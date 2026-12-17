from dataclasses import replace
from uuid import uuid4

from fastapi.testclient import TestClient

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
        resumen = lista.json()["organizaciones"]
        assert [r["id"] for r in resumen] == [creada.json()["id"]]
        assert set(resumen[0]) == {"id", "nombre", "perfil", "estado"}
        assert cliente.get(ruta + "?pagina=1", headers=h_admin).json() == {"organizaciones": []}
        assert cliente.get(ruta + "?pagina=-1", headers=h_admin).status_code == 422
        identidad.repositorio.usuarios[admin.id] = replace(admin, administrador_global=False)
        assert cliente.get(ruta, headers=h_admin).status_code == 403
        cliente.delete("/iam/sesiones/actual", headers=h_admin)
        assert cliente.get(ruta, headers=h_admin).status_code == 401
