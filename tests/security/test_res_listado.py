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
