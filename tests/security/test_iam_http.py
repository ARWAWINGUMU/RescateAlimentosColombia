"""V1: ataques HTTP a IAM real; identidades y datos exclusivamente sintéticos.

RESCATE_API_URL identifica la API; DATABASE_URL debe apuntar a su misma BD de
pruebas. IAM_SECURITY_JWT_KEY es su clave sintética para el caso de expiración.
El acceso SQL solo prepara membresía/fechas, nunca reemplaza la autorización HTTP.
"""

import os
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import httpx
import jwt
import pytest
from sqlalchemy import create_engine, text

pytestmark = pytest.mark.seguridad
CONTRASENA = "fixture-seguridad-iam-no-real"


@dataclass(frozen=True)
class Cuenta:
    id: str
    token: str = field(repr=False)

    def cabeceras(self, organizacion=None):
        return {
            "Authorization": "Bearer " + self.token,
            **({"X-Organizacion-Id": organizacion} if organizacion else {}),
        }


@pytest.fixture
def iam_http(api_url):
    with httpx.Client(base_url=api_url, timeout=15) as cliente:
        yield cliente


def registrar(cliente, correo=None):
    correo = correo or f"seg-iam-{uuid4().hex}@example.org"
    creada = cliente.post(
        "/iam/usuarios",
        json={"correo": correo, "nombre": "Fixture IAM", "contrasena": CONTRASENA},
    )
    assert creada.status_code == 201, creada.status_code
    iniciada = cliente.post("/iam/sesiones", json={"correo": correo, "contrasena": CONTRASENA})
    assert iniciada.status_code == 201, iniciada.status_code
    assert iniciada.headers["Cache-Control"] == "no-store"
    return Cuenta(creada.json()["id"], iniciada.json()["accessToken"])


@pytest.fixture
def iam_cuenta(iam_http):
    return registrar(iam_http)


def solicitar(cliente, cuenta, **cabeceras):
    return cliente.post(
        "/iam/organizaciones",
        headers=cuenta.cabeceras() | cabeceras,
        json={
            "nombre": "Organización sintética IAM",
            "perfil": "RECEPTORA",
            "identificacionTipo": "SINTETICA",
            "identificacionValor": uuid4().hex,
            "municipio": "Funza",
            "contacto": "Fixture sin datos personales",
        },
    )


def error(respuesta, estado, codigo):
    assert respuesta.status_code == estado, respuesta.status_code
    assert respuesta.json()["codigo"] == codigo
    assert respuesta.json()["requestId"] == respuesta.headers["X-Request-ID"]


def test_seg_iam_01_registro_no_autoconcede_administrador(iam_http):
    correo = f"seg-iam-{uuid4().hex}@example.org"
    respuesta = iam_http.post(
        "/iam/usuarios",
        json={
            "correo": correo,
            "nombre": "Fixture",
            "contrasena": CONTRASENA,
            "administrador_global": True,
        },
    )
    error(respuesta, 422, "datos_invalidos")
    # El intento rechazado tampoco creó una cuenta con ese correo.
    cuenta = registrar(iam_http, correo)
    org = solicitar(iam_http, cuenta)
    assert org.status_code == 201
    denegada = iam_http.post(
        f"/iam/organizaciones/{org.json()['id']}/suspensiones",
        headers=cuenta.cabeceras(),
        json={"versionEsperada": 1, "motivo": "Intento sintético"},
    )
    error(denegada, 403, "administrador_requerido")


@pytest.mark.parametrize("campo", ["sub", "exp", "perfil"])
def test_seg_iam_02_jwt_modificado_no_autentica(iam_http, iam_cuenta, campo):
    import base64
    import json

    cabecera, carga, firma = iam_cuenta.token.split(".")
    datos = json.loads(base64.urlsafe_b64decode(carga + "=" * (-len(carga) % 4)))
    datos[campo] = {"sub": str(uuid4()), "exp": datos["exp"] + 3600, "perfil": "ADMINISTRADOR"}[
        campo
    ]
    nueva = base64.urlsafe_b64encode(json.dumps(datos).encode()).rstrip(b"=").decode()
    alterada = Cuenta(iam_cuenta.id, f"{cabecera}.{nueva}.{firma}")
    error(solicitar(iam_http, alterada), 401, "sesion_invalida")
    assert solicitar(iam_http, iam_cuenta).status_code == 201  # control positivo


