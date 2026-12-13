"""Indexación idempotente del corpus normativo y recuperación por similitud (RAG, E3)."""

import logging
from dataclasses import dataclass

from rescate.compliance_traceability.application.puertos import (
    FallaIA,
    IAErrorProveedor,
    ProveedorEmbeddings,
    Recuperacion,
    RepositorioCorpus,
)
from rescate.compliance_traceability.domain.corpus import FragmentoNormativo, version_corpus
from rescate.shared.contratos.unidad_de_trabajo import FabricaUnidadDeTrabajo

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class ResumenIndexacion:
    nuevos: int
    actualizados: int
    sin_cambios: int
    eliminados: int
    version_corpus: str


class IndexadorCorpus:
    """Embebe solo lo nuevo o lo que cambió (texto, cita o modelo) y borra lo que ya no está
    en el corpus. Correrlo dos veces seguidas no llama al proveedor la segunda vez."""

    def __init__(
        self,
        unidad_de_trabajo: FabricaUnidadDeTrabajo,
        repositorio: RepositorioCorpus,
        embeddings: ProveedorEmbeddings,
    ):
        self._uow, self._repo, self._embeddings = unidad_de_trabajo, repositorio, embeddings

    def indexar(self, fragmentos: list[FragmentoNormativo]) -> ResumenIndexacion:
        ids = [f.id for f in fragmentos]
        if len(set(ids)) != len(ids):
            repetidos = sorted({i for i in ids if ids.count(i) > 1})
            raise ValueError(f"Identificadores de fragmento repetidos: {repetidos}")
        modelo = self._embeddings.modelo
        with self._uow() as uow:
            previos = {i.fragmento.id: i for i in self._repo.indexados(uow)}
        pendientes = [
            f
            for f in fragmentos
            if f.id not in previos
            or previos[f.id].huella != f.huella()
            or previos[f.id].modelo_embedding != modelo
        ]
        # Fuera de la transacción: el proveedor puede tardar y no debe retener la conexión.
        vectores = (
            self._embeddings.embeber_documentos([_texto_a_embeber(f) for f in pendientes])
            if pendientes
            else []
        )
        sobrantes = sorted(set(previos) - set(ids))
        with self._uow() as uow:
            for fragmento, vector in zip(pendientes, vectores, strict=True):
                self._repo.guardar(uow, fragmento, modelo, vector)
            if sobrantes:
                self._repo.eliminar(uow, sobrantes)
        nuevos = sum(1 for f in pendientes if f.id not in previos)
        resumen = ResumenIndexacion(
            nuevos=nuevos,
            actualizados=len(pendientes) - nuevos,
            sin_cambios=len(fragmentos) - len(pendientes),
            eliminados=len(sobrantes),
            version_corpus=version_corpus((f.id, f.huella()) for f in fragmentos),
        )
        log.info("corpus_indexado", extra={**resumen.__dict__, "modelo": modelo})
        return resumen


def _texto_a_embeber(f: FragmentoNormativo) -> str:
    return f"{f.norma}, {f.seccion}. {f.texto}"


class RecuperadorVectorial:
    """Implementa `RecuperadorNormativo`: embebe la consulta y busca por coseno."""

    def __init__(
        self,
        unidad_de_trabajo: FabricaUnidadDeTrabajo,
        repositorio: RepositorioCorpus,
        embeddings: ProveedorEmbeddings,
    ):
        self._uow, self._repo, self._embeddings = unidad_de_trabajo, repositorio, embeddings

    def recuperar(self, consulta: str, k: int) -> Recuperacion:
        vector = self._embeddings.embeber_consulta(consulta)
        modelo = self._embeddings.modelo
        try:
            with self._uow() as uow:
                fragmentos = self._repo.buscar(uow, vector, modelo, k)
                indexados = self._repo.indexados(uow)
        except FallaIA:
            raise
        except Exception as error:  # base caída o sin migrar: la IA se degrada, no rompe
            raise IAErrorProveedor(f"Corpus no disponible: {type(error).__name__}") from error
        version = version_corpus(
            (i.fragmento.id, i.huella) for i in indexados if i.modelo_embedding == modelo
        )
        return Recuperacion(tuple(fragmentos), version if indexados else None)
