"""Caso de uso de prevalidación con respaldo de reglas (RF-CUM-04, RF-CUM-05, RN-09).

Las reglas corren siempre. La IA, si hay imagen, aporta datos extraídos y, con el agente
(E3), hallazgos normativos con cita ya validada (I-PRE-3); ante cualquier falla la
prevalidación termina `Degradada` en modo `Reglas` y el donante puede seguir.
"""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from rescate.compliance_traceability.application.puertos import (
    AgentePrevalidacion,
    AnalisisIA,
    ExtractorEtiquetas,
    FallaIA,
    IADeshabilitada,
    IAErrorProveedor,
    IASalidaInvalida,
    IATiempoAgotado,
    RepositorioPrevalidaciones,
)
from rescate.compliance_traceability.domain.prevalidacion import (
    Estado,
    LoteDeclarado,
    Modo,
    MotivoDegradacion,
    Prevalidacion,
    Traza,
)
from rescate.compliance_traceability.domain.reglas import aplicar_reglas, comparar_extraidos
from rescate.shared.contratos.autorizacion import Accion, Actor, Perfil, PuertoAutorizacion
from rescate.shared.contratos.unidad_de_trabajo import FabricaUnidadDeTrabajo
from rescate.shared.errores import NoAutorizado, NoEncontrado
from rescate.shared.eventos import EventoDominio

log = logging.getLogger(__name__)

_MOTIVOS: dict[type[FallaIA], MotivoDegradacion] = {
    IATiempoAgotado: MotivoDegradacion.TIMEOUT,
    IAErrorProveedor: MotivoDegradacion.ERROR_PROVEEDOR,
    IASalidaInvalida: MotivoDegradacion.SALIDA_INVALIDA,
    IADeshabilitada: MotivoDegradacion.IA_DESHABILITADA,
}


@dataclass(frozen=True)
class Imagen:
    contenido: bytes
    mime: str


def _motivo(falla: FallaIA) -> MotivoDegradacion:
    for tipo, motivo in _MOTIVOS.items():
        if isinstance(falla, tipo):
            return motivo
    return MotivoDegradacion.ERROR_PROVEEDOR


class ServicioPrevalidacion:
    def __init__(
        self,
        unidad_de_trabajo: FabricaUnidadDeTrabajo,
        repositorio: RepositorioPrevalidaciones,
        autorizacion: PuertoAutorizacion,
        reloj: Callable[[], datetime],
        extractor: ExtractorEtiquetas | None,
        agente: AgentePrevalidacion | None = None,
    ):
        self._uow = unidad_de_trabajo
        self._repo = repositorio
        self._autorizacion = autorizacion
        self._reloj = reloj
        self._extractor = extractor
        self._agente = agente  # si está, reemplaza al extractor solo (ADR-004, E3)

    def _analizar(self, lote: LoteDeclarado, imagen: Imagen) -> AnalisisIA:
        if self._agente is not None:
            return self._agente.analizar(lote, imagen.contenido, imagen.mime)
        assert self._extractor is not None
        return AnalisisIA(self._extractor.extraer(imagen.contenido, imagen.mime))

    def prevalidar(
        self,
        actor: Actor,
        lote: LoteDeclarado,
        lote_id: str | None = None,
        imagen: Imagen | None = None,
    ) -> Prevalidacion:
        if actor.perfil is not Perfil.DONANTE:
            raise NoAutorizado("perfil_incompatible", "Solo un donante prevalida lotes")
        self._autorizacion.autorizar(actor, Accion.PUBLICAR, lote_id).exigir()

        ahora = self._reloj()
        hallazgos = aplicar_reglas(lote, ahora)  # siempre (I-PRE-2)
        modo, estado, motivo, extraidos, traza = Modo.REGLAS, Estado.COMPLETADA, None, None, Traza()

        if imagen is not None:
            ia = self._agente or self._extractor
            if ia is None:
                estado, motivo = Estado.DEGRADADA, MotivoDegradacion.IA_DESHABILITADA
            else:
                inicio = time.perf_counter()
                analisis = None
                try:
                    analisis = self._analizar(lote, imagen)
                    extraidos, modo = analisis.datos_extraidos, Modo.IA
                    hallazgos += comparar_extraidos(lote, extraidos)
                    hallazgos += analisis.hallazgos
                except FallaIA as falla:
                    estado, motivo = Estado.DEGRADADA, _motivo(falla)
                    log.warning(
                        "prevalidacion_degradada",
                        extra={"motivo": motivo.value, "error": type(falla).__name__},
                    )
                traza = Traza(
                    modelo=ia.modelo,
                    version_prompt=ia.version_prompt,
                    latencia_ms=round((time.perf_counter() - inicio) * 1000),
                    descartados=analisis.descartados if analisis else 0,
                    version_corpus=analisis.version_corpus if analisis else None,
                )

        prevalidacion = Prevalidacion(
            id=str(uuid4()),
            lote_id=lote_id,
            usuario_id=actor.usuario_id,
            organizacion_id=actor.organizacion_id,
            lote=lote,
            modo=modo,
            estado=estado,
            hallazgos=tuple(hallazgos),
            creada_en=ahora.astimezone(UTC).isoformat(),
            motivo_degradacion=motivo,
            datos_extraidos=extraidos,
            traza=traza,
        )
        tipo = (
            "PrevalidacionCompletada" if estado is Estado.COMPLETADA else "PrevalidacionDegradada"
        )
        with self._uow() as uow:
            self._repo.guardar(uow, prevalidacion)
            uow.registrar_evento(
                EventoDominio(
                    tipo,
                    "CUM",
                    prevalidacion.id,
                    {
                        "prevalidacionId": prevalidacion.id,
                        "loteId": lote_id,
                        "resultado": prevalidacion.resumen(),
                        "modo": modo.value,
                    },
                    actor_id=actor.usuario_id,
                    ocurrido_en=ahora,
                )
            )
        log.info(
            "prevalidacion_registrada",
            extra={
                "prevalidacionId": prevalidacion.id,
                "modo": modo.value,
                "estado": estado.value,
                "hallazgos": len(hallazgos),
                "latenciaMs": traza.latencia_ms,
                "descartados": traza.descartados,
            },
        )
        return prevalidacion

    def consultar(self, actor: Actor, prevalidacion_id: str) -> Prevalidacion:
        with self._uow() as uow:
            prevalidacion = self._repo.obtener(uow, prevalidacion_id)
        visible = prevalidacion is not None and (
            prevalidacion.organizacion_id == actor.organizacion_id
            or actor.perfil is Perfil.ADMINISTRADOR
        )
        if not visible:
            raise NoEncontrado("prevalidacion_no_encontrada", "No existe la prevalidación")
        if actor.perfil is Perfil.ADMINISTRADOR and prevalidacion.organizacion_id != (
            actor.organizacion_id
        ):
            self._autorizacion.autorizar(actor, Accion.ADMINISTRAR).exigir()
        return prevalidacion
