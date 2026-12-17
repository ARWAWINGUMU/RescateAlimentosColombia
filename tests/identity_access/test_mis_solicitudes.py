from dataclasses import replace
from uuid import uuid4

from fastapi.testclient import TestClient

from rescate.main import create_app
from rescate.shared.dependencias import construir


def test_rf_iam_04_esc_iam_52_solicitante_sigue_estado_sin_obtener_representacion(cfg):
    deps = construir(cfg)
    with TestClient(create_app(cfg, deps)) as cliente:
        identidad = deps.extras["iam_identidad"]
        persona = identidad.registrar("persona@example.org", "Persona", "fixture")
        admin = identidad.registrar("admin@example.org", "Admin", "fixture")
        identidad.repositorio.usuarios[admin.id] = replace(admin, administrador_global=True)
        token, _ = identidad.iniciar(persona.correo, "fixture")
        token_admin, _ = identidad.iniciar(admin.correo, "fixture")
        headers = {"Authorization": f"Bearer {token}"}
        solicitud = cliente.post(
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
        ).json()
        id = solicitud["id"]
        lista = cliente.get("/iam/solicitudes/propias", headers=headers)
        assert lista.status_code == 200
        assert lista.headers["cache-control"] == "no-store"
        assert lista.json() == {
            "solicitudes": [
                {
                    "id": id,
                    "nombre": "Fundación fixture",
                    "perfil": "RECEPTORA",
                    "estado": "Pendiente",
                }
            ]
        }
        assert cliente.get("/iam/organizaciones/propias", headers=headers).json() == {
            "organizaciones": []
        }
        assert cliente.get(f"/iam/organizaciones/{id}", headers=headers).status_code == 404
        detalle = cliente.get(f"/iam/solicitudes/propias/{id}", headers=headers)
        assert detalle.status_code == 200
        assert detalle.headers["cache-control"] == "no-store"
        assert detalle.json()["motivoDecision"] is None
        assert set(detalle.json()) == {
            "id",
            "nombre",
            "perfil",
            "estado",
            "identificacionTipo",
            "identificacionValor",
            "municipio",
            "contacto",
            "motivoDecision",
        }
        decision = cliente.post(
            f"/iam/organizaciones/{id}/decisiones",
            headers={
                "Authorization": f"Bearer {token_admin}",
            },
            json={
                "versionEsperada": 1,
                "aprobar": False,
                "motivo": "Corrige el contacto",
                "evidenciaIds": [],
            },
        )
        assert decision.status_code == 201
        actual = cliente.get(f"/iam/solicitudes/propias/{id}", headers=headers).json()
        assert actual["estado"] == "Rechazada"
        assert actual["motivoDecision"] == "Corrige el contacto"
        assert cliente.get("/iam/organizaciones/propias", headers=headers).json() == {
            "organizaciones": []
        }


def test_rf_iam_03_esc_iam_53_otras_cuentas_no_ven_solicitudes_ajenas(cfg):
    deps = construir(cfg)
    with TestClient(create_app(cfg, deps)) as cliente:
        identidad = deps.extras["iam_identidad"]
        autor = identidad.registrar("autor@example.org", "Autor", "fixture")
        otra = identidad.registrar("otra@example.org", "Otra", "fixture")
        token_autor, _ = identidad.iniciar(autor.correo, "fixture")
        token_otra, _ = identidad.iniciar(otra.correo, "fixture")
        solicitud = cliente.post(
            "/iam/organizaciones",
            headers={"Authorization": f"Bearer {token_autor}"},
            json={
                "nombre": "Donante fixture",
                "perfil": "DONANTE",
                "identificacionTipo": "NIT",
                "identificacionValor": str(uuid4()),
                "municipio": "Funza",
                "contacto": "Fixture",
            },
        ).json()
        for administrador in (False, True):
            identidad.repositorio.usuarios[otra.id] = replace(
                otra, administrador_global=administrador
            )
            headers = {"Authorization": f"Bearer {token_otra}", "X-Actor-Perfil": "ADMINISTRADOR"}
            assert cliente.get(
                "/iam/solicitudes/propias", headers=headers, params={"usuarioId": autor.id}
            ).json() == {"solicitudes": []}
            for id in (solicitud["id"], str(uuid4())):
                respuesta = cliente.get(f"/iam/solicitudes/propias/{id}", headers=headers)
                assert respuesta.status_code == 404
                assert respuesta.json()["codigo"] == "solicitud_no_encontrada"
        assert cliente.get("/iam/solicitudes/propias").status_code == 401
        identidad.cerrar(token_autor)
        assert (
            cliente.get(
                "/iam/solicitudes/propias", headers={"Authorization": f"Bearer {token_autor}"}
            ).status_code
            == 401
        )
