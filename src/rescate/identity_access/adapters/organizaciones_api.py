from datetime import date, datetime
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Query, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt

from rescate.identity_access.adapters.api import RESPUESTAS_ERROR
from rescate.identity_access.domain.organizaciones import (
    Criterio,
    DatosOrganizacion,
    Evidencia,
    PerfilOrganizacion,
)
from rescate.shared.errores import NoAutenticado
from rescate.shared.textos import Referencia, TextoLargo, TextoLinea

_bearer = HTTPBearer(auto_error=False)


class Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Solicitud(Estricto):
    nombre: TextoLinea
    perfil: PerfilOrganizacion
    identificacionTipo: TextoLinea
    identificacionValor: TextoLinea
    municipio: TextoLinea
    contacto: TextoLinea


class Version(Estricto):
    versionEsperada: StrictInt = Field(ge=1)


class Correccion(Version):
    nombre: TextoLinea
    municipio: TextoLinea
    contacto: TextoLinea


class EvidenciaEntrada(Version):
    criterio: Criterio
    referencia: Referencia
    tipo: TextoLinea
    emisor: TextoLinea
    fechaEmision: date
    resultado: Literal["Pendiente", "Aceptada", "Rechazada"]
    usuarioRepresentadoId: UUID | None = None
    vigencia: date | None = None


class DecisionEntrada(Version):
    aprobar: StrictBool
    motivo: TextoLargo
    evidenciaIds: list[UUID]


class Suspension(Version):
    motivo: TextoLargo


class RepresentanteEntrada(Version):
    usuarioId: UUID
    motivo: TextoLargo
    evidenciaIds: list[UUID] = Field(min_length=2, max_length=2)


class EvidenciaRespuesta(Estricto):
    id: UUID
    criterio: str
    referencia: str
    tipo: str
    emisor: str
    fechaEmision: date
    resultado: str
    usuarioRepresentadoId: UUID | None
    vigencia: date | None
    revisadaPor: UUID | None


class OrganizacionRespuesta(Estricto):
    nombre: str = Field(min_length=1)
    perfil: PerfilOrganizacion
    identificacionTipo: str = Field(min_length=1)
    identificacionValor: str = Field(min_length=1)
    municipio: str = Field(min_length=1)
    contacto: str = Field(min_length=1)
    id: UUID
    estado: Literal["Pendiente", "Verificada", "Rechazada", "Suspendida"]
    version: int
    evidencias: list[EvidenciaRespuesta]


class DecisionRespuesta(Estricto):
    organizacion: OrganizacionRespuesta
    decisionId: UUID


class OrganizacionPropiaRespuesta(Estricto):
    id: UUID
    nombre: str
    perfil: PerfilOrganizacion
    estado: Literal["Pendiente", "Verificada", "Rechazada", "Suspendida"]


class OrganizacionesPropiasRespuesta(Estricto):
    organizaciones: list[OrganizacionPropiaRespuesta]


class SolicitudPropiaResumen(OrganizacionPropiaRespuesta):
    pass


class SolicitudesPropiasRespuesta(Estricto):
    solicitudes: list[SolicitudPropiaResumen]


class SolicitudPropiaDetalle(SolicitudPropiaResumen):
    identificacionTipo: str
    identificacionValor: str
    municipio: str
    contacto: str
    motivoDecision: str | None


def _respuesta(org):
    return OrganizacionRespuesta(
        id=org.id,
        nombre=org.nombre,
        perfil=org.perfil,
        estado=org.estado,
        version=org.version,
        identificacionTipo=org.datos.identificacion_tipo,
        identificacionValor=org.datos.identificacion_valor,
        municipio=org.datos.municipio,
        contacto=org.datos.contacto,
        evidencias=[
            EvidenciaRespuesta(
                id=e.id,
                criterio=e.criterio.value,
                referencia=e.referencia,
                tipo=e.tipo,
                emisor=e.emisor,
                fechaEmision=e.fecha_emision,
                resultado=e.resultado,
                usuarioRepresentadoId=e.usuario_representado_id,
                vigencia=e.vigencia,
                revisadaPor=e.revisada_por,
            )
            for e in org.evidencias
        ],
    )


