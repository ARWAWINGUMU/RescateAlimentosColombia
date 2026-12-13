"""Orquestación local de tareas en clones desechables."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from time import monotonic

from evals.calibracion import leer
from evals.consolidar import CONTEXTOS, consolidar

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent


def escribir(p, d):
    p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf8")


def proceso(args, cwd, entrada=None, timeout=900):
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in ("DATABASE_URL", "GEMINI_API_KEY", "GOOGLE_API_KEY", "PYTHONPATH")
    }
    return subprocess.run(
        args, cwd=cwd, env=env, input=entrada, capture_output=True, timeout=timeout, check=True
    ).stdout


def evaluar_juez(args, t, diff, tmp):
    i = t["id"]
    solicitud = {
        "tarea": t,
        "parche": diff.decode(),
        "rubrica": args.rubrica.read_text(encoding="utf8"),
    }
    respuesta = subprocess.run(
        ([sys.executable] if args.juez.suffix == ".py" else []) + [str(args.juez.resolve())],
        input=json.dumps(solicitud).encode(),
        timeout=180,
        capture_output=True,
        check=True,
        cwd=REPO,
    )
    nota = json.loads(respuesta.stdout)
    if (
        not isinstance(nota, dict)
        or nota.get("id") != i
        or str(nota.get("evaluador")).lower() != "gemini"
    ):
        raise ValueError("Juez incompatible")
    nota["sha256"] = hashlib.sha256(diff.replace(b"\r\n", b"\n")).hexdigest()
    ruta = Path(tmp) / "nota.json"
    escribir(ruta, [nota])
    if not leer(ruta, {i: nota["sha256"]}, "gemini")[i]:
        raise ValueError("Juez sin notas")
    return nota


def ejecutar(t, ctx, base, dataset, destino, args):
    i = t["id"]
    reporte = destino / f"{i}.json"
    with tempfile.TemporaryDirectory() as tmp:
        copia = Path(tmp) / "repo"
        proceso(["git", "clone", "--no-hardlinks", "--no-checkout", str(REPO), str(copia)], tmp)

        def git(*cmd):
            return proceso(["git", *cmd], copia)

        git("checkout", "--detach", base)
        if args.reproducir:
            original = ROOT / "reports" / f"artefactos-{ctx}" / f"{i}.patch"
            git("apply", "--ignore-space-change", str(original))
        else:
            prompt = (
                t["prompt"]
                + "\nSolo modifica "
                + json.dumps(t["archivos_permitidos"])
                + ". Sin commits."
            )
            proceso(["codex", "exec", "--sandbox", "workspace-write", "-"], copia, prompt.encode())
        if git("rev-parse", "HEAD").decode().strip() != base:
            raise ValueError("El generador cambió HEAD")
        git("add", "-A")
        diff = git("diff", "--cached", "--binary", base)
        if not diff:
            raise ValueError("Sin cambios")
        (destino / f"{i}.patch").write_bytes(diff)
        comando = [
            sys.executable,
            str(ROOT / "run_evals.py"),
            "--dataset",
            str(dataset),
            "--tarea",
            i,
            "--raiz",
            str(copia),
            "--commit-base",
            base,
            "--reporte",
            str(reporte),
        ]
        if args.cobertura:
            comando.extend(
                [
                    "--base-cobertura",
                    str(args.cobertura.resolve()),
                    "--reporte-cobertura",
                    str(destino / f"cobertura-{i}.json"),
                ]
            )
        try:
            proceso(comando, copia)
        except subprocess.CalledProcessError:
            if not reporte.exists():
                raise
        resultado = json.loads(reporte.read_text(encoding="utf8"))
        if resultado.get("aprobado") is not True:
            return None
        if args.juez:
            return evaluar_juez(args, t, diff, tmp)
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modo = parser.add_mutually_exclusive_group(required=True)
    modo.add_argument("--reproducir", action="store_true")
    modo.add_argument("--generar", action="store_true")
    parser.add_argument("--base", default="HEAD")
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--tarea", action="append")
    parser.add_argument("--juez", type=Path)
    parser.add_argument("--rubrica", type=Path)
    parser.add_argument("--cobertura", type=Path)
    args = parser.parse_args()
    if bool(args.juez) != bool(args.rubrica):
        parser.error("Indique juez y rúbrica juntos")
    base = (
        proceso(["git", "rev-parse", "--verify", "--end-of-options", args.base + "^{commit}"], REPO)
        .decode()
        .strip()
    )
    salida = args.salida.resolve()
    datasets = salida / "dataset"
    datasets.mkdir(parents=True, exist_ok=False)
    errores = {}
    duraciones = {}
    dataset_unico = []
    seleccion = set(args.tarea or [])
    for ctx in CONTEXTOS:
        archivo = ROOT / "dataset" / f"tareas-{ctx}.jsonl"
        if not archivo.exists():
            continue
        tareas = [
            json.loads(linea)
            for linea in archivo.read_text(encoding="utf-8-sig").splitlines()
            if linea.strip()
        ]
        tareas = [t for t in tareas if not args.tarea or t["id"] in seleccion]
        if not tareas:
            continue
        dataset_unico.extend(tareas)
        dataset = datasets / archivo.name
        dataset.write_text("".join(json.dumps(t) + "\n" for t in tareas), encoding="utf8")
        destino = salida / "reports" / f"artefactos-{ctx}"
        destino.mkdir(parents=True)
        consolidar(salida)
        notas = []
        for t in tareas:
            i = t["id"]
            seleccion.discard(i)
            inicio = monotonic()
            print(i, flush=True)
            try:
                nota = ejecutar(t, ctx, base, dataset, destino, args)
                if nota:
                    notas.append(nota)
                    escribir(destino.parent / f"revision-{ctx}-gemini.json", notas)
            except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as exc:
                errores[i] = type(exc).__name__
            finally:
                duraciones[i] = round(monotonic() - inicio, 3)
    if seleccion or not list(datasets.iterdir()):
        parser.error("Selección de tareas inválida")
    (datasets / "tareas.jsonl").write_text(
        "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in dataset_unico), encoding="utf8"
    )
    resumen = consolidar(salida)
    resumen.update(
        segundos_por_tarea=duraciones,
        costo=None,
        generador="codex" if args.generar else None,
        compara_cobertura=bool(args.cobertura),
    )
    resumen.update(
        base=base, errores=errores, modo="reproduccion" if args.reproducir else "generacion"
    )
    escribir(salida / "resultado.json", resumen)
    rol = "conjunta" if args.juez else "determinista"
    return int(
        bool(errores)
        or resumen["total"][rol]["tasa"] != 1
        or bool(resumen["total"][rol]["pendientes"])
    )


if __name__ == "__main__":
    sys.exit(main())
