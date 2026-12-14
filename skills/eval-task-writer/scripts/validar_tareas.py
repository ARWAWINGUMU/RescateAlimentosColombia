"""Valida un archivo `evals/dataset/tareas-<ctx>.jsonl` del Golden Dataset de E3.

Solo usa la biblioteca estándar. Revisa el esquema que consumen `evals/run_evals.py` y
`evals/consolidar.py`, el alcance de cada tarea y que sus criterios sean verificables. Con
`--base <commit>` además ejecuta cada nodo de aceptación en una copia desechable de ese
commit y exige que la tarea tenga al menos un nodo que no exista o falle allí.

Salida: una línea por hallazgo, `CODIGO  ID  mensaje`. Los códigos `AVISO-…` no cambian el
resultado. Código de salida: 0 sin errores, 1 con errores, 2 si no se pudo validar.
"""

import argparse
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

CAMPOS = ("id", "tipo", "prompt", "archivos_permitidos", "criterios_aceptacion", "pytest_nodes")
CONTEXTOS = ("IAM", "DON", "RES", "CUM")
TIPOS = frozenset({"regla_negocio", "correccion_defecto", "casos_borde", "refactorizacion"})
PATRON_ID = re.compile(r"T-(IAM|DON|RES|CUM)-[0-9]{2}")
PATRON_NODO = re.compile(r"(tests/[\w./-]+\.py)::(test_\w+)(\[[^\]]+\])?")
PATRON_ARCHIVO = re.compile(r"(?:src|tests|docs|specs)/[\w./-]+")
RUTA_LOCAL = re.compile(r"[A-Za-z]:[\\/]|/(?:Users|home|tmp)/|AppData|\\Users\\", re.IGNORECASE)
# Lo que el agente no debe poder tocar: graders, dataset, Skills, CI y consolidados.
PROTEGIDOS = (
    "evals/",
    "skills/",
    ".github/",
    "docs/specs/prompt-logbook.md",
    "docs/specs/rtm.csv",
)
VAGAS = re.compile(
    r"\b(adecuad\w*|correctamente|apropiad\w*|razonabl\w*|suficient\w*|bien|mejor\w*|"
    r"limpi\w*|legibl\w*|robust\w*|óptim\w*|eficient\w*|funciona\w*|sin problemas|etc)\b",
    re.IGNORECASE,
)
# Un dato verificable: número, identificador de código, código de regla o ruta.
ANCLA = re.compile(
    r"[0-9]|\w+_\w+|[a-z][A-Z]|\b[A-Z]{2,}-[A-Z0-9-]+\b|::|/\w|«[^»]+»|`[^`]+`|'[^']+'"
)
# Criterios de alcance que comprueba el grader determinista aunque no lleven un dato:
# nodos de aceptación, suite, archivos permitidos, Ruff o hexagonal-guard.
CONTROL = re.compile(r"\b(nodos?|suite|archivos permitidos|ruff|hexagonal-guard)\b", re.IGNORECASE)


@dataclass(frozen=True)
class Hallazgo:
    codigo: str
    tarea: str
    mensaje: str

    @property
    def es_error(self) -> bool:
        return not self.codigo.startswith("AVISO-")

    def __str__(self) -> str:
        return f"{self.codigo}  {self.tarea}  {self.mensaje}"


def contexto_de(archivo: Path) -> str | None:
    coincidencia = re.fullmatch(r"tareas-(iam|don|res|cum)\.jsonl", archivo.name)
    return coincidencia.group(1).upper() if coincidencia else None


def funciones_de_prueba(fuente: str) -> set[str]:
    """Nombres `test_*` definidos en el módulo o en sus clases."""
    nombres: set[str] = set()
    for nodo in ast.walk(ast.parse(fuente)):
        if isinstance(nodo, ast.FunctionDef | ast.AsyncFunctionDef) and nodo.name.startswith(
            "test_"
        ):
            nombres.add(nodo.name)
    return nombres