class SolicitudRevisionRespuesta(OrganizacionPropiaRespuesta):
    fechaSolicitud: datetime | None


class BandejaRevisionRespuesta(Estricto):
    organizaciones: list[SolicitudRevisionRespuesta]
    total: int


class ExpedienteRevisionRespuesta(Estricto):
    organizacion: OrganizacionRespuesta
    solicitanteId: UUID | None
    solicitanteNombre: str | None
    conflictoInteres: bool
    representanteAsignado: bool


def crear_router(servicio, identidad):
    router = APIRouter(prefix="/iam", tags=["IAM"], responses=RESPUESTAS_ERROR)

    def usuario(credencial: HTTPAuthorizationCredentials | None = Depends(_bearer)):
        if credencial is None:
            raise NoAutenticado("sesion_invalida", "Sesión inválida")
        return identidad.autenticar(credencial.credentials)

    @router.get(
        "/revision/solicitudes/{id}",
        response_model=ExpedienteRevisionRespuesta,
        operation_id="consultarExpedienteRevision",
    )
    def consultar_revision(id: UUID, respuesta: Response, actor=Depends(usuario)):
        org, conflicto, nombre = servicio.consultar_revision(actor.id, str(id))
        respuesta.headers["Cache-Control"] = "no-store"
        return ExpedienteRevisionRespuesta(
            organizacion=_respuesta(org),
            solicitanteId=org.solicitante_id,
            solicitanteNombre=nombre,
            conflictoInteres=conflicto,
            representanteAsignado=any(m.activa for m in org.membresias),
        )

    @router.get(
        "/solicitudes/propias",
        response_model=SolicitudesPropiasRespuesta,
        operation_id="listarMisSolicitudes",
    )
    def listar_solicitudes(respuesta: Response, actor=Depends(usuario)):
        propias = servicio.listar_solicitudes_propias(actor.id)
        respuesta.headers["Cache-Control"] = "no-store"
        return SolicitudesPropiasRespuesta(
            solicitudes=[
                SolicitudPropiaResumen(id=o.id, nombre=o.nombre, perfil=o.perfil, estado=o.estado)
                for o in propias
            ]
        )

    @router.get(
        "/solicitudes/propias/{id}",
        response_model=SolicitudPropiaDetalle,
        operation_id="consultarMiSolicitud",
    )
    def consultar_solicitud(id: UUID, respuesta: Response, actor=Depends(usuario)):
        org, motivo = servicio.consultar_solicitud_propia(actor.id, str(id))
        respuesta.headers["Cache-Control"] = "no-store"
        return SolicitudPropiaDetalle(
            id=org.id,
            nombre=org.nombre,
            perfil=org.perfil,
            estado=org.estado,
            identificacionTipo=org.datos.identificacion_tipo,
            identificacionValor=org.datos.identificacion_valor,
            municipio=org.datos.municipio,
            contacto=org.datos.contacto,
            motivoDecision=motivo,
        )

    @router.post(
        "/organizaciones",
        status_code=201,
        response_model=OrganizacionRespuesta,
        operation_id="solicitarOrganizacion",
    )
    def solicitar(datos: Solicitud, actor=Depends(usuario)):
        return _respuesta(
            servicio.solicitar(
                actor.id,
                datos.nombre,
                datos.perfil,
                DatosOrganizacion(
                    datos.identificacionTipo,
                    datos.identificacionValor,
                    datos.municipio,
                    datos.contacto,
                ),
            )
        )

    @router.get(
        "/revision/solicitudes",
        response_model=BandejaRevisionRespuesta,
        operation_id="listarSolicitudesRevision",
    )
    def listar_revision(
        respuesta: Response,
        pagina: int = Query(default=0, ge=0, le=100000),
        busqueda: str = Query(default="", max_length=255),
        estado: Literal["Pendiente", "Verificada", "Rechazada", "Suspendida"] | None = None,
        orden: Literal["recientes", "antiguas"] = "recientes",
        actor=Depends(usuario),
    ):
        solicitudes, total = servicio.listar_revision(actor.id, pagina, busqueda, estado, orden)
        respuesta.headers["Cache-Control"] = "no-store"
        return BandejaRevisionRespuesta(
            total=total,
            organizaciones=[
                SolicitudRevisionRespuesta(
                    id=o.id,
                    nombre=o.nombre,
                    perfil=o.perfil,
                    estado=o.estado,
                    fechaSolicitud=o.fecha_solicitud,
                )
                for o in solicitudes
            ],
        )

    @router.get(
        "/organizaciones/propias",
        response_model=OrganizacionesPropiasRespuesta,
        operation_id="listarMisOrganizaciones",
    )
    def listar_propias(respuesta: Response, actor=Depends(usuario)):
        propias = servicio.listar_propias(actor.id)
        respuesta.headers["Cache-Control"] = "no-store"
        return OrganizacionesPropiasRespuesta(
            organizaciones=[
                OrganizacionPropiaRespuesta(
                    id=o.id, nombre=o.nombre, perfil=o.perfil, estado=o.estado
                )
                for o in propias
            ]
        )

    @router.get(
        "/organizaciones/{id}",
        response_model=OrganizacionRespuesta,
        operation_id="consultarOrganizacion",
    )
    def consultar(id: UUID, actor=Depends(usuario)):
        return _respuesta(servicio.consultar(actor.id, str(id)))

    @router.patch(
        "/organizaciones/{id}",
        response_model=OrganizacionRespuesta,
        operation_id="corregirOrganizacion",
    )
    def corregir(id: UUID, datos: Correccion, actor=Depends(usuario)):
        return _respuesta(
            servicio.corregir(
                actor.id,
                str(id),
                datos.versionEsperada,
                datos.nombre,
                datos.municipio,
                datos.contacto,
            )
        )

    @router.post(
        "/organizaciones/{id}/evidencias",
        status_code=201,
        response_model=OrganizacionRespuesta,
        operation_id="agregarEvidencia",
    )
    def agregar(id: UUID, datos: EvidenciaEntrada, actor=Depends(usuario)):
        evidencia = Evidencia(
            str(uuid4()),
            datos.criterio,
            datos.referencia,
            datos.tipo,
            datos.emisor,
            datos.fechaEmision,
            datos.resultado,
            str(datos.usuarioRepresentadoId) if datos.usuarioRepresentadoId else None,
            datos.vigencia,
        )
        return _respuesta(
            servicio.agregar_evidencia(actor.id, str(id), datos.versionEsperada, evidencia)
        )

    @router.post(
        "/organizaciones/{id}/decisiones",
        status_code=201,
        response_model=DecisionRespuesta,
        operation_id="decidirOrganizacion",
    )
    def decidir(id: UUID, datos: DecisionEntrada, actor=Depends(usuario)):
        org, decision = servicio.decidir(
            actor.id,
            str(id),
            datos.versionEsperada,
            datos.aprobar,
            datos.motivo,
            tuple(str(e) for e in datos.evidenciaIds),
        )
        return DecisionRespuesta(organizacion=_respuesta(org), decisionId=decision.id)

    @router.post(
        "/organizaciones/{id}/reenvios",
        response_model=OrganizacionRespuesta,
        operation_id="reenviarOrganizacion",
    )
    def reenviar(id: UUID, datos: Version, actor=Depends(usuario)):
        return _respuesta(servicio.reenviar(actor.id, str(id), datos.versionEsperada))

    @router.post(
        "/organizaciones/{id}/suspensiones",
        status_code=201,
        response_model=DecisionRespuesta,
        operation_id="suspenderOrganizacion",
    )
    def suspender(id: UUID, datos: Suspension, actor=Depends(usuario)):
        org, decision = servicio.suspender(actor.id, str(id), datos.versionEsperada, datos.motivo)
        return DecisionRespuesta(organizacion=_respuesta(org), decisionId=decision.id)

    @router.post(
        "/organizaciones/{id}/representantes",
        status_code=201,
        response_model=OrganizacionRespuesta,
        operation_id="asignarRepresentante",
    )
    def asignar_representante(id: UUID, datos: RepresentanteEntrada, actor=Depends(usuario)):
        return _respuesta(
            servicio.asignar_representante(
                actor.id,
                str(id),
                datos.versionEsperada,
                str(datos.usuarioId),
                datos.motivo,
                tuple(str(e) for e in datos.evidenciaIds),
            )
        )

    return router
