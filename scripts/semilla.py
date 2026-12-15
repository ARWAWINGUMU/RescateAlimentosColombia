"""Entorno local aislado para la sustentación. Ejecutar con uv run scripts/semilla.py."""

import argparse
import json
import os
import secrets
import subprocess
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[1]
CARPETA = Path.home() / ".rescate-demo"
ROLES = ("admin", "donante", "receptora")


def guardar(ruta, datos):
    temporal = ruta.with_suffix(".tmp")
    with temporal.open("w", encoding="utf8") as archivo:
        temporal.chmod(0o600)
        json.dump(datos, archivo, ensure_ascii=False, indent=2)
    temporal.replace(ruta)


def iniciar(ruta):
    if ruta.exists():
        return json.loads(ruta.read_text(encoding="utf8"))
    datos = {
        "inicio": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "instancia": secrets.token_hex(5),
        "cuentas": {
            rol: {"correo": f"{rol}@example.org", "contrasena": secrets.token_urlsafe(20) + "Aa1!"}
            for rol in ROLES
        },
        "db": secrets.token_hex(24),
        "jwt": secrets.token_hex(48),
    }
    guardar(ruta, datos)
    return datos


def compose(datos, *args):
    entorno = dict(
        os.environ,
        COMPOSE_DISABLE_ENV_FILE="1",
        POSTGRES_USER="rescate",
        POSTGRES_DB="rescate",
        POSTGRES_PASSWORD=datos["db"],
        IAM_JWT_KEY=datos["jwt"],
    )
    cmd = [
        "docker",
        "compose",
        "-p",
        "rescate-demo-" + datos["instancia"],
        "-f",
        "docker-compose.yml",
        "-f",
        "compose.demo.yaml",
        *args,
    ]
    salida = subprocess.run(
        cmd, cwd=RAIZ, env=entorno, check=True, stdout=subprocess.PIPE, text=True, timeout=900
    )  # noqa: S603
    return salida.stdout.strip()


def pedir(cliente, metodo, ruta, cab=None, cuerpo=None, clave=None):
    headers = dict(cab or {})
    if clave:
        headers["Idempotency-Key"] = "demo-" + clave
    r = cliente.request(metodo, ruta, headers=headers, json=cuerpo)
    if not r.is_success:
        raise RuntimeError(f"{metodo} {ruta}: HTTP {r.status_code}")
    return r.json() if r.content else {}


def verificar(c, admin, sesion, cuenta, rol, persistir):
    base = "/iam/organizaciones"
    if "organizacion" not in cuenta:
        org = pedir(
            c,
            "POST",
            base,
            sesion,
            {
                "nombre": "Panadería El Trigal Demo"
                if rol == "donante"
                else "Fundación Mesa Compartida Demo",
                "perfil": rol.upper(),
                "identificacionTipo": "NIT",
                "identificacionValor": "9000000001" if rol == "donante" else "9000000002",
                "municipio": "Funza",
                "contacto": cuenta["correo"],
            },
        )
        cuenta["organizacion"] = org["id"]
        persistir()
    ruta = base + "/" + cuenta["organizacion"]
    org = pedir(c, "GET", ruta, admin)
    if org["estado"] != "Verificada":
        criterios = ["IDENTIDAD", "REPRESENTACION"]
        if rol == "receptora":
            criterios += ["ESAL", "OBJETO_SOCIAL", "LOGISTICA"]
        for criterio in criterios:
            if any(e["criterio"] == criterio for e in org["evidencias"]):
                continue
            org = pedir(
                c,
                "POST",
                ruta + "/evidencias",
                admin,
                {
                    "versionEsperada": org["version"],
                    "criterio": criterio,
                    "referencia": f"DEMO-{rol}-{criterio}",
                    "tipo": "Documento sintético",
                    "emisor": "Sustentación",
                    "fechaEmision": (datetime.now(UTC) - timedelta(days=1)).date().isoformat(),
                    "resultado": "Aceptada",
                    "usuarioRepresentadoId": cuenta["id"],
                },
            )
        ids = {e["criterio"]: e["id"] for e in org["evidencias"]}
        if not cuenta.get("representante"):
            org = pedir(
                c,
                "POST",
                ruta + "/representantes",
                admin,
                {
                    "versionEsperada": org["version"],
                    "usuarioId": cuenta["id"],
                    "motivo": "Representante de demostración",
                    "evidenciaIds": [ids[k] for k in criterios[:2]],
                },
            )
            cuenta["representante"] = True
            persistir()
        org = pedir(
            c,
            "POST",
            ruta + "/decisiones",
            admin,
            {
                "versionEsperada": org["version"],
                "aprobar": True,
                "motivo": "Verificación de demostración",
                "evidenciaIds": list(ids.values()),
            },
        )["organizacion"]
    if org["estado"] != "Verificada" or org["perfil"] != rol.upper():
        raise RuntimeError("La organización no corresponde al perfil esperado")
    sesion["X-Organizacion-Id"] = org["id"]


def donacion(inicio, alimento, cantidad):
    fin = (inicio + timedelta(days=6)).isoformat()
    return {
        "puntoRecogida": {"direccion": "Punto de demostración 1", "municipio": "Funza"},
        "lotes": [
            {
                "alimento": alimento,
                "categoria": "CAT-01",
                "cantidad": str(cantidad),
                "unidad": "unidad",
                "pesoUnitarioKg": "0.5",
                "fechaLimite": (inicio + timedelta(days=8)).date().isoformat(),
                "tipoFecha": "duracionMinima",
                "plazoAprovechamiento": fin,
                "ventanaRecogida": {
                    "inicio": (inicio - timedelta(minutes=5)).isoformat(),
                    "fin": fin,
                },
                "conservacion": "Lugar fresco y seco",
                "declaracionAptitud": True,
            }
        ],
    }


