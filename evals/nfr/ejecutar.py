"""Controlador de carga para la instancia sintética rescatenfr12."""

import json
import os
import subprocess
from collections import Counter
from math import ceil
from pathlib import Path

base = Path(__file__).resolve().parent
os.chdir(base.parents[1])
out = Path("evals/reports/nfr12")
out.mkdir(exist_ok=True)
tmp = Path(".venv/nfr12")
tmp.mkdir(exist_ok=True)
os.environ.update(
    POSTGRES_PUERTO="127.0.0.1:55433",
    API_PUERTO="127.0.0.1:18080",
    AUTENTICACION="iam",
    GEMINI_API_KEY="",
    NIVEL_LOG="WARNING",
)


def docker(*args, stdin=None):
    return subprocess.run(
        ["docker", *args],
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf8",
        errors="replace",
        check=True,
    ).stdout.strip()


def sql(s, *args):
    return docker(
        "exec",
        "-i",
        "rescatenfr12-db-1",
        "sh",
        "-c",
        'psql -At -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" "$@"',
        "sql",
        *args,
        stdin=s,
    )


def lotes(a, b):
    sql((base / "lotes.sql").read_text(encoding="utf-8-sig"), "-v", f"inicio={a}", "-v", f"fin={b}")


def serie(caso):
    name = "nfr-" + caso
    if caso != "sesion":
        docker(
            "run",
            "-d",
            "--name",
            name,
            "--network",
            "rescatenfr12_default",
            "--mount",
            f"type=bind,source={base},target=/nfr,readonly",
            "-e",
            "CASO=" + caso,
            "-e",
            "LOTE=historia",
            "grafana/k6:0.57.0",
            "run",
            "-q",
            "--out",
            "json=/tmp/raw.json",
            "/nfr/carga.js",
        )
    print("En curso", caso, flush=True)
    if docker("wait", name) != "0":
        raise RuntimeError(name)
    raw = tmp / (caso + ".json")
    docker("cp", name + ":/tmp/raw.json", str(raw))
    valores = []
    estados = Counter()
    ok = 0
    omitidas = 0
    tiempos = []
    with raw.open() as f:
        for linea in f:
            x = json.loads(linea)
            d = x["data"]
            if x["type"] != "Point" or (d.get("tags") or {}).get("scenario") != "formal":
                continue
            m = x["metric"]
            if m == "latencia":
                valores.append(d["value"])
            if m == "dropped_iterations":
                omitidas += d["value"]
            if m == "correctas":
                ok += d["value"]
                estados[d["tags"]["status"]] += 1
                tiempos.append(d["time"])
    objetivo = (
        dict(
            sesion=2, habilitacion=20, catalogo=15, historial=5, reglas=20, reserva=20, eventos=50
        )[caso]
        * 600
    )
    n = sum(estados.values())

    def percentiles(v):
        v.sort()
        return [round(v[ceil(len(v) * q) - 1], 3) for q in [0.95, 0.99]] if v else [None, None]

    resultado = dict(
        caso=caso,
        previo_s=60,
        medicion_s=600,
        objetivo=objetivo,
        iniciadas=n,
        recibidas=len(valores),
        omitidas=omitidas,
        estados=estados,
        esperadas=ok,
        porcentaje=round(100 * ok / max(n, objetivo), 4),
        rps=len(valores) / 600,
        p95_p99_ms=percentiles(valores),
        primera=min(tiempos),
        ultima=max(tiempos),
    )
    if caso == "reserva":
        logs = subprocess.run(
            ["docker", "logs", "rescatenfr12-api-1"], capture_output=True, text=True
        ).stdout
        tramo = [int(s.split()[1]) / 1e6 for s in logs.splitlines() if s.startswith("NFR_DON ")]
        if len(tramo) == 13200 and ok == 12000:
            resultado["don_ms"] = percentiles(tramo[1200:])
        resultado["tramos_totales"] = len(tramo)
    (out / (caso + ".json")).write_text(json.dumps(resultado, indent=2) + "\n")
    from informe import actualizar

    actualizar()
    print(resultado, flush=True)


if __name__ == "__main__":
    serie("sesion")
    docker(
        "compose",
        "-p",
        "rescatenfr12",
        "-f",
        "docker-compose.yml",
        "-f",
        "evals/nfr/compose.yml",
        "up",
        "-d",
        "--wait",
        "api",
    )
    serie("habilitacion")
    lotes(0, 1999)
    serie("catalogo")
    docker("exec", "rescatenfr12-api-1", "python", "/sonda/historia.py")
    serie("historial")
    lotes(2000, 13199)
    serie("reserva")
    serie("reglas")
    serie("eventos")
    docker("compose", "-p", "rescatenfr12", "stop")
    nombres = Path(".venv/activos-nfr.txt").read_text(encoding="utf-8-sig").splitlines()
    for nombre in nombres:
        if (
            nombre.startswith(("devops-grupo7-", "devops-unal-chatwoot-"))
            or nombre == "rescatee3jda-db-1"
        ):
            docker("start", nombre)
