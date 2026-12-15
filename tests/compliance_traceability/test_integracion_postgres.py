"""CUM con PostgreSQL real: migración, cadena, deduplicación, alteración y outbox."""

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from rescate.main import create_app
from rescate.shared.bd import crear_motor
from rescate.shared.dependencias import construir
from rescate.shared.eventos import EventoDominio
from rescate.shared.migraciones import aplicar

pytestmark = pytest.mark.integracion

ADMIN = {
    "X-Actor-Usuario": "u-a",
    "X-Actor-Organizacion": "plataforma",
    "X-Actor-Perfil": "ADMINISTRADOR",
}


@pytest.fixture
def entorno(cfg, url_bd):
    cfg.database_url = url_bd
    motor = crear_motor(cfg)
    aplicar(motor)
    limpiar = text("TRUNCATE cum.registro_auditoria, cum.prevalidacion RESTART IDENTITY")
    with motor.begin() as c:
        c.execute(limpiar)
    deps = construir(cfg, motor)
    try:
        with TestClient(create_app(cfg, deps)) as cliente:
            yield cliente, deps, motor
    finally:
        # ESC-CUM-04 altera un registro: sin esta limpieza, una API que use después la
        # misma base reportaría como no íntegro cualquier expediente.
        with motor.begin() as c:
            c.execute(limpiar)
        motor.dispose()


def reserva_creada(lote: str) -> EventoDominio:
    return EventoDominio(
        "ReservaCreada",
        "RES",
        str(uuid4()),
        {
            "reservaId": str(uuid4()),
            "loteId": lote,
            "donanteId": "panaderia",
            "receptoraId": "fundacion",
            "cantidadReservada": Decimal("6.5"),
            "unidad": "pan",
            "venceEn": "2026-12-06T21:00:00+00:00",
        },
    )


def test_cadena_deduplicacion_y_alteracion_en_postgres(entorno):
    cliente, deps, motor = entorno
    servicio = deps.extras["cum.auditoria"]
    lote = f"lote-{uuid4()}"
    eventos = [reserva_creada(lote) for _ in range(3)]
    for evento in eventos:
        servicio.asentar_evento(evento)
    assert servicio.asentar_evento(eventos[0]) is None  # ESC-CUM-02 con la restricción única

    r = cliente.get(f"/auditoria/expedientes/{lote}", headers=ADMIN)
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    assert len(cuerpo["registros"]) == 3
    assert cuerpo["integridad"]["integra"] is True
    assert cuerpo["registros"][0]["datos"]["cantidadReservada"] == "6.5"

    with motor.begin() as c:  # ESC-CUM-04: alteración directa en la base
        c.execute(
            text(
                "UPDATE cum.registro_auditoria "
                "SET contenido = jsonb_set(contenido, '{datos,cantidadReservada}', '\"999\"') "
                "WHERE secuencia = 2"
            )
        )
    integridad = cliente.get(f"/auditoria/expedientes/{lote}", headers=ADMIN).json()["integridad"]
    assert (integridad["integra"], integridad["primerRegistroRoto"]) == (False, 2)


def test_flujo_reserva_outbox_y_prevalidacion_en_postgres(entorno, publicar_lote):
    cliente, deps, motor = entorno
    # El lote se publica por la API de DON (inventario real; T024 de DON).
    lote, _ = publicar_lote(cliente, "40", donante="panaderia")
    creada = cliente.post(
        "/reservas",
        headers={
            "X-Actor-Usuario": "u-f",
            "X-Actor-Organizacion": "fundacion",
            "X-Actor-Perfil": "RECEPTORA",
            "Idempotency-Key": lote,
        },
        json={"loteId": lote, "cantidad": "6"},
    )
    assert creada.status_code == 201, creada.text
    deps.publicador.publicar_pendientes()
    registros = cliente.get(f"/auditoria/expedientes/{lote}", headers=ADMIN).json()["registros"]
    assert {r["tipo"] for r in registros} == {
        "LotePublicado",
        "ReservaCreada",
        "InventarioComprometido",
    }

    p = cliente.post(
        "/prevalidaciones",
        headers={
            "X-Actor-Usuario": "u-p",
            "X-Actor-Organizacion": "panaderia",
            "X-Actor-Perfil": "DONANTE",
        },
        json={
            "categoria": "CAT-02",
            "descripcion": "Arroz",
            "cantidad": "10",
            "unidad": "kg",
            "fechaLimite": date(2030, 1, 1).isoformat(),
            "tipoFecha": "duracionMinima",
        },
    )
    assert p.status_code == 201, p.text
    prevalidacion_id = p.json()["prevalidacionId"]
    with motor.connect() as c:
        guardada = c.execute(
            text("SELECT datos->>'estado' FROM cum.prevalidacion WHERE id = :id"),
            {"id": prevalidacion_id},
        ).scalar_one()
        en_outbox = c.execute(
            text("SELECT count(*) FROM shared.outbox WHERE agregado_id = :id"),
            {"id": prevalidacion_id},
        ).scalar_one()
    assert (guardada, en_outbox) == ("Completada", 1)
