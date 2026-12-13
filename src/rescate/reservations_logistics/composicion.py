"""Conecta Reservas con los puertos compartidos de la aplicación."""

import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import timedelta
from secrets import token_urlsafe

from starlette.concurrency import run_in_threadpool

from rescate.reservations_logistics.adapters.api import crear_router
from rescate.reservations_logistics.adapters.persistence.reservas import PersistenciaReservas
from rescate.reservations_logistics.application.service import ServicioReservas
from rescate.shared.contratos.autorizacion import Accion

log = logging.getLogger(__name__)
_INTERVALO_EXPIRACION_S = 60

_ACCIONES = {
    "listar": Accion.RESERVAR,
    "crear": Accion.RESERVAR,
    "cancelar": Accion.RESERVAR,
    "recoger": Accion.REGISTRAR_RECOGIDA,
    "confirmar": Accion.CONFIRMAR_RECEPCION,
}


def registrar(app, deps):
    persistencia = PersistenciaReservas(deps)

    def autorizar(actor, operacion, referencia, *, receptora_id=None):
        deps.autorizacion.autorizar(
            actor, _ACCIONES[operacion], referencia, receptora_id=receptora_id
        ).exigir()
        return True

    servicio = ServicioReservas(
        persistencia.transaccion,
        autorizar,
        deps.reloj,
        lambda: token_urlsafe(24),
        timedelta(minutes=30),
        lambda: "v1",
    )
    router = crear_router(servicio, deps.obtener_actor)

    async def expirar_periodicamente(detener):
        while not detener.is_set():
            try:
                await run_in_threadpool(servicio.expirar_lote, persistencia.buscar_vencidas)
            except Exception:
                log.exception("reservas_fallo_expiracion")
            try:
                await asyncio.wait_for(detener.wait(), timeout=_INTERVALO_EXPIRACION_S)
            except TimeoutError:
                continue

    @asynccontextmanager
    async def ciclo_de_vida(_app):
        detener = asyncio.Event()
        tarea = asyncio.create_task(expirar_periodicamente(detener))
        try:
            yield
        finally:
            detener.set()
            await tarea

    router.lifespan_context = ciclo_de_vida
    app.include_router(router)
