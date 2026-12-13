"""Control de aceptación con IAM y lote sintético exclusivo de rep13."""

import json
from uuid import uuid4

from sonda_res import post, sesion


def verificar():
    h = sesion()
    clave = str(uuid4())
    datos = dict(loteId="nfr-24", cantidad="1")
    cab = {**h, "Idempotency-Key": clave}
    resultados = {}
    resultados["sin_sesion"], _ = post("/reservas", datos, {"Idempotency-Key": clave})
    resultados["cantidad_cero"], _ = post(
        "/reservas", {**datos, "cantidad": "0"}, {**h, "Idempotency-Key": str(uuid4())}
    )
    resultados["creacion"], creada = post("/reservas", datos, cab)
    if resultados["creacion"] != 201:
        raise RuntimeError("Falló la reserva de control")
    try:
        resultados["repeticion"], otra = post("/reservas", datos, cab)
        resultados["misma_reserva"] = otra.get("reservaId") == creada["reservaId"]
        resultados["omite_codigo"] = "codigo" not in otra
        resultados["conflicto"], _ = post("/reservas", {**datos, "cantidad": "2"}, cab)
    finally:
        resultados["cancelacion"], _ = post(
            "/reservas/" + creada["reservaId"] + "/cancelaciones",
            {},
            {**h, "Idempotency-Key": str(uuid4())},
        )
    print(json.dumps(resultados, indent=2))
    if resultados != dict(
        sin_sesion=401,
        cantidad_cero=422,
        creacion=201,
        repeticion=200,
        misma_reserva=True,
        omite_codigo=True,
        conflicto=409,
        cancelacion=200,
    ):
        raise RuntimeError("Revisar controles de Reservas")


if __name__ == "__main__":
    verificar()
