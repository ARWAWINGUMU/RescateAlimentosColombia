"""Mis reservas con IAM, organizaciones verificadas y PostgreSQL reales."""

import pytest


@pytest.mark.seguridad
def test_mis_reservas_aisla_receptoras(cliente_cum, mundo_cum):
    def listar(sesion):
        respuesta = cliente_cum.get(
            "/reservas",
            params={"pagina": 1, "tamanoPagina": 10, "estado": "activa"},
            headers=sesion.cabeceras(),
        )
        assert respuesta.status_code == 200
        return respuesta.json()

    propias = listar(mundo_cum.receptora)
    assert mundo_cum.reserva in {r["reservaId"] for r in propias["reservas"]}
    assert all("codigo" not in r for r in propias["reservas"])
    ajenas = listar(mundo_cum.receptora_ajena)
    assert ajenas["reservas"] == []
    assert ajenas["total"] == 0


@pytest.mark.seguridad
def test_reserva_y_cancelacion_repetidas_conservan_inventario(cliente_cum, mundo_cum):
    from decimal import Decimal
    from uuid import uuid4

    from .cum_entorno import publicar_lote

    donante = mundo_cum.donante_a
    receptora = mundo_cum.receptora
    lote = publicar_lote(cliente_cum, donante)

    def disponible():
        respuesta = cliente_cum.get("/lotes/propios", headers=donante.cabeceras())
        assert respuesta.status_code == 200
        filas = respuesta.json()["lotes"]
        return Decimal(next(f["disponible"] for f in filas if f["loteId"] == lote))

    assert disponible() == 10
    h = {**receptora.cabeceras(), "Idempotency-Key": uuid4().hex}
    datos = {"loteId": lote, "cantidad": 3}
    creada = cliente_cum.post("/reservas", headers=h, json=datos)
    assert creada.status_code == 201
    reserva = creada.json()["reservaId"]
    repetida = cliente_cum.post("/reservas", headers=h, json=datos)
    assert repetida.status_code == 200
    assert repetida.json()["reservaId"] == reserva
    assert "codigo" not in repetida.json()
    assert disponible() == 7
    h["Idempotency-Key"] = uuid4().hex
    for _ in range(2):
        respuesta = cliente_cum.post(f"/reservas/{reserva}/cancelaciones", headers=h)
        assert respuesta.status_code == 200
        assert respuesta.json()["estado"] == "cancelada"
        assert disponible() == 10


@pytest.mark.seguridad
def test_recogida_y_recepcion_repetidas_con_expediente_integro(cliente_cum, mundo_cum):
    from decimal import Decimal
    from uuid import uuid4

    from .cum_entorno import esperar_tipos, publicar_lote

    donante, receptora = mundo_cum.donante_a, mundo_cum.receptora
    lote = publicar_lote(cliente_cum, donante)

    def enviar(ruta, actor, clave, datos):
        return cliente_cum.post(
            ruta, headers={**actor.cabeceras(), "Idempotency-Key": clave}, json=datos
        )

    creada = enviar("/reservas", receptora, uuid4().hex, {"loteId": lote, "cantidad": 3})
    assert creada.status_code == 201
    ruta = "/reservas/" + creada.json()["reservaId"]
    entrega = {
        "codigo": creada.json()["codigo"],
        "cantidadEntregada": 3,
        "condicionesConfirmadas": True,
    }
    recepcion = {"cantidadRecibida": 3, "costoTransporte": 0, "versionAvisoAceptada": "v1"}
    for accion, actor, datos, estado in [
        ("recogidas", donante, entrega, "recogida"),
        ("confirmaciones", receptora, recepcion, "cerrada"),
    ]:
        clave = uuid4().hex
        for _ in range(2):
            respuesta = enviar(f"{ruta}/{accion}", actor, clave, datos)
            assert respuesta.status_code == 200
            assert respuesta.json()["estado"] == estado

    propios = cliente_cum.get("/lotes/propios", headers=donante.cabeceras())
    assert propios.status_code == 200
    saldo = next(f for f in propios.json()["lotes"] if f["loteId"] == lote)
    assert tuple(Decimal(saldo[k]) for k in ("disponible", "comprometida", "entregada")) == (
        7,
        0,
        3,
    )
    tipos = {"ReservaCreada", "RecogidaRegistrada", "RecepcionConfirmada"}
    expediente = esperar_tipos(cliente_cum, mundo_cum.admin, lote, tipos)
    assert expediente["integridad"]["integra"] is True
    eventos = [r["tipo"] for r in expediente["registros"]]
    assert all(eventos.count(tipo) == 1 for tipo in tipos)
