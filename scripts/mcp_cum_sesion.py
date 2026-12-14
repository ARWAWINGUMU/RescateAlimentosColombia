"""Sesión de ejemplo con el servidor MCP de CUM usando el cliente oficial del SDK.

Lanza el servidor por stdio en modo `--demo` (memoria), lista las herramientas y llama a
cada una, más tres casos negativos. Imprime cada solicitud y la respuesta tal como la
devuelve el SDK (JSON), para registrarla como evidencia en docs/architecture/mcp-cum.md.

Ejecutar desde la raíz del repositorio:

    uv run python scripts/mcp_cum_sesion.py
"""

import json
import sys
import tempfile

import anyio
from mcp import ClientSession, StdioServerParameters, stdio_client

ENTORNO = {
    "CUM_MCP_HABILITADO": "1",
    "CUM_MCP_ADMIN_USUARIO": "u-admin-demo",
    "CUM_MCP_ADMIN_ORGANIZACION": "plataforma",
    "AUTENTICACION": "fake",
    "DATABASE_URL": "",  # --demo exige memoria
}


def _imprimir(titulo: str, valor) -> None:
    print(f"### {titulo}")
    print(json.dumps(valor, ensure_ascii=False, indent=2))
    print()


def _id_prevalidacion(errlog) -> str:
    errlog.seek(0)
    for linea in errlog.read().splitlines():
        if '"cum_mcp_demo"' in linea:
            return json.loads(linea)["prevalidacionId"]
    raise RuntimeError("El servidor no registró los datos de demostración")


async def sesion() -> None:
    parametros = StdioServerParameters(
        command=sys.executable,
        args=["-m", "rescate.compliance_traceability.adapters.mcp", "--demo"],
        env=ENTORNO,
    )
    with tempfile.TemporaryFile("w+", encoding="utf-8") as errlog:
        async with stdio_client(parametros, errlog=errlog) as (lectura, escritura):
            async with ClientSession(lectura, escritura) as sesion:
                inicio = await sesion.initialize()
                _imprimir(
                    "initialize -> serverInfo",
                    inicio.server_info.model_dump(by_alias=True, exclude_none=True),
                )
                herramientas = await sesion.list_tools()
                _imprimir(
                    "tools/list",
                    herramientas.model_dump(by_alias=True, exclude_none=True),
                )
                llamadas = [
                    ("consultar_expediente", {"identificador": "lote-demo-1"}),
                    ("consultar_prevalidacion", {"prevalidacion_id": _id_prevalidacion(errlog)}),
                    ("consultar_expediente", {"identificador": "lote-1'; DROP TABLE x"}),
                    ("consultar_expediente", {"identificador": "lote-que-no-existe"}),
                    ("prevalidar_lote", {"categoria": "CAT-01"}),
                ]
                for nombre, argumentos in llamadas:
                    resultado = await sesion.call_tool(nombre, argumentos)
                    _imprimir(
                        f"tools/call {nombre} {json.dumps(argumentos, ensure_ascii=False)}",
                        resultado.model_dump(by_alias=True, exclude_none=True),
                    )


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    anyio.run(sesion)
