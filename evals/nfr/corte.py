"""Comprueba siete series y calcula el intervalo observado de sondas."""

import argparse
import json
from datetime import datetime
from pathlib import Path

from evals.nfr.verificar import METAS, ventana, verificar


def piloto(lineas):
    minutos = {}
    for linea in lineas:
        fila = json.loads(linea)
        fecha = datetime.fromisoformat(fila["fecha"])
        if fecha.tzinfo is None or fecha.second or fecha.microsecond or fecha in minutos:
            raise ValueError("Minuto ambiguo o repetido")
        if type(fila["esperada"]) is not bool:
            raise ValueError("Resultado de sonda inválido")
        minutos[fecha] = fila["esperada"]
    if not minutos:
        raise ValueError("Sin sondas")
    inicio, fin = min(minutos), max(minutos)
    n = int((fin - inicio).total_seconds() / 60) + 1
    return dict(
        inicio=inicio.isoformat(),
        fin=fin.isoformat(),
        minutos=n,
        ausentes=n - len(minutos),
        exitos=sum(minutos.values()),
        fallos=len(minutos) - sum(minutos.values()),
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("series", type=Path)
    cli.add_argument("sondas", type=Path)
    cli.add_argument("salida", type=Path)
    args = cli.parse_args()
    series = {}
    for nombre, (tasa, p95, p99) in METAS.items():
        r = json.loads((args.series / f"{nombre}.json").read_bytes())
        verificar(nombre, r, args.series / "raw")
        if r["caso"] != nombre or abs(ventana(r) - 600) > 5:
            raise ValueError("Repetir " + nombre)
        if r["recibidas"] != tasa * 600 or r["omitidas"] or r["esperadas"] != r["recibidas"]:
            raise ValueError("Revisar carga o resultados de " + nombre)
        a, b = r["p95_p99_ms"]
        series[nombre] = dict(
            r, intervalo_s=round(ventana(r), 3), latencia_en_meta=a <= p95 and b <= p99
        )
    lineas = args.sondas.read_text(encoding="utf-8-sig").splitlines()
    resumen = piloto(lineas)
    if len(lineas) != 70:
        raise ValueError("Se esperaban 70 observaciones del piloto")
    args.salida.mkdir(parents=True, exist_ok=False)
    (args.salida / "sondas.jsonl").write_text("\n".join(lineas) + "\n", encoding="utf8")
    (args.salida / "corte.json").write_text(
        json.dumps(dict(series=series, piloto=resumen), indent=2) + "\n", encoding="utf8"
    )
    print(resumen)


if __name__ == "__main__":
    main()
