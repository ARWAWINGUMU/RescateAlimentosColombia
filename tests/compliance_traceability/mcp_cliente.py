"""Cliente MCP de prueba: lanza el servidor de CUM por stdio con el SDK oficial."""

import json
import sys
import tempfile
from collections.abc import Awaitable, Callable
from typing import Any

import anyio
from mcp import ClientSession, StdioServerParameters, stdio_client

MODULO = "rescate.compliance_traceability.adapters.mcp"

ENTORNO_BASE = {
    "CUM_MCP_HABILITADO": "1",
    "CUM_MCP_ADMIN_USUARIO": "u-admin",
    "CUM_MCP_ADMIN_ORGANIZACION": "plataforma",
    "AUTENTICACION": "fake",
    "ENTORNO": "pruebas",
    "OUTBOX_INTERVALO_S": "0",
    "DATABASE_URL": "",
    "GEMINI_API_KEY": "",
}


def lineas_de_log(errlog) -> list[dict[str, Any]]:
    errlog.seek(0)
    lineas = []
    for linea in errlog.read().splitlines():
        try:
            lineas.append(json.loads(linea))
        except ValueError:
            continue
    return lineas


def con_sesion(
    escenario: Callable[[ClientSession, Any], Awaitable[Any]],
    *,
    demo: bool = False,
    entorno: dict[str, str] | None = None,
    cwd: str | None = None,
) -> Any:
    """Ejecuta `escenario(sesion, errlog)` contra un servidor recién lanzado y lo cierra."""

    async def correr() -> Any:
        parametros = StdioServerParameters(
            command=sys.executable,
            args=["-m", MODULO, *(["--demo"] if demo else [])],
            env={**ENTORNO_BASE, **(entorno or {})},
            cwd=cwd,
        )
        with tempfile.TemporaryFile("w+", encoding="utf-8") as errlog:
            async with stdio_client(parametros, errlog=errlog) as (lectura, escritura):
                async with ClientSession(lectura, escritura) as sesion:
                    await sesion.initialize()
                    return await escenario(sesion, errlog)

    return anyio.run(correr)


def texto(resultado) -> str:
    return " ".join(c.text for c in resultado.content if c.type == "text")


def claves(valor: Any) -> set[str]:
    """Todas las claves de un JSON anidado."""
    if isinstance(valor, dict):
        return set(valor) | {k for v in valor.values() for k in claves(v)}
    if isinstance(valor, list):
        return {k for v in valor for k in claves(v)}
    return set()
