"""Pruebas del validador de la Skill eval-task-writer (skills/eval-task-writer/scripts)."""

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
SCRIPT = RAIZ / "skills/eval-task-writer/scripts/validar_tareas.py"

_spec = importlib.util.spec_from_file_location("validar_tareas", SCRIPT)
vt = importlib.util.module_from_spec(_spec)
sys.modules["validar_tareas"] = vt  # dataclasses resuelve el módulo por su nombre
_spec.loader.exec_module(vt)

PRUEBA = "tests/cum/test_reglas.py"
CODIGO = "src/rescate/cum/reglas.py"


def tarea(**cambios) -> dict:
    base = {
        "id": "T-CUM-01",
        "tipo": "correccion_defecto",
        "prompt": f"Corrige {CODIGO} y agrega test_litro_no_genera_hallazgo en {PRUEBA}.",
        "archivos_permitidos": [CODIGO, PRUEBA],
        "criterios_aceptacion": ["aplicar_reglas con unidad litro devuelve []."],
        "pytest_nodes": [f"{PRUEBA}::test_litro_no_genera_hallazgo"],
    }
    return {**base, **cambios}


@pytest.fixture
def repo(tmp_path) -> Path:
    (tmp_path / "src/rescate/cum").mkdir(parents=True)
    (tmp_path / CODIGO).write_text("UNIDADES = {'kg'}\n", encoding="utf-8")
    (tmp_path / "tests/cum").mkdir(parents=True)
    (tmp_path / PRUEBA).write_text("def test_existente():\n    assert True\n", encoding="utf-8")
    return tmp_path


def validar(repo: Path, *tareas: dict, nombre="tareas-cum.jsonl", **kwargs):
    archivo = repo / nombre
    archivo.write_text(
        "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tareas), encoding="utf-8"
    )
    return vt.validar(archivo, repo, **kwargs)


def codigos(hallazgos) -> list[str]:
    return [h.codigo for h in hallazgos]


def test_una_tarea_completa_no_tiene_errores(repo):
    hallazgos = validar(repo, tarea())
    assert not [h for h in hallazgos if h.es_error]


@pytest.mark.parametrize("campo", vt.CAMPOS)
def test_cada_campo_es_obligatorio(repo, campo):
    incompleta = {k: v for k, v in tarea().items() if k != campo}
    assert ("CAMPO-FALTANTE", campo) in {(h.codigo, h.mensaje) for h in validar(repo, incompleta)}


def test_listas_vacias_y_tipos_incorrectos(repo):
    hallazgos = validar(repo, tarea(pytest_nodes=[], criterios_aceptacion="texto", prompt=" "))
    assert codigos(hallazgos).count("TIPO-CAMPO") == 3


@pytest.mark.parametrize(
    ("cambios", "codigo"),
    [
        ({"id": "T-CUM-1"}, "ID-FORMATO"),
        ({"id": "TAREA-01"}, "ID-FORMATO"),
        ({"id": "T-RES-01"}, "ID-CONTEXTO"),
        ({"tipo": "bugfix"}, "TIPO-NO-PERMITIDO"),
        ({"tipo": "casos-borde"}, "TIPO-NO-PERMITIDO"),
    ],
)
def test_identificador_y_tipo(repo, cambios, codigo):
    assert codigo in codigos(validar(repo, tarea(**cambios)))


def test_id_duplicado(repo):
    assert "ID-DUPLICADO" in codigos(validar(repo, tarea(), tarea()))


def test_el_contexto_sale_del_nombre_o_del_argumento(repo):
    otra = tarea(id="T-RES-01")
    assert "ID-CONTEXTO" not in codigos(validar(repo, otra, nombre="tareas.jsonl"))
    assert "ID-CONTEXTO" in codigos(validar(repo, otra, nombre="tareas.jsonl", contexto="CUM"))


def test_todos_los_tipos_permitidos_pasan(repo):
    for tipo in sorted(vt.TIPOS):
        assert "TIPO-NO-PERMITIDO" not in codigos(validar(repo, tarea(tipo=tipo)))


