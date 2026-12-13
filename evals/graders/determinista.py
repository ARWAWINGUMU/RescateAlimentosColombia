"""Ejecuta los controles reproducibles de una copia de trabajo de RescateAlimentos."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=RAIZ)
    parser.add_argument("--reporte", type=Path)
    parser.add_argument("--reporte-cobertura", type=Path)
    parser.add_argument("--base-cobertura", type=Path)
    parser.add_argument("--pytest-node", action="append", default=[])
    args = parser.parse_args()
    raiz = args.raiz.resolve()
    if not (raiz / "src" / "rescate").is_dir():
        parser.error(f"No se encontró src/rescate en {raiz}")
    if args.base_cobertura and not args.reporte_cobertura:
        parser.error("--base-cobertura requiere --reporte-cobertura")

    python = sys.executable
    contratos = [
        f"docs/architecture/openapi/{contexto}.json"
        for contexto in (
            "compliance-traceability",
            "donations-inventory",
            "identity-access",
            "reservations-logistics",
        )
    ]
    controles = {
        "compilacion": [python, "-m", "compileall", "-q", "src", "tests", "evals"],
        "lint": [python, "-m", "ruff", "check", "src", "tests", "evals"],
        "arquitectura": [python, "skills/hexagonal-guard/scripts/hexagonal_guard.py"],
        "esquemas_openapi": [python, "-m", "openapi_spec_validator", *contratos],
        "contratos_api": [python, "-m", "evals.graders.contratos"],
    }
    if args.reporte_cobertura:
        comando = [
            python,
            "-m",
            "evals.graders.cobertura",
            "--reporte",
            str(args.reporte_cobertura.resolve()),
        ]
        if args.base_cobertura:
            comando.extend(("--base", str(args.base_cobertura.resolve())))
        controles["pruebas_y_cobertura"] = comando
    else:
        controles["pruebas_y_contratos"] = [python, "-m", "pytest", "-m", "not integracion", "-q"]
    with tempfile.TemporaryDirectory() as temporal:
        reportes_aceptacion = {}
        for indice, nodo in enumerate(args.pytest_node, 1):
            if not nodo.startswith("tests/") or "::" not in nodo:
                parser.error("--pytest-node requiere un selector tests/ruta.py::test_nombre")
            nombre = f"aceptacion_{indice}"
            xml = Path(temporal) / f"{nombre}.xml"
            controles[nombre] = [python, "-m", "pytest", "-q", f"--junitxml={xml}", nodo]
            reportes_aceptacion[nombre] = (nodo, xml)

        resultados = {}
        for nombre, comando in controles.items():
            print(f"\n[{nombre}]", flush=True)
            try:
                proceso = subprocess.run(
                    comando,
                    cwd=raiz,
                    env={**os.environ, "PYTHONPATH": str(raiz / "src")},
                    timeout=300,
                    check=False,
                )
                resultado = {"codigo_salida": proceso.returncode}
            except subprocess.TimeoutExpired:
                resultado = {"codigo_salida": None, "error": "timeout"}

            if nombre in reportes_aceptacion:
                nodo, xml = reportes_aceptacion[nombre]
                resultado["nodo"] = nodo
                if resultado["codigo_salida"] == 0:
                    try:
                        casos = ET.parse(xml).findall(".//testcase")
                        if not casos or any(caso.find("skipped") is not None for caso in casos):
                            resultado["error"] = (
                                "La prueba de aceptación debe ejecutarse sin omisiones"
                            )
                    except (OSError, ET.ParseError):
                        resultado["error"] = "Reporte de aceptación ausente o inválido"
            resultados[nombre] = resultado

    aprobado = all(
        resultado["codigo_salida"] == 0 and "error" not in resultado
        for resultado in resultados.values()
    )
    reporte = json.dumps(
        {"aprobado": aprobado, "controles": resultados}, ensure_ascii=False, indent=2
    )
    print(reporte)
    if args.reporte:
        args.reporte.parent.mkdir(parents=True, exist_ok=True)
        args.reporte.write_text(reporte + "\n", encoding="utf-8")
    return int(not aprobado)


if __name__ == "__main__":
    raise SystemExit(main())
