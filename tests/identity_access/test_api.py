from dataclasses import replace

from fastapi.testclient import TestClient

from rescate.main import create_app
from rescate.shared.dependencias import construir


def test_rf_iam_01_esc_iam_03_y_rf_iam_02_sesion(cfg, caplog):
    with TestClient(create_app(cfg)) as cliente:
        datos = {"correo": "persona@example.org", "nombre": "Persona", "contrasena": "secreto-123"}
        contrato = cliente.get("/openapi.json").json()["paths"]
        assert contrato["/iam/usuarios"]["post"]["operationId"] == "registrarUsuario"
        assert contrato["/iam/sesiones"]["post"]["operationId"] == "iniciarSesion"
        assert contrato["/iam/sesiones/actual"]["delete"]["operationId"] == "cerrarSesion"
        assert (
            cliente.post("/iam/usuarios", json={**datos, "administrador_global": True}).status_code
            == 422
        )
        alta = cliente.post("/iam/usuarios", json=datos)
        assert alta.status_code == 201
        assert set(alta.json()) == {"id", "correo", "nombre", "estado"}
        inicio = cliente.post(
            "/iam/sesiones", json={"correo": datos["correo"], "contrasena": datos["contrasena"]}
        )
        assert inicio.status_code == 201
        assert inicio.headers["cache-control"] == "no-store"
        token = inicio.json()["accessToken"]
        headers = {"Authorization": f"Bearer {token}"}
        assert cliente.delete("/iam/sesiones/actual", headers=headers).status_code == 204
        assert cliente.delete("/iam/sesiones/actual", headers=headers).status_code == 401
        assert "secreto-123" not in caplog.text
        assert token not in caplog.text


def test_modo_iam_no_hereda_fake(cfg):
    cfg.autenticacion = "iam"
    deps = construir(cfg)
    with TestClient(create_app(cfg, deps)) as cliente:
        respuesta = cliente.post(
            "/reservas",
            json={},
            headers={
                "X-Actor-Usuario": "inventado",
                "X-Actor-Organizacion": "inventada",
                "X-Actor-Perfil": "RECEPTORA",
            },
        )
        assert respuesta.status_code == 401
        assert respuesta.json()["codigo"] == "sesion_invalida"


def test_contrasena_excesiva_se_rechaza_antes_del_hash(cfg, monkeypatch):
    from rescate.identity_access.adapters.security.credenciales import SeguridadIdentidad

    def no_hash(*args):
        raise AssertionError("No debe procesar la entrada excesiva")

    monkeypatch.setattr(SeguridadIdentidad, "hash", no_hash)
    with TestClient(create_app(cfg, construir(cfg))) as cliente:
        datos = {"correo": "p@example.org", "nombre": "Persona", "contrasena": "s" * 1025}
        assert cliente.post("/iam/usuarios", json=datos).status_code == 422
        assert (
            cliente.post(
                "/iam/sesiones", json={"correo": datos["correo"], "contrasena": datos["contrasena"]}
            ).status_code
            == 422
        )


def test_rf_iam_02_03_permiso_administrativo_lectura_autenticada_y_vigente(cfg):
    deps = construir(cfg)
    with TestClient(create_app(cfg, deps)) as cliente:
        identidad = deps.extras["iam_identidad"]
        usuario = identidad.registrar("admin@example.org", "Nombre no otorga permisos", "fixture")
        token, _ = identidad.iniciar(usuario.correo, "fixture")
        ruta = "/iam/sesiones/actual"
        assert cliente.get(ruta).status_code == 401
        headers = {"Authorization": f"Bearer {token}", "X-Actor-Perfil": "ADMINISTRADOR"}
        respuesta = cliente.get(ruta, headers=headers)
        assert respuesta.status_code == 200
        assert respuesta.headers["cache-control"] == "no-store"
        assert respuesta.json() == {
            "usuarioId": usuario.id,
            "nombre": usuario.nombre,
            "administradorGlobal": False,
        }
        identidad.repositorio.usuarios[usuario.id] = replace(usuario, administrador_global=True)
        assert cliente.get(ruta, headers=headers).json()["administradorGlobal"] is True
        identidad.repositorio.usuarios[usuario.id] = usuario
        assert cliente.get(ruta, headers=headers).json()["administradorGlobal"] is False
        identidad.cerrar(token)
        assert cliente.get(ruta, headers=headers).status_code == 401
