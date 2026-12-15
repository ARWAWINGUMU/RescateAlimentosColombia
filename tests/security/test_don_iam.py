"""Controles HTTP de DON con autenticación IAM real (V2: manipulación de parámetros e IDOR).

Ver docs/security/vector-don.md. A diferencia de tests/donations_inventory/test_api.py (modo
`fake`, el actor sale de cabeceras sin verificación), estas pruebas usan `integrada` con
AUTENTICACION=iam y JWT real: solo así un ataque de identidad o de membresía significa algo.
"""

from uuid import uuid4

import pytest
from tests.identity_access.test_actor_integrado import cabeceras
from tests.identity_access.test_actor_integrado import integrada as integrada

from rescate.identity_access.domain.organizaciones import (
    DatosOrganizacion,
    Membresia,
    Organizacion,
    PerfilOrganizacion,
)


def _lote_valido() -> dict:
    return {
        "alimento": "pan",
        "categoria": "CAT-01",
        "cantidad": "10",
        "unidad": "paquete",
        "pesoUnitarioKg": "0.5",
        "fechaLimite": "2026-12-20",
        "tipoFecha": "duracionMinima",
        "plazoAprovechamiento": "2026-12-18T23:00:00Z",
        "ventanaRecogida": {"inicio": "2026-12-17T13:00:00Z", "fin": "2026-12-18T22:00:00Z"},
        "conservacion": "lugar fresco y seco",
        "declaracionAptitud": True,
    }


def _cuerpo(municipio: str = "Funza") -> dict:
    return {
        "puntoRecogida": {"direccion": "Cra 10 # 5-20", "municipio": municipio},
        "lotes": [_lote_valido()],
    }


def _segundo_donante(identidad, repositorio_orgs):
    """Crea una segunda organización Donante verificada, distinta de la de `integrada`."""
    usuario = identidad.registrar("otra-panaderia@example.org", "Otra Panadería", "sintetica")
    org = Organizacion(
        str(uuid4()),
        "Segunda panadería",
        PerfilOrganizacion.DONANTE,
        "Verificada",
        membresias=(Membresia(usuario.id, PerfilOrganizacion.DONANTE.value, True),),
        datos=DatosOrganizacion("SEGUNDA", str(uuid4()), "Mosquera", "Contacto"),
    )
    repositorio_orgs.organizaciones[org.id] = org
    token, _ = identidad.iniciar(usuario.correo, "sintetica")
    return org, token


def test_sin_autenticacion_no_publica_ni_lista_lotes_propios(integrada):
    cliente, *_ = integrada
    sin_auth = {"Idempotency-Key": str(uuid4())}
    publicado = cliente.post("/donaciones", json=_cuerpo(), headers=sin_auth)
    assert publicado.status_code == 401
    propios = cliente.get("/lotes/propios", headers=sin_auth)
    assert propios.status_code == 401


def test_otro_donante_jamas_ve_los_lotes_de_otra_organizacion(
    integrada, publicar_lote, lote_del_donante
):
    cliente, deps, identidad, _, orgs, token, _, ahora, lote_id = integrada
    repositorio_orgs = deps.extras["iam_organizaciones"].repositorio
    segunda_org, segundo_token = _segundo_donante(identidad, repositorio_orgs)

    segundo_lote_id, _ = publicar_lote(
        cliente, "15", ahora=ahora[0], cabeceras=cabeceras(segundo_token, segunda_org)
    )

    pagina = 1
    while True:
        respuesta = cliente.get(
            "/lotes/propios",
            params={"pagina": pagina, "tamanoPagina": 50},
            headers=cabeceras(token, orgs["DONANTE"]),
        )
        assert respuesta.status_code == 200
        cuerpo = respuesta.json()
        assert all(lote["loteId"] != segundo_lote_id for lote in cuerpo["lotes"])
        if pagina * 50 >= cuerpo["total"]:
            break
        pagina += 1

    propio = lote_del_donante(
        cliente, segundo_lote_id, cabeceras=cabeceras(segundo_token, segunda_org)
    )
    assert propio["loteId"] == segundo_lote_id
    with pytest.raises(AssertionError):
        lote_del_donante(cliente, lote_id, cabeceras=cabeceras(segundo_token, segunda_org))


def test_perfil_receptora_no_publica_ni_lista_lotes_propios(integrada):
    cliente, _, _, _, orgs, token, _, _, _ = integrada
    headers = cabeceras(token, orgs["RECEPTORA"])
    publicado = cliente.post(
        "/donaciones", json=_cuerpo(), headers={**headers, "Idempotency-Key": str(uuid4())}
    )
    assert publicado.status_code == 403
    propios = cliente.get("/lotes/propios", headers=headers)
    assert propios.status_code == 403


def test_filtro_del_catalogo_rechaza_parametros_fuera_de_forma(integrada):
    cliente, _, _, _, orgs, token, _, _, _ = integrada
    headers = cabeceras(token, orgs["RECEPTORA"])
    inyeccion = cliente.get("/lotes", params={"categoria": "CAT-01' OR '1'='1"}, headers=headers)
    assert inyeccion.status_code == 422
    negativo = cliente.get("/lotes", params={"disponibleMinimo": "-5"}, headers=headers)
    assert negativo.status_code == 422
    fuera_del_piloto = cliente.get("/lotes", params={"municipio": "Bogotá"}, headers=headers)
    assert fuera_del_piloto.status_code == 422
