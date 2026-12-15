"""Repositorios de DON sobre PostgreSQL, en la transacción de la unidad de trabajo
(`uow.conexion`). Tablas del esquema `don` (migración 001_don.sql).

Bloqueos (research R2): primero `pg_advisory_xact_lock` por (reserva, clave) y luego la
fila del lote con `FOR UPDATE`; liberar y consumir bloquean la asignación y después el
lote. El orden es siempre el mismo, así que no hay interbloqueos.
"""

from datetime import datetime

from sqlalchemy import text

from rescate.donations_inventory.application.puertos import (
    FiltroCatalogo,
    LoteEnCatalogo,
    Repositorios,
)
from rescate.donations_inventory.domain.aviso import Aviso
from rescate.donations_inventory.domain.donacion import (
    Donacion,
    PuntoRecogida,
    SolicitudPublicacion,
)
from rescate.donations_inventory.domain.lote import (
    Asignacion,
    Declaracion,
    EstadoAsignacion,
    EstadoLote,
    Lote,
    VentanaRecogida,
)
from rescate.shared.contratos.unidad_de_trabajo import UnidadDeTrabajo

_LEER_LOTE = text(
    """SELECT
        id, donacion_id, donante_id, municipio, alimento, categoria, cantidad_total, unidad,
        peso_unitario_kg, fecha_limite, tipo_fecha, limite_utc, plazo_aprovechamiento,
        ventana_inicio, ventana_fin, conservacion, declaracion_por, declaracion_en,
        comprometida, consumida, no_aprovechada, faltante, estado, motivos, alertado,
        recordado, creado_en, publicado_en
    FROM don.lote WHERE id = :id"""
)
_BLOQUEAR_LOTE = text(
    """SELECT
        id, donacion_id, donante_id, municipio, alimento, categoria, cantidad_total, unidad,
        peso_unitario_kg, fecha_limite, tipo_fecha, limite_utc, plazo_aprovechamiento,
        ventana_inicio, ventana_fin, conservacion, declaracion_por, declaracion_en,
        comprometida, consumida, no_aprovechada, faltante, estado, motivos, alertado,
        recordado, creado_en, publicado_en
    FROM don.lote WHERE id = :id FOR UPDATE"""
)
_LOTES_DEL_DONANTE = text(
    """SELECT
        id, donacion_id, donante_id, municipio, alimento, categoria, cantidad_total, unidad,
        peso_unitario_kg, fecha_limite, tipo_fecha, limite_utc, plazo_aprovechamiento,
        ventana_inicio, ventana_fin, conservacion, declaracion_por, declaracion_en,
        comprometida, consumida, no_aprovechada, faltante, estado, motivos, alertado,
        recordado, creado_en, publicado_en
    FROM don.lote WHERE donante_id = :donante
    ORDER BY creado_en DESC, id DESC LIMIT :limite OFFSET :desplazamiento"""
)
_CONTAR_LOTES_DEL_DONANTE = text("SELECT count(*) FROM don.lote WHERE donante_id = :donante")
# Elegible a :ahora (FR-005) con disponible > 0; el estado Publicado usa el índice parcial
# lote_catalogo. Los filtros nulos no restringen.
_CATALOGO = text(
    """SELECT c.*, d.direccion FROM (
        SELECT
            id, donacion_id, donante_id, municipio, alimento, categoria, cantidad_total, unidad,
            peso_unitario_kg, fecha_limite, tipo_fecha, limite_utc, plazo_aprovechamiento,
            ventana_inicio, ventana_fin, conservacion, declaracion_por, declaracion_en,
            comprometida, consumida, no_aprovechada, faltante, estado, motivos, alertado,
            recordado, creado_en, publicado_en
        FROM don.lote WHERE
            estado = 'Publicado' AND plazo_aprovechamiento > :ahora AND limite_utc > :ahora
            AND disponible > 0
            AND (CAST(:municipio AS text) IS NULL OR municipio = :municipio)
            AND (CAST(:categoria AS text) IS NULL OR categoria = :categoria)
            AND (CAST(:minimo AS numeric) IS NULL OR disponible >= :minimo)
        ORDER BY limite_utc, id LIMIT :limite OFFSET :desplazamiento
    ) AS c
    JOIN don.donacion AS d ON d.id = c.donacion_id
    ORDER BY c.limite_utc, c.id"""
)
_CONTAR_CATALOGO = text(
    """SELECT count(*) FROM don.lote WHERE
        estado = 'Publicado' AND plazo_aprovechamiento > :ahora AND limite_utc > :ahora
        AND disponible > 0
        AND (CAST(:municipio AS text) IS NULL OR municipio = :municipio)
        AND (CAST(:categoria AS text) IS NULL OR categoria = :categoria)
        AND (CAST(:minimo AS numeric) IS NULL OR disponible >= :minimo)"""
)
_GUARDAR_LOTE = text(
    """
    INSERT INTO don.lote (
        id, donacion_id, donante_id, municipio, alimento, categoria, cantidad_total, unidad,
        peso_unitario_kg, fecha_limite, tipo_fecha, limite_utc, plazo_aprovechamiento,
        ventana_inicio, ventana_fin, conservacion, declaracion_por, declaracion_en,
        comprometida, consumida, no_aprovechada, faltante, estado, motivos, alertado,
        recordado, creado_en, publicado_en
    ) VALUES (
        :id, :donacion_id, :donante_id, :municipio, :alimento, :categoria, :cantidad_total,
        :unidad, :peso_unitario_kg, :fecha_limite, :tipo_fecha, :limite_utc,
        :plazo_aprovechamiento, :ventana_inicio, :ventana_fin, :conservacion,
        :declaracion_por, :declaracion_en, :comprometida, :consumida, :no_aprovechada,
        :faltante, :estado, :motivos, :alertado, :recordado, :creado_en, :publicado_en
    )
    ON CONFLICT (id) DO UPDATE SET
        comprometida = EXCLUDED.comprometida,
        consumida = EXCLUDED.consumida,
        no_aprovechada = EXCLUDED.no_aprovechada,
        faltante = EXCLUDED.faltante,
        estado = EXCLUDED.estado,
        alertado = EXCLUDED.alertado,
        recordado = EXCLUDED.recordado
    """
)

