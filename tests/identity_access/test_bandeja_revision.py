from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from rescate.identity_access.domain.organizaciones import (
    DatosOrganizacion,
    Organizacion,
    PerfilOrganizacion,
)
from rescate.main import create_app
from rescate.shared.dependencias import construir


def test_rf_iam_04_esc_iam_54_bandeja_solo_admin_activo(cfg):
    deps = construir(cfg)
    with TestClient(create_app(cfg, deps)) as cliente:
        identidad = deps.extras["iam_identidad"]
        persona = identidad.registrar("persona@example.org", "Persona", "fixture")
        admin = identidad.registrar("admin@example.org", "Admin", "fixture")
        identidad.repositorio.usuarios[admin.id] = replace(admin, administrador_global=True)
        token, _ = identidad.iniciar(persona.correo, "fixture")
        token_admin, _ = identidad.iniciar(admin.correo, "fixture")
        headers = {"Authorization": f"Bearer {token}"}
        h_admin = {"Authorization": f"Bearer {token_admin}"}
        creada = cliente.post(
            "/iam/organizaciones",
            headers=headers,
            json={
                "nombre": "Fundación fixture",
                "perfil": "RECEPTORA",
                "identificacionTipo": "NIT",
                "identificacionValor": str(uuid4()),
                "municipio": "Funza",
                "contacto": "Fixture",
            },
        )
        assert creada.status_code == 201
        ruta = "/iam/revision/solicitudes"
        assert cliente.get(ruta).status_code == 401
        assert cliente.get(ruta, headers=headers).status_code == 403
        lista = cliente.get(ruta, headers=h_admin)
        assert lista.status_code == 200
        assert lista.headers["cache-control"] == "no-store"
        detalle_ruta = ruta + "/" + creada.json()["id"]
        assert cliente.get(detalle_ruta, headers=headers).status_code == 403
        detalle = cliente.get(detalle_ruta, headers=h_admin)
        assert detalle.headers["cache-control"] == "no-store"
        assert detalle.json()["solicitanteId"] == persona.id
        assert detalle.json()["solicitanteNombre"] == "Persona"
        assert detalle.json()["conflictoInteres"] is False
        assert detalle.json()["representanteAsignado"] is False
        propia = cliente.post(
            "/iam/organizaciones",
            headers=h_admin,
            json={
                "nombre": "Organización propia",
                "perfil": "DONANTE",
                "identificacionTipo": "NIT",
                "identificacionValor": str(uuid4()),
                "municipio": "Funza",
                "contacto": "Fixture",
            },
        ).json()
        assert (
            cliente.get(ruta + "/" + propia["id"], headers=h_admin).json()["conflictoInteres"]
            is True
        )
        assert (
            cliente.post(
                "/iam/organizaciones/" + propia["id"] + "/decisiones",
                headers=h_admin,
                json={
                    "versionEsperada": 1,
                    "aprobar": False,
                    "motivo": "Intento propio",
                    "evidenciaIds": [],
                },
            ).status_code
            == 403
        )
        resumen = lista.json()["organizaciones"]
        assert [r["id"] for r in resumen] == [creada.json()["id"]]
        assert set(resumen[0]) == {"id", "nombre", "perfil", "estado", "fechaSolicitud"}
        assert cliente.get(ruta + "?pagina=1", headers=h_admin).json() == {
            "organizaciones": [],
            "total": 2,
        }
        assert cliente.get(ruta + "?pagina=-1", headers=h_admin).status_code == 422
        identidad.repositorio.usuarios[admin.id] = replace(admin, administrador_global=False)
        assert cliente.get(ruta, headers=h_admin).status_code == 403
        cliente.delete("/iam/sesiones/actual", headers=h_admin)
        assert cliente.get(ruta, headers=h_admin).status_code == 401


def test_rf_iam_04_esc_iam_55_filtra_y_ordena_antes_de_paginar_mil_solicitudes(cfg):
    deps = construir(cfg)
    with TestClient(create_app(cfg, deps)) as cliente:
        identidad = deps.extras["iam_identidad"]
        admin = identidad.registrar("admin@example.org", "Admin", "fixture")
        identidad.repositorio.usuarios[admin.id] = replace(admin, administrador_global=True)
        token, _ = identidad.iniciar(admin.correo, "fixture")
        headers = {"Authorization": f"Bearer {token}"}
        repo = deps.extras["iam_organizaciones"].repositorio
        inicio = datetime(2026, 12, 1, tzinfo=UTC)
        for n in range(1001):
            org = Organizacion(
                str(uuid4()),
                f"Fundación {n:04}",
                PerfilOrganizacion.RECEPTORA,
                datos=DatosOrganizacion("NIT", str(n), "Funza", "Fixture"),
            )
            repo.organizaciones[org.id] = replace(
                org, estado="Verificada" if n == 1000 else "Pendiente"
            )
            repo.movimientos.append(
                {
                    "tipo": "SolicitudCreada",
                    "organizacion_id": org.id,
                    "ocurrido_en": inicio + timedelta(minutes=n),
                }
            )
        ruta = "/iam/revision/solicitudes"

        def buscar(**params):
            respuesta = cliente.get(ruta, headers=headers, params=params)
            assert respuesta.status_code == 200
            return respuesta.json()

        primera = buscar()
        assert primera["total"] == 1001
        assert len(primera["organizaciones"]) == 50
        assert primera["organizaciones"][0]["nombre"] == "Fundación 1000"
        segunda = buscar(pagina=1)
        assert not (
            {o["id"] for o in primera["organizaciones"]}
            & {o["id"] for o in segunda["organizaciones"]}
        )
        assert buscar(orden="antiguas")["organizaciones"][0]["nombre"] == "Fundación 0000"
        assert buscar(busqueda="1000", estado="Verificada")["total"] == 1
        assert buscar(busqueda="1000", estado="Pendiente")["total"] == 0
        assert buscar(busqueda="%'")["total"] == 0
        assert (
            cliente.get(ruta, headers=headers, params={"orden": "nombre; DROP"}).status_code == 422
        )
