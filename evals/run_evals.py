"""Selecciona una tarea y califica su artefacto determinísticamente."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

EVALS = Path(__file__).resolve().parent


def archivos_modificados(raiz: Path, base: str) -> set[str]:
    comandos = (
        ["diff", "--name-only", "-z", "--no-renames", base, "--"],
        ["ls-files", "--others", "--exclude-standard", "-z"],
    )
    archivos = set()
    for comando in comandos:
        salida = subprocess.check_output(["git", *comando], cwd=raiz, encoding="utf-8")
        archivos.update(archivo for archivo in salida.split("\0") if archivo)
    return archivos


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=EVALS / "dataset/tareas-res.jsonl")
    parser.add_argument("--tarea", required=True)
    parser.add_argument("--raiz", type=Path, required=True, help="Copia con el artefacto")
    parser.add_argument("--reporte", type=Path, required=True)
    parser.add_argument("--reporte-cobertura", type=Path)
    parser.add_argument("--base-cobertura", type=Path)
    parser.add_argument("--commit-base", help="SHA completo para validar archivos permitidos")
    args = parser.parse_args()
    try:
        tareas = [
            json.loads(linea)
            for linea in args.dataset.read_text(encoding="utf-8").splitlines()
            if linea.strip()
        ]
        candidatas = [tarea for tarea in tareas if tarea["id"] == args.tarea]
        if len(candidatas) != 1:
            parser.error(f"Se esperaba una tarea con id {args.tarea}")
        tarea = candidatas[0]
        nodos = tarea["pytest_nodes"]
        if not isinstance(nodos, list) or not nodos or not all(isinstance(n, str) for n in nodos):
            parser.error("La tarea debe declarar una lista no vacía de pytest_nodes")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(f"Dataset inválido: {error}")

    if args.commit_base:
        if len(args.commit_base) not in (40, 64) or not all(
            caracter in "0123456789abcdef" for caracter in args.commit_base
        ):
            parser.error("--commit-base requiere un SHA hexadecimal completo")
        try:
            modificados = archivos_modificados(args.raiz, args.commit_base)
            permitidos = set(tarea["archivos_permitidos"])
        except (OSError, subprocess.CalledProcessError, KeyError, TypeError) as error:
            parser.error(f"No se pudo verificar el alcance del artefacto: {error}")
        fuera_de_alcance = sorted(modificados - permitidos)
        if fuera_de_alcance or not modificados:
            reporte = {
                "aprobado": False,
                "tarea": args.tarea,
                "archivos_modificados": sorted(modificados),
                "archivos_fuera_de_alcance": fuera_de_alcance,
            }
            salida = json.dumps(reporte, ensure_ascii=False, indent=2)
            args.reporte.parent.mkdir(parents=True, exist_ok=True)
            args.reporte.write_text(salida + "\n", encoding="utf-8")
            print(salida)
            return 1

    comando = [
        sys.executable,
        str(EVALS / "graders/determinista.py"),
        "--raiz",
        str(args.raiz),
        "--reporte",
        str(args.reporte),
    ]
    for nodo in nodos:
        comando.extend(("--pytest-node", nodo))
    if args.reporte_cobertura:
        comando.extend(("--reporte-cobertura", str(args.reporte_cobertura)))
    if args.base_cobertura:
        comando.extend(("--base-cobertura", str(args.base_cobertura)))
    return subprocess.run(comando, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
