"""Reglas administrativas puras; persistencia y autorización HTTP quedan fuera."""

from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from enum import StrEnum

from rescate.identity_access.domain.identidad import Usuario
from rescate.shared.errores import Conflicto, DatosInvalidos, NoAutorizado


class PerfilOrganizacion(StrEnum):
    DONANTE = "DONANTE"
    RECEPTORA = "RECEPTORA"


class Criterio(StrEnum):
    ESAL = "ESAL"
    OBJETO_SOCIAL = "OBJETO_SOCIAL"
    LOGISTICA = "LOGISTICA"
    IDENTIDAD = "IDENTIDAD"
    REPRESENTACION = "REPRESENTACION"


@dataclass(frozen=True)
class ResumenOrganizacion:
    id: str
    nombre: str
    perfil: PerfilOrganizacion
    estado: str


@dataclass(frozen=True)
class ResumenRevision(ResumenOrganizacion):
    fecha_solicitud: datetime | None


@dataclass(frozen=True)
class DatosOrganizacion:
    identificacion_tipo: str
    identificacion_valor: str
    municipio: str
    contacto: str

    def __post_init__(self):
        if not all(
            v.strip()
            for v in (
                self.identificacion_tipo,
                self.identificacion_valor,
                self.municipio,
                self.contacto,
            )
        ):
            raise DatosInvalidos("datos_organizacion_invalidos")


@dataclass(frozen=True)
class Membresia:
    usuario_id: str
    rol: str
    activa: bool


@dataclass(frozen=True)
class Evidencia:
    id: str
    criterio: Criterio
    referencia: str
    tipo: str
    emisor: str
    fecha_emision: date
    resultado: str
    usuario_representado_id: str | None = None
    vigencia: date | None = None
    revisada_por: str | None = None

    def __post_init__(self):
        if (
            not all(v.strip() for v in (self.id, self.referencia, self.tipo, self.emisor))
            or not isinstance(self.criterio, Criterio)
            or not isinstance(self.fecha_emision, date)
            or self.resultado not in {"Pendiente", "Aceptada", "Rechazada"}
        ):
            raise DatosInvalidos("evidencia_invalida")


@dataclass(frozen=True)
class DecisionVerificacion:
    id: str
    organizacion_id: str
    administrador_id: str
    motivo: str
    ocurrida_en: datetime
    estado_anterior: str
    estado_nuevo: str
    version_organizacion: int
    evidencia_ids: tuple[str, ...]
    tipo_evento: str


def _administrador(usuario: Usuario) -> None:
    if usuario.estado != "Activo" or not usuario.administrador_global:
        raise NoAutorizado("administrador_requerido")


