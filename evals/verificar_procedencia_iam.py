"""Verifica huellas IAM y normaliza solo metadatos, sin recalificar ni llamar a IA."""

import argparse
import hashlib
import json
from pathlib import Path


def huella(datos):
    return hashlib.sha256(datos.replace(b"\r\n", b"\n")).hexdigest()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--normalizar", action="store_true")
    args = cli.parse_args()
    raiz = Path(__file__).resolve().parent
    tareas = {
        t["id"]: t
        for t in (
            json.loads(linea)
            for linea in (raiz / "dataset/tareas-iam.jsonl").read_text(encoding="utf8").splitlines()
            if linea.strip()
        )
    }
    ruta = raiz / "reports/revision-iam-gemini.json"
    notas = json.loads(ruta.read_text(encoding="utf8"))
    if len(notas) != len(tareas) or len({n["id"] for n in notas}) != len(tareas):
        raise ValueError("Tareas faltantes o duplicadas")
    for nota in notas:
        tarea = tareas[nota["id"]]
        canonica = huella(json.dumps(tarea, sort_keys=True).encode())
        original = huella(json.dumps(tarea, sort_keys=True, ensure_ascii=False).encode())
        if nota["tarea_sha256"] not in (canonica, original):
            raise ValueError("Tarea distinta de la evaluada: " + nota["id"])
        parche = raiz / f"reports/artefactos-iam/{nota['id']}.patch"
        if huella(parche.read_bytes()) != nota["sha256"]:
            raise ValueError("Parche distinto: " + nota["id"])
        if args.normalizar:
            nota.setdefault("tarea_sha256_utf8_original", nota["tarea_sha256"])
            nota["tarea_sha256"] = canonica
            nota["tarea_sha256_algoritmo"] = "json.dumps(sort_keys=True, ensure_ascii=True) UTF-8"
        elif nota["tarea_sha256"] != canonica:
            raise ValueError("Normalización de metadatos pendiente: " + nota["id"])
    if "Cafe\\u0301" not in tareas["T-IAM-04"]["prompt"]:
        raise ValueError("El prompt no conserva el escape literal NFC")
    if args.normalizar:
        ruta.write_text(json.dumps(notas, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print("5 tareas y parches verificados; escape literal NFC conservado; sin llamadas IA")


if __name__ == "__main__":
    main()