def leer_tareas(archivo: Path) -> tuple[list[tuple[int, dict]], list[Hallazgo]]:
    tareas, hallazgos = [], []
    texto = archivo.read_text(encoding="utf-8-sig")
    for numero, linea in enumerate(texto.splitlines(), 1):
        if not linea.strip():
            continue
        try:
            dato = json.loads(linea)
        except json.JSONDecodeError as error:
            hallazgos.append(Hallazgo("JSON-INVALIDO", f"línea {numero}", str(error)))
            continue
        if not isinstance(dato, dict):
            hallazgos.append(Hallazgo("JSON-INVALIDO", f"línea {numero}", "no es un objeto"))
            continue
        tareas.append((numero, dato))
    if not tareas and not hallazgos:
        hallazgos.append(Hallazgo("DATASET-VACIO", "-", "el archivo no tiene tareas"))
    return tareas, hallazgos


def _lista_de_textos(valor) -> bool:
    return isinstance(valor, list) and bool(valor) and all(isinstance(v, str) for v in valor)


def validar_esquema(i: str, tarea: dict) -> list[Hallazgo]:
    h = []
    for campo in CAMPOS:
        if campo not in tarea:
            h.append(Hallazgo("CAMPO-FALTANTE", i, campo))
    for campo in sorted(set(tarea) - set(CAMPOS)):
        h.append(Hallazgo("AVISO-CAMPO-EXTRA", i, f"{campo}: el pipeline lo ignora"))
    for campo in ("id", "tipo", "prompt"):
        if campo in tarea and (not isinstance(tarea[campo], str) or not tarea[campo].strip()):
            h.append(Hallazgo("TIPO-CAMPO", i, f"{campo} debe ser texto no vacío"))
    for campo in ("archivos_permitidos", "criterios_aceptacion", "pytest_nodes"):
        if campo in tarea and not _lista_de_textos(tarea[campo]):
            h.append(Hallazgo("TIPO-CAMPO", i, f"{campo} debe ser una lista no vacía de textos"))
    return h


def validar_identidad(i: str, tarea: dict, contexto: str | None, vistos: set[str]):
    h = []
    if not PATRON_ID.fullmatch(i):
        h.append(Hallazgo("ID-FORMATO", i, "se espera T-<IAM|DON|RES|CUM>-NN"))
    elif contexto and not i.startswith(f"T-{contexto}-"):
        h.append(Hallazgo("ID-CONTEXTO", i, f"el archivo es de {contexto}"))
    if i in vistos:
        h.append(Hallazgo("ID-DUPLICADO", i, "el id ya aparece antes en el archivo"))
    vistos.add(i)
    tipo = tarea.get("tipo")
    if isinstance(tipo, str) and tipo not in TIPOS:
        h.append(Hallazgo("TIPO-NO-PERMITIDO", i, f"{tipo!r}; use uno de {sorted(TIPOS)}"))
    return h


def validar_textos(i: str, tarea: dict) -> list[Hallazgo]:
    h = []
    textos = [tarea.get("prompt"), *(tarea.get("criterios_aceptacion") or [])]
    textos += list(tarea.get("archivos_permitidos") or [])
    if any(isinstance(t, str) and RUTA_LOCAL.search(t) for t in textos):
        h.append(Hallazgo("RUTA-LOCAL", i, "hay una ruta local de una máquina"))
    for n, criterio in enumerate(tarea.get("criterios_aceptacion") or [], 1):
        if not isinstance(criterio, str) or not criterio.strip():
            h.append(Hallazgo("CRITERIO-VACIO", i, f"criterio {n}"))
            continue
        vaga = VAGAS.search(criterio)
        if vaga and not ANCLA.search(criterio):
            h.append(Hallazgo("CRITERIO-VAGO", i, f"criterio {n}: «{vaga.group(0)}» sin dato"))
        elif vaga:
            h.append(Hallazgo("AVISO-CRITERIO-VAGO", i, f"criterio {n}: «{vaga.group(0)}»"))
        elif not ANCLA.search(criterio) and not CONTROL.search(criterio):
            h.append(Hallazgo("AVISO-CRITERIO-SIN-DATO", i, f"criterio {n}: sin dato verificable"))
    return h