def esperar_expedientes(c, rec, reservas):
    """El outbox entrega los eventos a CUM después de confirmar cada transacción."""
    pendientes = {r["id"]: 3 if r.get("cerrada") else 2 for r in reservas.values()}
    for _ in range(30):
        for identidad, minimo in list(pendientes.items()):
            respuesta = c.get("/auditoria/expedientes/" + identidad, headers=rec)
            if respuesta.status_code in (403, 404):
                continue
            respuesta.raise_for_status()
            expediente = respuesta.json()
            if not expediente["integridad"]["integra"]:
                raise RuntimeError("CUM informó que la cadena de auditoría no está íntegra")
            if len(expediente["registros"]) >= minimo:
                del pendientes[identidad]
        if not pendientes:
            print("Expedientes de demo disponibles e íntegros")
            return
        time.sleep(1)
    raise RuntimeError("CUM aún no muestra los expedientes completos. Revisar el outbox y repetir.")


def sembrar(c, datos, persistir):
    sesiones = {}
    for rol, cuenta in datos["cuentas"].items():
        acceso = {k: cuenta[k] for k in ("correo", "contrasena")}
        if "id" not in cuenta:
            cuenta["id"] = pedir(
                c, "POST", "/iam/usuarios", cuerpo={**acceso, "nombre": "Demo " + rol}
            )["id"]
            persistir()
        if rol == "admin" and not datos.get("administrador"):
            compose(
                datos,
                "exec",
                "-T",
                "api",
                "python",
                "-m",
                "rescate.identity_access.adapters.bootstrap",
                "--correo",
                cuenta["correo"],
            )
            datos["administrador"] = True
            persistir()
        token = pedir(c, "POST", "/iam/sesiones", cuerpo=acceso)["accessToken"]
        sesiones[rol] = {"Authorization": "Bearer " + token}
        if rol != "admin":
            verificar(c, sesiones["admin"], sesiones[rol], cuenta, rol, persistir)
    don, rec = sesiones["donante"], sesiones["receptora"]
    inicio = datetime.fromisoformat(datos["inicio"])
    lotes = datos.setdefault("lotes", {})
    reservas = datos.setdefault("reservas", {})
    for i, (nombre, cantidad) in enumerate(
        [("Pan integral", 20), ("Arepas de maíz", 15), ("Galletas de avena", 12)]
    ):
        if nombre not in lotes:
            lote = pedir(
                c, "POST", "/donaciones", don, donacion(inicio, nombre, cantidad), f"donacion-{i}"
            )["lotes"][0]
            if lote["estado"] != "Publicado":
                raise RuntimeError("Lote sin publicar")
            lotes[nombre] = lote["loteId"]
            persistir()
        if i == 0:
            continue
        if nombre not in reservas:
            creada = pedir(
                c,
                "POST",
                "/reservas",
                rec,
                {"loteId": lotes[nombre], "cantidad": 2},
                f"reserva-{i}",
            )
            if "codigo" not in creada:
                raise RuntimeError(
                    "No se recuperó el código de un alta interrumpida. Usar otro escenario."
                )
            reservas[nombre] = {"id": creada["reservaId"], "codigo": creada["codigo"]}
            persistir()
        r = reservas[nombre]
        base = "/reservas/" + r["id"]
        if "codigo" in r:
            pedir(
                c,
                "POST",
                base + "/recogidas",
                don,
                {"codigo": r["codigo"], "cantidadEntregada": 2, "condicionesConfirmadas": True},
                f"recogida-{i}",
            )
            del r["codigo"]
            persistir()
        if i == 2 and not r.get("cerrada"):
            pedir(
                c,
                "POST",
                base + "/confirmaciones",
                rec,
                {"cantidadRecibida": 2, "costoTransporte": 0, "versionAvisoAceptada": "v1"},
                "confirmacion-2",
            )
            r["cerrada"] = True
            persistir()
    esperar_expedientes(c, rec, reservas)
    propios = pedir(c, "GET", "/lotes/propios", don)
    mis = pedir(c, "GET", "/reservas", rec)
    print("Lotes propios:", propios["total"], "Reservas:", mis["total"])
    for r in mis["reservas"]:
        print(r["reservaId"], r["estado"])
    for sesion in sesiones.values():
        pedir(c, "DELETE", "/iam/sesiones/actual", sesion)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--escenario", type=int, default=1, choices=range(1, 100), metavar="N")
    parser.add_argument("--detener", action="store_true")
    args = parser.parse_args()
    CARPETA.mkdir(mode=0o700, exist_ok=True)
    ruta = CARPETA / f"escenario-{args.escenario}.json"
    if args.detener:
        if ruta.exists():
            compose(iniciar(ruta), "stop")
        return
    datos = iniciar(ruta)
    compose(datos, "up", "-d", "--build", "--wait", "--wait-timeout", "150")
    puerto = compose(datos, "port", "web", "8080")
    if not puerto.startswith("127.0.0.1:") or not puerto[10:].isdigit():
        raise RuntimeError("Se requiere una web local")
    url = "http://" + puerto
    with httpx.Client(base_url=url + "/api/", trust_env=False, timeout=30) as c:
        sembrar(c, datos, lambda: guardar(ruta, datos))
    accesos = ruta.with_suffix(".accesos.json")
    guardar(
        accesos,
        {
            k: {a: b for a, b in v.items() if a in ("correo", "contrasena", "organizacion")}
            for k, v in datos["cuentas"].items()
        },
    )
    print("Web:", url, "Accesos privados:", accesos)


if __name__ == "__main__":
    main()
