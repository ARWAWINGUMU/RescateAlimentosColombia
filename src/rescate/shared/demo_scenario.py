"""Escenario E3 sintético e idempotente para una sustentación en Render.

Se ejecuta exclusivamente con DEMO_SCENARIO_ENABLED=true y sobre las cuentas
de prueba de IAM. No borra datos ni modifica organizaciones reales.
La primera ejecución guarda un instante estable para reintentos y reinicios.
"""
import os
import time
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy import text

from rescate.main import create_app
from rescate.shared.bd import crear_motor
from rescate.shared.config import configuracion

ESCENARIO = "sustentacion-e3-v1"
PRODUCTOS = (
    ("Pan integral de panaderia", 20, "CAT-01"),
    ("Arepas de maiz empacadas", 15, "CAT-01"),
    ("Galletas de avena empacadas", 12, "CAT-05"),
    ("Frutas de temporada", 16, "CAT-04"),
    ("Canastas de verduras frescas", 10, "CAT-04"),
)


def pedir(client, metodo, ruta, headers=None, body=None, clave=None):
    cabeceras = dict(headers or {})
    if clave:
        cabeceras["Idempotency-Key"] = f"e3-{ESCENARIO}-{clave}"
    respuesta = client.request(metodo, ruta, headers=cabeceras, json=body)
    if not respuesta.is_success:
        codigo = ""
        try:
            codigo = respuesta.json().get("codigo", "")
        except (ValueError, AttributeError):
            pass
        raise RuntimeError(f"demo_scenario {metodo} {ruta}: HTTP {respuesta.status_code} {codigo}")
    return respuesta.json() if respuesta.content else {}


def donacion(instante, nombre, cantidad, categoria, aptitud=True):
    limite = instante + timedelta(days=8)
    fin = instante + timedelta(days=6)
    return {
        "puntoRecogida": {
            "direccion": "Punto de recogida DEMO, Funza, Cundinamarca",
            "municipio": "Funza",
        },
        "lotes": [{
            "alimento": nombre,
            "categoria": categoria,
            "cantidad": str(cantidad),
            "unidad": "unidad",
            "pesoUnitarioKg": "0.5",
            "fechaLimite": limite.date().isoformat(),
            "tipoFecha": "duracionMinima",
            "plazoAprovechamiento": fin.isoformat(),
            "ventanaRecogida": {
                "inicio": (instante - timedelta(minutes=5)).isoformat(),
                "fin": fin.isoformat(),
            },
            "conservacion": "Lugar fresco, limpio y seco",
            "declaracionAptitud": aptitud,
        }],
    }


def iniciar_sesion(client, rol):
    clave = os.environ["DEMO_" + rol.upper() + "_PASSWORD"]
    acceso = pedir(
        client, "POST", "/iam/sesiones",
        body={"correo": f"{rol}@example.org", "contrasena": clave},
    )
    headers = {"Authorization": "Bearer " + acceso["accessToken"]}
    if rol != "admin":
        propias = pedir(client, "GET", "/iam/organizaciones/propias", headers)["organizaciones"]
        perfil = rol.upper()
        opciones = [o for o in propias if o["perfil"] == perfil and o["estado"] == "Verificada"
                    and o["nombre"] in ("Panadería El Trigal Demo", "Fundación Mesa Compartida Demo")]
        if len(opciones) != 1:
            raise RuntimeError("No se encontró una única organización sintética verificada de " + rol)
        headers["X-Organizacion-Id"] = opciones[0]["id"]
    return headers


