import json
import logging

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy.exc import DataError, OperationalError

from rescate.shared.api import instalar_http_comun
from rescate.shared.errores import (
    Conflicto,
    DatosInvalidos,
    NoAutenticado,
    NoAutorizado,
    NoDisponible,
    NoEncontrado,
)
from rescate.shared.logs import FormatoJson, configurar_logs


class Entrada(BaseModel):
    cantidad: int


@pytest.fixture
def cliente() -> TestClient:
    configurar_logs("DEBUG")
    app = FastAPI()
    instalar_http_comun(app)
    errores = {
        "invalido": DatosInvalidos("cantidad_invalida"),
        "anonimo": NoAutenticado("actor_requerido"),
        "prohibido": NoAutorizado("perfil_incompatible"),
        "ausente": NoEncontrado("lote_no_encontrado", loteId="L1"),
        "conflicto": Conflicto("inventario_insuficiente"),
        "caido": NoDisponible("autorizacion_no_disponible"),
    }

    @app.get("/error/{tipo}")
    def lanzar(tipo: str):
        raise errores[tipo]

    @app.get("/texto/{estado}")
    def texto(estado: str):
        class ErrorTexto(Exception):
            sqlstate = estado

        raise DataError("consulta privada", {}, ErrorTexto("detalle privado"))

    @app.get("/bd")
    def bd():
        raise OperationalError("SELECT 1", {}, Exception("conexión rechazada"))

    @app.get("/http")
    def http():
        raise HTTPException(status_code=409, detail={"codigo": "conflicto_idempotencia"})

    @app.get("/roto")
    def roto():
        raise RuntimeError("fallo inesperado")

    @app.get("/log")
    def registrar():
        logging.getLogger("prueba").info("dentro_de_ruta", extra={"loteId": "L1"})
        return {"ok": True}

    @app.post("/validar")
    def validar(entrada: Entrada):
        return entrada

    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize(
    ("tipo", "estado", "codigo"),
    [
        ("invalido", 422, "cantidad_invalida"),
        ("anonimo", 401, "actor_requerido"),
        ("prohibido", 403, "perfil_incompatible"),
        ("ausente", 404, "lote_no_encontrado"),
        ("conflicto", 409, "inventario_insuficiente"),
        ("caido", 503, "autorizacion_no_disponible"),
    ],
)
def test_errores_de_negocio_se_traducen_a_http(cliente, tipo, estado, codigo):
    respuesta = cliente.get(f"/error/{tipo}")
    assert respuesta.status_code == estado
    cuerpo = respuesta.json()
    assert cuerpo["codigo"] == codigo
    assert cuerpo["requestId"] == respuesta.headers["X-Request-ID"]


def test_detalles_del_error_viajan_en_el_cuerpo(cliente):
    assert cliente.get("/error/ausente").json()["detalles"] == {"loteId": "L1"}


def test_caida_de_bd_responde_503_con_reintento(cliente):
    respuesta = cliente.get("/bd")
    assert respuesta.status_code == 503
    assert respuesta.json()["codigo"] == "base_de_datos_no_disponible"
    assert respuesta.headers["Retry-After"] == "5"


def test_http_exception_con_codigo_conserva_el_formato(cliente):
    respuesta = cliente.get("/http")
    assert respuesta.status_code == 409
    assert respuesta.json()["codigo"] == "conflicto_idempotencia"


def test_error_no_controlado_responde_500_con_request_id(cliente):
    respuesta = cliente.get("/roto")
    assert respuesta.status_code == 500
    assert respuesta.json()["codigo"] == "error_interno"
    assert respuesta.json()["requestId"] == respuesta.headers["X-Request-ID"]


def test_validacion_de_entrada_usa_el_formato_comun(cliente):
    respuesta = cliente.post("/validar", json={"cantidad": "muchos"})
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "datos_invalidos"
    assert respuesta.json()["detalles"][0]["campo"] == "body.cantidad"


def test_request_id_del_cliente_se_respeta_si_es_seguro(cliente):
    assert (
        cliente.get("/log", headers={"X-Request-ID": "abc-123"}).headers["X-Request-ID"]
        == "abc-123"
    )


def test_request_id_inseguro_se_reemplaza(cliente):
    generado = cliente.get("/log", headers={"X-Request-ID": "x\ny" * 40}).headers["X-Request-ID"]
    assert len(generado) == 32 and "\n" not in generado


def test_logs_de_la_ruta_y_de_la_peticion_llevan_el_request_id(cliente, caplog):
    with caplog.at_level(logging.INFO):
        respuesta = cliente.get("/log", headers={"X-Request-ID": "rid-1"})
    assert respuesta.status_code == 200
    de_ruta = [r for r in caplog.records if r.getMessage() == "dentro_de_ruta"]
    de_peticion = [r for r in caplog.records if r.getMessage() == "peticion"]
    assert de_ruta and de_ruta[0].request_id == "rid-1"
    assert de_peticion and de_peticion[0].request_id == "rid-1"
    assert de_peticion[0].estado == 200


def test_formato_json_incluye_extras_y_request_id():
    registro = logging.LogRecord("prueba", logging.INFO, "", 0, "suceso", (), None)
    registro.request_id = "rid-2"
    registro.loteId = "L9"
    datos = json.loads(FormatoJson().format(registro))
    assert datos["mensaje"] == "suceso"
    assert datos["requestId"] == "rid-2"
    assert datos["loteId"] == "L9"


@pytest.mark.parametrize("estado,codigo", [("22001", 422), ("22021", 422), ("22012", 500)])
def test_error_de_texto_no_expone_detalles(cliente, estado, codigo):
    r = cliente.get("/texto/" + estado)
    assert r.status_code == codigo
    assert "privad" not in r.text
    assert r.json()["requestId"] == r.headers["X-Request-ID"]