_ASIGNACION_POR_CLAVE = text(
    """SELECT
        id, lote_id, reserva_id, clave_idempotencia, cantidad, estado, creada_en,
        cantidad_entregada, cantidad_faltante, volvio_al_disponible, cerrada_en
    FROM don.asignacion WHERE reserva_id = :reserva AND clave_idempotencia = :clave"""
)
_BLOQUEAR_ASIGNACION = text(
    """SELECT
        id, lote_id, reserva_id, clave_idempotencia, cantidad, estado, creada_en,
        cantidad_entregada, cantidad_faltante, volvio_al_disponible, cerrada_en
    FROM don.asignacion WHERE id = :id FOR UPDATE"""
)
_GUARDAR_ASIGNACION = text(
    """
    INSERT INTO don.asignacion (
        id, lote_id, reserva_id, clave_idempotencia, cantidad, estado, creada_en,
        cantidad_entregada, cantidad_faltante, volvio_al_disponible, cerrada_en
    ) VALUES (
        :id, :lote_id, :reserva_id, :clave_idempotencia, :cantidad, :estado, :creada_en,
        :cantidad_entregada, :cantidad_faltante, :volvio_al_disponible, :cerrada_en
    )
    ON CONFLICT (id) DO UPDATE SET
        estado = EXCLUDED.estado,
        cantidad_entregada = EXCLUDED.cantidad_entregada,
        cantidad_faltante = EXCLUDED.cantidad_faltante,
        volvio_al_disponible = EXCLUDED.volvio_al_disponible,
        cerrada_en = EXCLUDED.cerrada_en
    """
)
_CANDADO = text("SELECT pg_advisory_xact_lock(hashtextextended(:llave, 0))")

