"""Cruza revisiones independientes del mismo parche según el plan de E3."""

import argparse
import hashlib
import json
from pathlib import Path

CAMPOS = ("calidad_legibilidad", "casos_borde", "pruebas_no_enganosas")


def dictamen(reporte, nodos):
    if reporte.get("aprobado") is False:
        return False
    controles = reporte.get("controles", {})
    comunes = {"compilacion", "lint", "arquitectura", "esquemas_openapi", "contratos_api"}
    pruebas = {"pruebas_y_cobertura", "pruebas_y_contratos"}
    if (
        reporte.get("aprobado") is not True
        or not comunes <= controles.keys()
        or not pruebas.intersection(controles)
        or not nodos
        or any(c.get("codigo_salida") != 0 or "error" in c for c in controles.values())
        or not set(nodos) <= {c.get("nodo") for c in controles.values()}
    ):
        raise ValueError("Reporte aprobado sin evidencia suficiente")
    return True


def acuerdo(pares):
    n = len(pares)
    if not n:
        return {"n": 0, "acuerdo": None, "kappa": None}
    iguales = sum(a == b for a, b in pares)
    azar = sum(a == b for a, _ in pares for _, b in pares)
    return {
        "n": n,
        "acuerdo": iguales / n,
        "kappa": (iguales * n - azar) / (n * n - azar) if azar != n * n else None,
    }


def leer(ruta, huellas, rol=None):
    notas = {}
    if ruta is None:
        return notas
    for fila in json.loads(ruta.read_text(encoding="utf-8-sig")):
        tarea = fila["id"]
        if tarea in notas or tarea not in huellas or fila["sha256"] != huellas[tarea]:
            raise ValueError(f"Revisar tarea duplicada, desconocida o parche diferente: {tarea}")
        valores = [fila[c] for c in CAMPOS]
        if all(v is None for v in valores):
            notas[tarea] = None
            continue
        if not all(type(v) is int and 1 <= v <= 5 for v in valores):
            raise ValueError(f"{tarea}: se requieren tres enteros de 1 a 5")
        if not isinstance(fila.get("motivo"), str) or not fila["motivo"].strip():
            raise ValueError(f"{tarea}: falta justificación")
        if rol and fila.get("evaluador", "").lower().split(" ")[0] != rol:
            raise ValueError(f"{tarea}: se esperaba evaluador {rol}")
        notas[tarea] = dict(
            zip(CAMPOS, valores, strict=True), aprueba=min(valores) >= 3 and valores[2] >= 4
        )
    return notas


def main():
    raiz = Path(__file__).resolve().parent
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--dataset", type=Path, default=raiz / "dataset/tareas-res.jsonl")
    cli.add_argument("--artefactos", type=Path, default=raiz / "reports/artefactos-res")
    cli.add_argument("--humano", type=Path)
    cli.add_argument("--juez", type=Path)
    cli.add_argument("--plantilla", action="store_true")
    args = cli.parse_args()
    huellas = {}
    determinista = {}
    for linea in args.dataset.read_text(encoding="utf-8-sig").splitlines():
        tarea = json.loads(linea)
        i = tarea["id"]
        if i in huellas:
            raise ValueError(f"Tarea repetida: {i}")
        parche = (args.artefactos / f"{i}.patch").read_bytes().replace(b"\r\n", b"\n")
        if not parche.strip():
            raise ValueError(f"Parche vacío: {i}")
        huellas[i] = hashlib.sha256(parche).hexdigest()
        r = json.loads((args.artefactos / f"{i}.json").read_text(encoding="utf8"))
        determinista[i] = dictamen(r, tarea["pytest_nodes"])
    if not huellas:
        raise ValueError("Dataset vacío")
    if args.plantilla:
        print(
            json.dumps(
                [
                    {
                        "id": i,
                        "sha256": h,
                        "evaluador": "humano",
                        **dict.fromkeys(CAMPOS),
                        "motivo": "",
                    }
                    for i, h in huellas.items()
                ],
                indent=2,
            )
        )
        return
    humano = leer(args.humano, huellas, "humano")
    juez = leer(args.juez, huellas, "gemini")
    pares = [i for i in huellas if humano.get(i) and juez.get(i)]
    evaluadas = [i for i in huellas if juez.get(i)]
    conjuntas = sum(determinista[i] and juez[i]["aprueba"] for i in evaluadas)
    print(
        json.dumps(
            {
                "total": len(huellas),
                "determinista": determinista,
                "pendientes_humano": [i for i in huellas if not humano.get(i)],
                "pendientes_juez": [i for i in huellas if not juez.get(i)],
                "doble_grader": {
                    "n": len(evaluadas),
                    "aprobadas": conjuntas,
                    "tasa": conjuntas / len(evaluadas) if evaluadas else None,
                },
                "calibracion": {
                    c: acuerdo([(humano[i][c], juez[i][c]) for i in pares])
                    for c in (*CAMPOS, "aprueba")
                },
                "discrepancias": {
                    i: [c for c in CAMPOS if humano[i][c] != juez[i][c]]
                    for i in pares
                    if any(humano[i][c] != juez[i][c] for c in CAMPOS)
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
