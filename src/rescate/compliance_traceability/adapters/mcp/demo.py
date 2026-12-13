"""Datos de demostración para el servidor MCP en memoria (`--demo`).

Siembra por los mismos casos de uso que usa la aplicación: el expediente con eventos del
catálogo (`asentar_evento`) y una prevalidación en modo reglas (`prevalidar`, como un
donante). Solo funciona sin `DATABASE_URL` y con `AUTENTICACION=fake`: nunca escribe en
una base real. Los identificadores sembrados se registran en stderr (`cum_mcp_demo`).
"""

import logging
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from rescate.compliance_traceability.adapters.mcp.arranque import ArranqueInvalido, Componentes
from rescate.compliance_traceability.domain.prevalidacion import LoteDeclarado, TipoFecha
from rescate.shared.contratos.autorizacion import Actor, Perfil
from rescate.shared.eventos import EventoDominio

log = logging.getLogger(__name__)

DONACION = "donacion-demo-1"
LOTE = "lote-demo-1"
RESERVA = "reserva-demo-1"
DONANTE = "org-panaderia-demo"
RECEPTORA = "org-fundacion-demo"


@dataclass(frozen=True)
class Sembrado:
    expediente: str
    prevalidacion_id: str


def sembrar(componentes: Componentes) -> Sembrado:
    deps = componentes.deps
    if deps.motor is not None or deps.configuracion.autenticacion != "fake":
        raise ArranqueInvalido("--demo solo funciona en memoria y con AUTENTICACION=fake")
    ahora = deps.reloj()
    fecha_limite = (ahora + timedelta(days=1)).date()  # cercana: la regla R-PRE-3 advierte
    eventos = [
        EventoDominio(
            "LotePublicado",
            "DON",
            LOTE,
            {
                "loteId": LOTE,
                "donacionId": DONACION,
                "donanteId": DONANTE,
                "categoria": "CAT-01",
                "unidad": "unidad",
                "cantidad": Decimal("40"),
                "plazoAprovechamiento": ahora + timedelta(hours=20),
                "fechaLimite": fecha_limite.isoformat(),
            },
            actor_id="u-demo-donante",
        ),
        EventoDominio(
            "ReservaCreada",
            "RES",
            RESERVA,
            {
                "reservaId": RESERVA,
                "loteId": LOTE,
                "donanteId": DONANTE,
                "receptoraId": RECEPTORA,
                "cantidadReservada": Decimal("12"),
                "unidad": "unidad",
                "venceEn": ahora + timedelta(hours=4),
            },
            actor_id="u-demo-receptora",
        ),
    ]
    for evento in eventos:
        componentes.auditoria.asentar_evento(evento)

    donante = Actor("u-demo-donante", DONANTE, Perfil.DONANTE)
    lote = LoteDeclarado(
        categoria="CAT-01",
        descripcion="Yogur natural en vaso de 200 g",
        cantidad=Decimal("40"),
        unidad="unidad",
        fecha_limite=fecha_limite,
        tipo_fecha=TipoFecha.VENCIMIENTO,
        conservacion="refrigerado",
    )
    prevalidacion = componentes.prevalidacion.prevalidar(donante, lote, LOTE)
    sembrado = Sembrado(LOTE, prevalidacion.id)
    log.info(
        "cum_mcp_demo",
        extra={"expediente": sembrado.expediente, "prevalidacionId": sembrado.prevalidacion_id},
    )
    return sembrado
