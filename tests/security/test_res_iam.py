"""Controles HTTP de RES con autenticacion IAM y persistencia en memoria."""

import pytest
from tests.identity_access.test_actor_integrado import cabeceras
from tests.identity_access.test_actor_integrado import integrada as integrada


@pytest.mark.parametrize(
    "caso,esperado",
    [("sesion_cerrada", 401), ("sin_membresia", 403), ("cantidad", 422), ("conflicto", 409)],
)
def test_rechazo_sin_efectos(integrada, lote_del_donante, caso, esperado):
    cliente, _, identidad, _, orgs, token, _, _, lote = integrada
    donante = orgs["DONANTE"]
    receptora = orgs["RECEPTORA"]
    usuario = identidad.registrar("control@example.org", "Control", "sintetica")
    otro, _ = identidad.iniciar(usuario.correo, "sintetica")
    h = cabeceras(token, receptora)
    datos = {"loteId": lote, "cantidad": "2"}
    if caso == "sesion_cerrada":
        identidad.cerrar(otro)
        h = cabeceras(otro, receptora)
    elif caso == "sin_membresia":
        h = cabeceras(otro, receptora)
    elif caso == "cantidad":
        datos["cantidad"] = "0"
    else:
        assert cliente.post("/reservas", headers=h, json=datos).status_code == 201
        datos["cantidad"] = "3"

    def saldo():
        actual = lote_del_donante(cliente, lote, cabeceras=cabeceras(token, donante))
        return actual["disponible"], actual["comprometida"], actual["entregada"]

    antes = saldo()
    assert antes == (("38", "2", "0") if caso == "conflicto" else ("40", "0", "0"))
    respuesta = cliente.post("/reservas", headers=h, json=datos)
    assert respuesta.status_code == esperado
    assert "reservaId" not in respuesta.json()
    assert saldo() == antes
