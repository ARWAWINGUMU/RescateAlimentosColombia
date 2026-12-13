"""Adaptador efímero. Solo en la red interna del Compose de carga."""

from time import perf_counter_ns
from uuid import uuid4

from fastapi import Depends

from rescate.main import create_app
from rescate.reservations_logistics.adapters.persistence.reservas import TransaccionReservas
from rescate.shared.contratos.autorizacion import Accion
from rescate.shared.eventos import EventoDominio

app = create_app()
deps = app.state.deps
original = TransaccionReservas.comprometer


def medir(self, *args, **kwargs):
    inicio = perf_counter_ns()
    resultado = original(self, *args, **kwargs)
    print("NFR_DON", perf_counter_ns() - inicio, flush=True)
    return resultado


TransaccionReservas.comprometer = medir


@app.get("/sonda/habilitacion")
def evaluar(accion: Accion, actor=Depends(deps.obtener_actor)):
    return deps.autorizacion.autorizar(actor, accion).resultado


@app.post("/sonda/eventos")
def asentar(lote: str, actor=Depends(deps.obtener_actor)):
    evento = EventoDominio(
        "ReservaCreada",
        "RES",
        str(uuid4()),
        dict(
            reservaId=str(uuid4()),
            loteId=lote,
            donanteId="fixture",
            receptoraId=actor.organizacion_id,
            cantidadReservada="1",
            unidad="unidad",
            venceEn="2027-01-01T00:00:00+00:00",
        ),
    )
    return deps.extras["cum.auditoria"].asentar_evento(evento) is not None
