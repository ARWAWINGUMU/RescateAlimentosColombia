"""La matriz debe seguir apuntando a escenarios y pruebas existentes."""

import ast
import re
from pathlib import Path


def test_matriz_res():
    raiz = Path(__file__).resolve().parents[1]
    docs = raiz / "docs/specs/reservations-logistics"
    feature = (docs / "scenarios.feature").read_text(encoding="utf8")
    matriz = (docs / "evidencia-e3.md").read_text(encoding="utf8")
    assert sorted(re.findall(r"@ESC-RES-[0-9]+", feature)) == sorted(
        "@" + i for i in re.findall(r"ESC-RES-[0-9]+", matriz)
    )
    enlaces = re.findall(r"\[(test_\w+)\]\(../../../(tests/[^)]+)\)", matriz)
    assert len(enlaces) >= 16
    for nombre, archivo in enlaces:
        modulo = ast.parse((raiz / archivo).read_text(encoding="utf8"))
        assert nombre in {n.name for n in modulo.body if isinstance(n, ast.FunctionDef)}