_LEER_DONACION = text(
    """SELECT id, donante_id, direccion, municipio, lotes, creada_en, publicada_en
       FROM don.donacion WHERE id = :id"""
)
_GUARDAR_DONACION = text(
    """
    INSERT INTO don.donacion (id, donante_id, direccion, municipio, lotes, creada_en, publicada_en)
    VALUES (:id, :donante_id, :direccion, :municipio, :lotes, :creada_en, :publicada_en)
    ON CONFLICT (id) DO UPDATE SET publicada_en = EXCLUDED.publicada_en
    """
)
_AGREGAR_AVISO = text(
    """
    INSERT INTO don.aviso (
        id, lote_id, donante_id, tipo, fecha_limite, tipo_fecha, disponible, creado_en
    ) VALUES (
        :id, :lote_id, :donante_id, :tipo, :fecha_limite, :tipo_fecha, :disponible, :creado_en
    )
    ON CONFLICT ON CONSTRAINT aviso_uno_por_lote_y_tipo DO NOTHING
    """
)
_AVISOS = text(
    """SELECT id, lote_id, donante_id, tipo, fecha_limite, tipo_fecha, disponible, creado_en
       FROM don.aviso
       WHERE CAST(:donante AS text) IS NULL OR donante_id = :donante
       ORDER BY creado_en DESC, id DESC LIMIT :limite OFFSET :desplazamiento"""
)
_CONTAR_AVISOS = text(
    """SELECT count(*) FROM don.aviso
       WHERE CAST(:donante AS text) IS NULL OR donante_id = :donante"""
)
_LEER_SOLICITUD = text(
    """SELECT organizacion_id, clave, huella, donacion_id, creada_en
       FROM don.solicitud_publicacion WHERE organizacion_id = :organizacion AND clave = :clave"""
)
_GUARDAR_SOLICITUD = text(
    """
    INSERT INTO don.solicitud_publicacion (organizacion_id, clave, huella, donacion_id, creada_en)
    VALUES (:organizacion_id, :clave, :huella, :donacion_id, :creada_en)
    """
)


def _lote(fila) -> Lote:
    declaracion = (
        Declaracion(fila.declaracion_por, fila.declaracion_en)
        if fila.declaracion_por is not None
        else None
    )
    return Lote(
        id=fila.id,
        donacion_id=fila.donacion_id,
        donante_id=fila.donante_id,
        municipio=fila.municipio,
        alimento=fila.alimento,
        categoria=fila.categoria,
        cantidad_total=fila.cantidad_total,
        unidad=fila.unidad,
        peso_unitario_kg=fila.peso_unitario_kg,
        fecha_limite=fila.fecha_limite,
        tipo_fecha=fila.tipo_fecha,
        limite_utc=fila.limite_utc,
        plazo_aprovechamiento=fila.plazo_aprovechamiento,
        ventana=VentanaRecogida(fila.ventana_inicio, fila.ventana_fin),
        conservacion=fila.conservacion,
        declaracion=declaracion,
        estado=EstadoLote(fila.estado),
        creado_en=fila.creado_en,
        publicado_en=fila.publicado_en,
        motivos=tuple(fila.motivos),
        comprometida=fila.comprometida,
        consumida=fila.consumida,
        no_aprovechada=fila.no_aprovechada,
        faltante=fila.faltante,
        alertado=fila.alertado,
        recordado=fila.recordado,
    )


def _parametros_lote(lote: Lote) -> dict:
    return {
        "id": lote.id,
        "donacion_id": lote.donacion_id,
        "donante_id": lote.donante_id,
        "municipio": lote.municipio,
        "alimento": lote.alimento,
        "categoria": lote.categoria,
        "cantidad_total": lote.cantidad_total,
        "unidad": lote.unidad,
        "peso_unitario_kg": lote.peso_unitario_kg,
        "fecha_limite": lote.fecha_limite,
        "tipo_fecha": lote.tipo_fecha,
        "limite_utc": lote.limite_utc,
        "plazo_aprovechamiento": lote.plazo_aprovechamiento,
        "ventana_inicio": lote.ventana.inicio,
        "ventana_fin": lote.ventana.fin,
        "conservacion": lote.conservacion,
        "declaracion_por": lote.declaracion.aceptada_por if lote.declaracion else None,
        "declaracion_en": lote.declaracion.aceptada_en if lote.declaracion else None,
        "comprometida": lote.comprometida,
        "consumida": lote.consumida,
        "no_aprovechada": lote.no_aprovechada,
        "faltante": lote.faltante,
        "estado": lote.estado.value,
        "motivos": list(lote.motivos),
        "alertado": lote.alertado,
        "recordado": lote.recordado,
        "creado_en": lote.creado_en,
        "publicado_en": lote.publicado_en,
    }


