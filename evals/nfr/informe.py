"""Actualiza únicamente el bloque de resultados de la corrida local."""

import json
from pathlib import Path


def actualizar():
    doc = Path("docs/plan/e3-seccion-3-borrador.md")
    inicio = "<!-- inicio nfr12 -->"
    fin = "<!-- fin nfr12 -->"
    lineas = [
        inicio,
        "## Series HTTP de rendimiento · corte 43899c6",
        "",
        "Docker Desktop 29.10.1, Intel i9-10900K, motor Linux con 20 CPU "
        "lógicas y 15,55 GiB. FastAPI y PostgreSQL 16.15 con límites individuales de "
        "2 vCPU y 2 GiB. k6 0.57.0 externo a ambas cuotas en red Compose. Sin otros "
        "proyectos activos durante el ensayo. Cada fila completada usa 60 s de "
        "calentamiento excluidos y 600 s a tasa constante. P95 y P99 por rango más "
        "próximo sobre respuestas recibidas, en ms. El porcentaje incluye ausencias "
        "y llegadas omitidas. IAM exige además respuesta en 2 s.",
        "",
        "| Serie | Meta/s | Recibidas/s | Recibidas / previstas | Esperadas "
        "| P95 / P99 | Objetivo ms |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    metas = {
        "sesion": "500 / 1000",
        "habilitacion": "100 / 200",
        "catalogo": "500 / 1000",
        "historial": "500 / 1200",
        "reserva": "300 / 600",
        "reglas": "300 / 800",
        "eventos": "200 / 500",
    }
    for caso, meta in metas.items():
        archivo = Path("evals/reports/nfr12") / (caso + ".json")
        if not archivo.exists():
            continue
        r = json.loads(archivo.read_text())
        from datetime import datetime

        segundos = (
            datetime.fromisoformat(r["ultima"]) - datetime.fromisoformat(r["primera"])
        ).total_seconds()
        tasa = f"{r['rps']:.3f}" if abs(segundos - 600) <= 5 else "Repetir"
        p, q = r["p95_p99_ms"]
        lineas.append(
            f"| [{caso}](../../{archivo.as_posix()}) | {r['objetivo'] // 600}"
            f" | {tasa} | {r['recibidas']} / {r['objetivo']} | "
            f"{r['porcentaje']:.3f}% | {p} / {q} | {meta} |"
        )
        if "don_ms" in r:
            a, b = r["don_ms"]
            lineas.append(
                f"| DON dentro de RES | 20 | 20 | 12000 / 12000 | 100% | {a} / {b} | 100 / 250 |"
            )
    lineas.extend(
        [
            "",
            "Solo se muestran series terminadas. Habilitación y eventos "
            "usan adaptadores de prueba sobre servicios reales. La tasa de historial "
            "(5/s) es experimental. El tramo DON comparte la carga de reservas. La serie "
            "de IA con proveedor externo sigue pendiente. "
            "[Método y límites](../../evals/nfr/README.md).",
            fin,
        ]
    )
    texto = doc.read_text(encoding="utf-8-sig")
    bloque = "\n".join(lineas)
    if inicio in texto:
        texto = texto[: texto.index(inicio)] + bloque + texto[texto.index(fin) + len(fin) :]
    else:
        texto = texto.replace(
            "## Rendimiento exploratorio", bloque + "\n\n## Rendimiento exploratorio"
        )
    doc.write_text(texto, encoding="utf8")
