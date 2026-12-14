"""Escenario de CUM para las pruebas de seguridad por HTTP (`test_cum_*.py`).

Construye por la API real, con JWT de IAM, un administrador, dos donantes y dos receptoras
verificadas, un lote publicado y una reserva. Lo único que no expone la API es habilitar al
administrador inicial: se usa el comando de IAM `bootstrap` dentro del contenedor `api`
(proyecto Compose en `RESCATE_DOCKER_PROYECTO`). Todas las identidades y claves son
sintéticas.
"""

import json
import os
import subprocess
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest

CLAVE_SINTETICA = "Clave-sintetica-seguridad-CUM-2026"
CORREO_ADMIN = "admin-seguridad-cum@example.org"


@dataclass(frozen=True)
class Sesion:
    usuario_id: str
    token: str = field(repr=False)  # nunca en la salida de pytest
    organizacion_id: str | None = None

    def cabeceras(self, organizacion_id: str | None = None) -> dict[str, str]:
        cabeceras = {"Authorization": f"Bearer {self.token}"}
        org = organizacion_id or self.organizacion_id
        if org:
            cabeceras["X-Organizacion-Id"] = org
        return cabeceras


def proyecto_docker() -> str:
    proyecto = os.environ.get("RESCATE_DOCKER_PROYECTO")
    if not proyecto:
        pytest.skip("Requiere RESCATE_DOCKER_PROYECTO (proyecto Compose de la API en prueba)")
    return proyecto


def docker(*args: str, entrada: str | None = None) -> str:
    resultado = subprocess.run(  # noqa: S603 - argumentos fijos de la prueba, sin shell
        ["docker", *args],  # noqa: S607
        input=entrada,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        timeout=120,
    )
    return resultado.stdout


def psql(sql: str) -> str:
    """SQL dentro del contenedor de la base del proyecto (solo para simular un intruso)."""
    return docker(
        "exec",
        "-i",
        f"{proyecto_docker()}-db-1",
        "psql",
        "-U",
        "rescate",
        "-d",
        "rescate",
        "-At",
        "-v",
        "ON_ERROR_STOP=1",
        entrada=sql,
    )


def logs_api(desde: str) -> str:
    return docker("logs", "--since", desde, f"{proyecto_docker()}-api-1") + ""


def _ok(respuesta: httpx.Response, *estados: int) -> dict:
    assert respuesta.status_code in estados, respuesta.text
    return respuesta.json() if respuesta.content else {}


def registrar(cliente: httpx.Client, correo: str) -> str | None:
    respuesta = cliente.post(
        "/iam/usuarios",
        json={"correo": correo, "nombre": "Prueba CUM", "contrasena": CLAVE_SINTETICA},
    )
    if respuesta.status_code == 409:
        return None
    return _ok(respuesta, 201)["id"]


def iniciar(cliente: httpx.Client, correo: str) -> str:
    respuesta = cliente.post(
        "/iam/sesiones", json={"correo": correo, "contrasena": CLAVE_SINTETICA}
    )
    return _ok(respuesta, 201)["accessToken"]


def _es_administrador(cliente: httpx.Client, token: str) -> bool:
    # Sin X-Organizacion-Id, IAM solo resuelve al administrador global; a los demás les
    # exige elegir organización (422 organizacion_requerida).
    respuesta = cliente.get(
        f"/auditoria/expedientes/sonda-{uuid4().hex}",
        headers={"Authorization": f"Bearer {token}"},
    )
    return respuesta.status_code == 404


def administrador(cliente: httpx.Client) -> Sesion:
    registrar(cliente, CORREO_ADMIN)
    token = iniciar(cliente, CORREO_ADMIN)
    if not _es_administrador(cliente, token):
        docker(
            "exec",
            f"{proyecto_docker()}-api-1",
            "python",
            "-m",
            "rescate.identity_access.adapters.bootstrap",
            "--correo",
            CORREO_ADMIN,
        )
        token = iniciar(cliente, CORREO_ADMIN)
        assert _es_administrador(cliente, token), "No se pudo habilitar el administrador"
    return Sesion("", token)


def _evidencia(cliente, admin: Sesion, org: dict, criterio: str, usuario_id: str) -> dict:
    respuesta = cliente.post(
        f"/iam/organizaciones/{org['id']}/evidencias",
        headers=admin.cabeceras(),
        json={
            "versionEsperada": org["version"],
            "criterio": criterio,
            "referencia": f"SINTETICA-{criterio}-{uuid4().hex[:8]}",
            "tipo": "Documento sintético",
            "emisor": "Prueba de seguridad",
            "fechaEmision": "2026-12-01",
            "resultado": "Aceptada",
            "usuarioRepresentadoId": usuario_id,
        },
    )
    return _ok(respuesta, 201)


