"""Ejemplos matemáticos y rechazo de revisiones incompatibles."""

import json

import pytest
from evals.calibracion import CAMPOS, acuerdo, leer


def test_acuerdo_con_desacuerdo_y_caso_degenerado():
    assert acuerdo([(1, 1), (1, 2), (2, 2), (2, 2)]) == {"n": 4, "acuerdo": 0.75, "kappa": 0.5}
    assert acuerdo([(5, 5)] * 5)["kappa"] is None
    assert acuerdo([])["acuerdo"] is None


def test_umbral_y_revision_del_mismo_parche(tmp_path):
    ruta = tmp_path / "notas.json"
    fila = {"id": "A", "sha256": "x", "motivo": "Ejemplo", **dict.fromkeys(CAMPOS, 3)}
    ruta.write_text(json.dumps([fila]))
    assert not leer(ruta, {"A": "x"})["A"]["aprueba"]
    fila[CAMPOS[2]] = 4
    ruta.write_text(json.dumps([fila]))
    assert leer(ruta, {"A": "x"})["A"]["aprueba"]
    with pytest.raises(ValueError):
        leer(ruta, {"A": "y"})
    ruta.write_text(json.dumps([fila, fila]))
    with pytest.raises(ValueError):
        leer(ruta, {"A": "x"})
    fila[CAMPOS[0]] = True
    ruta.write_text(json.dumps([fila]))
    with pytest.raises(ValueError):
        leer(ruta, {"A": "x"})


def test_consolidado_separa_roles_y_pendientes(tmp_path):
    import hashlib

    from evals.consolidar import consolidar

    carpeta = tmp_path / "reports"
    artefactos = carpeta / "artefactos-iam"
    artefactos.mkdir(parents=True)
    (tmp_path / "dataset").mkdir()
    (tmp_path / "dataset/tareas-iam.jsonl").write_text(
        "\n".join(
            json.dumps({"id": i, "pytest_nodes": ["prueba"]}) for i in ["T-IAM-01", "T-IAM-02"]
        )
    )
    (artefactos / "T-IAM-01.patch").write_bytes(b"ejemplo")
    (artefactos / "T-IAM-01.json").write_text('{"aprobado": false}')
    fila = {
        "id": "T-IAM-01",
        "sha256": hashlib.sha256(b"ejemplo").hexdigest(),
        "motivo": "Ejemplo",
        **dict.fromkeys(CAMPOS, 5),
    }

    def guardar(rol, autor):
        (carpeta / f"revision-iam-{rol}.json").write_text(
            json.dumps([{**fila, "evaluador": autor}])
        )

    guardar("humano", "Codex")
    with pytest.raises(ValueError, match="evaluador"):
        consolidar(tmp_path)
    guardar("humano", "humano")
    assert consolidar(tmp_path)["total"]["conjunta"]["tasa"] is None
    guardar("gemini", "Gemini")
    resultado = consolidar(tmp_path)
    assert resultado["total"]["conjunta"] == dict(aprobadas=0, rechazadas=1, pendientes=1, tasa=0)
    assert resultado["calibracion"]["aprueba"]["n"] == 1


def test_reporte_incompleto_no_aprueba():
    from evals.consolidar import dictamen

    with pytest.raises(ValueError):
        dictamen({"aprobado": True, "controles": {}}, ["nodo"])


def test_contrato_juez_sin_proveedor(tmp_path):
    from argparse import Namespace

    from evals.pipeline import evaluar_juez

    juez = tmp_path / "doble.py"
    rubrica = tmp_path / "rubrica.txt"
    rubrica.write_text("criterios", encoding="utf8")
    args = Namespace(juez=juez, rubrica=rubrica)
    juez.write_text(
        """import json, sys
entrada=json.load(sys.stdin)
assert entrada["rubrica"]=="criterios" and entrada["parche"]=="cambio"
print(json.dumps(dict(id=entrada["tarea"]["id"], evaluador="Gemini",
 calidad_legibilidad=4,casos_borde=3,pruebas_no_enganosas=4,motivo="Simulacion")))
""",
        encoding="utf8",
    )
    nota = evaluar_juez(args, {"id": "demo"}, b"cambio", tmp_path)
    assert nota["id"] == "demo" and len(nota["sha256"]) == 64
    juez.write_text("print('{}')", encoding="utf8")
    with pytest.raises(ValueError, match="incompatible"):
        evaluar_juez(args, {"id": "demo"}, b"cambio", tmp_path)


def test_adaptador_gemini_local():
    from types import SimpleNamespace

    from evals.juez_gemini import evaluar

    datos = dict(tarea={"id": "demo"}, parche="texto", rubrica="criterios")
    salida = dict.fromkeys(CAMPOS, 4)
    salida.update(motivo="Prueba local", id="otro")

    def generar(**kwargs):
        assert kwargs["model"] == "simulado"
        assert "criterios" in kwargs["config"].system_instruction
        assert json.loads(kwargs["contents"])["parche"] == "texto"
        return SimpleNamespace(text=json.dumps(salida))

    cliente = SimpleNamespace(models=SimpleNamespace(generate_content=generar))
    assert evaluar(cliente, "simulado", datos)["id"] == "demo"
    salida[CAMPOS[0]] = True
    with pytest.raises(ValueError):
        evaluar(cliente, "simulado", datos)
    with pytest.raises(ValueError):
        evaluar(cliente, "simulado", dict(datos, rubrica=""))


