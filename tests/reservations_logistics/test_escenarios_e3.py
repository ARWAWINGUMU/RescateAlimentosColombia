"""ESC-RES-02 y 07 con los adaptadores HTTP de la aplicacion."""

from decimal import Decimal
from time import monotonic, sleep

from fastapi.testclient import TestClient
from tests.donations_inventory.test_res_con_inventario_real import RECEPTORA, Sistema, hora, post
from tests.identity_access.test_actor_integrado import cabeceras
from tests.identity_access.test_actor_integrado import integrada as integrada

from rescate.donations_inventory.domain.lote import VentanaRecogida


def test_sin_verificacion_conserva_inventario(integrada, lote_del_donante):
    cliente, deps, identidad, _, orgs, token, _, _, lote = integrada
    admin = next(u for u in identidad.repositorio.usuarios.values() if u.administrador_global)
    deps.extras["iam_organizaciones"].suspender(admin.id, orgs["RECEPTORA"].id, 1, "Prueba")
    h = cabeceras(token, orgs["RECEPTORA"])
    for _ in range(2):
        r = cliente.post("/reservas", headers=h, json={"loteId": lote, "cantidad": "30"})
        assert r.status_code == 403 and r.json()["codigo"] == "organizacion_no_verificada"
    estado = lote_del_donante(cliente, lote, cabeceras=cabeceras(token, orgs["DONANTE"]))
    assert (estado["disponible"], estado["comprometida"]) == ("40", "0")


def test_expiracion_inelegible(cfg):
    s = Sistema(cfg)
    fin = hora("2026-12-08 10:00")
    lote = s.sembrar(
        cantidad=Decimal(6),
        ventana=VentanaRecogida(hora("2026-12-08 09:30"), fin),
        plazo_aprovechamiento=fin,
    )
    with TestClient(s.app) as c:
        r = post(c, "/reservas", "expira", {"loteId": lote.id, "cantidad": "6"}, RECEPTORA)
        assert r.status_code == 201, r.text
        assert s.lote(lote.id).comprometida == 6
    s.reloj.ahora = fin
    with TestClient(s.app) as c:
        limite = monotonic() + 5
        while s.lote(lote.id).comprometida and monotonic() < limite:
            sleep(0.05)
        actual = s.lote(lote.id)
        assert (actual.disponible, actual.comprometida, actual.no_aprovechada) == (0, 0, 6)
        filas = c.get("/reservas", headers=RECEPTORA).json()["reservas"]
        assert [(f["reservaId"], f["estado"]) for f in filas] == [
            (r.json()["reservaId"], "expirada")
        ]
