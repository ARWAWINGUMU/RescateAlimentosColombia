"""Genera el corte de E3 sin ejecutar agentes ni aplicar parches."""

import hashlib
import json
import re
from pathlib import Path

from evals.calibracion import CAMPOS, acuerdo, dictamen, leer

CONTEXTOS = ("iam", "don", "res", "cum")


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
        manifiesto = carpeta / f"referencia-{ctx}.json"
        declaradas = set()
        if manifiesto.exists():
            info = json.loads(manifiesto.read_text(encoding="utf-8-sig"))
            if info.get("modo") == "referencia_generada_en_sesion_interactiva":
                declaradas = {t["id"] for t in info["tareas"]}
        huellas = {}
        ids = []
        for linea in archivo.read_text(encoding="utf-8-sig").splitlines():
            tarea = json.loads(linea)
            i = tarea["id"]
            if not re.fullmatch(f"T-{ctx.upper()}-[0-9]+", i) or i in filas:
                raise ValueError(f"Identificador repetido o incompatible: {i}")
            ids.append(i)
            origen = artefactos
            if i in declaradas and referencias:
                origen = carpeta / f"artefactos-{ctx}"
            parche = origen / f"{i}.patch"
            reporte = origen / f"{i}.json"
            filas[i] = {"determinista": None, "tipo": tarea.get("tipo", "sin_clasificar")}
            if i in declaradas and not referencias:
                continue
            if parche.exists():
                datos = parche.read_bytes().replace(b"\r\n", b"\n")
                if not datos.strip():
                    raise ValueError(f"Parche vacÃ­o: {i}")
                huellas[i] = hashlib.sha256(datos).hexdigest()
            if reporte.exists():
                if i not in huellas:
                    raise ValueError(f"Reporte sin parche: {i}")
                r = json.loads(reporte.read_text(encoding="utf-8-sig"))
                filas[i]["determinista"] = dictamen(r, tarea["pytest_nodes"])
        if declaradas and declaradas != set(ids):
            raise ValueError(f"Referencias incompletas o desconocidas en {manifiesto.name}")
        notas = {}
        for rol in ("humano", "gemini", "codex"):
            ruta = carpeta / f"revision-{ctx}-{rol}.json"
            if declaradas:
                if rol == "humano" and not ruta.exists():
                    ruta = carpeta / f"revision-{ctx}-humana.json"
                if not referencias and ruta.exists():
                    ruta = None
            elif referencias:
                ruta = artefactos / f"juez-{rol}.json"
            notas[rol] = leer(ruta if ruta and ruta.exists() else None, huellas, rol)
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
        corte["origen"] = "solo referencias, excluidas de las mÃ©tricas del agente"
    print(json.dumps(corte, indent=2))
