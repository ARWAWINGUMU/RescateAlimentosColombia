"""Audita las series terminadas con las muestras originales, sin consultar la API."""

import json
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
# Solicitudes por segundo, P95 y P99 en ms. Historial usa carga experimental.
METAS = {
    "sesion": (2, 500, 1000),
    "habilitacion": (20, 100, 200),
    "catalogo": (15, 500, 1000),
    "historial": (5, 500, 1200),
    "reserva": (20, 300, 600),
    "reglas": (20, 300, 800),
    "eventos": (50, 200, 500),
}


def ventana(resumen):
    from datetime import datetime

    return (
        datetime.fromisoformat(resumen["ultima"]) - datetime.fromisoformat(resumen["primera"])
    ).total_seconds()


def verificar(caso, resumen, muestras=RAIZ / ".venv/nfr12"):
    tasa, p95, p99 = METAS[caso]
    valores = []
    estados = Counter()
    totales = Counter()
    with (muestras / f"{caso}.json").open(encoding="utf8") as archivo:
        for linea in archivo:
            if not linea.startswith(
                (
                    '{"metric":"latencia"',
                    '{"metric":"correctas"',
                    '{"metric":"dropped_iterations"',
                    '{"metric":"http_reqs"',
                )
            ):
                continue
            punto = json.loads(linea)
            d = punto["data"]
            if punto["type"] != "Point" or d["tags"].get("scenario") != "formal":
                continue
            metrica = punto["metric"]
            if metrica == "latencia":
                valores.append(d["value"])
            elif metrica == "correctas":
                estados[d["tags"]["status"]] += 1
            totales[metrica] += d["value"]
    valores.sort()
    n = len(valores)
    objetivo = tasa * 600
    percentiles = [valores[(n * q - 1) // 100] if n else None for q in (95, 99)]
    esperado = dict(
        objetivo=objetivo,
        recibidas=n,
        iniciadas=sum(estados.values()),
        esperadas=totales["correctas"],
        omitidas=totales["dropped_iterations"],
        estados=dict(estados),
        p95_p99_ms=percentiles,
        medicion_s=600,
        previo_s=60,
    )
    errores = [k for k, v in esperado.items() if resumen.get(k) != v]
    extra = totales["http_reqs"] - sum(estados.values())
    print(f"{caso}: HTTP reales {totales['http_reqs']}, fuera de muestra {extra}")
    if extra and not (caso in ("habilitacion", "catalogo") and extra == 1 and n == objetivo):
        errores.append("iteraciones sin validación")
    if errores:
        raise ValueError(f"{caso}: revisar {errores}")
    intervalo = ventana(resumen)
    if abs(intervalo - 600) > 5:
        print(f"REPETIR {caso}: intervalo de {intervalo:.2f} s incompatible con 600 s")
    latencia = bool(n and percentiles[0] <= p95 and percentiles[1] <= p99)
    print(
        f"{caso}: {n}/{objetivo}, P95/P99 {percentiles} ms, "
        f"latencia dentro de meta: {latencia}, esperadas {totales['correctas']}, "
        f"omitidas {totales['dropped_iterations']}, "
        f"desvío de llegadas {totales['http_reqs'] + totales['dropped_iterations'] - objetivo:+}"
    )


if __name__ == "__main__":
    for nombre in METAS:
        ruta = RAIZ / "evals/reports/nfr12" / f"{nombre}.json"
        if ruta.exists():
            verificar(nombre, json.loads(ruta.read_text(encoding="utf8")))