def preparar(client, inicio):
    admin = iniciar_sesion(client, "admin")
    donante = iniciar_sesion(client, "donante")
    receptora = iniciar_sesion(client, "receptora")

    lotes = {}
    for i, (nombre, cantidad, categoria) in enumerate(PRODUCTOS):
        r = pedir(client, "POST", "/donaciones", donante,
                  donacion(inicio, nombre, cantidad, categoria), f"don-{i}")
        lote = r["lotes"][0]
        if lote["estado"] != "Publicado":
            raise RuntimeError(f"Lote de demostracion no publicado: {nombre}: {lote['motivos']}")
        lotes[nombre] = lote["loteId"]

    # Un borrador intencional con motivo visible para enseñar las reglas de publicación.
    r = pedir(client, "POST", "/donaciones", donante,
              donacion(inicio, "Producto de prueba sin declaracion", 4, "CAT-01", False),
              "borrador-aptitud")
    if r["lotes"][0]["estado"] != "Borrador":
        raise RuntimeError("El ejemplo de lote no apto no quedo en Borrador")

    # Reservas históricas completas; dejar INTACTO el lote de 10 unidades para el demo en vivo.
    reservas = {}
    for i, producto in enumerate(("Arepas de maiz empacadas", "Galletas de avena empacadas")):
        respuesta = pedir(client, "POST", "/reservas", receptora,
                          {"loteId": lotes[producto], "cantidad": 2}, f"res-{i}")
        reserva_id = respuesta["reservaId"]
        reservas[producto] = reserva_id
        if "codigo" in respuesta:
            pedir(client, "POST", f"/reservas/{reserva_id}/recogidas", donante,
                  {"codigo": respuesta["codigo"], "cantidadEntregada": 2,
                   "condicionesConfirmadas": True}, f"recogida-{i}")
        else:
            # La respuesta de idempotencia puede reflejar el estado inicial aunque
            # la reserva ya haya avanzado a Recogida/Cerrada.
            lista = pedir(client, "GET", "/reservas", receptora)["reservas"]
            actual = next((r for r in lista if r["reservaId"] == reserva_id), None)
            if not actual or actual["estado"] not in ("recogida", "cerrada"):
                raise RuntimeError("Reserva previa sin codigo recuperable ni recogida confirmada")
        if i == 1:
            pedir(client, "POST", f"/reservas/{reserva_id}/confirmaciones", receptora,
                  {"cantidadRecibida": 2, "costoTransporte": 0,
                   "versionAvisoAceptada": "v1"}, "confirmacion-1")

    catalogo = pedir(client, "GET", "/lotes?municipio=Funza", receptora)
    preparado = [l for l in catalogo["lotes"]
                 if l["loteId"] == lotes["Canastas de verduras frescas"]]
    if len(preparado) != 1 or Decimal(preparado[0]["disponible"]) != 10:
        raise RuntimeError("El lote de 10 unidades para la demostracion no esta intacto")
    propios = pedir(client, "GET", "/lotes/propios", donante)
    historial = pedir(client, "GET", "/reservas", receptora)
    if propios["total"] < 6 or historial["total"] < 2:
        raise RuntimeError("No aparecen los datos de donaciones o de reservas")

    # Los eventos de RES y DON entran en CUM por el outbox; comprobar la cadena real.
    verificada = False
    for _ in range(15):
        r = client.get("/auditoria/expedientes/" +
                       reservas["Galletas de avena empacadas"], headers=admin)
        if r.status_code == 200:
            expediente = r.json()
            if not expediente["integridad"]["integra"]:
                raise RuntimeError("Cadena de auditoria del demo no integra")
            if len(expediente["registros"]) >= 3:
                verificada = True
                break
        time.sleep(1)
    if not verificada:
        raise RuntimeError("La cadena de eventos del demo aun no esta disponible")

    for headers in (admin, donante, receptora):
        pedir(client, "DELETE", "/iam/sesiones/actual", headers)
    print("demo_escenario_verificado: 5 lotes publicados, 1 borrador, "
          "2 reservas historicas, 1 recogida confirmada, 10 unidades libres, auditoria integra")


def main():
    if os.environ.get("DEMO_SCENARIO_ENABLED", "").lower() != "true":
        return
    # Usar una sola transaccion para serializar la preparación y recordar la fecha.
    motor = crear_motor(configuracion())
    try:
        with motor.begin() as db:
            db.execute(text("SELECT pg_advisory_xact_lock(9700471)"))
            # Si una ejecución previa quedó incompleta, recuperar el instante
            # original desde la donación ya registrada. Así la misma clave de
            # idempotencia conserva exactamente el mismo cuerpo JSON.
            fecha_previa = db.execute(text(
                "SELECT l.plazo_aprovechamiento "
                "FROM don.solicitud_publicacion s "
                "JOIN don.lote l ON l.donacion_id = s.donacion_id "
                "WHERE s.clave = :clave LIMIT 1"
            ), {"clave": f"e3-{ESCENARIO}-don-0"}).scalar_one_or_none()
            inicio = (fecha_previa - timedelta(days=6)) if fecha_previa else (
                datetime.now(UTC).replace(microsecond=0)
            )
            db.execute(text(
                "INSERT INTO shared.demo_escenarios(id, iniciado_en) "
                "VALUES (:id, :inicio) ON CONFLICT(id) DO NOTHING"
            ), {"id": ESCENARIO, "inicio": inicio})
            estado = db.execute(text(
                "SELECT iniciado_en, completado_en FROM shared.demo_escenarios WHERE id=:id"
            ), {"id": ESCENARIO}).one()
            if estado.completado_en is not None:
                print("demo_escenario_ya_preparado")
                return
            # TestClient ejecuta la misma aplicación FastAPI y su outbox que usa la web.
            with TestClient(create_app()) as client:
                preparar(client, estado.iniciado_en)
            db.execute(text(
                "UPDATE shared.demo_escenarios SET completado_en=:fin WHERE id=:id"
            ), {"id": ESCENARIO, "fin": datetime.now(UTC)})
    finally:
        motor.dispose()


if __name__ == "__main__":
    main()
