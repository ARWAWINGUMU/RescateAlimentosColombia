"""Router RES. El punto de composición aporta el servicio y la identidad."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Header, Query, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from rescate.reservations_logistics.application.service import (
    Actor,
    ServicioReservas,
)
from rescate.reservations_logistics.domain.reserva import EstadoReserva, Reserva
from rescate.shared.textos import PATRON_LINEA, TextoLargo, TextoLinea


class ErrorReserva(BaseModel):
    codigo: str
    mensaje: str
    requestId: str
    detalles: dict | list | None = None


class CrearReserva(BaseModel):
    loteId: TextoLinea
    cantidad: Decimal = Field(gt=0)


class RegistrarRecogida(BaseModel):
    codigo: TextoLinea
    cantidadEntregada: Decimal = Field(gt=0)
    condicionesConfirmadas: Literal[True]


class Novedad(BaseModel):
    tipo: TextoLinea
    descripcion: TextoLargo


class ConfirmarRecepcion(BaseModel):
    cantidadRecibida: Decimal = Field(ge=0)
    costoTransporte: Decimal = Field(ge=0)
    versionAvisoAceptada: TextoLinea
    novedad: Novedad | None = None


class RespuestaReserva(BaseModel):
    reservaId: str
    loteId: str
    cantidadReservada: Decimal
    unidad: str
    estado: Literal["activa", "cancelada", "expirada", "recogida", "cerrada"]
    venceEn: datetime
    cantidadEntregada: Decimal | None = None
    cantidadFaltante: Decimal | None = None
    cantidadRecibida: Decimal | None = None


class PaginaReservas(BaseModel):
    reservas: list[RespuestaReserva]
    total: int
    pagina: int
    tamanoPagina: int


class ReservaCreadaRespuesta(RespuestaReserva):
    codigo: str


def respuesta(reserva: Reserva) -> dict:
    datos = {
        "reservaId": reserva.id,
        "loteId": reserva.lote,
        "cantidadReservada": reserva.cantidad,
        "unidad": reserva.asignacion.unidad,
        "estado": reserva.estado,
        "venceEn": reserva.vence,
    }
    if reserva.entregada is not None:
        datos.update(
            cantidadEntregada=reserva.entregada,
            cantidadFaltante=reserva.cantidad - reserva.entregada,
        )
    if reserva.recibida is not None:
        datos["cantidadRecibida"] = reserva.recibida
    return datos


def crear_router(servicio: ServicioReservas, obtener_actor) -> APIRouter:
    errores = {estado: {"model": ErrorReserva} for estado in (401, 403, 422, 503)}
    router = APIRouter(prefix="/reservas", tags=["Reservas"], responses=errores)
    actor_dep = Depends(obtener_actor)
    clave_dep = Header(alias="Idempotency-Key", min_length=1, max_length=255, pattern=PATRON_LINEA)

    @router.get(
        "",
        operation_id="listarMisReservas",
        response_model=PaginaReservas,
        response_model_exclude_none=True,
    )
    def listar(
        salida: Response,
        actor: Actor = actor_dep,
        estado: EstadoReserva | None = None,
        pagina: int = Query(1, ge=1, le=1000000),
        tamanoPagina: int = Query(20, ge=1, le=100),
    ):
        registros, total = servicio.listar(actor, estado, pagina, tamanoPagina)
        salida.headers["Cache-Control"] = "private, no-store"
        return {
            "reservas": [respuesta(r) for r in registros],
            "total": total,
            "pagina": pagina,
            "tamanoPagina": tamanoPagina,
        }

    @router.post(
        "",
        status_code=201,
        operation_id="crearReserva",
        response_model=ReservaCreadaRespuesta,
        response_model_exclude_none=True,
        responses={200: {"model": RespuestaReserva}, 409: {"model": ErrorReserva}},
    )
    def crear(
        entrada: CrearReserva, salida: Response, actor: Actor = actor_dep, clave: str = clave_dep
    ):
        reserva, codigo = servicio.crear(actor, clave, entrada.loteId, entrada.cantidad)
        salida.headers["Cache-Control"] = "no-store"
        if codigo is None:
            return JSONResponse(
                content=RespuestaReserva(**respuesta(reserva)).model_dump(
                    mode="json", exclude_none=True
                ),
                headers={"Cache-Control": "no-store"},
            )
        return {**respuesta(reserva), "codigo": codigo}

    @router.post(
        "/{reservaId}/cancelaciones",
        responses={404: {"model": ErrorReserva}, 409: {"model": ErrorReserva}},
        operation_id="cancelarReserva",
        response_model=RespuestaReserva,
        response_model_exclude_none=True,
    )
    def cancelar(reservaId: TextoLinea, actor: Actor = actor_dep, clave: str = clave_dep):
        return respuesta(servicio.cancelar(actor, clave, reservaId))

    @router.post(
        "/{reservaId}/recogidas",
        responses={404: {"model": ErrorReserva}, 409: {"model": ErrorReserva}},
        operation_id="registrarRecogida",
        response_model=RespuestaReserva,
        response_model_exclude_none=True,
    )
    def recoger(
        reservaId: TextoLinea,
        entrada: RegistrarRecogida,
        actor: Actor = actor_dep,
        clave: str = clave_dep,
    ):
        return respuesta(
            servicio.recoger(
                actor,
                clave,
                reservaId,
                entrada.codigo,
                entrada.cantidadEntregada,
                entrada.condicionesConfirmadas,
            )
        )

    @router.post(
        "/{reservaId}/confirmaciones",
        responses={404: {"model": ErrorReserva}, 409: {"model": ErrorReserva}},
        operation_id="confirmarRecepcion",
        response_model=RespuestaReserva,
        response_model_exclude_none=True,
    )
    def confirmar(
        reservaId: TextoLinea,
        entrada: ConfirmarRecepcion,
        actor: Actor = actor_dep,
        clave: str = clave_dep,
    ):
        novedad = (entrada.novedad.tipo, entrada.novedad.descripcion) if entrada.novedad else None
        return respuesta(
            servicio.confirmar(
                actor,
                clave,
                reservaId,
                entrada.cantidadRecibida,
                entrada.costoTransporte,
                entrada.versionAvisoAceptada,
                novedad,
            )
        )

    return router
