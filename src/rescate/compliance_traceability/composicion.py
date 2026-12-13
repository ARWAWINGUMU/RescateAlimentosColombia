"""Conecta CUM con la aplicación: router, suscripción a eventos y adaptadores de IA.

`main.py` lo descubre solo (docs/architecture/contratos-frontera.md §4).
"""

import logging

from rescate.compliance_traceability.adapters.api import crear_router
from rescate.compliance_traceability.adapters.ia.agente import AgentePrevalidacionLangGraph
from rescate.compliance_traceability.adapters.ia.configuracion import ConfiguracionIACUM
from rescate.compliance_traceability.adapters.ia.embeddings import EmbeddingsGemini
from rescate.compliance_traceability.adapters.ia.gemini import (
    ConCortocircuito,
    ExtractorEtiquetasGemini,
)
from rescate.compliance_traceability.adapters.ia.redactor import RedactorHallazgosGemini
from rescate.compliance_traceability.adapters.persistence.auditoria import (
    RepositorioAuditoriaEnMemoria,
    RepositorioAuditoriaSql,
)
from rescate.compliance_traceability.adapters.persistence.corpus import (
    RepositorioCorpusEnMemoria,
    RepositorioCorpusSql,
)
from rescate.compliance_traceability.adapters.persistence.prevalidaciones import (
    RepositorioPrevalidacionesEnMemoria,
    RepositorioPrevalidacionesSql,
)
from rescate.compliance_traceability.application.auditoria import ServicioAuditoria
from rescate.compliance_traceability.application.corpus import RecuperadorVectorial
from rescate.compliance_traceability.application.prevalidacion import ServicioPrevalidacion
from rescate.shared.eventos import TODOS

log = logging.getLogger(__name__)


def registrar(app, deps) -> None:
    con_bd = deps.motor is not None
    repo_auditoria = RepositorioAuditoriaSql() if con_bd else RepositorioAuditoriaEnMemoria()
    repo_prevalidaciones = (
        RepositorioPrevalidacionesSql() if con_bd else RepositorioPrevalidacionesEnMemoria()
    )

    cfg = deps.configuracion
    cfg_ia = ConfiguracionIACUM()
    extractor = agente = None
    if cfg.gemini_api_key and cfg_ia.cum_agente:
        # El grafo tiene el límite global (20 s); los pasos, uno propio menor.
        embeddings = EmbeddingsGemini(cfg.gemini_api_key, cfg_ia.gemini_modelo_embeddings)
        # Sin base de datos el corpus está vacío: el agente extrae y no redacta hallazgos.
        repo_corpus = RepositorioCorpusSql() if con_bd else RepositorioCorpusEnMemoria()
        agente = ConCortocircuito(
            AgentePrevalidacionLangGraph(
                ExtractorEtiquetasGemini(
                    cfg.gemini_api_key, cfg.gemini_modelo, tiempo_limite_s=10.0
                ),
                RecuperadorVectorial(deps.unidad_de_trabajo, repo_corpus, embeddings),
                RedactorHallazgosGemini(cfg.gemini_api_key, cfg.gemini_modelo),
                tiempo_limite_s=cfg_ia.cum_agente_tiempo_limite_s,
                fragmentos_por_consulta=cfg_ia.cum_rag_fragmentos,
            )
        )
    elif cfg.gemini_api_key:
        extractor = ConCortocircuito(
            ExtractorEtiquetasGemini(cfg.gemini_api_key, cfg.gemini_modelo)
        )
    log.info(
        "cum_ia_configurada",
        extra={"ia": bool(extractor or agente), "agente": agente is not None},
    )

    auditoria = ServicioAuditoria(
        deps.unidad_de_trabajo, repo_auditoria, deps.autorizacion, deps.reloj
    )
    prevalidacion = ServicioPrevalidacion(
        deps.unidad_de_trabajo,
        repo_prevalidaciones,
        deps.autorizacion,
        deps.reloj,
        extractor,
        agente,
    )
    deps.bus.suscribir(TODOS, auditoria.asentar_evento)
    deps.extras["cum.auditoria"] = auditoria  # para pruebas y diagnósticos
    deps.extras["cum.prevalidacion"] = prevalidacion  # lo reutiliza el servidor MCP
    app.include_router(crear_router(auditoria, prevalidacion, deps.obtener_actor))
