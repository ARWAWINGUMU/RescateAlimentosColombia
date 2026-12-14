"""Genera el corte de E3 sin ejecutar agentes ni aplicar parches."""

import hashlib
import json
import re
from pathlib import Path

from evals.calibracion import CAMPOS, acuerdo, leer

CONTEXTOS = ("iam", "don", "res", "cum")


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


def consolidar(raiz, *, referencias=False):
    """Separa las soluciones de referencia de las corridas del agente."""
    prefijo = "referencia" if referencias else "artefactos"
    carpeta = raiz / "reports"
    filas = {}
    pares = []
    for ctx in CONTEXTOS:
        archivo = raiz / "dataset" / f"tareas-{ctx}.jsonl"
        if not archivo.exists():
            continue
        artefactos = carpeta / f"{prefijo}-{ctx}"
        huellas = {}
        ids = []
        for linea in archivo.read_text(encoding="utf-8-sig").splitlines():
            tarea = json.loads(linea)
            i = tarea["id"]
            if not re.fullmatch(f"T-{ctx.upper()}-[0-9]+", i) or i in filas:
                raise ValueError(f"Identificador repetido o incompatible: {i}")
            ids.append(i)
            parche = artefactos / f"{i}.patch"
            reporte = artefactos / f"{i}.json"
            filas[i] = {"determinista": None, "tipo": tarea.get("tipo", "sin_clasificar")}
            if parche.exists():
                datos = parche.read_bytes().replace(b"\r\n", b"\n")
                if not datos.strip():
                    raise ValueError(f"Parche vacío: {i}")
                huellas[i] = hashlib.sha256(datos).hexdigest()
            if reporte.exists():
                if i not in huellas:
                    raise ValueError(f"Reporte sin parche: {i}")
                r = json.loads(reporte.read_text(encoding="utf-8-sig"))
                filas[i]["determinista"] = dictamen(r, tarea["pytest_nodes"])
        notas = {}
        for rol in ("humano", "gemini", "codex"):
            ruta = carpeta / f"revision-{ctx}-{rol}.json"
            if referencias:
                ruta = artefactos / f"juez-{rol}.json"
            notas[rol] = leer(ruta if ruta.exists() else None, huellas, rol)
            for i in ids:
                nota = notas[rol].get(i)
                filas[i][rol] = nota["aprueba"] if nota else None
        for i in ids:
            h, g = notas["humano"].get(i), notas["gemini"].get(i)
            if h and g:
                pares.append((h, g))
            d = filas[i]["determinista"]
            filas[i]["conjunta"] = d and g["aprueba"] if d is not None and g else None

    def resumen(grupo):
        salida = {"tareas": len(grupo)}
        for rol in ("determinista", "gemini", "humano", "codex", "conjunta"):
            valores = [f[rol] for f in grupo if f[rol] is not None]
            salida[rol] = {
                "aprobadas": sum(valores),
                "rechazadas": len(valores) - sum(valores),
                "pendientes": len(grupo) - len(valores),
                "tasa": sum(valores) / len(valores) if valores else None,
            }
        return salida

    return {
        "minimo": 20,
        "faltan": max(0, 20 - len(filas)),
        "total": resumen(list(filas.values())),
        "por_tipo": {
            tipo: resumen([v for v in filas.values() if v["tipo"] == tipo])
            for tipo in sorted({f["tipo"] for f in filas.values()})
        },
        "contextos": {
            c: resumen([v for i, v in filas.items() if i.startswith(f"T-{c.upper()}-")])
            for c in CONTEXTOS
        },
        "tareas": filas,
        "calibracion": {k: acuerdo([(h[k], g[k]) for h, g in pares]) for k in (*CAMPOS, "aprueba")},
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--referencias", action="store_true", help="Solo soluciones de referencia")
    args = parser.parse_args()
    corte = consolidar(Path(__file__).resolve().parent, referencias=args.referencias)
    if args.referencias:
        corte["origen"] = "solo referencias, excluidas de las métricas del agente"
    print(json.dumps(corte, indent=2))