def validar_alcance(i: str, tarea: dict, raiz: Path) -> list[Hallazgo]:
    h = []
    permitidos = tarea.get("archivos_permitidos")
    if not _lista_de_textos(permitidos):
        return h
    if len(set(permitidos)) != len(permitidos):
        h.append(Hallazgo("ARCHIVO-DUPLICADO", i, "archivos_permitidos repite una ruta"))
    for ruta in permitidos:
        if ruta.startswith("/") or "\\" in ruta or ".." in Path(ruta).parts:
            h.append(Hallazgo("ARCHIVO-RUTA", i, f"{ruta}: use una ruta relativa al repositorio"))
            continue
        if any(ruta.startswith(p) if p.endswith("/") else ruta == p for p in PROTEGIDOS):
            h.append(Hallazgo("ARCHIVO-PROTEGIDO", i, f"{ruta}: el agente no debe tocarlo"))
            continue
        destino = raiz / ruta
        if not destino.exists():
            if destino.parent.is_dir():
                h.append(Hallazgo("AVISO-ARCHIVO-NUEVO", i, f"{ruta} no existe: lo crea el agente"))
            else:
                h.append(Hallazgo("ARCHIVO-INEXISTENTE", i, f"{ruta}: no existe ni su carpeta"))
    prompt = tarea.get("prompt") or ""
    if isinstance(prompt, str) and not any(r in prompt for r in permitidos):
        h.append(Hallazgo("AVISO-PROMPT-SIN-ARCHIVO", i, "el prompt no nombra ningún archivo"))
    return h


def validar_nodos(i: str, tarea: dict, raiz: Path) -> list[Hallazgo]:
    h = []
    nodos = tarea.get("pytest_nodes")
    if not _lista_de_textos(nodos):
        return h
    permitidos = set(tarea.get("archivos_permitidos") or [])
    prompt = tarea.get("prompt") if isinstance(tarea.get("prompt"), str) else ""
    if len(set(nodos)) != len(nodos):
        h.append(Hallazgo("NODO-DUPLICADO", i, "pytest_nodes repite un nodo"))
    nuevos = 0
    for nodo in nodos:
        partes = PATRON_NODO.fullmatch(nodo)
        if not partes:
            h.append(Hallazgo("NODO-FORMATO", i, f"{nodo}: se espera tests/ruta.py::test_x"))
            continue
        archivo, funcion = partes.group(1), partes.group(2)
        ruta = raiz / archivo
        try:
            existentes = funciones_de_prueba(ruta.read_text(encoding="utf-8"))
        except (OSError, SyntaxError):
            existentes = set()
        existe = funcion in existentes
        nuevos += not existe
        if archivo not in permitidos:
            if existe:
                h.append(Hallazgo("AVISO-NODO-REGRESION", i, f"{nodo}: archivo no editable"))
            else:
                h.append(
                    Hallazgo("NODO-FUERA-DE-ALCANCE", i, f"{nodo}: su archivo no está permitido")
                )
        if not existe and funcion not in prompt:
            h.append(Hallazgo("NODO-NO-MENCIONADO", i, f"{funcion}: el prompt no lo nombra"))
        if existe:
            h.append(Hallazgo("AVISO-NODO-EXISTE", i, f"{nodo} ya existe en la copia revisada"))
    if not nuevos:
        h.append(Hallazgo("AVISO-SIN-NODO-NUEVO", i, "todos los nodos existen ya"))
    return h


