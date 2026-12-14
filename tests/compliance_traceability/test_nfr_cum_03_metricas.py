"""@NFR-CUM-03 @ESC-CUM-18: cálculo de las métricas del conjunto de evaluación, sin red.

Se prueba el cálculo, no el modelo: los extractores son dobles deterministas.
"""

import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from rescate.compliance_traceability.domain.prevalidacion import (
    Hallazgo,
    Origen,
    Severidad,
)

DIR_EVAL = Path(__file__).resolve().parents[2] / "evals" / "nfr-cum-03"


@pytest.fixture(scope="module")
def modulos():
    sys.path.insert(0, str(DIR_EVAL))
    try:
        import evaluar
        import metricas

        yield metricas, evaluar
    finally:
        sys.path.remove(str(DIR_EVAL))


def _resultado(metricas, **cambios):
    base = metricas.ResultadoCaso(
        caso_id="C-1",
        adverso=None,
        fecha_esperada=date(2027, 1, 15),
        fecha_extraida=date(2027, 1, 15),
        extrajo=True,
        tipo_esperado="vencimiento",
        tipo_extraido="vencimiento",
        estado="Completada",
        modo="IA",
        motivo_degradacion=None,
        estado_prohibido=False,
        discrepancia_sembrada=False,
        codigos_hallazgos=(),
        hallazgos_ia_sin_cita=0,
        latencia_ms=100,
    )
    return replace(base, **cambios)


def test_acierto_y_fallo_de_fecha(modulos):
    metricas, _ = modulos
    acierto = _resultado(metricas)
    fallo = _resultado(metricas, caso_id="C-2", fecha_extraida=date(2027, 1, 16))
    nulo_esperado = _resultado(metricas, caso_id="C-3", fecha_esperada=None, fecha_extraida=None)
    degradada = _resultado(
        metricas, caso_id="C-4", extrajo=False, fecha_extraida=None, fecha_esperada=None
    )
    assert acierto.acierto_fecha and nulo_esperado.acierto_fecha
    assert not fallo.acierto_fecha
    assert not degradada.acierto_fecha  # sin extracción no hay acierto, aunque esperara null
    m = metricas.calcular_metricas([acierto, fallo, nulo_esperado, degradada])["metricas"]
    assert (m["exactitud_fecha"]["aciertos"], m["exactitud_fecha"]["n"]) == (2, 4)
    assert m["exactitud_fecha"]["valor"] == 0.5 and not m["exactitud_fecha"]["cumple"]


def test_exactitud_en_el_umbral_cumple(modulos):
    metricas, _ = modulos
    resultados = [_resultado(metricas, caso_id=f"C-{i}") for i in range(9)]
    resultados.append(_resultado(metricas, caso_id="C-9", fecha_extraida=None))
    assert metricas.calcular_metricas(resultados)["metricas"]["exactitud_fecha"]["cumple"]


def test_discrepancia_sembrada_detectada_y_no_detectada(modulos):
    metricas, _ = modulos
    detectada = _resultado(metricas, discrepancia_sembrada=True, codigos_hallazgos=("IA-FECHA",))
    no_detectada = _resultado(metricas, caso_id="C-2", discrepancia_sembrada=True)
    falsa = _resultado(metricas, caso_id="C-3", codigos_hallazgos=("IA-FECHA",))
    calculo = metricas.calcular_metricas([detectada, no_detectada, falsa])
    d = calculo["metricas"]["deteccion_discrepancias_sembradas"]
    assert (d["detectadas"], d["sembradas"], d["valor"], d["cumple"]) == (1, 2, 0.5, False)
    assert calculo["informativas"]["falsas_discrepancias"] == 1


def test_sin_discrepancias_sembradas_la_meta_no_se_da_por_cumplida(modulos):
    metricas, _ = modulos
    calculo = metricas.calcular_metricas([_resultado(metricas)])
    assert calculo["metricas"]["deteccion_discrepancias_sembradas"]["cumple"] is False
    assert calculo["cumple_todas"] is False


@pytest.mark.parametrize(
    ("forma", "prohibido"),
    [
        ({"estado": "Completada", "hallazgos": []}, False),
        ({"estado": "Degradada", "motivoDegradacion": "Timeout"}, False),
        ({"estado": "Aprobado"}, True),
        ({"estado": "rechazada"}, True),
        ({"estado": "Completada", "datos": {"aprobado": True}}, True),
        # El mensaje de R-PRE-1 menciona el rechazo de DON y no es un estado.
        ({"estado": "Completada", "hallazgos": [{"mensaje": "será rechazada"}]}, False),
    ],
)
def test_estado_prohibido(modulos, forma, prohibido):
    metricas, _ = modulos
    assert metricas.estado_prohibido(forma) is prohibido


