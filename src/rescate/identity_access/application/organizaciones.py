from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from uuid import uuid4

from rescate.identity_access.application.puertos import (
    RepositorioIdentidad,
    RepositorioOrganizaciones,
)
from rescate.identity_access.domain.organizaciones import (
    DatosOrganizacion,
    Evidencia,
    Organizacion,
    PerfilOrganizacion,
)
from rescate.shared.contratos.unidad_de_trabajo import FabricaUnidadDeTrabajo
from rescate.shared.errores import (
    Conflicto,
    DatosInvalidos,
    NoAutenticado,
    NoAutorizado,
    NoEncontrado,
)
from rescate.shared.eventos import EventoDominio


class ServicioOrganizaciones:
    def __init__(
        self,
        fabrica: FabricaUnidadDeTrabajo,
        identidades: RepositorioIdentidad,
        repositorio: RepositorioOrganizaciones,
        reloj: Callable[[], datetime],
    ):
        self.fabrica, self.identidades, self.repositorio, self.reloj = (
            fabrica,
            identidades,
            repositorio,
            reloj,
        )

    def _actor(self, uow, usuario_id):
        usuario = self.identidades.por_id(uow, usuario_id)
        if usuario is None or usuario.estado != "Activo":
            raise NoAutenticado("sesion_invalida", "Sesión inválida")
        return usuario

    def _org(self, uow, id):
        org = self.repositorio.obtener(uow, id)
        if org is None:
            raise NoEncontrado("organizacion_no_encontrada")
        return org

    def _visible(self, usuario, org):
        if not usuario.administrador_global and not any(
            m.usuario_id == usuario.id and m.activa for m in org.membresias
        ):
            raise NoEncontrado("organizacion_no_encontrada")

    def _movimiento(self, uow, org, actor, tipo, anterior):
        self.repositorio.movimiento(
            uow,
            {
                "id": str(uuid4()),
                "organizacion_id": org.id,
                "usuario_id": actor.id,
                "tipo": tipo,
                "estado_anterior": anterior,
                "estado_nuevo": org.estado,
                "version": org.version,
                "ocurrido_en": self.reloj(),
            },
        )

    def solicitar(
        self, usuario_id, nombre: str, perfil: PerfilOrganizacion, datos: DatosOrganizacion
    ):
        with self.fabrica() as uow:
            actor = self._actor(uow, usuario_id)
            org = Organizacion(str(uuid4()), nombre, perfil, datos=datos, solicitante_id=actor.id)
            self.repositorio.crear(uow, org)
            self._movimiento(uow, org, actor, "SolicitudCreada", None)
        return org

    def consultar(self, usuario_id, id):
        with self.fabrica() as uow:
            actor, org = self._actor(uow, usuario_id), self._org(uow, id)
            self._visible(actor, org)
        return org

    def consultar_revision(self, usuario_id, id):
        with self.fabrica() as uow:
            actor = self._actor(uow, usuario_id)
            if not actor.administrador_global:
                raise NoAutorizado("administrador_requerido")
            org = self._org(uow, id)
            solicitante = (
                self.identidades.por_id(uow, org.solicitante_id) if org.solicitante_id else None
            )
            return org, org.tiene_conflicto(actor.id), solicitante.nombre if solicitante else None

    def listar_propias(self, usuario_id):
        with self.fabrica() as uow:
            actor = self._actor(uow, usuario_id)
            return self.repositorio.listar_propias(uow, actor.id)

    def listar_revision(self, usuario_id, pagina=0, busqueda="", estado=None, orden="recientes"):
        with self.fabrica() as uow:
            actor = self._actor(uow, usuario_id)
            if not actor.administrador_global:
                raise NoAutorizado("administrador_requerido")
            return self.repositorio.listar_revision(uow, pagina, busqueda.strip(), estado, orden)

    def listar_solicitudes_propias(self, usuario_id):
        with self.fabrica() as uow:
            actor = self._actor(uow, usuario_id)
            return self.repositorio.listar_solicitudes_propias(uow, actor.id)

    def consultar_solicitud_propia(self, usuario_id, id):
        with self.fabrica() as uow:
            actor = self._actor(uow, usuario_id)
            org = self.repositorio.obtener(uow, id)
            if org is None or org.solicitante_id != actor.id:
                raise NoEncontrado("solicitud_no_encontrada")
            motivo = self.repositorio.ultimo_motivo(uow, org.id)
        return org, motivo

    def asignar_representante(
        self, usuario_id, id, version, representado_id, motivo, evidencia_ids
    ):
        with self.fabrica() as uow:
            actor = self._actor(uow, usuario_id)
            if not actor.administrador_global:
                raise NoAutorizado("administrador_requerido")
            org = self._org(uow, id)
            representado = self.identidades.por_id(uow, representado_id)
            if representado is None:
                raise NoEncontrado("usuario_no_encontrado")
            nueva = org.asignar_representante(actor, representado, version, evidencia_ids, motivo)
            self.repositorio.guardar(uow, nueva, version)
            self.repositorio.registrar_alta(
                uow,
                {
                    "id": str(uuid4()),
                    "organizacion_id": org.id,
                    "usuario_id": representado.id,
                    "administrador_id": actor.id,
                    "rol": org.perfil.value,
                    "motivo": motivo.strip(),
                    "evidencia_identidad_id": next(
                        e.id
                        for e in org.evidencias
                        if e.id in evidencia_ids and e.criterio.value == "IDENTIDAD"
                    ),
                    "evidencia_representacion_id": next(
                        e.id
                        for e in org.evidencias
                        if e.id in evidencia_ids and e.criterio.value == "REPRESENTACION"
                    ),
                    "version": nueva.version,
                    "ocurrido_en": self.reloj(),
                },
            )
            self._movimiento(uow, nueva, actor, "RepresentanteAsignado", org.estado)
        return nueva

    def agregar_evidencia(self, usuario_id, id, version, evidencia: Evidencia):
        with self.fabrica() as uow:
            actor, org = self._actor(uow, usuario_id), self._org(uow, id)
            self._visible(actor, org)
            org._version(version)
            if org.estado not in {"Pendiente", "Rechazada"}:
                raise Conflicto("estado_organizacion_incompatible")
            if evidencia.resultado != "Pendiente" and not actor.administrador_global:
                raise NoAutorizado("revision_administrativa_requerida")
            if evidencia.resultado != "Pendiente" and org.tiene_conflicto(actor.id):
                raise NoAutorizado("conflicto_interes")
            if (
                evidencia.usuario_representado_id is not None
                and self.identidades.por_id(uow, evidencia.usuario_representado_id) is None
            ):
                raise DatosInvalidos("referencia_evidencia_invalida")
            evidencia = replace(
                evidencia, revisada_por=(actor.id if evidencia.resultado != "Pendiente" else None)
            )
            nueva = replace(org, evidencias=(*org.evidencias, evidencia), version=org.version + 1)
            self.repositorio.guardar(uow, nueva, version)
            self._movimiento(uow, nueva, actor, "EvidenciaAgregada", org.estado)
        return nueva

    def corregir(self, usuario_id, id, version, nombre, municipio, contacto):
        with self.fabrica() as uow:
            actor, org = self._actor(uow, usuario_id), self._org(uow, id)
            self._visible(actor, org)
            org._version(version)
            if org.estado not in {"Pendiente", "Rechazada"}:
                raise Conflicto("estado_organizacion_incompatible")
            nueva = replace(
                org,
                nombre=nombre,
                datos=replace(org.datos, municipio=municipio, contacto=contacto),
                version=version + 1,
            )
            self.repositorio.guardar(uow, nueva, version)
            self._movimiento(uow, nueva, actor, "ExpedienteCorregido", org.estado)
        return nueva

    def reenviar(self, usuario_id, id, version):
        with self.fabrica() as uow:
            actor, org = self._actor(uow, usuario_id), self._org(uow, id)
            self._visible(actor, org)
            nueva = org.reenviar(version)
            self.repositorio.guardar(uow, nueva, version)
            self._movimiento(uow, nueva, actor, "OrganizacionReenviada", org.estado)
        return nueva

    def _resolver(self, usuario_id, id, version, motivo, aprobar, evidencia_ids, suspender):
        with self.fabrica() as uow:
            actor = self._actor(uow, usuario_id)
            if not actor.administrador_global:
                raise NoAutorizado("administrador_requerido")
            org = self._org(uow, id)
            momento, decision_id = self.reloj(), str(uuid4())
            if suspender:
                nueva, decision = org.suspender(actor, motivo, version, momento, decision_id)
            else:
                nueva, decision = org.decidir(
                    actor, aprobar, motivo, version, evidencia_ids, momento, decision_id
                )
            self.repositorio.guardar(uow, nueva, version)
            self.repositorio.guardar_decision(uow, decision)
            self._movimiento(uow, nueva, actor, decision.tipo_evento, org.estado)
            uow.registrar_evento(
                EventoDominio(
                    decision.tipo_evento,
                    "IAM",
                    org.id,
                    {
                        "organizacionId": org.id,
                        "perfil": org.perfil.value,
                        "estadoAnterior": decision.estado_anterior,
                        "estadoNuevo": decision.estado_nuevo,
                        "versionOrganizacion": nueva.version,
                        "decisionId": decision.id,
                        "motivo": decision.motivo,
                    },
                    actor_id=actor.id,
                    ocurrido_en=momento,
                    id_evento=decision.id,
                )
            )
        return nueva, decision

    def decidir(self, usuario_id, id, version, aprobar, motivo, evidencia_ids):
        return self._resolver(usuario_id, id, version, motivo, aprobar, evidencia_ids, False)

    def suspender(self, usuario_id, id, version, motivo):
        return self._resolver(usuario_id, id, version, motivo, False, (), True)
