"""RF-RES-06: consulta propia, filtros y paginación."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from rescate.main import create_app
from rescate.shared.bd import crear_motor
from rescate.shared.dependencias import construir
from rescate.shared.migraciones import aplicar


def verificar(cfg, publicar_lote, motor=None):
    with TestClient(create_app(cfg, construir(cfg, motor))) as c:
        lote, _ = publicar_lote(c, "10")

        def actor():
            return {
                "X-Actor-Usuario": "ana",
                "X-Actor-Perfil": "RECEPTORA",
                "X-Actor-Organizacion": str(uuid4()),
            }

        propia, otra = actor(), actor()

        def crear(headers):
            r = c.post(
                "/reservas",
                headers={**headers, "Idempotency-Key": str(uuid4())},
                json={"loteId": lote, "cantidad": "1"},
            )
            assert r.status_code == 201
            return r.json()["reservaId"]

        ids = {crear(propia), crear(propia)}
        ajena = crear(otra)

        def listar(**params):
            r = c.get("/reservas", headers=propia, params=params)
            assert r.status_code == 200 and "no-store" in r.headers["cache-control"]
            assert "codigo" not in r.text and ajena not in r.text
            assert r.json()["total"] == 2
            return r.json()["reservas"]

        assert {listar(pagina=i, tamanoPagina=1)[0]["reservaId"] for i in (1, 2)} == ids
        assert listar(pagina=3, tamanoPagina=1) == []
        assert len(listar(estado="activa")) == 2
        assert c.get("/reservas?estado=cancelada", headers=propia).json()["total"] == 0
        assert (
            c.get("/reservas", headers={**propia, "X-Actor-Perfil": "DONANTE"}).status_code == 403
        )
        assert c.get("/reservas").status_code == 401
        for q in ["pagina=0", "tamanoPagina=101", "estado=otro"]:
            assert c.get("/reservas?" + q, headers=propia).status_code == 422


def test_mis_reservas(cfg, publicar_lote):
    verificar(cfg, publicar_lote)


@pytest.mark.integracion
def test_mis_reservas_postgres(cfg, url_bd, publicar_lote):
    cfg.database_url = url_bd
    motor = crear_motor(cfg)
    try:
        aplicar(motor)
        verificar(cfg, publicar_lote, motor)
    finally:
        motor.dispose()
