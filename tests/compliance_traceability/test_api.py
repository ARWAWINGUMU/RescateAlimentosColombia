"""HTTP de CUM con la aplicación compartida (modo fake, memoria)."""

import base64
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from rescate.main import create_app
from rescate.shared.dependencias import construir


def actor(perfil, organizacion):
    return {
        "X-Actor-Usuario": f"u-{organizacion}",
        "X-Actor-Organizacion": organizacion,
        "X-Actor-Perfil": perfil,
    }


@pytest.fixture
def app_cum(cfg):
    deps = construir(cfg)
    with TestClient(create_app(cfg, deps)) as cliente:
        yield cliente, deps


@pytest.fixture
def lote_id(app_cum, publicar_lote):
    """Lote publicado por la API de DON (inventario real; T024 de DON)."""
    cliente, _ = app_cum
    return publicar_lote(cliente, "40", donante="panaderia").lote_id


def reservar(cliente, deps, lote_id):
    creada = cliente.post(
        "/reservas",
        headers={**actor("RECEPTORA", "fundacion"), "Idempotency-Key": "k-1"},
        json={"loteId": lote_id, "cantidad": "6"},
    )
    assert creada.status_code == 201, creada.text
    deps.publicador.publicar_pendientes()  # el outbox entrega los eventos a CUM
    return creada.json()["reservaId"]


def test_expediente_de_punta_a_punta_desde_una_reserva(app_cum, lote_id):
    cliente, deps = app_cum
    reserva_id = reservar(cliente, deps, lote_id)
    r = cliente.get(
        f"/auditoria/expedientes/{lote_id}", headers=actor("ADMINISTRADOR", "plataforma")
    )
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    # LotePublicado viene de publicar el lote por la API de DON.
    assert [x["tipo"] for x in cuerpo["registros"]] == [
        "LotePublicado",
        "InventarioComprometido",
        "ReservaCreada",
    ]
    assert cuerpo["integridad"] == {"integra": True, "primerRegistroRoto": None, "verificados": 3}
    assert cuerpo["registros"][2]["agregadoId"] == reserva_id
    # la receptora titular ve su reserva; el código de recogida nunca aparece
    propia = cliente.get(
        f"/auditoria/expedientes/{reserva_id}", headers=actor("RECEPTORA", "fundacion")
    )
    assert propia.status_code == 200
    assert "codigo" not in str(propia.json())


def test_expediente_ajeno_403_y_sin_registros_404(app_cum, lote_id):
    cliente, deps = app_cum
    reservar(cliente, deps, lote_id)
    ajena = cliente.get(f"/auditoria/expedientes/{lote_id}", headers=actor("RECEPTORA", "otra"))
    assert ajena.status_code == 403
    assert ajena.json()["codigo"] == "no_participante" and ajena.json()["requestId"]
    vacio = cliente.get("/auditoria/expedientes/nada", headers=actor("ADMINISTRADOR", "plataforma"))
    assert vacio.status_code == 404


def cuerpo_prevalidacion(**cambios):
    return {
        "loteId": "borrador-1",
        "categoria": "CAT-01",
        "descripcion": "Pan tajado",
        "cantidad": "20",
        "unidad": "paquete",
        "fechaLimite": "2020-01-01",
        "tipoFecha": "duracionMinima",
        **cambios,
    }


def test_prevalidar_sin_imagen_y_consultarla(app_cum):
    cliente, _ = app_cum
    r = cliente.post(
        "/prevalidaciones", headers=actor("DONANTE", "panaderia"), json=cuerpo_prevalidacion()
    )
    assert r.status_code == 201, r.text
    cuerpo = r.json()
    assert (cuerpo["modo"], cuerpo["estado"]) == ("Reglas", "Completada")
    assert [h["codigo"] for h in cuerpo["hallazgos"]] == ["R-PRE-1"]
    assert "no aprueba ni rechaza" in cuerpo["aviso"]
    consulta = cliente.get(
        f"/prevalidaciones/{cuerpo['prevalidacionId']}", headers=actor("DONANTE", "panaderia")
    )
    assert consulta.status_code == 200 and consulta.json() == cuerpo
    otra = cliente.get(
        f"/prevalidaciones/{cuerpo['prevalidacionId']}", headers=actor("DONANTE", "otra")
    )
    assert otra.status_code == 404


