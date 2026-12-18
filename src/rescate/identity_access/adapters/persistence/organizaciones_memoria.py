from rescate.identity_access.domain.organizaciones import ResumenOrganizacion, ResumenRevision
from rescate.shared.errores import Conflicto


class RepositorioOrganizacionesMemoria:
    def __init__(self):
        self.organizaciones = {}
        self.decisiones = {}
        self.movimientos = []
        self.altas = []

    def listar_solicitudes_propias(self, uow, usuario_id):
        propias = [
            ResumenOrganizacion(o.id, o.nombre, o.perfil, o.estado)
            for o in self.organizaciones.values()
            if o.solicitante_id == usuario_id
        ]
        return sorted(propias, key=lambda o: (o.nombre.lower(), o.id))

    def ultimo_motivo(self, uow, organizacion_id):
        decisiones = [d for d in self.decisiones.values() if d.organizacion_id == organizacion_id]
        ultima = max(decisiones, key=lambda d: (d.ocurrida_en, d.id), default=None)
        return ultima.motivo if ultima else None

    def listar_revision(self, uow, pagina, busqueda, estado, orden):
        fechas = {}
        for movimiento in self.movimientos:
            if movimiento["tipo"] == "SolicitudCreada":
                id = movimiento["organizacion_id"]
                fecha = movimiento["ocurrido_en"]
                if id not in fechas or fecha < fechas[id]:
                    fechas[id] = fecha
        todas = [
            ResumenRevision(o.id, o.nombre, o.perfil, o.estado, fechas.get(o.id))
            for o in self.organizaciones.values()
            if busqueda.lower() in o.nombre.lower() and (estado is None or o.estado == estado)
        ]
        todas.sort(key=lambda o: o.id)
        con_fecha = [o for o in todas if o.fecha_solicitud is not None]
        con_fecha.sort(key=lambda o: o.fecha_solicitud, reverse=orden == "recientes")
        ordenadas = con_fecha + [o for o in todas if o.fecha_solicitud is None]
        return ordenadas[pagina * 50 : (pagina + 1) * 50], len(todas)

    def listar_propias(self, uow, usuario_id):
        propias = [
            ResumenOrganizacion(o.id, o.nombre, o.perfil, o.estado)
            for o in self.organizaciones.values()
            if any(
                m.usuario_id == usuario_id and m.activa and m.rol == o.perfil.value
                for m in o.membresias
            )
        ]
        return sorted(propias, key=lambda o: (o.nombre.lower(), o.id))

    def registrar_alta(self, uow, datos):
        self.altas.append(datos)
        uow.al_revertir(lambda: self.altas.remove(datos))

    def crear(self, uow, org):
        if any(
            o.datos.identificacion_tipo == org.datos.identificacion_tipo
            and o.datos.identificacion_valor == org.datos.identificacion_valor
            for o in self.organizaciones.values()
        ):
            raise Conflicto("identificacion_duplicada")
        self.organizaciones[org.id] = org
        uow.al_revertir(lambda: self.organizaciones.pop(org.id, None))

    def obtener(self, uow, id):
        return self.organizaciones.get(id)

    def guardar(self, uow, org, version):
        anterior = self.organizaciones[org.id]
        if anterior.version != version:
            raise Conflicto("version_organizacion_desactualizada")
        self.organizaciones[org.id] = org
        uow.al_revertir(lambda: self.organizaciones.__setitem__(org.id, anterior))

    def guardar_decision(self, uow, decision):
        self.decisiones[decision.id] = decision
        uow.al_revertir(lambda: self.decisiones.pop(decision.id, None))

    def movimiento(self, uow, datos):
        self.movimientos.append(datos)
        uow.al_revertir(lambda: self.movimientos.remove(datos))
