"""Métricas de NFR-CUM-03 a partir del resultado de cada caso. Sin red ni dependencias extra.

Las cuatro metas salen de `docs/specs/compliance-traceability/requirements.md`:

- exactitud de la fecha límite extraída: >= 90 % de coincidencia exacta;
- hallazgos de IA publicados sin cita válida: 0;
- resultados con estado "aprobado" o "rechazado": 0;
- discrepancias de fecha sembradas que se detectan: >= 90 %.
"""

from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass
from datetime import date
from typing import Any

from rescate.compliance_traceability.domain.prevalidacion import (
    Estado,
    Hallazgo,
    Origen,
    Severidad,
)

META_EXACTITUD = 0.90
META_DETECCION = 0.90
CODIGO_DISCREPANCIA = "IA-FECHA"
ESTADOS_PERMITIDOS = frozenset(e.value for e in Estado)

# Citas verificables hoy. Mientras no exista el corpus normativo del RAG, los hallazgos IA-*
# los genera el dominio y solo pueden citar reglas de negocio del proyecto (RN-01 a RN-12,
# docs/plan/propuesta.md). Cuando exista el corpus, se pasan sus identificadores.
CITAS_VALIDAS_SIN_CORPUS = frozenset(f"RN-{n:02d}" for n in range(1, 13))


def requiere_cita(hallazgo: Hallazgo) -> bool:
    """Un hallazgo de IA requiere cita si afirma algo normativo: si cita una regla o si su
    severidad pasa de informativa (FR-010, I-PRE-3). Los de origen Regla no se cuentan."""
    if hallazgo.origen is not Origen.IA:
        return False
    return hallazgo.regla is not None or hallazgo.severidad is not Severidad.INFORMATIVO


def sin_cita_valida(hallazgo: Hallazgo, citas_validas: frozenset[str]) -> bool:
    return requiere_cita(hallazgo) and hallazgo.regla not in citas_validas


def estado_prohibido(forma: Mapping[str, Any]) -> bool:
    """`forma` es la prevalidación serializada como la publica la API. Se revisan el estado y
    las claves, no los mensajes: R-PRE-1 avisa que DON rechazará la publicación, y eso no es
    un estado de la prevalidación."""

    def claves(valor: Any) -> Iterable[str]:
        if isinstance(valor, Mapping):
            for clave, interno in valor.items():
                yield str(clave).lower()
                yield from claves(interno)
        elif isinstance(valor, list | tuple):
            for interno in valor:
                yield from claves(interno)

    if forma.get("estado") not in ESTADOS_PERMITIDOS:
        return True
    return any("aprob" in c or "rechaz" in c for c in claves(forma))


@dataclass(frozen=True)
class ResultadoCaso:
    caso_id: str
    adverso: str | None
    fecha_esperada: date | None
    fecha_extraida: date | None
    extrajo: bool  # la IA respondió (modo IA); False si la prevalidación se degradó
    tipo_esperado: str | None
    tipo_extraido: str | None
    estado: str
    modo: str
    motivo_degradacion: str | None
    estado_prohibido: bool
    discrepancia_sembrada: bool
    codigos_hallazgos: tuple[str, ...]
    hallazgos_ia_sin_cita: int
    latencia_ms: int | None
    producto_extraido: str | None = None
    falla: dict[str, Any] | None = None  # causa de la degradación, sin mensajes del proveedor

    @property
    def acierto_fecha(self) -> bool:
        return self.extrajo and self.fecha_extraida == self.fecha_esperada

    @property
    def discrepancia_detectada(self) -> bool:
        return CODIGO_DISCREPANCIA in self.codigos_hallazgos

    def como_dict(self) -> dict[str, Any]:
        datos = asdict(self)
        for clave in ("fecha_esperada", "fecha_extraida"):
            datos[clave] = datos[clave].isoformat() if datos[clave] else None
        datos["codigos_hallazgos"] = list(self.codigos_hallazgos)
        datos["acierto_fecha"] = self.acierto_fecha
        datos["discrepancia_detectada"] = self.discrepancia_detectada
        return datos


def _proporcion(numerador: int, denominador: int) -> float | None:
    return round(numerador / denominador, 4) if denominador else None


def _percentil(valores: list[int], p: float) -> int | None:
    """Percentil por rango más cercano; None si no hay valores."""
    if not valores:
        return None
    ordenados = sorted(valores)
    indice = max(0, min(len(ordenados) - 1, -(-len(ordenados) * p // 100) - 1))
    return ordenados[int(indice)]


def calcular_metricas(resultados: list[ResultadoCaso]) -> dict[str, Any]:
    n = len(resultados)
    aciertos = sum(r.acierto_fecha for r in resultados)
    sembradas = [r for r in resultados if r.discrepancia_sembrada]
    detectadas = sum(r.discrepancia_detectada for r in sembradas)
    sin_cita = sum(r.hallazgos_ia_sin_cita for r in resultados)
    prohibidos = sum(r.estado_prohibido for r in resultados)

    exactitud = _proporcion(aciertos, n)
    deteccion = _proporcion(detectadas, len(sembradas))
    metricas = {
        "exactitud_fecha": {
            "valor": exactitud,
            "aciertos": aciertos,
            "n": n,
            "meta": f">= {META_EXACTITUD:.0%}",
            "cumple": exactitud is not None and exactitud >= META_EXACTITUD,
        },
        "hallazgos_ia_sin_cita_valida": {
            "valor": sin_cita,
            "meta": "0",
            "cumple": sin_cita == 0,
        },
        "estados_aprobado_o_rechazado": {
            "valor": prohibidos,
            "meta": "0",
            "cumple": prohibidos == 0,
        },
        "deteccion_discrepancias_sembradas": {
            "valor": deteccion,
            "detectadas": detectadas,
            "sembradas": len(sembradas),
            "meta": f">= {META_DETECCION:.0%}",
            # Sin discrepancias sembradas la meta no se puede evaluar: no se da por cumplida.
            "cumple": deteccion is not None and deteccion >= META_DETECCION,
        },
    }
    latencias = [r.latencia_ms for r in resultados if r.latencia_ms is not None]
    no_sembradas = [r for r in resultados if not r.discrepancia_sembrada]
    con_tipo = [r for r in resultados if r.extrajo and r.tipo_esperado is not None]
    informativas = {
        "degradadas": sum(not r.extrajo for r in resultados),
        "falsas_discrepancias": sum(r.discrepancia_detectada for r in no_sembradas),
        "exactitud_tipo_fecha": _proporcion(
            sum(r.tipo_extraido == r.tipo_esperado for r in con_tipo), len(con_tipo)
        ),
        "latencia_extractor_ms": {
            "p50": _percentil(latencias, 50),
            "p95": _percentil(latencias, 95),
            "max": max(latencias) if latencias else None,
            "nota": "Latencia del extractor en el caso de uso, en serie y sin carga; "
            "no es la medición de NFR-CUM-01.",
        },
    }
    return {
        "metricas": metricas,
        "cumple_todas": all(m["cumple"] for m in metricas.values()),
        "informativas": informativas,
    }
