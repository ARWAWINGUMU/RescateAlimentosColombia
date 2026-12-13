from uuid import uuid4

from rescate.main import create_app
from rescate.shared.eventos import EventoDominio

app = create_app()
servicio = app.state.deps.extras["cum.auditoria"]
for _ in range(100):
    assert (
        servicio.asentar_evento(
            EventoDominio(
                "ReservaCreada",
                "RES",
                str(uuid4()),
                dict(
                    reservaId=str(uuid4()),
                    loteId="historia",
                    donanteId="fixture",
                    receptoraId="f1584b99-5a47-7098-6ad7-5bb8d29e9734",
                    cantidadReservada="1",
                    unidad="unidad",
                    venceEn="2027-01-01T00:00:00+00:00",
                ),
            )
        )
        is not None
    )
