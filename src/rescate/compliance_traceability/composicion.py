"""Conecta CUM con la aplicación: router, suscripción a eventos y adaptador de IA.

`main.py` lo descubre solo (docs/architecture/contratos-frontera.md §4).
"""

import logging

from rescate.compliance_traceability.adapters.api import crear_router
from rescate.compliance_traceability.adapters.ia.gemini import (
    ConCortocircuito,
    ExtractorEtiquetasGemini,
)
from rescate.compliance_traceability.adapters.persistence.auditoria import (
    RepositorioAuditoriaEnMemoria,
    RepositorioAuditoriaSql,
)
from rescate.compliance_traceability.adapters.persistence.prevalidaciones import (
    RepositorioPrevalidacionesEnMemoria,
    RepositorioPrevalidacionesSql,
)
from rescate.compliance_traceability.application.auditoria import ServicioAuditoria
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
    extractor = None
    if cfg.gemini_api_key:
        extractor = ConCortocircuito(
            ExtractorEtiquetasGemini(cfg.gemini_api_key, cfg.gemini_modelo)
        )
    log.info("cum_ia_configurada", extra={"ia": extractor is not None})

    auditoria = ServicioAuditoria(
        deps.unidad_de_trabajo, repo_auditoria, deps.autorizacion, deps.reloj
    )
    prevalidacion = ServicioPrevalidacion(
        deps.unidad_de_trabajo, repo_prevalidaciones, deps.autorizacion, deps.reloj, extractor
    )
    deps.bus.suscribir(TODOS, auditoria.asentar_evento)
    deps.extras["cum.auditoria"] = auditoria  # para pruebas y diagnósticos
    deps.extras["cum.prevalidacion"] = prevalidacion  # lo reutiliza el servidor MCP
    app.include_router(crear_router(auditoria, prevalidacion, deps.obtener_actor))
