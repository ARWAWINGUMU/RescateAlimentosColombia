"""Puertos de salida de CUM. Sin frameworks (ADR-001): los implementan los adaptadores."""

from dataclasses import dataclass
from typing import Protocol

from rescate.compliance_traceability.domain.auditoria import RegistroAuditoria
from rescate.compliance_traceability.domain.corpus import FragmentoNormativo, HallazgoPropuesto
from rescate.compliance_traceability.domain.prevalidacion import (
    DatosExtraidos,
    Hallazgo,
    LoteDeclarado,
    Prevalidacion,
)
from rescate.shared.contratos.unidad_de_trabajo import UnidadDeTrabajo


class RepositorioAuditoria(Protocol):
    def bloquear_cadena(self, uow: UnidadDeTrabajo) -> None:
        """Serializa el asiento hasta el fin de la transacción (research R3)."""
        ...

    def existe(self, uow: UnidadDeTrabajo, id_evento: str) -> bool: ...
    def ultima_huella(self, uow: UnidadDeTrabajo) -> str | None: ...
    def agregar(self, uow: UnidadDeTrabajo, registro: RegistroAuditoria) -> RegistroAuditoria:
        """Agrega al final de la cadena y devuelve el registro con su secuencia."""
        ...

    def buscar_por_referencia(
        self, uow: UnidadDeTrabajo, identificador: str
    ) -> list[RegistroAuditoria]:
        """Registros con el identificador en sus referencias, en orden de secuencia."""
        ...

    def todos_en_orden(self, uow: UnidadDeTrabajo) -> list[RegistroAuditoria]: ...


class RepositorioPrevalidaciones(Protocol):
    def guardar(self, uow: UnidadDeTrabajo, prevalidacion: Prevalidacion) -> None: ...
    def obtener(self, uow: UnidadDeTrabajo, prevalidacion_id: str) -> Prevalidacion | None: ...


# --- Extractor de etiquetas (IA) y sus fallas tipadas (research R7) -----------------------


class FallaIA(Exception):
    """Base: la IA no dio un resultado utilizable. El caso de uso responde con reglas."""


class IATiempoAgotado(FallaIA):
    """Superó el tiempo límite, o el cortocircuito está abierto."""


class IAErrorProveedor(FallaIA):
    """El proveedor respondió con error o no se pudo conectar."""


class IASalidaInvalida(FallaIA):
    """La respuesta no cumple el esquema esperado."""


class IADeshabilitada(FallaIA):
    """No hay clave configurada o la IA está apagada por configuración."""


class ExtractorEtiquetas(Protocol):
    modelo: str
    version_prompt: str

    def extraer(self, imagen: bytes, mime: str) -> DatosExtraidos:
        """Lee producto, fecha límite y tipo de fecha. Lanza una subclase de `FallaIA`."""
        ...


# --- RAG normativo (ADR-004, E3) ----------------------------------------------------------


class ProveedorEmbeddings(Protocol):
    """Convierte texto en vectores de `dimension` componentes, normalizados (norma 1).

    Lanza una subclase de `FallaIA`. Documentos y consultas se embeben por separado porque
    algunos modelos distinguen la tarea."""

    modelo: str
    dimension: int

    def embeber_documentos(self, textos: list[str]) -> list[list[float]]: ...
    def embeber_consulta(self, texto: str) -> list[float]: ...


@dataclass(frozen=True)
class FragmentoIndexado:
    fragmento: FragmentoNormativo
    huella: str
    modelo_embedding: str


class RepositorioCorpus(Protocol):
    """Fragmentos del corpus con su *embedding* (pgvector en `cum.fragmento_normativo`)."""

    def indexados(self, uow: UnidadDeTrabajo) -> list[FragmentoIndexado]: ...
    def guardar(
        self,
        uow: UnidadDeTrabajo,
        fragmento: FragmentoNormativo,
        modelo_embedding: str,
        vector: list[float],
    ) -> None:
        """Inserta o reemplaza por `fragmento.id`."""
        ...

    def eliminar(self, uow: UnidadDeTrabajo, ids: list[str]) -> None: ...
    def buscar(
        self, uow: UnidadDeTrabajo, vector: list[float], modelo_embedding: str, k: int
    ) -> list[FragmentoNormativo]:
        """Los `k` fragmentos más cercanos por coseno, solo del mismo modelo de embeddings."""
        ...


@dataclass(frozen=True)
class Recuperacion:
    fragmentos: tuple[FragmentoNormativo, ...]
    version_corpus: str | None


class RecuperadorNormativo(Protocol):
    def recuperar(self, consulta: str, k: int) -> Recuperacion:
        """Fragmentos pertinentes para la consulta. Lanza una subclase de `FallaIA`."""
        ...


class RedactorHallazgos(Protocol):
    """Redacta hallazgos normativos que citan los fragmentos recibidos, por su id."""

    modelo: str
    version_prompt: str

    def redactar(
        self,
        lote: LoteDeclarado,
        extraidos: DatosExtraidos,
        fragmentos: tuple[FragmentoNormativo, ...],
    ) -> list[HallazgoPropuesto]:
        """Lanza una subclase de `FallaIA`. Las citas se validan después, en el dominio."""
        ...


# --- Agente de prevalidación --------------------------------------------------------------


@dataclass(frozen=True)
class AnalisisIA:
    """Lo que aporta la IA a una prevalidación: datos extraídos y hallazgos con cita ya
    validados (I-PRE-3), más lo que va a la traza."""

    datos_extraidos: DatosExtraidos
    hallazgos: tuple[Hallazgo, ...] = ()
    descartados: int = 0
    version_corpus: str | None = None


class AgentePrevalidacion(Protocol):
    """Extrae, recupera normativa, redacta y valida citas. Ante cualquier falla lanza una
    subclase de `FallaIA` y el caso de uso responde con reglas (RN-09)."""

    modelo: str
    version_prompt: str

    def analizar(self, lote: LoteDeclarado, imagen: bytes, mime: str) -> AnalisisIA: ...
