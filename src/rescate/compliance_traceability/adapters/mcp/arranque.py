"""Arranque del servidor MCP de CUM: habilitación, actor y dependencias.

Modelo de autorización (docs/architecture/mcp-cum.md §4):

- Deshabilitado por defecto: solo arranca con `CUM_MCP_HABILITADO=1`.
- Corre localmente, por stdio, como proceso hijo del cliente MCP del administrador. No
  abre puertos.
- El actor es un administrador fijo (`CUM_MCP_ADMIN_USUARIO`, `CUM_MCP_ADMIN_ORGANIZACION`).
  Cada llamada pasa por la autorización de la aplicación: con `AUTENTICACION=iam`, IAM
  comprueba que ese usuario sea administrador global activo; en modo `fake` (desarrollo)
  se confía en el perfil, como en la API.

Las dependencias se construyen igual que la aplicación (`rescate.main.create_app`): misma
configuración, `DATABASE_URL` o memoria, y los mismos `proveer` de cada contexto.
"""

import logging
import sys
from collections.abc import Mapping
from contextlib import redirect_stdout
from dataclasses import dataclass

from rescate.compliance_traceability.application.auditoria import ServicioAuditoria
from rescate.compliance_traceability.application.prevalidacion import ServicioPrevalidacion
from rescate.main import create_app
from rescate.shared.bd import crear_motor
from rescate.shared.config import Configuracion
from rescate.shared.contratos.autorizacion import Actor, Perfil
from rescate.shared.dependencias import Dependencias, construir

log = logging.getLogger(__name__)

VARIABLE_HABILITADO = "CUM_MCP_HABILITADO"
VARIABLE_USUARIO = "CUM_MCP_ADMIN_USUARIO"
VARIABLE_ORGANIZACION = "CUM_MCP_ADMIN_ORGANIZACION"


class ArranqueInvalido(Exception):
    """Falta habilitar el servidor o configurar el actor. El proceso sale con código 2."""


@dataclass(frozen=True)
class Componentes:
    auditoria: ServicioAuditoria
    prevalidacion: ServicioPrevalidacion
    actor: Actor
    deps: Dependencias


def habilitado(entorno: Mapping[str, str]) -> bool:
    return entorno.get(VARIABLE_HABILITADO, "").strip().lower() in {"1", "true", "si", "sí"}


def actor_desde_entorno(entorno: Mapping[str, str]) -> Actor:
    usuario = entorno.get(VARIABLE_USUARIO, "").strip()
    organizacion = entorno.get(VARIABLE_ORGANIZACION, "").strip()
    if not (usuario and organizacion):
        raise ArranqueInvalido(
            f"Defina {VARIABLE_USUARIO} y {VARIABLE_ORGANIZACION} con el administrador que consulta"
        )
    return Actor(usuario, organizacion, Perfil.ADMINISTRADOR)


def construir_componentes(entorno: Mapping[str, str], cfg: Configuracion) -> Componentes:
    if not habilitado(entorno):
        raise ArranqueInvalido(
            f"El servidor MCP de CUM está deshabilitado. Defina {VARIABLE_HABILITADO}=1 para "
            "usarlo (solo local, para el administrador)."
        )
    actor = actor_desde_entorno(entorno)
    # stdout es el canal del protocolo MCP: los logs y cualquier impresión de la composición
    # van a stderr (configurar_logs toma sys.stdout al momento de llamarse).
    with redirect_stdout(sys.stderr):
        deps = construir(cfg, crear_motor(cfg) if cfg.database_url else None)
        create_app(cfg, deps)  # corre proveer() y registrar() de cada contexto
    log.info(
        "cum_mcp_preparado",
        extra={"bd": deps.motor is not None, "autenticacion": cfg.autenticacion},
    )
    return Componentes(deps.extras["cum.auditoria"], deps.extras["cum.prevalidacion"], actor, deps)
