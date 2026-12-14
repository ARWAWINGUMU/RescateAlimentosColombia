"""Router HTTP de CUM (specs/004-compliance-traceability/contracts/api.md)."""

import base64
import binascii
import unicodedata
from datetime import date
from decimal import Decimal
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Path
from pydantic import AfterValidator, BaseModel, Field, StringConstraints, field_validator

from rescate.compliance_traceability.adapters.persistence.prevalidaciones import (
    prevalidacion_a_dict,
)
from rescate.compliance_traceability.application.auditoria import Expediente, ServicioAuditoria
from rescate.compliance_traceability.application.prevalidacion import (
    Imagen,
    ServicioPrevalidacion,
)
from rescate.compliance_traceability.domain.auditoria import RegistroAuditoria
from rescate.compliance_traceability.domain.prevalidacion import LoteDeclarado, TipoFecha
from rescate.shared.contratos.autorizacion import Actor

MAX_IMAGEN_BYTES = 5 * 1024 * 1024
MIMES_ADMITIDOS = ("image/jpeg", "image/png", "image/webp")
AVISO = "Resultado consultivo: no aprueba ni rechaza el lote (RN-12)."

# Límites de entrada (docs/security/vector-cum.md, SEG-CUM-06 y SEG-CUM-14). Un byte nulo
# llegaba a PostgreSQL y respondía 500; un texto desmedido se guardaba completo, y en el
# expediente, además, quedaba para siempre en la cadena de auditoría.
PATRON_IDENTIFICADOR = r"^[A-Za-z0-9._:-]+$"
MAX_IDENTIFICADOR = 128
_SALTOS = frozenset("\t\n\r")


def _sin_controles(valor: str) -> str:
    """Rechaza caracteres de control (incluido el byte nulo) en campos de una línea."""
    if any(unicodedata.category(c) == "Cc" for c in valor):
        raise ValueError("El texto contiene caracteres de control")
    return valor


def _sin_controles_salvo_saltos(valor: str) -> str:
    if any(unicodedata.category(c) == "Cc" and c not in _SALTOS for c in valor):
        raise ValueError("El texto contiene caracteres de control")
    return valor


Codigo = Annotated[
    str, StringConstraints(min_length=1, max_length=20), AfterValidator(_sin_controles)
]
Descripcion = Annotated[
    str,
    StringConstraints(min_length=1, max_length=500),
    AfterValidator(_sin_controles_salvo_saltos),
]
Conservacion = Annotated[
    str,
    StringConstraints(max_length=200),
    AfterValidator(_sin_controles_salvo_saltos),
]
IdReferencia = Annotated[
    str, StringConstraints(max_length=MAX_IDENTIFICADOR, pattern=PATRON_IDENTIFICADOR)
]
Identificador = Annotated[
    str, Path(min_length=1, max_length=MAX_IDENTIFICADOR, pattern=PATRON_IDENTIFICADOR)
]


class ImagenEtiqueta(BaseModel):
    mime: Literal["image/jpeg", "image/png", "image/webp"]
    base64: str = Field(min_length=1)

    @field_validator("base64")
    @classmethod
    def _tamano(cls, valor: str) -> str:
        try:
            contenido = base64.b64decode(valor, validate=True)
        except (binascii.Error, ValueError) as error:
            raise ValueError("La imagen no está en base64 válido") from error
        if len(contenido) > MAX_IMAGEN_BYTES:
            raise ValueError("La imagen supera 5 MB")
        return valor

    def a_imagen(self) -> Imagen:
        return Imagen(base64.b64decode(self.base64), self.mime)


class SolicitudPrevalidacion(BaseModel):
    loteId: IdReferencia | None = None
    categoria: Codigo
    descripcion: Descripcion
    cantidad: Decimal
    unidad: Codigo
    fechaLimite: date
    tipoFecha: TipoFecha
    conservacion: Conservacion | None = None
    imagen: ImagenEtiqueta | None = None


class CitaRespuesta(BaseModel):
    fragmentoId: str
    norma: str
    seccion: str
    url: str


