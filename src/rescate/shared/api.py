"""Piezas HTTP compartidas: middleware de petición (request_id + log) y manejadores de error.

Formato de error para todos los contextos:

    {"codigo": "inventario_insuficiente", "mensaje": "...", "requestId": "...", "detalles": {...}}
"""

import logging
import time
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DataError, DBAPIError, OperationalError
from sqlalchemy.exc import TimeoutError as TimeoutPool
from starlette.exceptions import HTTPException as StarletteHTTPException

from rescate.shared.contexto import (
    fijar_request_id,
    nuevo_request_id,
    request_id_actual,
    restablecer_request_id,
)
from rescate.shared.errores import (
    Conflicto,
    DatosInvalidos,
    ErrorNegocio,
    NoAutenticado,
    NoAutorizado,
    NoDisponible,
    NoEncontrado,
)

log = logging.getLogger("rescate.http")

CABECERA_REQUEST_ID = "X-Request-ID"

_ESTADOS: dict[type[ErrorNegocio], int] = {
    DatosInvalidos: 422,
    NoAutenticado: 401,
    NoAutorizado: 403,
    NoEncontrado: 404,
    Conflicto: 409,
    NoDisponible: 503,
}


def estado_http(error: ErrorNegocio) -> int:
    for clase in type(error).__mro__:
        if clase in _ESTADOS:
            return _ESTADOS[clase]
    return 400


def cuerpo_error(codigo: str, mensaje: str, detalles: Any = None) -> dict:
    cuerpo = {"codigo": codigo, "mensaje": mensaje, "requestId": request_id_actual()}
    if detalles:
        cuerpo["detalles"] = detalles
    return cuerpo


async def _middleware_peticion(request: Request, call_next):
    request_id = nuevo_request_id(request.headers.get(CABECERA_REQUEST_ID))
    token = fijar_request_id(request_id)
    inicio = time.perf_counter()
    estado = 500
    try:
        try:
            respuesta = await call_next(request)
        except Exception:
            log.exception("error_no_controlado")
            respuesta = JSONResponse(
                cuerpo_error("error_interno", "Error interno; reporte el requestId"),
                status_code=500,
            )
        estado = respuesta.status_code
        respuesta.headers[CABECERA_REQUEST_ID] = request_id
        return respuesta
    finally:
        log.info(
            "peticion",
            extra={
                "metodo": request.method,
                "ruta": request.url.path,
                "estado": estado,
                "duracionMs": round((time.perf_counter() - inicio) * 1000, 2),
            },
        )
        restablecer_request_id(token)


async def _error_negocio(_: Request, error: ErrorNegocio) -> JSONResponse:
    estado = estado_http(error)
    nivel = logging.ERROR if estado >= 500 else logging.INFO
    log.log(nivel, "error_negocio", extra={"codigo": error.codigo, "estado": estado})
    return JSONResponse(
        cuerpo_error(error.codigo, error.mensaje, error.detalles or None), status_code=estado
    )


async def _error_validacion(_: Request, error: RequestValidationError) -> JSONResponse:
    detalles = [
        {"campo": ".".join(str(p) for p in e.get("loc", ())), "problema": e.get("msg")}
        for e in error.errors()
    ]
    return JSONResponse(
        cuerpo_error("datos_invalidos", "La solicitud no cumple el contrato", detalles),
        status_code=422,
    )


async def _error_http(_: Request, error: StarletteHTTPException) -> JSONResponse:
    detalle = error.detail
    if isinstance(detalle, dict) and "codigo" in detalle:
        codigo = str(detalle["codigo"])
        mensaje = str(detalle.get("mensaje", codigo))
    else:
        codigo, mensaje = f"http_{error.status_code}", str(detalle)
    return JSONResponse(
        cuerpo_error(codigo, mensaje), status_code=error.status_code, headers=error.headers
    )


async def _error_base_datos(_: Request, error: Exception) -> JSONResponse:
    # Solo longitud y codificacion de texto. Otros DataError pueden ser fallos internos.
    if (
        isinstance(error, DataError)
        and not error.connection_invalidated
        and getattr(error.orig, "sqlstate", None) in {"22001", "22021"}
    ):
        return JSONResponse(
            cuerpo_error("datos_invalidos", "Texto fuera de longitud o codificación permitida"),
            status_code=422,
        )
    if isinstance(error, DBAPIError) and not isinstance(error, OperationalError):
        if not error.connection_invalidated:
            raise error
    log.error("base_de_datos_no_disponible", extra={"tipoError": type(error).__name__})
    return JSONResponse(
        cuerpo_error("base_de_datos_no_disponible", "La base de datos no responde; reintente"),
        status_code=503,
        headers={"Retry-After": "5"},
    )


def instalar_http_comun(app: FastAPI) -> None:
    app.middleware("http")(_middleware_peticion)
    app.add_exception_handler(ErrorNegocio, _error_negocio)
    app.add_exception_handler(RequestValidationError, _error_validacion)
    app.add_exception_handler(StarletteHTTPException, _error_http)
    app.add_exception_handler(OperationalError, _error_base_datos)
    app.add_exception_handler(TimeoutPool, _error_base_datos)
    app.add_exception_handler(DBAPIError, _error_base_datos)