def _asignacion(fila) -> Asignacion:
    return Asignacion(
        id=fila.id,
        lote_id=fila.lote_id,
        reserva_id=fila.reserva_id,
        clave_idempotencia=fila.clave_idempotencia,
        cantidad=fila.cantidad,
        estado=EstadoAsignacion(fila.estado),
        creada_en=fila.creada_en,
        cantidad_entregada=fila.cantidad_entregada,
        cantidad_faltante=fila.cantidad_faltante,
        volvio_al_disponible=fila.volvio_al_disponible,
        cerrada_en=fila.cerrada_en,
    )


class RepositorioLotesSql:
    def obtener(self, uow: UnidadDeTrabajo, lote_id: str) -> Lote | None:
        fila = uow.conexion.execute(_LEER_LOTE, {"id": lote_id}).one_or_none()
        return None if fila is None else _lote(fila)

    def obtener_para_actualizar(self, uow: UnidadDeTrabajo, lote_id: str) -> Lote | None:
        fila = uow.conexion.execute(_BLOQUEAR_LOTE, {"id": lote_id}).one_or_none()
        return None if fila is None else _lote(fila)

    def guardar(self, uow: UnidadDeTrabajo, lote: Lote) -> None:
        uow.conexion.execute(_GUARDAR_LOTE, _parametros_lote(lote))

    def listar_por_donante(
        self, uow: UnidadDeTrabajo, donante_id: str, desplazamiento: int, limite: int
    ) -> tuple[list[Lote], int]:
        filas = uow.conexion.execute(
            _LOTES_DEL_DONANTE,
            {"donante": donante_id, "limite": limite, "desplazamiento": desplazamiento},
        ).all()
        total = uow.conexion.execute(
            _CONTAR_LOTES_DEL_DONANTE, {"donante": donante_id}
        ).scalar_one()
        return [_lote(fila) for fila in filas], total

    def listar_catalogo(
        self,
        uow: UnidadDeTrabajo,
        ahora: datetime,
        filtro: FiltroCatalogo,
        desplazamiento: int,
        limite: int,
    ) -> tuple[list[LoteEnCatalogo], int]:
        condicion = {
            "ahora": ahora,
            "municipio": filtro.municipio,
            "categoria": filtro.categoria,
            "minimo": filtro.disponible_minimo,
        }
        filas = uow.conexion.execute(
            _CATALOGO, {**condicion, "limite": limite, "desplazamiento": desplazamiento}
        ).all()
        total = uow.conexion.execute(_CONTAR_CATALOGO, condicion).scalar_one()
        return [LoteEnCatalogo(_lote(fila), fila.direccion) for fila in filas], total

    def bloquear_clave(self, uow: UnidadDeTrabajo, reserva_id: str, clave: str) -> None:
        uow.conexion.execute(_CANDADO, {"llave": "don:" + reserva_id + ":" + clave})

    def buscar_asignacion_por_clave(
        self, uow: UnidadDeTrabajo, reserva_id: str, clave: str
    ) -> Asignacion | None:
        fila = uow.conexion.execute(
            _ASIGNACION_POR_CLAVE, {"reserva": reserva_id, "clave": clave}
        ).one_or_none()
        return None if fila is None else _asignacion(fila)

    def obtener_asignacion_para_actualizar(
        self, uow: UnidadDeTrabajo, asignacion_id: str
    ) -> Asignacion | None:
        fila = uow.conexion.execute(_BLOQUEAR_ASIGNACION, {"id": asignacion_id}).one_or_none()
        return None if fila is None else _asignacion(fila)

    def guardar_asignacion(self, uow: UnidadDeTrabajo, asignacion: Asignacion) -> None:
        uow.conexion.execute(
            _GUARDAR_ASIGNACION,
            {
                "id": asignacion.id,
                "lote_id": asignacion.lote_id,
                "reserva_id": asignacion.reserva_id,
                "clave_idempotencia": asignacion.clave_idempotencia,
                "cantidad": asignacion.cantidad,
                "estado": asignacion.estado.value,
                "creada_en": asignacion.creada_en,
                "cantidad_entregada": asignacion.cantidad_entregada,
                "cantidad_faltante": asignacion.cantidad_faltante,
                "volvio_al_disponible": asignacion.volvio_al_disponible,
                "cerrada_en": asignacion.cerrada_en,
            },
        )


