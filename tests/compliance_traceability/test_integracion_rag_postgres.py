"""RAG de CUM con PostgreSQL + pgvector real: migración, indexación idempotente, búsqueda
por coseno y prevalidación con el agente (extractor y redactor dobles, sin red)."""

import pytest
from sqlalchemy import text

from rescate.compliance_traceability.adapters.ia.agente import (
    AgentePrevalidacionLangGraph,
    armar_consulta,
)
from rescate.compliance_traceability.adapters.ia.corpus_markdown import cargar_corpus
from rescate.compliance_traceability.adapters.ia.embeddings import EmbeddingsDeterministas
from rescate.compliance_traceability.adapters.persistence.corpus import (
    RepositorioCorpusEnMemoria,
    RepositorioCorpusSql,
)
from rescate.compliance_traceability.adapters.persistence.prevalidaciones import (
    RepositorioPrevalidacionesSql,
)
from rescate.compliance_traceability.application.corpus import (
    IndexadorCorpus,
    RecuperadorVectorial,
)
from rescate.compliance_traceability.application.prevalidacion import ServicioPrevalidacion
from rescate.compliance_traceability.domain.corpus import HallazgoPropuesto
from rescate.compliance_traceability.domain.prevalidacion import Estado, Modo
from rescate.shared.bd import crear_motor
from rescate.shared.fakes import AutorizacionFake
from rescate.shared.migraciones import aplicar
from rescate.shared.uow import AlmacenEnMemoria, UnidadDeTrabajoEnMemoria, UnidadDeTrabajoSql

from .test_rag_agente import (
    AHORA,
    ART_8_NUM_2,
    DONANTE,
    EXTRAIDOS,
    IMAGEN,
    INVENTADO,
    LOTE,
    ExtractorDoble,
)

pytestmark = pytest.mark.integracion


class RedactorQueCita:
    modelo, version_prompt = "redactor-doble", "hallazgos-v1"

    def redactar(self, lote, extraidos, fragmentos):
        return [
            HallazgoPropuesto("Advertencia", "Con cita", (fragmentos[0].id,)),
            HallazgoPropuesto("Informativo", "Inventada", (INVENTADO,)),
        ]


@pytest.fixture
def motor(cfg, url_bd):
    cfg.database_url = url_bd
    motor = crear_motor(cfg)
    aplicar(motor)
    with motor.begin() as c:
        c.execute(text("TRUNCATE cum.fragmento_normativo, cum.prevalidacion"))
    yield motor
    motor.dispose()


def test_la_migracion_crea_la_extension_y_la_columna_vectorial(motor):
    with motor.connect() as c:
        extension = c.execute(
            text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
        ).scalar_one_or_none()
        tipo = c.execute(
            text(
                "SELECT format_type(atttypid, atttypmod) FROM pg_attribute "
                "WHERE attrelid = 'cum.fragmento_normativo'::regclass AND attname = 'embedding'"
            )
        ).scalar_one()
    assert extension is not None and tipo == "vector(768)"


def test_indexa_idempotente_busca_por_coseno_y_el_agente_cita_lo_recuperado(motor):
    uow = lambda: UnidadDeTrabajoSql(motor)  # noqa: E731
    repo, embeddings = RepositorioCorpusSql(), EmbeddingsDeterministas()
    corpus = cargar_corpus()
    indexador = IndexadorCorpus(uow, repo, embeddings)
    primera = indexador.indexar(corpus)
    segunda = indexador.indexar(corpus)
    assert primera.nuevos == len(corpus)
    assert (segunda.nuevos, segunda.actualizados, segunda.sin_cambios) == (0, 0, len(corpus))
    with motor.connect() as c:
        assert c.execute(text("SELECT count(*) FROM cum.fragmento_normativo")).scalar_one() == (
            len(corpus)
        )

    recuperador = RecuperadorVectorial(uow, repo, embeddings)
    recuperacion = recuperador.recuperar(armar_consulta(LOTE, EXTRAIDOS), 4)
    ids = [f.id for f in recuperacion.fragmentos]
    assert len(ids) == 4 and ART_8_NUM_2 in ids
    assert recuperacion.version_corpus == primera.version_corpus
    # Mismo orden que el repositorio en memoria: pgvector y el coseno de Python coinciden.
    almacen = AlmacenEnMemoria()
    memoria = RepositorioCorpusEnMemoria()
    IndexadorCorpus(lambda: UnidadDeTrabajoEnMemoria(almacen), memoria, embeddings).indexar(corpus)
    en_memoria = RecuperadorVectorial(
        lambda: UnidadDeTrabajoEnMemoria(almacen), memoria, embeddings
    ).recuperar(armar_consulta(LOTE, EXTRAIDOS), 4)
    assert [f.id for f in en_memoria.fragmentos] == ids

    agente = AgentePrevalidacionLangGraph(ExtractorDoble(), recuperador, RedactorQueCita())
    servicio = ServicioPrevalidacion(
        uow, RepositorioPrevalidacionesSql(), AutorizacionFake(), lambda: AHORA, None, agente
    )
    p = servicio.prevalidar(DONANTE, LOTE, imagen=IMAGEN)
    assert (p.modo, p.estado, p.traza.descartados) == (Modo.IA, Estado.COMPLETADA, 1)
    with motor.connect() as c:
        guardada = c.execute(
            text("SELECT datos FROM cum.prevalidacion WHERE id = :id"), {"id": p.id}
        ).scalar_one()
    [normativo] = [h for h in guardada["hallazgos"] if h["codigo"] == "IA-NORMA"]
    assert normativo["citas"][0]["fragmentoId"] == ids[0]
    assert guardada["traza"]["descartados"] == 1
    assert guardada["traza"]["versionCorpus"] == primera.version_corpus


def test_si_el_corpus_no_responde_la_prevalidacion_sigue_con_reglas(motor):
    """@RN-09: el recuperador falla (tabla inaccesible) y la prevalidación se degrada."""
    uow = lambda: UnidadDeTrabajoSql(motor)  # noqa: E731

    class RepoRoto(RepositorioCorpusSql):
        def buscar(self, uow, vector, modelo_embedding, k):
            uow.conexion.execute(text("SELECT * FROM cum.no_existe"))

    agente = AgentePrevalidacionLangGraph(
        ExtractorDoble(),
        RecuperadorVectorial(uow, RepoRoto(), EmbeddingsDeterministas()),
        RedactorQueCita(),
    )
    servicio = ServicioPrevalidacion(
        uow, RepositorioPrevalidacionesSql(), AutorizacionFake(), lambda: AHORA, None, agente
    )
    p = servicio.prevalidar(DONANTE, LOTE, imagen=IMAGEN)
    assert (p.modo, p.estado, p.motivo_degradacion.value) == (
        Modo.REGLAS,
        Estado.DEGRADADA,
        "ErrorProveedor",
    )
