"""Sonda sintética de RES para ejecutar dentro de la API de ensayos."""

import json
import sys
from datetime import UTC, datetime
from hashlib import md5
from time import sleep, time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import UUID


def post(ruta, datos, headers):
    req = Request(
        "http://127.0.0.1:8000" + ruta,
        json.dumps(datos).encode(),
        {"Content-Type": "application/json", **headers},
    )
    try:
        with urlopen(req, timeout=5) as r:
            return r.status, json.load(r)
    except HTTPError as exc:
        return exc.code, {}


def sesion():
    estado, datos = post(
        "/iam/sesiones", dict(correo="nfr1@example.org", contrasena="fixture-nfr12"), {}
    )
    if estado != 201:
        raise ValueError("Sin sesión de ensayo")
    return {
        "Authorization": "Bearer " + datos["accessToken"],
        "X-Organizacion-Id": str(UUID(md5(b"o1", usedforsecurity=False).hexdigest())),
    }


def medir(minuto):
    registro = dict(fecha=datetime.fromtimestamp(minuto * 60, UTC).isoformat(), esperada=False)
    try:
        h = sesion()
        clave = f"sonda-{minuto}"
        estado, datos = post(
            "/reservas", dict(loteId="nfr-19", cantidad="1"), {**h, "Idempotency-Key": clave}
        )
        registro["creacion"] = estado
        if estado in (200, 201) and datos.get("reservaId"):
            codigo, cierre = post(
                "/reservas/" + datos["reservaId"] + "/cancelaciones",
                {},
                {**h, "Idempotency-Key": "fin-" + clave},
            )
            registro["cancelacion"] = codigo
            registro["esperada"] = (
                estado == 201
                and datos.get("estado") == "activa"
                and codigo == 200
                and cierre.get("estado") == "cancelada"
                and cierre.get("reservaId") == datos["reservaId"]
            )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        registro["error"] = type(exc).__name__
    return registro


if __name__ == "__main__":
    for i in range(int(sys.argv[1])):
        if i:
            sleep(60 - time() % 60)
        print(json.dumps(medir(int(time() // 60))), flush=True)
