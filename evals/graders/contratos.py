"""Compara los cuatro contratos del repositorio con el OpenAPI de FastAPI."""

import json
import runpy
from pathlib import Path

from rescate.main import create_app
from rescate.shared.config import Configuracion

CONTEXTOS = (
    "compliance-traceability",
    "donations-inventory",
    "identity-access",
    "reservations-logistics",
)


def main() -> int:
    checker = runpy.run_path("skills/contract-checker/scripts/check_openapi.py")
    observado = create_app(Configuracion(_env_file=None, database_url=None)).openapi()
    diferencias = []
    avisos = []
    rutas_documentadas = {"/salud", "/salud/lista"}
    for contexto in CONTEXTOS:
        archivo = Path("docs/architecture/openapi") / f"{contexto}.json"
        esperado = json.loads(archivo.read_text(encoding="utf-8"))
        rutas_documentadas.update(esperado["paths"])
        prefijos = {"/" + ruta.split("/")[1] for ruta in esperado["paths"]}
        for prefijo in sorted(prefijos):
            diferencias.extend(checker["compare"](esperado, observado, prefijo))
            esperadas = checker["operations"](esperado, prefijo)
            publicadas = checker["operations"](observado, prefijo)
            for metodo, ruta in sorted(esperadas.keys() & publicadas.keys()):
                clave = (metodo, ruta)
                codigos_esperados = set(esperadas[clave]["responses"])
                codigos_publicados = set(publicadas[clave]["responses"])
                cambios = codigos_esperados ^ codigos_publicados
                for codigo in sorted(cambios):
                    detalle = (
                        "ausente en OpenAPI publicado"
                        if codigo in codigos_esperados
                        else "ausente en el contrato del repositorio"
                    )
                    mensaje = f"{metodo} {ruta}: respuesta {codigo} {detalle}"
                    if codigo.startswith("2"):
                        diferencias.append(mensaje)
                    else:
                        avisos.append(mensaje)

    for ruta in sorted(observado["paths"].keys() - rutas_documentadas):
        diferencias.append(f"Ruta sin contrato: {ruta}")
    print(json.dumps({"diferencias": diferencias, "avisos": avisos}, ensure_ascii=True))
    return int(bool(diferencias))


if __name__ == "__main__":
    raise SystemExit(main())
