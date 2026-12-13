"""Mide la lógica de negocio y verifica el umbral y la regresión de cobertura."""

import argparse
import json
import tempfile
from fractions import Fraction
from pathlib import Path

import coverage
import pytest

CONTEXTOS = (
    "identity_access",
    "donations_inventory",
    "reservations_logistics",
    "compliance_traceability",
)


def proporcion(resumen: dict) -> Fraction:
    return Fraction(resumen["cubiertas"], resumen["lineas"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reporte", type=Path, required=True)
    parser.add_argument("--base", type=Path)
    args = parser.parse_args()
    contextos = {contexto: {"cubiertas": 0, "lineas": 0} for contexto in CONTEXTOS}
    raiz = Path("src/rescate")
    fuentes = [
        raiz / contexto / capa for contexto in contextos for capa in ("domain", "application")
    ]

    with tempfile.TemporaryDirectory() as temporal:
        ruta = Path(temporal) / "cobertura.json"
        medicion = coverage.Coverage(
            source=[str(fuente) for fuente in fuentes], data_file=None, config_file=False
        )
        medicion.start()
        try:
            codigo = pytest.main(["-m", "not integracion", "-q"])
        finally:
            medicion.stop()
        if codigo:
            return int(codigo)
        medicion.json_report(outfile=str(ruta))
        archivos = json.loads(ruta.read_text(encoding="utf-8"))["files"]

    for archivo, dato in archivos.items():
        contexto = Path(archivo).relative_to(raiz).parts[0]
        resumen = dato["summary"]
        contextos[contexto]["cubiertas"] += resumen["covered_lines"]
        contextos[contexto]["lineas"] += resumen["num_statements"]
    if any(not resumen["lineas"] for resumen in contextos.values()):
        parser.error("Falta cobertura de lógica de negocio para uno o más contextos")

    total = {
        campo: sum(item[campo] for item in contextos.values()) for campo in ("cubiertas", "lineas")
    }
    minimo_aprobado = proporcion(total) >= Fraction(4, 5)
    regresiones = []
    if args.base:
        try:
            base = json.loads(args.base.read_text(encoding="utf-8"))["contextos"]
            regresiones = [
                contexto
                for contexto, resumen in contextos.items()
                if proporcion(resumen) < proporcion(base[contexto])
            ]
        except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError) as error:
            parser.error(f"Reporte base de cobertura inválido: {error}")

    for resumen in [total, *contextos.values()]:
        resumen["porcentaje"] = round(float(proporcion(resumen) * 100), 2)
    aprobado = minimo_aprobado and not regresiones
    reporte = {
        "aprobado": aprobado,
        "umbral": 80,
        "total": total,
        "contextos": contextos,
        "regresiones": regresiones,
    }
    salida = json.dumps(reporte, ensure_ascii=False, indent=2)
    args.reporte.parent.mkdir(parents=True, exist_ok=True)
    args.reporte.write_text(salida + "\n", encoding="utf-8")
    print(salida)
    return int(not aprobado)


if __name__ == "__main__":
    raise SystemExit(main())
