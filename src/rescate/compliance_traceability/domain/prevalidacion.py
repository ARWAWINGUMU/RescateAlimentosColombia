"""Prevalidación consultiva de un lote (RF-CUM-04, RF-CUM-05; domain.md §3.3).

El resultado nunca aprueba ni rechaza (I-PRE-1, RN-12): no existe ese estado.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum


class TipoFecha(StrEnum):
    VENCIMIENTO = "vencimiento"
    DURACION_MINIMA = "duracionMinima"
    ESTIMADA = "estimada"


class Modo(StrEnum):
    IA = "IA"
    REGLAS = "Reglas"


class Estado(StrEnum):
    COMPLETADA = "Completada"
    DEGRADADA = "Degradada"


class MotivoDegradacion(StrEnum):
    TIMEOUT = "Timeout"
    ERROR_PROVEEDOR = "ErrorProveedor"
    SALIDA_INVALIDA = "SalidaInvalida"
    IA_DESHABILITADA = "IADeshabilitada"


class Origen(StrEnum):
    REGLA = "Regla"
    IA = "IA"


class Severidad(StrEnum):
    INCUMPLE_REGLA = "IncumpleRegla"
    ADVERTENCIA = "Advertencia"
    INFORMATIVO = "Informativo"


@dataclass(frozen=True)
class LoteDeclarado:
    categoria: str
    descripcion: str
    cantidad: Decimal
    unidad: str
    fecha_limite: date
    tipo_fecha: TipoFecha
    conservacion: str | None = None


@dataclass(frozen=True)
class DatosExtraidos:
    """Lo que la IA leyó de la etiqueta. Queda por confirmar y nunca reemplaza lo
    declarado (I-PRE-4)."""

    producto: str | None
    fecha_limite: date | None
    tipo_fecha: TipoFecha | None
    por_confirmar: bool = True


@dataclass(frozen=True)
class CitaNormativa:
    """Referencia a un fragmento del corpus normativo (domain.md §2, §3.4)."""

    fragmento_id: str
    norma: str
    seccion: str
    url: str


@dataclass(frozen=True)
class Hallazgo:
    codigo: str
    origen: Origen
    severidad: Severidad
    mensaje: str
    regla: str | None = None
    citas: tuple[CitaNormativa, ...] = ()


@dataclass(frozen=True)
class Traza:
    modelo: str | None = None
    version_prompt: str | None = None
    latencia_ms: int | None = None
    descartados: int = 0
    version_corpus: str | None = None


@dataclass(frozen=True)
class Prevalidacion:
    id: str
    lote_id: str | None
    usuario_id: str
    organizacion_id: str
    lote: LoteDeclarado
    modo: Modo
    estado: Estado
    hallazgos: tuple[Hallazgo, ...]
    creada_en: str  # ISO 8601 UTC
    motivo_degradacion: MotivoDegradacion | None = None
    datos_extraidos: DatosExtraidos | None = None
    traza: Traza = field(default_factory=Traza)

    def __post_init__(self) -> None:
        if (self.estado is Estado.DEGRADADA) != (self.motivo_degradacion is not None):
            raise ValueError("Solo una prevalidación degradada lleva motivo (I-PRE-5)")
        if self.estado is Estado.DEGRADADA and self.modo is not Modo.REGLAS:
            raise ValueError("Una prevalidación degradada queda en modo Reglas (I-PRE-5)")
        if self.datos_extraidos is not None and self.modo is not Modo.IA:
            raise ValueError("Solo el modo IA tiene datos extraídos")

    def resumen(self) -> dict[str, int]:
        """Conteo por severidad: lo que viaja en el evento como `resultado`."""
        return {s.value: sum(1 for h in self.hallazgos if h.severidad is s) for s in Severidad}