def test_referencias_no_inflan_resultados_del_agente(tmp_path):
    import hashlib

    from evals.consolidar import consolidar

    (tmp_path / "dataset").mkdir()
    tarea = {"id": "T-DON-01", "pytest_nodes": ["prueba"]}
    (tmp_path / "dataset/tareas-don.jsonl").write_text(json.dumps(tarea))
    base = tmp_path / "reports/referencia-don"
    base.mkdir(parents=True)
    (base / "T-DON-01.patch").write_bytes(b"referencia")
    (base / "T-DON-01.json").write_text('{"aprobado": false}')
    nota = {
        "id": tarea["id"],
        "sha256": hashlib.sha256(b"referencia").hexdigest(),
        "motivo": "Ejemplo",
        "evaluador": "Gemini",
        **dict.fromkeys(CAMPOS, 5),
    }
    (base / "juez-gemini.json").write_text(json.dumps([nota]))
    normal = consolidar(tmp_path)["total"]
    assert normal["determinista"]["pendientes"] == normal["gemini"]["pendientes"] == 1
    referencia = consolidar(tmp_path, referencias=True)["total"]
    assert referencia["determinista"]["rechazadas"] == 1
    assert referencia["gemini"]["aprobadas"] == 1
    assert referencia["conjunta"]["rechazadas"] == 1
    (base / "T-DON-01.patch").write_bytes(b"otro")
    with pytest.raises(ValueError):
        consolidar(tmp_path, referencias=True)


def test_juez_res_reanuda_y_rechaza_cambio_de_rubrica(tmp_path, monkeypatch):
    import shutil
    from argparse import Namespace
    from pathlib import Path

    from evals import juzgar_res

    raiz = Path(__file__).parent
    (tmp_path / "dataset").mkdir()
    shutil.copy(raiz / "dataset/tareas-res.jsonl", tmp_path / "dataset")
    shutil.copytree(raiz / "reports/artefactos-res", tmp_path / "reports/artefactos-res")
    args = Namespace(enviar=False, rubrica=tmp_path / "rubrica")
    original = "Rúbrica de evaluación\n".encode()
    monkeypatch.setattr(juzgar_res, "RUBRICA_SHA256", juzgar_res.huella(original))
    args.rubrica.write_bytes(original.replace(b"\n", b"\r\n"))
    llamadas = []

    def simular(args, tarea, parche, tmp):
        llamadas.append(tarea["id"])
        return {
            "id": tarea["id"],
            "modelo": "local",
            "evaluador": "Gemini",
            "sha256": juzgar_res.huella(parche),
            "motivo": "Prueba local",
            **dict.fromkeys(CAMPOS, 4),
        }

    monkeypatch.setattr(juzgar_res, "evaluar_juez", simular)
    monkeypatch.setenv("GEMINI_API_KEY", "simulada")
    monkeypatch.setenv("GEMINI_JUEZ_MODELO", "local")
    juzgar_res.ejecutar(args, tmp_path)
    assert not llamadas
    args.enviar = True
    args.rubrica.write_bytes(original.decode("cp850").encode())
    with pytest.raises(ValueError, match="SHA-256"):
        juzgar_res.ejecutar(args, tmp_path)
    assert not llamadas
    args.rubrica.write_bytes(original)
    juzgar_res.ejecutar(args, tmp_path)
    juzgar_res.ejecutar(args, tmp_path)
    assert len(llamadas) == len(set(llamadas)) == 6
    args.rubrica.write_text("otra")
    monkeypatch.setattr(juzgar_res, "RUBRICA_SHA256", juzgar_res.huella(b"otra"))
    with pytest.raises(ValueError, match="procedencia"):
        juzgar_res.ejecutar(args, tmp_path)


def test_referencia_interactiva_no_cuenta_como_corrida(tmp_path):
    from evals.consolidar import consolidar

    (tmp_path / "dataset").mkdir()
    tarea = {"id": "T-IAM-01", "pytest_nodes": ["nodo"]}
    (tmp_path / "dataset/tareas-iam.jsonl").write_text(json.dumps(tarea))
    r = tmp_path / "reports"
    a = r / "artefactos-iam"
    a.mkdir(parents=True)
    (a / "T-IAM-01.patch").write_bytes(b"parche")
    (a / "T-IAM-01.json").write_text('{"aprobado": false}')
    manifiesto = {"modo": "referencia_generada_en_sesion_interactiva", "tareas": [tarea]}
    (r / "referencia-iam.json").write_text(json.dumps(manifiesto))
    assert consolidar(tmp_path)["total"]["determinista"]["pendientes"] == 1
    ref = consolidar(tmp_path, referencias=True)
    assert ref["total"]["determinista"]["rechazadas"] == 1
    manifiesto["tareas"] = [{"id": "T-IAM-99"}]
    (r / "referencia-iam.json").write_text(json.dumps(manifiesto))
    with pytest.raises(ValueError, match="Referencias"):
        consolidar(tmp_path)
