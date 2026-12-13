"""Correspondencia del contrato público con FastAPI y su comportamiento HTTP."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from rescate.main import create_app


def test_respuestas_publicadas_res(cfg):
    ruta = Path(__file__).parents[2] / "docs/architecture/openapi/reservations-logistics.json"
    contrato = json.loads(ruta.read_text(encoding="utf8"))
    publicado = create_app(cfg).openapi()
    for path, operaciones in contrato["paths"].items():
        esperado = operaciones["post"]["responses"]
        observado = publicado["paths"][path]["post"]["responses"]
        assert set(observado) == set(esperado), path


def test_reserva_reintento_y_cancelacion(cfg, publicar_lote, lote_del_donante):
    with TestClient(create_app(cfg)) as cliente:
        lote, _ = publicar_lote(cliente, "10")
        cabeceras = {
            "Idempotency-Key": "operacion",
            "X-Actor-Usuario": "persona",
            "X-Actor-Organizacion": "fundacion",
            "X-Actor-Perfil": "RECEPTORA",
        }
        datos = {"loteId": lote, "cantidad": "2"}

        def enviar(cantidad):
            return cliente.post(
                "/reservas", headers=cabeceras, json={**datos, "cantidad": cantidad}
            )

        creada = enviar("2")
        assert creada.status_code == 201
        repetida = enviar("2")
        assert repetida.status_code == 200
        assert repetida.json()["reservaId"] == creada.json()["reservaId"]
        assert "codigo" not in repetida.json()
        for respuesta, estado in [(enviar("3"), 409), (enviar("0"), 422)]:
            assert respuesta.status_code == estado
            assert {"codigo", "mensaje", "requestId"} <= respuesta.json().keys()
        assert lote_del_donante(cliente, lote)["disponible"] == "8"
        ruta = f"/reservas/{creada.json()['reservaId']}/cancelaciones"
        assert (
            cliente.post(ruta, headers={**cabeceras, "Idempotency-Key": "cancelar"}).status_code
            == 200
        )
        assert lote_del_donante(cliente, lote)["disponible"] == "10"
