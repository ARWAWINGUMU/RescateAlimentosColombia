from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field

from rescate.identity_access.application.identidad import ServicioIdentidad
from rescate.shared.errores import NoAutenticado
from rescate.shared.textos import CorreoSesion, TextoLinea

_bearer = HTTPBearer(auto_error=False)


class ErrorRespuesta(BaseModel):
    codigo: str
    mensaje: str
    requestId: str
    detalles: dict | list | None = None


RESPUESTAS_ERROR = {estado: {"model": ErrorRespuesta} for estado in (401, 403, 404, 409, 422, 503)}


class Registro(BaseModel):
    model_config = ConfigDict(extra="forbid")
    correo: TextoLinea
    nombre: TextoLinea
    contrasena: str = Field(
        min_length=1, max_length=1024, repr=False, json_schema_extra={"writeOnly": True}
    )


class Credenciales(BaseModel):
    model_config = ConfigDict(extra="forbid")
    correo: CorreoSesion
    contrasena: str = Field(max_length=1024, repr=False, json_schema_extra={"writeOnly": True})


class UsuarioPublico(BaseModel):
    id: UUID
    correo: str
    nombre: str
    estado: str


class SesionPublica(BaseModel):
    accessToken: str
    tokenType: str = "bearer"
    expiraEn: datetime


class IdentidadSesionPublica(BaseModel):
    usuarioId: UUID
    nombre: str
    administradorGlobal: bool


def crear_router(servicio: ServicioIdentidad) -> APIRouter:
    router = APIRouter(prefix="/iam", tags=["IAM"], responses=RESPUESTAS_ERROR)

    @router.post(
        "/usuarios", status_code=201, response_model=UsuarioPublico, operation_id="registrarUsuario"
    )
    def registrar(datos: Registro):
        usuario = servicio.registrar(datos.correo, datos.nombre, datos.contrasena)
        return UsuarioPublico(
            id=UUID(usuario.id), correo=usuario.correo, nombre=usuario.nombre, estado=usuario.estado
        )

    @router.post(
        "/sesiones", status_code=201, response_model=SesionPublica, operation_id="iniciarSesion"
    )
    def iniciar(datos: Credenciales, respuesta: Response):
        token, sesion = servicio.iniciar(datos.correo, datos.contrasena)
        respuesta.headers["Cache-Control"] = "no-store"
        return SesionPublica(accessToken=token, expiraEn=sesion.expira_en)

    @router.get(
        "/sesiones/actual",
        response_model=IdentidadSesionPublica,
        operation_id="consultarSesionActual",
    )
    def consultar_actual(
        respuesta: Response,
        credencial: HTTPAuthorizationCredentials | None = Depends(_bearer),
    ):
        if credencial is None:
            raise NoAutenticado("sesion_invalida", "Sesión inválida")
        usuario = servicio.autenticar(credencial.credentials)
        respuesta.headers["Cache-Control"] = "no-store"
        return IdentidadSesionPublica(
            usuarioId=UUID(usuario.id),
            nombre=usuario.nombre,
            administradorGlobal=usuario.administrador_global,
        )

    @router.delete("/sesiones/actual", status_code=204, operation_id="cerrarSesion")
    def cerrar(credencial: HTTPAuthorizationCredentials | None = Depends(_bearer)):
        if credencial is None:
            raise NoAutenticado("sesion_invalida", "Sesión inválida")
        servicio.cerrar(credencial.credentials)
        return Response(status_code=204)

    return router
