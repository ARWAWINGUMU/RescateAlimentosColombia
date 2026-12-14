"""Repositorios de prevalidaciones: PostgreSQL y memoria, y su forma serializada."""

import json
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import text

from rescate.compliance_traceability.domain.prevalidacion import (
    CitaNormativa,
    DatosExtraidos,
    Estado,
    Hallazgo,
    LoteDeclarado,
    Modo,
    MotivoDegradacion,
    Origen,
    Prevalidacion,
    Severidad,
    TipoFecha,
    Traza,
)
from rescate.shared.contratos.unidad_de_trabajo import UnidadDeTrabajo


def prevalidacion_a_dict(p: Prevalidacion) -> dict[str, Any]:
    """Forma JSON de una prevalidación: la usan la persistencia y la API (contracts/api.md)."""
    extraidos = p.datos_extraidos
    return {
        "prevalidacionId": p.id,
        "loteId": p.lote_id,
        "usuarioId": p.usuario_id,
        "organizacionId": p.organizacion_id,
        "loteDeclarado": {
            "categoria": p.lote.categoria,
            "descripcion": p.lote.descripcion,
            "cantidad": str(p.lote.cantidad),
            "unidad": p.lote.unidad,
            "fechaLimite": p.lote.fecha_limite.isoformat(),
            "tipoFecha": p.lote.tipo_fecha.value,
            "conservacion": p.lote.conservacion,
        },
        "modo": p.modo.value,
        "estado": p.estado.value,
        "motivoDegradacion": p.motivo_degradacion.value if p.motivo_degradacion else None,
        "datosExtraidos": None
        if extraidos is None
        else {
            "producto": extraidos.producto,
            "fechaLimite": extraidos.fecha_limite.isoformat() if extraidos.fecha_limite else None,
            "tipoFecha": extraidos.tipo_fecha.value if extraidos.tipo_fecha else None,
            "porConfirmar": extraidos.por_confirmar,
        },
        "hallazgos": [
            {
                "codigo": h.codigo,
                "origen": h.origen.value,
                "severidad": h.severidad.value,
                "mensaje": h.mensaje,
                "regla": h.regla,
                "citas": [
                    {
                        "fragmentoId": c.fragmento_id,
                        "norma": c.norma,
                        "seccion": c.seccion,
                        "url": c.url,
                    }
                    for c in h.citas
                ],
            }
            for h in p.hallazgos
        ],
        "traza": {
            "modelo": p.traza.modelo,
            "versionPrompt": p.traza.version_prompt,
            "latenciaMs": p.traza.latencia_ms,
            "descartados": p.traza.descartados,
            "versionCorpus": p.traza.version_corpus,
        },
        "creadaEn": p.creada_en,
    }


def _fecha(valor: str | None) -> date | None:
    return date.fromisoformat(valor) if valor else None


def prevalidacion_desde_dict(d: dict[str, Any]) -> Prevalidacion:
    lote, extraidos, traza = d["loteDeclarado"], d["datosExtraidos"], d["traza"]
    return Prevalidacion(
        id=d["prevalidacionId"],
        lote_id=d["loteId"],
        usuario_id=d["usuarioId"],
        organizacion_id=d["organizacionId"],
        lote=LoteDeclarado(
            categoria=lote["categoria"],
            descripcion=lote["descripcion"],
            cantidad=Decimal(lote["cantidad"]),
            unidad=lote["unidad"],
            fecha_limite=date.fromisoformat(lote["fechaLimite"]),
            tipo_fecha=TipoFecha(lote["tipoFecha"]),
            conservacion=lote["conservacion"],
        ),
        modo=Modo(d["modo"]),
        estado=Estado(d["estado"]),
        hallazgos=tuple(
            Hallazgo(
                h["codigo"],
                Origen(h["origen"]),
                Severidad(h["severidad"]),
                h["mensaje"],
                h["regla"],
                # Las prevalidaciones de E2 se guardaron sin citas.
                tuple(
                    CitaNormativa(c["fragmentoId"], c["norma"], c["seccion"], c["url"])
                    for c in h.get("citas", [])
                ),
            )
            for h in d["hallazgos"]
        ),
        creada_en=d["creadaEn"],
        motivo_degradacion=MotivoDegradacion(d["motivoDegradacion"])
        if d["motivoDegradacion"]
        else None,
        datos_extraidos=None
        if extraidos is None
        else DatosExtraidos(
            producto=extraidos["producto"],
            fecha_limite=_fecha(extraidos["fechaLimite"]),
            tipo_fecha=TipoFecha(extraidos["tipoFecha"]) if extraidos["tipoFecha"] else None,
            por_confirmar=extraidos["porConfirmar"],
        ),
        traza=Traza(
            modelo=traza["modelo"],
            version_prompt=traza["versionPrompt"],
            latencia_ms=traza["latenciaMs"],
            descartados=traza["descartados"],
            version_corpus=traza.get("versionCorpus"),
        ),
    )


class RepositorioPrevalidacionesSql:
    def guardar(self, uow: UnidadDeTrabajo, prevalidacion: Prevalidacion) -> None:
        uow.conexion.execute(
            text(
                """
                INSERT INTO cum.prevalidacion (id, lote_id, organizacion_id, creada_en, datos)
                VALUES (:id, :lote, :organizacion, :creada, CAST(:datos AS jsonb))
                """
            ),
            {
                "id": prevalidacion.id,
                "lote": prevalidacion.lote_id,
                "organizacion": prevalidacion.organizacion_id,
                "creada": prevalidacion.creada_en,
                "datos": json.dumps(prevalidacion_a_dict(prevalidacion), ensure_ascii=False),
            },
        )

    def obtener(self, uow: UnidadDeTrabajo, prevalidacion_id: str) -> Prevalidacion | None:
        datos = uow.conexion.execute(
            text("SELECT datos FROM cum.prevalidacion WHERE id = :id"), {"id": prevalidacion_id}
        ).scalar_one_or_none()
        return prevalidacion_desde_dict(datos) if datos is not None else None


class RepositorioPrevalidacionesEnMemoria:
    def __init__(self) -> None:
        self.prevalidaciones: dict[str, Prevalidacion] = {}

    def guardar(self, uow: UnidadDeTrabajo, prevalidacion: Prevalidacion) -> None:
        self.prevalidaciones[prevalidacion.id] = prevalidacion
        uow.al_revertir(lambda: self.prevalidaciones.pop(prevalidacion.id, None))

    def obtener(self, uow: UnidadDeTrabajo, prevalidacion_id: str) -> Prevalidacion | None:
        return self.prevalidaciones.get(prevalidacion_id)
