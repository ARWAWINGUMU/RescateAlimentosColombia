"""Evalúa los parches RES existentes sin regenerarlos ni aplicar cambios."""

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path

from evals.calibracion import leer
from evals.consolidar import consolidar
from evals.pipeline import ROOT, escribir, evaluar_juez

# Rúbrica de DON en 2bed06e usada para las seis evaluaciones RES de E3.
RUBRICA_SHA256 = "db63af4d08a3b79c6aefe5ccf3ededbba5babf4e0f1fb97614713b9017d6da7e"


def huella(datos):
    return hashlib.sha256(datos.replace(b"\r\n", b"\n")).hexdigest()


def ejecutar(args, raiz=ROOT):
    rubrica = args.rubrica.read_bytes()
    if not rubrica.strip():
        raise ValueError("Rúbrica vacía")
    if huella(rubrica) != RUBRICA_SHA256:
        raise ValueError("Revisar procedencia de la rúbrica RES: SHA-256 distinto al de E3")
    modelo = os.getenv("GEMINI_JUEZ_MODELO")
    if args.enviar and not (modelo and os.getenv("GEMINI_API_KEY")):
        raise ValueError("Configura GEMINI_API_KEY y GEMINI_JUEZ_MODELO localmente")
    corte = consolidar(raiz)["tareas"]
    ruta = raiz / "reports/revision-res-gemini.json"
    tareas = {}
    for linea in (raiz / "dataset/tareas-res.jsonl").read_text(encoding="utf-8-sig").splitlines():
        tarea = json.loads(linea)
        i = tarea["id"]
        if corte[i]["determinista"] is None:
            raise ValueError(f"Falta evidencia para {i}")
        parche = (raiz / f"reports/artefactos-res/{i}.patch").read_bytes()
        tareas[i] = (
            tarea,
            parche,
            {
                "rubrica_sha256": huella(rubrica),
                "tarea_sha256": huella(json.dumps(tarea, sort_keys=True).encode()),
            },
        )
    notas = json.loads(ruta.read_text(encoding="utf-8-sig")) if ruta.exists() else []
    previas = leer(
        ruta if ruta.exists() else None, {i: huella(t[1]) for i, t in tareas.items()}, "gemini"
    )
    for nota in notas:
        i = nota["id"]
        if not previas[i] or any(nota.get(k) != v for k, v in tareas[i][2].items()):
            raise ValueError(f"Revisar procedencia de {i}")
        if modelo and nota.get("modelo") != modelo:
            raise ValueError(f"Modelo diferente para {i}")
    pendientes = sorted(tareas.keys() - previas.keys())
    print(f"{len(tareas)} tareas. Pendientes: {pendientes}")
    if not args.enviar:
        return
    with tempfile.TemporaryDirectory(dir=ruta.parent) as tmp:
        for i in pendientes:
            tarea, parche, origen = tareas[i]
            if args.rubrica.read_bytes() != rubrica:
                raise ValueError("La rúbrica cambió durante la ejecución")
            nota = evaluar_juez(args, tarea, parche, tmp)
            if nota.get("modelo") != modelo:
                raise ValueError("Modelo inesperado")
            notas.append({**nota, **origen})
            borrador = Path(tmp) / "avance.json"
            escribir(borrador, notas)
            borrador.replace(ruta)
            print(f"{i} guardada")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rubrica", type=Path, default=ROOT / "rubricas/calidad-pruebas.md")
    parser.add_argument("--enviar", action="store_true", help="Enviar tarea y parche a Gemini")
    parser.set_defaults(juez=ROOT / "juez_gemini.py")
    ejecutar(parser.parse_args())
