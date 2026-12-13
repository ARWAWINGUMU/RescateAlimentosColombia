"""Validación de campos de una línea en las tres rutas de entrada."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from tests.donations_inventory.test_api import DONANTE, RECEPTORA, lote

from rescate.main import create_app
from rescate.shared.bd import crear_motor
from rescate.shared.dependencias import construir
from rescate.shared.migraciones import aplicar


def comprobar(cliente, valor):
    casos = [
        ("/reservas", RECEPTORA, dict(loteId=valor, cantidad="1"), "body.loteId"),
        (
            "/iam/usuarios",
            {},
            dict(nombre=valor, correo="prueba@example.org", contrasena="sintetica"),
            "body.nombre",
        ),
        (
            "/donaciones",
            DONANTE,
            dict(
                puntoRecogida=dict(direccion="Calle 1", municipio="Funza"),
                lotes=[lote(alimento=valor)],
            ),
            "body.lotes.0.alimento",
        ),
    ]
    resultados = {}
    for ruta, h, datos, campo in casos:
        r = cliente.post(ruta, headers={**h, "Idempotency-Key": str(uuid4())}, json=datos)
        resultados[ruta] = r.status_code
        if r.status_code == 422:
            assert r.json()["codigo"] == "datos_invalidos"
            assert r.json()["requestId"] == r.headers["X-Request-ID"]
            assert campo in [d["campo"] for d in r.json()["detalles"]]
    assert resultados == dict.fromkeys(resultados, 422), resultados


@pytest.mark.parametrize(
    "valor", ["texto\x00final", "x" * 256, "a\nb"], ids=["nulo", "largo", "salto"]
)
def test_textos_invalidos(cfg, valor):
    with TestClient(create_app(cfg)) as cliente:
        comprobar(cliente, valor)


@pytest.mark.integracion
def test_textos_postgres(cfg, url_bd):
    cfg.database_url = url_bd
    motor = crear_motor(cfg)
    try:
        aplicar(motor)
        with TestClient(create_app(cfg, construir(cfg, motor))) as cliente:
            comprobar(cliente, "texto\x00final")
            comprobar(cliente, "x" * 1_048_576)
    finally:
        motor.dispose()