@pytest.mark.parametrize(
    ("criterio", "codigo"),
    [
        ("La suite sigue funcionando correctamente.", "CRITERIO-VAGO"),
        ("Cada prueba cubre bien su caso borde.", "CRITERIO-VAGO"),
        ("El código queda más limpio y legible.", "CRITERIO-VAGO"),
        ("Devuelve correctamente ['R-PRE-4'].", "AVISO-CRITERIO-VAGO"),
        ("La prevalidación termina y no bloquea.", "AVISO-CRITERIO-SIN-DATO"),
        ("", "CRITERIO-VACIO"),
    ],
)
def test_criterios_vagos_o_sin_dato(repo, criterio, codigo):
    assert codigo in codigos(validar(repo, tarea(criterios_aceptacion=[criterio])))


@pytest.mark.parametrize(
    "criterio",
    [
        "Devuelve IA-FECHA e IA-FECHA-VENCIDA con 2026-12-05.",
        "Lanza IASalidaInvalida.",
        "Los nodos de aceptación existen, se ejecutan y pasan.",
        "La suite sin integración conserva su resultado.",
    ],
)
def test_criterios_verificables_no_generan_hallazgos(repo, criterio):
    hallazgos = validar(repo, tarea(criterios_aceptacion=[criterio]))
    assert not [h for h in hallazgos if "CRITERIO" in h.codigo]


@pytest.mark.parametrize(
    ("nodo", "codigo"),
    [
        ("tests/cum/test_reglas.py", "NODO-FORMATO"),
        ("test_reglas.py::test_litro", "NODO-FORMATO"),
        ("tests/cum/test_reglas.py::prueba_litro", "NODO-FORMATO"),
        ("tests/cum/test_reglas.py::test_litro\r", "NODO-FORMATO"),
        ("tests/cum/test_otro.py::test_litro_no_genera_hallazgo", "NODO-FUERA-DE-ALCANCE"),
        ("tests/cum/test_reglas.py::test_no_nombrado", "NODO-NO-MENCIONADO"),
    ],
)
def test_nodos_invalidos(repo, nodo, codigo):
    assert codigo in codigos(validar(repo, tarea(pytest_nodes=[nodo])))


def test_nodo_parametrizado_y_nodo_de_regresion(repo):
    nodos = [
        f"{PRUEBA}::test_litro_no_genera_hallazgo[g]",
        f"{PRUEBA}::test_existente",
    ]
    hallazgos = validar(repo, tarea(pytest_nodes=nodos))
    assert not [h for h in hallazgos if h.es_error]
    assert "AVISO-NODO-EXISTE" in codigos(hallazgos)


def test_solo_nodos_existentes_avisa(repo):
    hallazgos = validar(repo, tarea(pytest_nodes=[f"{PRUEBA}::test_existente"]))
    assert "AVISO-SIN-NODO-NUEVO" in codigos(hallazgos)


def test_nodo_existente_fuera_de_los_archivos_permitidos_es_regresion(repo):
    permitidos = [CODIGO]
    hallazgos = validar(
        repo,
        tarea(archivos_permitidos=permitidos, pytest_nodes=[f"{PRUEBA}::test_existente"]),
    )
    assert "AVISO-NODO-REGRESION" in codigos(hallazgos)
    assert "NODO-FUERA-DE-ALCANCE" not in codigos(hallazgos)


