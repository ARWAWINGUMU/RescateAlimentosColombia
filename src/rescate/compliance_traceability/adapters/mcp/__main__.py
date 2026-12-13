"""Punto de entrada: `python -m rescate.compliance_traceability.adapters.mcp [--demo]`.

Transporte stdio: el cliente MCP (p. ej. Claude Code) lanza este proceso y habla por su
entrada y salida estándar. Ver docs/architecture/mcp-cum.md.
"""

import argparse
import os
import sys

from rescate.compliance_traceability.adapters.mcp.arranque import (
    ArranqueInvalido,
    construir_componentes,
)
from rescate.compliance_traceability.adapters.mcp.servidor import crear_servidor
from rescate.shared.config import Configuracion


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m rescate.compliance_traceability.adapters.mcp",
        description="Servidor MCP de solo lectura de CUM (stdio).",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Siembra un expediente y una prevalidación de ejemplo (solo en memoria).",
    )
    args = parser.parse_args(argv)
    try:
        componentes = construir_componentes(os.environ, Configuracion())
        if args.demo:
            from rescate.compliance_traceability.adapters.mcp.demo import sembrar

            sembrar(componentes)
    except ArranqueInvalido as error:
        print(f"rescate-cum MCP: {error}", file=sys.stderr)
        return 2
    servidor = crear_servidor(componentes.auditoria, componentes.prevalidacion, componentes.actor)
    servidor.run("stdio")
    return 0


if __name__ == "__main__":
    sys.exit(main())