def organizacion_verificada(cliente: httpx.Client, admin: Sesion, perfil: str) -> Sesion:
    """Usuario nuevo con su organización `perfil` verificada por el administrador."""
    correo = f"cum-{perfil.lower()}-{uuid4().hex[:10]}@example.org"
    usuario_id = registrar(cliente, correo)
    token = iniciar(cliente, correo)
    org = _ok(
        cliente.post(
            "/iam/organizaciones",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "nombre": f"Organización sintética {perfil}",
                "perfil": perfil,
                "identificacionTipo": "NIT",
                "identificacionValor": f"9{uuid4().int % 10**9:09d}",
                "municipio": "Funza",
                "contacto": "contacto@example.org",
            },
        ),
        201,
    )
    criterios = ["IDENTIDAD", "REPRESENTACION"]
    if perfil == "RECEPTORA":
        criterios += ["ESAL", "OBJETO_SOCIAL", "LOGISTICA"]
    for criterio in criterios:
        org = _evidencia(cliente, admin, org, criterio, usuario_id)
    ids = {e["criterio"]: e["id"] for e in org["evidencias"]}
    org = _ok(
        cliente.post(
            f"/iam/organizaciones/{org['id']}/representantes",
            headers=admin.cabeceras(),
            json={
                "versionEsperada": org["version"],
                "usuarioId": usuario_id,
                "motivo": "Alta sintética para pruebas de seguridad",
                "evidenciaIds": [ids["IDENTIDAD"], ids["REPRESENTACION"]],
            },
        ),
        201,
    )
    decision = _ok(
        cliente.post(
            f"/iam/organizaciones/{org['id']}/decisiones",
            headers=admin.cabeceras(),
            json={
                "versionEsperada": org["version"],
                "aprobar": True,
                "motivo": "Verificación sintética",
                "evidenciaIds": list(ids.values()),
            },
        ),
        201,
    )
    assert decision["organizacion"]["estado"] == "Verificada"
    return Sesion(usuario_id, token, org["id"])


def _instante(valor: datetime) -> str:
    return valor.astimezone(UTC).isoformat().replace("+00:00", "Z")


def publicar_lote(cliente: httpx.Client, donante: Sesion, cantidad: str = "10") -> str:
    ahora = datetime.now(UTC)
    fin = ahora + timedelta(hours=48)
    respuesta = cliente.post(
        "/donaciones",
        headers={**donante.cabeceras(), "Idempotency-Key": "seg-cum-" + uuid4().hex},
        json={
            "puntoRecogida": {"direccion": "Cra 10 # 5-20", "municipio": "Funza"},
            "lotes": [
                {
                    "alimento": "pan",
                    "categoria": "CAT-01",
                    "cantidad": cantidad,
                    "unidad": "unidad",
                    "pesoUnitarioKg": "0.5",
                    "fechaLimite": (ahora + timedelta(days=10)).date().isoformat(),
                    "tipoFecha": "duracionMinima",
                    "plazoAprovechamiento": _instante(fin),
                    "ventanaRecogida": {
                        "inicio": _instante(ahora - timedelta(hours=1)),
                        "fin": _instante(fin),
                    },
                    "conservacion": "lugar fresco y seco",
                    "declaracionAptitud": True,
                }
            ],
        },
    )
    [lote] = _ok(respuesta, 201)["lotes"]
    assert lote["estado"] == "Publicado", lote
    return lote["loteId"]


def reservar(cliente: httpx.Client, receptora: Sesion, lote_id: str, cantidad: str) -> str:
    respuesta = cliente.post(
        "/reservas",
        headers={**receptora.cabeceras(), "Idempotency-Key": "seg-cum-" + uuid4().hex},
        json={"loteId": lote_id, "cantidad": cantidad},
    )
    return _ok(respuesta, 201)["reservaId"]


def expediente(cliente: httpx.Client, sesion: Sesion, identificador: str) -> httpx.Response:
    return cliente.get(f"/auditoria/expedientes/{identificador}", headers=sesion.cabeceras())


def esperar_tipos(
    cliente: httpx.Client, admin: Sesion, identificador: str, tipos: set[str], limite_s=20.0
) -> dict:
    """El outbox asienta los eventos de forma asíncrona: espera a que estén en el expediente."""
    final = time.monotonic() + limite_s
    while True:
        respuesta = expediente(cliente, admin, identificador)
        if respuesta.status_code == 200:
            cuerpo = respuesta.json()
            if tipos <= {r["tipo"] for r in cuerpo["registros"]}:
                return cuerpo
        if time.monotonic() > final:
            raise AssertionError(f"Sin {tipos} en {identificador}: {respuesta.text[:300]}")
        time.sleep(0.5)


@dataclass(frozen=True)
class MundoCum:
    admin: Sesion
    donante_a: Sesion
    donante_b: Sesion
    receptora: Sesion  # reservó parte del lote de A: participa en su expediente
    receptora_ajena: Sesion  # verificada, pero sin relación con el lote
    lote_a: str
    reserva: str


def construir_mundo(cliente: httpx.Client) -> MundoCum:
    admin = administrador(cliente)
    donante_a = organizacion_verificada(cliente, admin, "DONANTE")
    donante_b = organizacion_verificada(cliente, admin, "DONANTE")
    receptora = organizacion_verificada(cliente, admin, "RECEPTORA")
    receptora_ajena = organizacion_verificada(cliente, admin, "RECEPTORA")
    lote = publicar_lote(cliente, donante_a)
    reserva = reservar(cliente, receptora, lote, "3")
    esperar_tipos(cliente, admin, lote, {"LotePublicado", "ReservaCreada"})
    return MundoCum(admin, donante_a, donante_b, receptora, receptora_ajena, lote, reserva)


def a_json(valor) -> str:
    return json.dumps(valor, ensure_ascii=False)
