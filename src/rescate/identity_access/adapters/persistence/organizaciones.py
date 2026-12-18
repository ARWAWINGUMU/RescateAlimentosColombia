from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from rescate.identity_access.domain.organizaciones import (
    Criterio,
    DatosOrganizacion,
    Evidencia,
    Membresia,
    Organizacion,
    PerfilOrganizacion,
    ResumenOrganizacion,
    ResumenRevision,
)
from rescate.shared.errores import Conflicto


def _parametros(org):
    return {
        "id": org.id,
        "nombre": org.nombre,
        "perfil": org.perfil.value,
        "identificacion_tipo": org.datos.identificacion_tipo,
        "identificacion_valor": org.datos.identificacion_valor,
        "municipio": org.datos.municipio,
        "contacto": org.datos.contacto,
        "estado": org.estado,
        "version": org.version,
        "solicitante_id": org.solicitante_id,
    }


class RepositorioOrganizacionesSql:
    def listar_revision(self, uow, pagina, busqueda, estado, orden):
        parametros = {"desplazamiento": pagina * 50, "busqueda": busqueda, "estado": estado}
        filtro = (
            " WHERE strpos(lower(o.nombre), lower(:busqueda)) > 0 "
            "AND (CAST(:estado AS text) IS NULL OR o.estado = :estado) "
        )
        total = uow.conexion.execute(
            text("SELECT count(*) FROM iam.organizaciones o" + filtro), parametros
        ).scalar_one()
        # Dos órdenes SQL constantes: nunca se interpola el valor recibido del navegador.
        orden_sql = (
            " ORDER BY fecha_solicitud DESC NULLS LAST, o.id"
            if orden == "recientes"
            else " ORDER BY fecha_solicitud ASC NULLS LAST, o.id"
        )
        filas = uow.conexion.execute(
            text(
                "SELECT o.id, o.nombre, o.perfil, o.estado, "
                "(SELECT min(m.ocurrido_en) FROM iam.movimientos_organizacion m "
                "WHERE m.organizacion_id = o.id AND m.tipo = 'SolicitudCreada') "
                "AS fecha_solicitud FROM iam.organizaciones o"
                + filtro
                + orden_sql
                + " LIMIT 50 OFFSET :desplazamiento"
            ),
            parametros,
        ).mappings()
        return [
            ResumenRevision(
                str(f["id"]),
                f["nombre"],
                PerfilOrganizacion(f["perfil"]),
                f["estado"],
                f["fecha_solicitud"],
            )
            for f in filas
        ], total

    def listar_solicitudes_propias(self, uow, usuario_id):
        filas = uow.conexion.execute(
            text(
                "SELECT id, nombre, perfil, estado FROM iam.organizaciones "
                "WHERE solicitante_id = :usuario ORDER BY lower(nombre), id"
            ),
            {"usuario": usuario_id},
        ).mappings()
        return [
            ResumenOrganizacion(
                str(f["id"]), f["nombre"], PerfilOrganizacion(f["perfil"]), f["estado"]
            )
            for f in filas
        ]

    def ultimo_motivo(self, uow, organizacion_id):
        return uow.conexion.execute(
            text(
                "SELECT motivo FROM iam.decisiones WHERE organizacion_id = :id "
                "ORDER BY ocurrida_en DESC, id DESC LIMIT 1"
            ),
            {"id": organizacion_id},
        ).scalar_one_or_none()

    def listar_propias(self, uow, usuario_id):
        filas = uow.conexion.execute(
            text(
                "SELECT o.id, o.nombre, o.perfil, o.estado FROM iam.organizaciones o "
                "WHERE EXISTS (SELECT 1 FROM iam.membresias m "
                "WHERE m.organizacion_id = o.id AND m.usuario_id = :usuario "
                "AND m.activa = true AND m.rol = o.perfil) "
                "ORDER BY lower(o.nombre), o.id"
            ),
            {"usuario": usuario_id},
        ).mappings()
        return [
            ResumenOrganizacion(
                str(f["id"]), f["nombre"], PerfilOrganizacion(f["perfil"]), f["estado"]
            )
            for f in filas
        ]

    def registrar_alta(self, uow, datos):
        uow.conexion.execute(
            text(
                "INSERT INTO iam.membresias (usuario_id,organizacion_id,rol,activa) "
                "VALUES (:usuario_id,:organizacion_id,:rol,true)"
            ),
            datos,
        )
        uow.conexion.execute(
            text(
                "INSERT INTO iam.altas_representantes "
                "(id,organizacion_id,usuario_id,administrador_id,motivo,"
                "evidencia_identidad_id,evidencia_representacion_id,version,ocurrido_en) "
                "VALUES (:id,:organizacion_id,:usuario_id,:administrador_id,:motivo,"
                ":evidencia_identidad_id,:evidencia_representacion_id,:version,:ocurrido_en)"
            ),
            datos,
        )

    def crear(self, uow, org):
        try:
            uow.conexion.execute(
                text(
                    "INSERT INTO iam.organizaciones "
                    "(id,nombre,perfil,identificacion_tipo,identificacion_valor,"
                    "municipio,contacto,estado,version,solicitante_id) "
                    "VALUES (:id,:nombre,:perfil,:identificacion_tipo,:identificacion_valor,"
                    ":municipio,:contacto,:estado,:version,:solicitante_id)"
                ),
                _parametros(org),
            )
        except IntegrityError as error:
            if (
                getattr(getattr(error.orig, "diag", None), "constraint_name", None)
                == "iam_organizaciones_identificacion_uq"
            ):
                raise Conflicto("identificacion_duplicada") from error
            raise

    def obtener(self, uow, id):
        fila = (
            uow.conexion.execute(
                text("SELECT * FROM iam.organizaciones WHERE id = :id FOR UPDATE"), {"id": id}
            )
            .mappings()
            .first()
        )
        if fila is None:
            return None
        membresias = (
            uow.conexion.execute(
                text("SELECT * FROM iam.membresias WHERE organizacion_id = :id"), {"id": id}
            )
            .mappings()
            .all()
        )
        evidencias = (
            uow.conexion.execute(
                text("SELECT * FROM iam.evidencias WHERE organizacion_id = :id ORDER BY id"),
                {"id": id},
            )
            .mappings()
            .all()
        )
        return Organizacion(
            str(fila["id"]),
            fila["nombre"],
            PerfilOrganizacion(fila["perfil"]),
            estado=fila["estado"],
            version=fila["version"],
            solicitante_id=str(fila["solicitante_id"]) if fila["solicitante_id"] else None,
            datos=DatosOrganizacion(
                fila["identificacion_tipo"],
                fila["identificacion_valor"],
                fila["municipio"],
                fila["contacto"],
            ),
            membresias=tuple(
                Membresia(str(m["usuario_id"]), m["rol"], m["activa"]) for m in membresias
            ),
            evidencias=tuple(
                Evidencia(
                    str(e["id"]),
                    Criterio(e["criterio"]),
                    e["referencia"],
                    e["tipo"],
                    e["emisor"],
                    e["fecha_emision"],
                    e["resultado"],
                    str(e["usuario_representado_id"]) if e["usuario_representado_id"] else None,
                    e["vigencia"],
                    str(e["revisada_por"]) if e["revisada_por"] else None,
                )
                for e in evidencias
            ),
        )

    def guardar(self, uow, org, version):
        resultado = uow.conexion.execute(
            text(
                "UPDATE iam.organizaciones SET nombre=:nombre, "
                "municipio=:municipio, contacto=:contacto, estado=:estado, version=:version "
                "WHERE id=:id AND version=:anterior"
            ),
            _parametros(org) | {"anterior": version},
        )
        if resultado.rowcount != 1:
            raise Conflicto("version_organizacion_desactualizada")
        existentes = {
            str(id)
            for id in uow.conexion.execute(
                text("SELECT id FROM iam.evidencias WHERE organizacion_id = :id"), {"id": org.id}
            ).scalars()
        }
        for evidencia in org.evidencias:
            if evidencia.id in existentes:
                continue  # La evidencia histórica no se sobrescribe.
            uow.conexion.execute(
                text(
                    "INSERT INTO iam.evidencias "
                    "(id,organizacion_id,criterio,referencia,tipo,emisor,fecha_emision,"
                    "resultado,usuario_representado_id,vigencia,revisada_por) "
                    "VALUES (:id,:org,:criterio,:ref,:tipo,:emisor,:fecha,:resultado,"
                    ":usuario,:vigencia,:revisada)"
                ),
                {
                    "id": evidencia.id,
                    "org": org.id,
                    "criterio": evidencia.criterio.value,
                    "ref": evidencia.referencia,
                    "tipo": evidencia.tipo,
                    "emisor": evidencia.emisor,
                    "fecha": evidencia.fecha_emision,
                    "resultado": evidencia.resultado,
                    "usuario": evidencia.usuario_representado_id,
                    "vigencia": evidencia.vigencia,
                    "revisada": evidencia.revisada_por,
                },
            )

    def guardar_decision(self, uow, d):
        uow.conexion.execute(
            text(
                "INSERT INTO iam.decisiones "
                "(id,organizacion_id,administrador_id,motivo,ocurrida_en,estado_anterior,"
                "estado_nuevo,version_organizacion,tipo_evento) "
                "VALUES (:id,:org,:admin,:motivo,:momento,:anterior,:nuevo,:version,:tipo)"
            ),
            {
                "id": d.id,
                "org": d.organizacion_id,
                "admin": d.administrador_id,
                "motivo": d.motivo,
                "momento": d.ocurrida_en,
                "anterior": d.estado_anterior,
                "nuevo": d.estado_nuevo,
                "version": d.version_organizacion,
                "tipo": d.tipo_evento,
            },
        )
        for id in d.evidencia_ids:
            uow.conexion.execute(
                text(
                    "INSERT INTO iam.decisiones_evidencias (decision_id,evidencia_id) "
                    "VALUES (:decision,:evidencia)"
                ),
                {"decision": d.id, "evidencia": id},
            )

    def movimiento(self, uow, datos):
        uow.conexion.execute(
            text(
                "INSERT INTO iam.movimientos_organizacion "
                "(id,organizacion_id,usuario_id,tipo,estado_anterior,estado_nuevo,"
                "version,ocurrido_en) "
                "VALUES (:id,:organizacion_id,:usuario_id,:tipo,:estado_anterior,"
                ":estado_nuevo,:version,:ocurrido_en)"
            ),
            datos,
        )