class HallazgoRespuesta(BaseModel):
    codigo: str
    origen: str
    severidad: str
    mensaje: str
    regla: str | None
    # Fragmentos del corpus normativo que sustentan el hallazgo (I-PRE-3). Todo hallazgo
    # normativo de la IA trae al menos uno; los de reglas, el de su norma si la hay.
    citas: list[CitaRespuesta] = []


class DatosExtraidosRespuesta(BaseModel):
    producto: str | None
    fechaLimite: date | None
    tipoFecha: str | None
    porConfirmar: bool


class PrevalidacionRespuesta(BaseModel):
    prevalidacionId: str
    loteId: str | None
    modo: Literal["IA", "Reglas"]
    estado: Literal["Completada", "Degradada"]
    motivoDegradacion: str | None
    datosExtraidos: DatosExtraidosRespuesta | None
    hallazgos: list[HallazgoRespuesta]
    creadaEn: str
    aviso: str = AVISO


class RegistroRespuesta(BaseModel):
    secuencia: int
    idEvento: str
    tipo: str
    contexto: str
    agregadoId: str
    actorId: str | None
    ocurridoEn: str
    registradoEn: str
    datos: dict[str, Any]
    huellaAnterior: str
    huella: str


class IntegridadRespuesta(BaseModel):
    integra: bool
    primerRegistroRoto: int | None
    verificados: int


class ExpedienteRespuesta(BaseModel):
    identificador: str
    integridad: IntegridadRespuesta
    registros: list[RegistroRespuesta]


def _registro(r: RegistroAuditoria) -> dict[str, Any]:
    return {
        "secuencia": r.secuencia,
        "idEvento": r.id_evento,
        "tipo": r.tipo,
        "contexto": r.contexto,
        "agregadoId": r.agregado_id,
        "actorId": r.actor_id,
        "ocurridoEn": r.ocurrido_en,
        "registradoEn": r.registrado_en,
        "datos": dict(r.datos),
        "huellaAnterior": r.huella_anterior,
        "huella": r.huella,
    }


def _expediente(e: Expediente) -> dict[str, Any]:
    return {
        "identificador": e.identificador,
        "integridad": {
            "integra": e.integridad.integra,
            "primerRegistroRoto": e.integridad.primer_registro_roto,
            "verificados": e.integridad.verificados,
        },
        "registros": [_registro(r) for r in e.registros],
    }


def crear_router(
    auditoria: ServicioAuditoria, prevalidacion: ServicioPrevalidacion, obtener_actor
) -> APIRouter:
    router = APIRouter(tags=["Cumplimiento y trazabilidad"])
    actor_dep = Depends(obtener_actor)

    @router.get(
        "/auditoria/expedientes/{identificador}",
        operation_id="consultarExpediente",
        response_model=ExpedienteRespuesta,
    )
    def consultar_expediente(identificador: Identificador, actor: Actor = actor_dep):
        return _expediente(auditoria.consultar_expediente(actor, identificador))

    @router.post(
        "/prevalidaciones",
        status_code=201,
        operation_id="prevalidarLote",
        response_model=PrevalidacionRespuesta,
    )
    def prevalidar(entrada: SolicitudPrevalidacion, actor: Actor = actor_dep):
        lote = LoteDeclarado(
            categoria=entrada.categoria,
            descripcion=entrada.descripcion,
            cantidad=entrada.cantidad,
            unidad=entrada.unidad,
            fecha_limite=entrada.fechaLimite,
            tipo_fecha=entrada.tipoFecha,
            conservacion=entrada.conservacion,
        )
        resultado = prevalidacion.prevalidar(
            actor,
            lote,
            entrada.loteId,
            entrada.imagen.a_imagen() if entrada.imagen else None,
        )
        return prevalidacion_a_dict(resultado)

    @router.get(
        "/prevalidaciones/{prevalidacionId}",
        operation_id="consultarPrevalidacion",
        response_model=PrevalidacionRespuesta,
    )
    def consultar_prevalidacion(prevalidacionId: Identificador, actor: Actor = actor_dep):
        return prevalidacion_a_dict(prevalidacion.consultar(actor, prevalidacionId))

    return router