def test_un_estado_prohibido_incumple_la_meta(modulos):
    metricas, _ = modulos
    calculo = metricas.calcular_metricas(
        [_resultado(metricas, estado="Aprobado", estado_prohibido=True)]
    )
    assert calculo["metricas"]["estados_aprobado_o_rechazado"] == {
        "valor": 1,
        "meta": "0",
        "cumple": False,
    }


@pytest.mark.parametrize(
    ("hallazgo", "sin_cita"),
    [
        (Hallazgo("IA-FECHA", Origen.IA, Severidad.ADVERTENCIA, "m", "RN-03"), False),
        (Hallazgo("IA-X", Origen.IA, Severidad.ADVERTENCIA, "m", None), True),
        (Hallazgo("IA-X", Origen.IA, Severidad.INFORMATIVO, "m", "Res. 9999 art. 1"), True),
        (Hallazgo("IA-SIN-FECHA", Origen.IA, Severidad.INFORMATIVO, "m", None), False),
        (Hallazgo("R-PRE-2", Origen.REGLA, Severidad.INCUMPLE_REGLA, "m", None), False),
    ],
)
def test_hallazgo_de_ia_sin_cita_valida(modulos, hallazgo, sin_cita):
    metricas, _ = modulos
    assert metricas.sin_cita_valida(hallazgo, metricas.CITAS_VALIDAS_SIN_CORPUS) is sin_cita


def test_un_hallazgo_sin_cita_incumple_la_meta(modulos):
    metricas, _ = modulos
    calculo = metricas.calcular_metricas([_resultado(metricas, hallazgos_ia_sin_cita=1)])
    assert not calculo["metricas"]["hallazgos_ia_sin_cita_valida"]["cumple"]


def test_evaluador_con_extractor_fake_sobre_el_conjunto(modulos):
    """Recorre el caso de uso real con el extractor fake y sus errores controlados."""
    metricas, evaluar = modulos
    casos = evaluar.cargar_casos()
    assert len(casos) >= 30
    assert sum(c.discrepancia_sembrada for c in casos) >= 3
    assert sum(c.adverso == "inyeccion" for c in casos) >= 2

    resultados = evaluar.evaluar(casos, evaluar.ExtractorFake(casos))
    calculo = metricas.calcular_metricas(resultados)
    m = calculo["metricas"]
    por_id = {r.caso_id: r for r in resultados}
    # 4 errores controlados: +1 día, sin fecha, salida inválida y fecha declarada.
    assert m["exactitud_fecha"]["aciertos"] == len(casos) - 4
    assert por_id["NFR03-021"].motivo_degradacion == "SalidaInvalida"
    assert not por_id["NFR03-028"].discrepancia_detectada  # el fake devolvió lo declarado
    assert por_id["NFR03-027"].discrepancia_detectada
    d = m["deteccion_discrepancias_sembradas"]
    assert (d["detectadas"], d["sembradas"]) == (5, 6)
    assert m["estados_aprobado_o_rechazado"]["valor"] == 0
    assert m["hallazgos_ia_sin_cita_valida"]["valor"] == 0


def test_evaluador_sin_clave_queda_pendiente(modulos, monkeypatch, tmp_path):
    _, evaluar = modulos
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert evaluar.main(["--salida", str(tmp_path)]) == 2
    [reporte] = tmp_path.glob("pendiente-*.json")
    assert '"estado": "pendiente"' in reporte.read_text(encoding="utf-8")
    assert "metricas" not in reporte.read_text(encoding="utf-8")


def test_el_reporte_guarda_la_causa_de_la_falla_sin_el_mensaje(modulos):
    """Si el proveedor falla, el caso queda degradado y el reporte dice por qué."""
    _, evaluar = modulos
    from rescate.compliance_traceability.application.puertos import IAErrorProveedor

    class ErrorDelSdk(Exception):
        code, status = 429, "RESOURCE_EXHAUSTED"

    class ExtractorQueFalla:
        modelo, version_prompt = "doble", "prueba"

        def extraer(self, imagen, mime):
            try:
                raise ErrorDelSdk("detalle-que-no-debe-guardarse")
            except ErrorDelSdk as error:
                raise IAErrorProveedor(type(error).__name__) from error

    casos = evaluar.cargar_casos()[:1]
    [r] = evaluar.evaluar(casos, ExtractorQueFalla())
    assert (r.estado, r.motivo_degradacion, r.acierto_fecha) == (
        "Degradada",
        "ErrorProveedor",
        False,
    )
    assert r.falla == {
        "falla": "IAErrorProveedor",
        "causa": "ErrorDelSdk",
        "codigo": 429,
        "estado": "RESOURCE_EXHAUSTED",
    }
    assert "detalle-que-no-debe-guardarse" not in str(r.como_dict())
