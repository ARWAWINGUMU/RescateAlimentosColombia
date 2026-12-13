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
    registro = dict(nombre="Prueba", correo="prueba@example.org", contrasena="sintetica")
    casos = [
        ("/reservas", RECEPTORA, dict(loteId=valor, cantidad="1"), "body.loteId"),
        ("/iam/usuarios", {}, dict(registro, nombre=valor), "body.nombre"),
        ("/iam/usuarios", {}, dict(registro, correo=valor + "@example.org"), "body.correo"),
        (
            "/iam/sesiones",
            {},
            dict(correo=valor + "@example.org", contrasena="sintetica"),
            "body.correo",
        ),
    ]
    for campo in ("alimento", "categoria", "unidad", "conservacion", "direccion", "municipio"):
        punto = dict(direccion="Calle 1", municipio="Funza")
        datos = lote()
        if campo in punto:
            punto[campo] = valor
            ubicacion = "body.puntoRecogida." + campo
        else:
            datos[campo] = valor
            ubicacion = "body.lotes.0." + campo
        casos.append(("/donaciones", DONANTE, dict(puntoRecogida=punto, lotes=[datos]), ubicacion))
    resultados = {}
    for ruta, h, datos, campo in casos:
        r = cliente.post(ruta, headers={**h, "Idempotency-Key": str(uuid4())}, json=datos)
        resultados[ruta + " " + campo] = r.status_code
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


def test_contratos_texto_de_entrada(cfg):
    """Evita que un nuevo campo de texto quede sin política de entrada."""
    from pydantic import TypeAdapter, ValidationError

    from rescate.shared.textos import TextoLargo, TextoLinea

    esquemas = create_app(cfg).openapi()["components"]["schemas"]
    for nombre in (
        "Registro",
        "Credenciales",
        "Solicitud",
        "Correccion",
        "EvidenciaEntrada",
        "DecisionEntrada",
        "Suspension",
        "RepresentanteEntrada",
        "LoteEntrada",
        "PuntoRecogidaEntrada",
        "CrearReserva",
        "RegistrarRecogida",
        "Novedad",
        "ConfirmarRecepcion",
    ):
        for campo, regla in esquemas[nombre]["properties"].items():
            if regla.get("type") != "string" or "format" in regla or "enum" in regla:
                continue
            if campo == "contrasena":
                assert regla["maxLength"] == 1024 and regla["writeOnly"]
                continue
            assert "maxLength" in regla and "pattern" in regla, (nombre, campo)
    linea = TypeAdapter(TextoLinea)
    assert linea.validate_python("ñ" * 255) == "ñ" * 255
    largo = TypeAdapter(TextoLargo)
    assert largo.validate_python("línea\n" + "á" * 2042).endswith("á")
    for valor in ("a\x00b", "a\x7fb", "a\x85b", "x" * 2049):
        with pytest.raises(ValidationError):
            largo.validate_python(valor)


def test_login_con_credenciales_incorrectas_sigue_en_401(cfg):
    with TestClient(create_app(cfg)) as c:
        for correo in ("", "desconocido@example.org"):
            r = c.post("/iam/sesiones", json={"correo": correo, "contrasena": "sintetica"})
            assert r.status_code == 401
