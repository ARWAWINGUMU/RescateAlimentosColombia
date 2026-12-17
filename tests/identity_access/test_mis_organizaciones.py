from dataclasses import replace
from uuid import uuid4

from fastapi.testclient import TestClient

from rescate.identity_access.domain.organizaciones import (
    DatosOrganizacion,
    Membresia,
    PerfilOrganizacion,
)
from rescate.main import create_app
from rescate.shared.dependencias import construir


def test_rf_iam_03_esc_iam_50_lista_solo_representaciones_activas_y_compatibles(cfg):
    deps = construir(cfg)
    with TestClient(create_app(cfg, deps)) as cliente:
        identidad = deps.extras["iam_identidad"]
        servicio = deps.extras["iam_organizaciones"]
        persona = identidad.registrar("persona@example.org", "Persona", "fixture")
        otra = identidad.registrar("otra@example.org", "Otra", "fixture")
        token, _ = identidad.iniciar(persona.correo, "fixture")
        esperadas = []
        for nombre, perfil, usuario, activa, rol, estado in [
            ("A donante", PerfilOrganizacion.DONANTE, persona.id, True, "DONANTE", "Verificada"),
            (
                "B receptora",
                PerfilOrganizacion.RECEPTORA,
                persona.id,
                True,
                "RECEPTORA",
                "Suspendida",
            ),
            ("C inactiva", PerfilOrganizacion.DONANTE, persona.id, False, "DONANTE", "Verificada"),
            ("D ajena", PerfilOrganizacion.DONANTE, otra.id, True, "DONANTE", "Verificada"),
            (
                "E rol incompatible",
                PerfilOrganizacion.DONANTE,
                persona.id,
                True,
                "RECEPTORA",
                "Verificada",
            ),
        ]:
            org = servicio.solicitar(
                persona.id,
                nombre,
                perfil,
                DatosOrganizacion("SINTETICA", str(uuid4()), "Funza", "Fixture"),
            )
            servicio.repositorio.organizaciones[org.id] = replace(
                org, estado=estado, membresias=(Membresia(usuario, rol, activa),)
            )
            if nombre.startswith(("A ", "B ")):
                esperadas.append(
                    {"id": org.id, "nombre": nombre, "perfil": perfil.value, "estado": estado}
                )
        movimientos = len(servicio.repositorio.movimientos)
        respuesta = cliente.get(
            "/iam/organizaciones/propias",
            params={"usuarioId": otra.id},
            headers={"Authorization": f"Bearer {token}", "X-Actor-Perfil": "ADMINISTRADOR"},
        )
        assert respuesta.status_code == 200
        assert respuesta.headers["cache-control"] == "no-store"
        assert respuesta.json() == {"organizaciones": esperadas}
        assert len(servicio.repositorio.movimientos) == movimientos


def test_rf_iam_03_admin_global_no_obtiene_organizaciones_ajenas_en_lista_propia(cfg):
    deps = construir(cfg)
    with TestClient(create_app(cfg, deps)) as cliente:
        identidad = deps.extras["iam_identidad"]
        admin = identidad.registrar("admin@example.org", "Admin", "fixture")
        identidad.repositorio.usuarios[admin.id] = replace(admin, administrador_global=True)
        deps.extras["iam_organizaciones"].solicitar(
            admin.id,
            "Solicitud sin representación",
            PerfilOrganizacion.DONANTE,
            DatosOrganizacion("SINTETICA", str(uuid4()), "Funza", "Fixture"),
        )
        token, _ = identidad.iniciar(admin.correo, "fixture")
        headers = {"Authorization": f"Bearer {token}"}
        assert cliente.get("/iam/organizaciones/propias", headers=headers).json() == {
            "organizaciones": []
        }
        assert cliente.get("/iam/organizaciones/propias").status_code == 401
        identidad.cerrar(token)
        assert cliente.get("/iam/organizaciones/propias", headers=headers).status_code == 401