@dataclass(frozen=True)
class Organizacion:
    id: str
    nombre: str
    perfil: PerfilOrganizacion
    estado: str = "Pendiente"
    version: int = 1
    evidencias: tuple[Evidencia, ...] = ()
    membresias: tuple[Membresia, ...] = ()
    datos: DatosOrganizacion | None = None
    solicitante_id: str | None = None

    def tiene_conflicto(self, usuario_id: str) -> bool:
        return self.solicitante_id == usuario_id or any(
            m.usuario_id == usuario_id for m in self.membresias
        )

    def asignar_representante(self, admin, usuario, version, evidencia_ids, motivo):
        _administrador(admin)
        if admin.id == usuario.id or self.tiene_conflicto(admin.id):
            raise NoAutorizado("conflicto_interes")
        self._version(version)
        if self.estado not in {"Pendiente", "Verificada"}:
            raise Conflicto("estado_organizacion_incompatible")
        if usuario.estado != "Activo" or not motivo.strip():
            raise DatosInvalidos("alta_representante_invalida")
        if any(m.usuario_id == usuario.id for m in self.membresias):
            raise Conflicto("membresia_existente")
        evidencias = [e for e in self.evidencias if e.id in evidencia_ids]
        miembros = {m.usuario_id for m in self.membresias}
        if (
            len(evidencia_ids) != 2
            or len(set(evidencia_ids)) != 2
            or {e.criterio for e in evidencias} != {Criterio.IDENTIDAD, Criterio.REPRESENTACION}
            or any(
                e.resultado != "Aceptada"
                or not e.revisada_por
                or e.revisada_por == usuario.id
                or e.revisada_por in miembros
                or (
                    e.criterio is Criterio.REPRESENTACION
                    and e.usuario_representado_id != usuario.id
                )
                for e in evidencias
            )
        ):
            raise DatosInvalidos("evidencia_incompleta")
        return replace(
            self,
            version=version + 1,
            membresias=(*self.membresias, Membresia(usuario.id, self.perfil.value, True)),
        )

    def __post_init__(self):
        if (
            not self.id.strip()
            or not self.nombre.strip()
            or not isinstance(self.perfil, PerfilOrganizacion)
            or self.estado not in {"Pendiente", "Verificada", "Rechazada", "Suspendida"}
            or self.version < 1
            or len({e.id for e in self.evidencias}) != len(self.evidencias)
        ):
            raise DatosInvalidos("organizacion_invalida")

    def _version(self, esperada: int) -> None:
        if self.version != esperada:
            raise Conflicto("version_organizacion_desactualizada")

    def _evidencias_aceptadas(self, ids: tuple[str, ...]) -> None:
        seleccionadas = [e for e in self.evidencias if e.id in ids and e.resultado == "Aceptada"]
        requeridos = (
            {Criterio.ESAL, Criterio.OBJETO_SOCIAL, Criterio.LOGISTICA}
            if self.perfil is PerfilOrganizacion.RECEPTORA
            else {Criterio.IDENTIDAD, Criterio.REPRESENTACION}
        )
        cubiertos = {e.criterio for e in seleccionadas}
        if not requeridos <= cubiertos:
            raise DatosInvalidos("evidencia_incompleta")
        if self.perfil is PerfilOrganizacion.DONANTE:
            representantes = {m.usuario_id for m in self.membresias if m.activa}
            if not any(
                e.criterio is Criterio.REPRESENTACION
                and e.usuario_representado_id in representantes
                for e in seleccionadas
            ):
                raise DatosInvalidos("evidencia_incompleta")

    def _transicion(self, administrador, nuevo_estado, motivo, momento, decision_id, ids, evento):
        if not motivo.strip():
            raise DatosInvalidos("motivo_requerido")
        if not decision_id.strip() or momento.tzinfo is None or momento.utcoffset() is None:
            raise DatosInvalidos("decision_invalida")
        nueva = replace(self, estado=nuevo_estado, version=self.version + 1)
        decision = DecisionVerificacion(
            decision_id,
            self.id,
            administrador.id,
            motivo.strip(),
            momento.astimezone(UTC),
            self.estado,
            nuevo_estado,
            nueva.version,
            ids,
            evento,
        )
        return nueva, decision

    def decidir(
        self,
        administrador: Usuario,
        aprobar: bool,
        motivo: str,
        version_esperada: int,
        evidencia_ids: tuple[str, ...],
        momento: datetime,
        decision_id: str,
    ) -> tuple["Organizacion", DecisionVerificacion]:
        _administrador(administrador)
        if type(aprobar) is not bool:
            raise DatosInvalidos("decision_invalida")
        if self.tiene_conflicto(administrador.id):
            raise NoAutorizado("conflicto_interes")
        self._version(version_esperada)
        if self.estado != "Pendiente":
            raise Conflicto("estado_organizacion_incompatible")
        if not motivo.strip():
            raise DatosInvalidos("motivo_requerido")
        if len(set(evidencia_ids)) != len(evidencia_ids) or not set(evidencia_ids) <= {
            e.id for e in self.evidencias
        }:
            raise DatosInvalidos("referencia_evidencia_invalida")
        if aprobar:
            self._evidencias_aceptadas(evidencia_ids)
        return self._transicion(
            administrador,
            "Verificada" if aprobar else "Rechazada",
            motivo,
            momento,
            decision_id,
            evidencia_ids,
            "OrganizacionVerificada" if aprobar else "OrganizacionRechazada",
        )

    def reenviar(self, version_esperada: int) -> "Organizacion":
        self._version(version_esperada)
        if self.estado != "Rechazada":
            raise Conflicto("estado_organizacion_incompatible")
        return replace(self, estado="Pendiente", version=self.version + 1)

    def suspender(
        self,
        administrador: Usuario,
        motivo: str,
        version_esperada: int,
        momento: datetime,
        decision_id: str,
    ) -> tuple["Organizacion", DecisionVerificacion]:
        _administrador(administrador)
        self._version(version_esperada)
        if self.estado != "Verificada":
            raise Conflicto("estado_organizacion_incompatible")
        return self._transicion(
            administrador, "Suspendida", motivo, momento, decision_id, (), "OrganizacionSuspendida"
        )