class RepositorioDonacionesSql:
    def obtener(self, uow: UnidadDeTrabajo, donacion_id: str) -> Donacion | None:
        fila = uow.conexion.execute(_LEER_DONACION, {"id": donacion_id}).one_or_none()
        if fila is None:
            return None
        return Donacion(
            fila.id,
            fila.donante_id,
            PuntoRecogida(fila.direccion, fila.municipio),
            tuple(fila.lotes),
            fila.creada_en,
            fila.publicada_en,
        )

    def guardar(self, uow: UnidadDeTrabajo, donacion: Donacion) -> None:
        uow.conexion.execute(
            _GUARDAR_DONACION,
            {
                "id": donacion.id,
                "donante_id": donacion.donante_id,
                "direccion": donacion.punto_recogida.direccion,
                "municipio": donacion.punto_recogida.municipio,
                "lotes": list(donacion.lotes),
                "creada_en": donacion.creada_en,
                "publicada_en": donacion.publicada_en,
            },
        )


class RepositorioSolicitudesSql:
    def bloquear(self, uow: UnidadDeTrabajo, organizacion_id: str, clave: str) -> None:
        uow.conexion.execute(_CANDADO, {"llave": "don:pub:" + organizacion_id + ":" + clave})

    def obtener(
        self, uow: UnidadDeTrabajo, organizacion_id: str, clave: str
    ) -> SolicitudPublicacion | None:
        fila = uow.conexion.execute(
            _LEER_SOLICITUD, {"organizacion": organizacion_id, "clave": clave}
        ).one_or_none()
        if fila is None:
            return None
        return SolicitudPublicacion(
            fila.organizacion_id, fila.clave, fila.huella, fila.donacion_id, fila.creada_en
        )

    def guardar(self, uow: UnidadDeTrabajo, solicitud: SolicitudPublicacion) -> None:
        uow.conexion.execute(
            _GUARDAR_SOLICITUD,
            {
                "organizacion_id": solicitud.organizacion_id,
                "clave": solicitud.clave,
                "huella": solicitud.huella,
                "donacion_id": solicitud.donacion_id,
                "creada_en": solicitud.creada_en,
            },
        )


class RepositorioAvisosSql:
    def agregar(self, uow: UnidadDeTrabajo, aviso: Aviso) -> bool:
        resultado = uow.conexion.execute(
            _AGREGAR_AVISO,
            {
                "id": aviso.id,
                "lote_id": aviso.lote_id,
                "donante_id": aviso.donante_id,
                "tipo": aviso.tipo,
                "fecha_limite": aviso.fecha_limite,
                "tipo_fecha": aviso.tipo_fecha,
                "disponible": aviso.disponible,
                "creado_en": aviso.creado_en,
            },
        )
        return resultado.rowcount == 1

    def listar(
        self, uow: UnidadDeTrabajo, donante_id: str | None, desplazamiento: int, limite: int
    ) -> tuple[list[Aviso], int]:
        filas = uow.conexion.execute(
            _AVISOS,
            {"donante": donante_id, "limite": limite, "desplazamiento": desplazamiento},
        ).all()
        total = uow.conexion.execute(_CONTAR_AVISOS, {"donante": donante_id}).scalar_one()
        avisos = [
            Aviso(
                fila.id,
                fila.lote_id,
                fila.donante_id,
                fila.tipo,
                fila.fecha_limite,
                fila.tipo_fecha,
                fila.disponible,
                fila.creado_en,
            )
            for fila in filas
        ]
        return avisos, total


def repositorios_sql() -> Repositorios:
    return Repositorios(
        RepositorioLotesSql(),
        RepositorioDonacionesSql(),
        RepositorioSolicitudesSql(),
        RepositorioAvisosSql(),
    )