def estado_en_base(copia: Path, nodo: str) -> str:
    """`ausente`, `falla` o `pasa`, ejecutando un solo nodo en la copia."""
    entorno = {**os.environ, "PYTHONPATH": str(copia / "src")}
    entorno.pop("DATABASE_URL", None)
    proceso = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", nodo],
        cwd=copia,
        env=entorno,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=600,
        check=False,
    )
    if proceso.returncode == 0:
        return "pasa"
    salida = proceso.stdout + proceso.stderr
    if proceso.returncode == 4 or "not found" in salida or "no tests ran" in salida:
        return "ausente"
    return "falla"


def validar_base(tareas: list[dict], raiz: Path, base: str) -> list[Hallazgo]:
    h = []
    with tempfile.TemporaryDirectory(prefix="eval-task-writer-") as temporal:
        copia = Path(temporal) / "base"
        subprocess.run(
            ["git", "-C", str(raiz), "worktree", "add", "--detach", str(copia), base],
            check=True,
            capture_output=True,
        )
        try:
            for tarea in tareas:
                i = tarea.get("id", "?")
                nodos = [n for n in tarea.get("pytest_nodes") or [] if PATRON_NODO.fullmatch(n)]
                estados = {n: estado_en_base(copia, n) for n in nodos}
                for nodo, estado in estados.items():
                    h.append(Hallazgo("AVISO-BASE", i, f"{nodo}: {estado} en {base}"))
                if nodos and all(e == "pasa" for e in estados.values()):
                    h.append(Hallazgo("BASE-SIN-NODO-ROJO", i, f"todos los nodos pasan en {base}"))
        finally:
            subprocess.run(
                ["git", "-C", str(raiz), "worktree", "remove", "--force", str(copia)],
                check=False,
                capture_output=True,
            )
    return h


def validar(archivo: Path, raiz: Path, contexto: str | None = None, base: str | None = None):
    contexto = contexto or contexto_de(archivo)
    tareas, hallazgos = leer_tareas(archivo)
    vistos: set[str] = set()
    for numero, tarea in tareas:
        i = tarea.get("id") if isinstance(tarea.get("id"), str) else f"línea {numero}"
        hallazgos += validar_esquema(i, tarea)
        hallazgos += validar_identidad(i, tarea, contexto, vistos)
        hallazgos += validar_textos(i, tarea)
        hallazgos += validar_alcance(i, tarea, raiz)
        hallazgos += validar_nodos(i, tarea, raiz)
    if base:
        hallazgos += validar_base([t for _, t in tareas], raiz, base)
    return hallazgos


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("archivo", type=Path, help="evals/dataset/tareas-<ctx>.jsonl")
    parser.add_argument("--raiz", type=Path, default=Path.cwd(), help="raíz del repositorio")
    parser.add_argument("--contexto", choices=CONTEXTOS, help="por defecto, el del archivo")
    parser.add_argument("--base", help="commit donde los nodos no deben existir o deben fallar")
    parser.add_argument("--json", action="store_true", help="salida en JSON")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not args.archivo.is_file() or not (args.raiz / "src").is_dir():
        print("No se encontró el archivo o la raíz del repositorio", file=sys.stderr)
        return 2
    try:
        hallazgos = validar(args.archivo, args.raiz.resolve(), args.contexto, args.base)
    except (OSError, subprocess.SubprocessError) as error:
        print(f"No se pudo validar: {error}", file=sys.stderr)
        return 2
    errores = [x for x in hallazgos if x.es_error]
    if args.json:
        datos = {
            "archivo": args.archivo.as_posix(),
            "errores": len(errores),
            "avisos": len(hallazgos) - len(errores),
            "hallazgos": [x.__dict__ for x in hallazgos],
        }
        print(json.dumps(datos, ensure_ascii=False, indent=2))
    else:
        for x in hallazgos:
            print(x)
        print(f"{len(errores)} errores, {len(hallazgos) - len(errores)} avisos")
    return int(bool(errores))


if __name__ == "__main__":
    sys.exit(main())