def test_seg_iam_03_cabeceras_fake_no_sustituyen_bearer(iam_http, iam_cuenta):
    respuesta = iam_http.post(
        "/iam/organizaciones",
        headers={
            "X-Actor-Usuario": iam_cuenta.id,
            "X-Actor-Organizacion": str(uuid4()),
            "X-Actor-Perfil": "ADMINISTRADOR",
        },
        json={
            "nombre": "Fixture",
            "perfil": "RECEPTORA",
            "identificacionTipo": "SINTETICA",
            "identificacionValor": uuid4().hex,
            "municipio": "Funza",
            "contacto": "Fixture",
        },
    )
    error(respuesta, 401, "sesion_invalida")


def test_seg_iam_04_logout_invalida_el_token_previo(iam_http, iam_cuenta):
    assert solicitar(iam_http, iam_cuenta).status_code == 201
    cerrada = iam_http.delete("/iam/sesiones/actual", headers=iam_cuenta.cabeceras())
    assert cerrada.status_code == 204
    error(solicitar(iam_http, iam_cuenta), 401, "sesion_invalida")


def test_seg_iam_05_cuenta_ajena_no_lee_expediente(iam_http, iam_cuenta):
    creada = solicitar(iam_http, iam_cuenta)
    assert creada.status_code == 201
    ajena = registrar(iam_http)
    respuesta = iam_http.get(
        f"/iam/organizaciones/{creada.json()['id']}", headers=ajena.cabeceras()
    )
    error(respuesta, 404, "organizacion_no_encontrada")
    assert "evidencias" not in respuesta.json()
    assert "Organización sintética IAM" not in respuesta.text


@pytest.mark.integracion
def test_seg_iam_06_receptora_pendiente_con_membresia_no_reserva(iam_http, iam_cuenta, url_bd):
    creada = solicitar(iam_http, iam_cuenta)
    assert creada.status_code == 201
    org = creada.json()["id"]
    motor = create_engine(url_bd)
    try:
        # Fixture propia IAM: aislar estado no verificado del rechazo sin membresía.
        with motor.begin() as conexion:
            conexion.execute(
                text(
                    "INSERT INTO iam.membresias (usuario_id,organizacion_id,rol,activa) "
                    "VALUES (:u,:o,'RECEPTORA',true)"
                ),
                {"u": iam_cuenta.id, "o": org},
            )
        respuesta = iam_http.post(
            "/reservas",
            headers=iam_cuenta.cabeceras(org) | {"Idempotency-Key": uuid4().hex},
            json={"loteId": str(uuid4()), "cantidad": "1"},
        )
        error(respuesta, 403, "organizacion_no_verificada")
        with motor.connect() as conexion:
            assert (
                conexion.execute(
                    text("SELECT count(*) FROM res.reserva WHERE datos->>'receptora'=:id"),
                    {"id": org},
                ).scalar_one()
                == 0
            )
    finally:
        motor.dispose()


@pytest.mark.integracion
def test_seg_iam_07_sesion_firmada_vencida_no_autentica(iam_http, iam_cuenta, url_bd):
    clave = os.environ.get("IAM_SECURITY_JWT_KEY")
    if not clave:
        pytest.skip("Requiere IAM_SECURITY_JWT_KEY sintética de la misma API de prueba")
    # Verificación previa evita atribuir a expiración el rechazo por clave equivocada.
    datos = jwt.decode(
        iam_cuenta.token, clave, algorithms=["HS256"], audience="rescate-api", issuer="rescate-iam"
    )
    sid = str(UUID(datos["sid"]))
    expira = int((datetime.now(UTC) - timedelta(seconds=5)).timestamp())
    datos.update(iat=expira - 1800, exp=expira)
    motor = create_engine(url_bd)
    try:
        with motor.begin() as conexion:
            actualizada = conexion.execute(
                text(
                    "UPDATE iam.sesiones SET creada_en=to_timestamp(:c), "
                    "expira_en=to_timestamp(:e) WHERE id=:id"
                ),
                {"c": datos["iat"], "e": datos["exp"], "id": sid},
            )
            assert actualizada.rowcount == 1, "DATABASE_URL no identifica la BD de esta sesión"
        vencida = Cuenta(iam_cuenta.id, jwt.encode(datos, clave, algorithm="HS256"))
        error(solicitar(iam_http, vencida), 401, "sesion_invalida")
    finally:
        motor.dispose()