def test_prevalidar_con_imagen_sin_clave_responde_201_degradada(app_cum):
    cliente, _ = app_cum
    imagen = {"mime": "image/png", "base64": base64.b64encode(b"png").decode()}
    r = cliente.post(
        "/prevalidaciones",
        headers=actor("DONANTE", "panaderia"),
        json=cuerpo_prevalidacion(imagen=imagen),
    )
    assert r.status_code == 201
    assert (r.json()["estado"], r.json()["motivoDegradacion"]) == ("Degradada", "IADeshabilitada")


@pytest.mark.parametrize(
    "imagen",
    [
        {"mime": "image/gif", "base64": base64.b64encode(b"gif").decode()},
        {"mime": "image/png", "base64": "%%%no-base64%%%"},
        {"mime": "image/png", "base64": base64.b64encode(b"x" * (5 * 1024 * 1024 + 1)).decode()},
    ],
)
def test_imagen_no_admitida_422(app_cum, imagen):
    cliente, _ = app_cum
    r = cliente.post(
        "/prevalidaciones",
        headers=actor("DONANTE", "panaderia"),
        json=cuerpo_prevalidacion(imagen=imagen),
    )
    assert r.status_code == 422


def test_solo_donante_prevalida_403(app_cum):
    cliente, _ = app_cum
    r = cliente.post(
        "/prevalidaciones", headers=actor("RECEPTORA", "fundacion"), json=cuerpo_prevalidacion()
    )
    assert r.status_code == 403


# ESC-CUM-32 y ESC-CUM-33 (E3, docs/security/vector-cum.md): entradas con caracteres de
# control o desmedidas se rechazan con 422 antes de llegar a la base o a la cadena.


@pytest.mark.parametrize(
    "campos",
    [
        {"descripcion": "Pan\x00tajado"},
        {"categoria": "CAT-01\x00"},
        {"unidad": "paquete\x07"},
        {"conservacion": "fresco\x00"},
        {"loteId": "borrador 17"},
        {"descripcion": "A" * 501},
        {"categoria": "C" * 21},
        {"conservacion": "f" * 201},
    ],
)
def test_prevalidacion_con_texto_de_control_o_desmedido_422(app_cum, campos):
    cliente, _ = app_cum
    r = cliente.post(
        "/prevalidaciones",
        headers=actor("DONANTE", "panaderia"),
        json=cuerpo_prevalidacion(**campos),
    )
    assert r.status_code == 422, r.text
    assert r.json()["codigo"] == "datos_invalidos"


def test_prevalidacion_admite_saltos_de_linea_en_la_descripcion(app_cum):
    cliente, _ = app_cum
    r = cliente.post(
        "/prevalidaciones",
        headers=actor("DONANTE", "panaderia"),
        json=cuerpo_prevalidacion(descripcion="Pan tajado\nbolsa de 500 g", loteId="lote-17"),
    )
    assert r.status_code == 201, r.text


@pytest.mark.parametrize("identificador", ["a\x00b", "lote\nfalso", "x" * 129, "' OR '1'='1"])
def test_identificador_mal_formado_422_sin_asentar_la_consulta(app_cum, identificador):
    cliente, deps = app_cum
    cadena = deps.extras["cum.auditoria"]._repo.registros
    antes = len(cadena)
    r = cliente.get(
        f"/auditoria/expedientes/{quote(identificador, safe='')}",
        headers=actor("RECEPTORA", "fundacion"),
    )
    assert r.status_code == 422, r.text
    assert len(cadena) == antes  # no entra en la cadena de auditoría