@pytest.mark.parametrize(
    ("ruta", "codigo"),
    [
        ("evals/graders/determinista.py", "ARCHIVO-PROTEGIDO"),
        ("skills/revision-humana.md", "ARCHIVO-PROTEGIDO"),
        (".github/workflows/ci.yml", "ARCHIVO-PROTEGIDO"),
        ("docs/specs/prompt-logbook.md", "ARCHIVO-PROTEGIDO"),
        ("/src/rescate/cum/reglas.py", "ARCHIVO-RUTA"),
        ("src/rescate/../cum/reglas.py", "ARCHIVO-RUTA"),
        ("src\\rescate\\cum\\reglas.py", "ARCHIVO-RUTA"),
        ("src/rescate/otro/nuevo.py", "ARCHIVO-INEXISTENTE"),
        ("src/rescate/cum/nuevo.py", "AVISO-ARCHIVO-NUEVO"),
    ],
)
def test_archivos_permitidos(repo, ruta, codigo):
    hallazgos = validar(repo, tarea(archivos_permitidos=[ruta, PRUEBA]))
    assert codigo in codigos(hallazgos)


def test_rutas_locales_en_el_prompt(repo):
    prompt = tarea()["prompt"] + " Usa C:/Users/alguien/repo."
    assert "RUTA-LOCAL" in codigos(validar(repo, tarea(prompt=prompt)))


def test_json_invalido_y_archivo_vacio(repo):
    archivo = repo / "tareas-cum.jsonl"
    archivo.write_text('{"id": "T-CUM-01"\n[1, 2]\n', encoding="utf-8")
    assert codigos(vt.validar(archivo, repo)) == ["JSON-INVALIDO", "JSON-INVALIDO"]
    archivo.write_text("\n", encoding="utf-8")
    assert codigos(vt.validar(archivo, repo)) == ["DATASET-VACIO"]


def test_codigos_de_salida_y_json(repo, capsys):
    archivo = repo / "tareas-cum.jsonl"
    archivo.write_text(json.dumps(tarea()) + "\n", encoding="utf-8")
    assert vt.main([str(archivo), "--raiz", str(repo)]) == 0
    archivo.write_text(json.dumps(tarea(tipo="otro")) + "\n", encoding="utf-8")
    capsys.readouterr()
    assert vt.main([str(archivo), "--raiz", str(repo), "--json"]) == 1
    salida = json.loads(capsys.readouterr().out)
    assert salida["errores"] == 1 and salida["hallazgos"][0]["codigo"] == "TIPO-NO-PERMITIDO"
    assert vt.main([str(repo / "no-existe.jsonl"), "--raiz", str(repo)]) == 2


@pytest.mark.skipif(shutil.which("git") is None, reason="requiere git")
def test_base_exige_un_nodo_ausente_o_que_falle(repo):
    def git(*args):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)

    (repo / PRUEBA).write_text(
        "def test_existente():\n    assert True\n\n\ndef test_roja():\n    assert False\n",
        encoding="utf-8",
    )
    git("init", "-q")
    git("add", "-A")
    git("-c", "user.name=x", "-c", "user.email=x@x", "commit", "-q", "-m", "base")
    verde = tarea(pytest_nodes=[f"{PRUEBA}::test_existente"])
    hallazgos = validar(repo, verde, base="HEAD")
    assert "BASE-SIN-NODO-ROJO" in codigos(hallazgos)

    nodos = [f"{PRUEBA}::test_roja", f"{PRUEBA}::test_litro_no_genera_hallazgo"]
    hallazgos = validar(repo, tarea(pytest_nodes=nodos), base="HEAD")
    estados = sorted(h.mensaje.split(": ")[1] for h in hallazgos if h.codigo == "AVISO-BASE")
    assert estados == ["ausente en HEAD", "falla en HEAD"]
    assert "BASE-SIN-NODO-ROJO" not in codigos(hallazgos)


def test_el_dataset_de_cum_del_repositorio_es_valido():
    hallazgos = vt.validar(RAIZ / "evals/dataset/tareas-cum.jsonl", RAIZ)
    assert not [str(h) for h in hallazgos if h.es_error]
    texto = (RAIZ / "evals/dataset/tareas-cum.jsonl").read_text(encoding="utf-8")
    tareas = [json.loads(linea) for linea in texto.splitlines()]
    assert [t["id"] for t in tareas] == [f"T-CUM-0{n}" for n in range(1, 6)]
    assert {t["tipo"] for t in tareas} == vt.TIPOS  # las cuatro clases del plan de E3
