"""Datos sintéticos opcionales para un despliegue de demostración.

No almacena contraseñas en el repositorio ni las imprime. Las cuentas y
organizaciones solo se crean la primera vez. Nunca cambia las contraseñas
de cuentas existentes ni se apropia de un administrador preexistente.
"""
import os
from datetime import UTC, datetime
from uuid import NAMESPACE_URL, uuid4, uuid5

from pwdlib import PasswordHash
from sqlalchemy import text

from rescate.shared.bd import crear_motor
from rescate.shared.config import configuracion


CUENTAS = (
    ("admin", "admin@example.org", "Administrador Demo", None, None),
    ("donante", "donante@example.org", "Donante Demo",
     "Panadería El Trigal Demo", "DONANTE"),
    ("receptora", "receptora@example.org", "Receptora Demo",
     "Fundación Mesa Compartida Demo", "RECEPTORA"),
)


def main() -> None:
    if os.getenv("DEMO_SEED_ENABLED", "").lower() != "true":
        return
    passwords = {rol: os.getenv("DEMO_" + rol.upper() + "_PASSWORD", "")
                 for rol, *_ in CUENTAS}
    if any(len(clave) < 16 for clave in passwords.values()):
        raise RuntimeError("Las tres contraseñas DEMO_*_PASSWORD requieren 16 caracteres o más")

    motor = crear_motor(configuracion())
    hash_password = PasswordHash.recommended()
    try:
        with motor.begin() as db:
            db.execute(text("SELECT pg_advisory_xact_lock(727002)"))
            creados = {}
            for rol, correo, nombre, _org, _perfil in CUENTAS:
                existente = db.execute(
                    text("SELECT id FROM iam.usuarios WHERE correo_normalizado=:correo"),
                    {"correo": correo},
                ).scalar_one_or_none()
                if existente is not None:
                    continue
                identificador = uuid4()
                db.execute(text(
                    "INSERT INTO iam.usuarios (id, correo_normalizado, nombre, hash_credencial) "
                    "VALUES (:id, :correo, :nombre, :hash)"
                ), {"id": identificador, "correo": correo, "nombre": nombre,
                    "hash": hash_password.hash(passwords[rol])})
                creados[rol] = identificador

            admin = creados.get("admin")
            if admin is not None:
                ya_hay_admin = db.execute(text(
                    "SELECT EXISTS (SELECT 1 FROM iam.administracion_inicial) OR "
                    "EXISTS (SELECT 1 FROM iam.usuarios WHERE administrador_global)"
                )).scalar_one()
                if not ya_hay_admin:
                    db.execute(text(
                        "INSERT INTO iam.administracion_inicial (unica, usuario_id, ocurrido_en) "
                        "VALUES (true, :id, :ahora)"
                    ), {"id": admin, "ahora": datetime.now(UTC)})
                    db.execute(text(
                        "UPDATE iam.usuarios SET administrador_global=true WHERE id=:id"
                    ), {"id": admin})

            for rol, correo, _nombre, org_nombre, perfil in CUENTAS:
                usuario_id = creados.get(rol)
                if not org_nombre or usuario_id is None:
                    continue
                org_id = uuid5(NAMESPACE_URL, "rescate-render-demo:" + rol)
                # Estas organizaciones son exclusivamente sintéticas, no verificaciones reales.
                db.execute(text(
                    "INSERT INTO iam.organizaciones "
                    "(id, nombre, perfil, identificacion_tipo, identificacion_valor, "
                    "municipio, contacto, estado, version) "
                    "VALUES (:id, :nombre, :perfil, 'NIT', :nit, 'Funza', :correo, "
                    "'Verificada', 1) ON CONFLICT (id) DO NOTHING"
                ), {"id": org_id, "nombre": org_nombre, "perfil": perfil,
                    "nit": "DEMO-" + rol.upper() + "-2026", "correo": correo})
                db.execute(text(
                    "INSERT INTO iam.membresias "
                    "(usuario_id, organizacion_id, rol, activa) "
                    "VALUES (:usuario, :org, :perfil, true) "
                    "ON CONFLICT (usuario_id, organizacion_id) DO NOTHING"
                ), {"usuario": usuario_id, "org": org_id, "perfil": perfil})
        print("demo_seed_completada")
    finally:
        motor.dispose()


if __name__ == "__main__":
    main()
