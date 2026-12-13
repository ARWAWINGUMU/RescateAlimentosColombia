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


def test_disponibilidad_mensual():
    from datetime import datetime, timedelta

    import pytest
    from evals.nfr.disponibilidad import COT, consolidar

    inicio = datetime(2026, 11, 1, tzinfo=COT)
    fin = datetime(2026, 12, 1, tzinfo=COT)
    serie = [(inicio + timedelta(minutes=i), True) for i in range(42984)]
    r = consolidar(2026, 11, serie, fin)
    assert r["cumple"] and r["ausentes"] == 216 and r["porcentaje"] == 99.5
    serie[-1] = (serie[-1][0], False)
    assert not consolidar(2026, 11, serie, fin)["cumple"]
    with pytest.raises(ValueError):
        consolidar(2026, 11, serie[:1] * 2, fin)
    with pytest.raises(ValueError):
        consolidar(2026, 11, [], inicio)


def test_sonda_res(monkeypatch):
    from evals.nfr import sonda_res

    monkeypatch.setattr(sonda_res, "sesion", lambda: {})

    def ejecutar(estado):
        respuestas = iter(
            [
                (estado, dict(reservaId="r", estado="activa")),
                (200, dict(reservaId="r", estado="cancelada")),
            ]
        )
        monkeypatch.setattr(sonda_res, "post", lambda *args: next(respuestas))
        return sonda_res.medir(123)

    assert ejecutar(201)["esperada"]
    assert not ejecutar(200)["esperada"]
    assert not ejecutar(503)["esperada"]


def test_intervalo_piloto():
    import pytest
    from evals.nfr.corte import piloto

    datos = [
        '{"fecha":"2026-12-13T16:33:00+00:00","esperada":false}',
        '{"fecha":"2026-12-13T16:35:00+00:00","esperada":true}',
    ]
    r = piloto(datos)
    assert (r["minutos"], r["ausentes"], r["exitos"], r["fallos"]) == (3, 1, 1, 1)
    with pytest.raises(ValueError):
        piloto(datos * 2)
