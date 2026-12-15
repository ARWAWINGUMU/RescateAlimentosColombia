"""Servidor MCP de CUM contra PostgreSQL: el proceso del servidor lee lo que la aplicación
asentó en la base y detecta una alteración de la cadena (ESC-CUM-03, ESC-CUM-04)."""

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import text

from rescate.compliance_traceability.domain.prevalidacion import LoteDeclarado, TipoFecha
from rescate.main import create_app
from rescate.shared.bd import crear_motor
from rescate.shared.contratos.autorizacion import Actor, Perfil
from rescate.shared.dependencias import construir
from rescate.shared.eventos import EventoDominio
from rescate.shared.migraciones import aplicar

from .mcp_cliente import con_sesion

pytestmark = pytest.mark.integracion


def _reserva_creada(lote: str) -> EventoDominio:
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
        actor_id="u-receptora",
    )


@pytest.fixture
def sembrado(cfg, url_bd):
    cfg.database_url = url_bd
    motor = crear_motor(cfg)
    aplicar(motor)
    limpiar = text("TRUNCATE cum.registro_auditoria, cum.prevalidacion RESTART IDENTITY")
    with motor.begin() as c:
        c.execute(limpiar)
    deps = construir(cfg, motor)
    create_app(cfg, deps)
    lote = f"lote-{uuid4()}"
    for _ in range(2):
        deps.extras["cum.auditoria"].asentar_evento(_reserva_creada(lote))
    prevalidacion = deps.extras["cum.prevalidacion"].prevalidar(
        Actor("u-donante", "panaderia", Perfil.DONANTE),
        LoteDeclarado(
            "CAT-01", "pan", Decimal("10"), "unidad", date(2026, 1, 1), TipoFecha.ESTIMADA
        ),
        lote,
    )
    try:
        yield url_bd, motor, lote, prevalidacion.id
    finally:
        # La prueba altera un registro (ESC-CUM-04): se limpia para no dejar la cadena rota
        # a una API que use después la misma base.
        with motor.begin() as c:
            c.execute(limpiar)
        motor.dispose()


def test_el_servidor_mcp_lee_el_expediente_y_la_prevalidacion_de_postgres(sembrado):
    url_bd, motor, lote, prevalidacion_id = sembrado

    async def consultar(sesion, _errlog):
        expediente = await sesion.call_tool("consultar_expediente", {"identificador": lote})
        prevalidacion = await sesion.call_tool(
            "consultar_prevalidacion", {"prevalidacion_id": prevalidacion_id}
        )
        return expediente, prevalidacion

    expediente, prevalidacion = con_sesion(consultar, entorno={"DATABASE_URL": url_bd})
    assert expediente.is_error is False, expediente.content
    cuerpo = expediente.structured_content
    assert [r["secuencia"] for r in cuerpo["registros"]] == [1, 2]
    assert cuerpo["integridad"]["integra"] is True
    assert cuerpo["registros"][0]["datos"]["cantidadReservada"] == "6.5"
    assert prevalidacion.is_error is False, prevalidacion.content
    assert prevalidacion.structured_content["loteId"] == lote
    assert "usuarioId" not in prevalidacion.structured_content

    with motor.begin() as c:  # ESC-CUM-04: alteración directa en la base
        c.execute(
            text(
                "UPDATE cum.registro_auditoria "
                "SET contenido = jsonb_set(contenido, '{datos,cantidadReservada}', '\"999\"') "
                "WHERE secuencia = 2"
            )
        )

    async def reconsultar(sesion, _errlog):
        return await sesion.call_tool("consultar_expediente", {"identificador": lote})

    alterado = con_sesion(reconsultar, entorno={"DATABASE_URL": url_bd})
    assert alterado.structured_content["integridad"] == {
        "integra": False,
        "primerRegistroRoto": 2,
        "verificados": 1,
    }
    with motor.connect() as c:  # la consulta por MCP no agregó registros
        assert c.execute(text("SELECT count(*) FROM cum.registro_auditoria")).scalar_one() == 2
