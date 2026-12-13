"""Persistencia RES sobre la unidad de trabajo compartida."""

import json
from contextlib import contextmanager
from dataclasses import replace
from decimal import Decimal

from pydantic import TypeAdapter
from sqlalchemy import text

from rescate.reservations_logistics.domain.reserva import Asignacion, EstadoReserva, Reserva
from rescate.shared.errores import NoEncontrado
from rescate.shared.eventos import EventoDominio

_RESERVA = TypeAdapter(Reserva)


class PersistenciaReservas:
    def __init__(self, deps):
        self.deps = deps
        self.reservas = {}
        self.reintentos = {}

    @contextmanager
    def transaccion(self):
        with self.deps.unidad_de_trabajo() as uow:
            yield TransaccionReservas(self, uow)

    def buscar_vencidas(self, corte, limite):
        with self.transaccion() as tx:
            if tx.sql is None:
                vencidas = sorted(
                    (r.vence, r.id)
                    for r in self.reservas.values()
                    if r.estado == EstadoReserva.ACTIVA and r.vence <= corte
                )
                return [identificador for _, identificador in vencidas[:limite]]
            return list(
                tx.sql.execute(
                    text("""
                    SELECT id FROM res.reserva
                    WHERE estado = 'activa' AND vence_en <= :corte
                    ORDER BY vence_en, id LIMIT :limite
                """),
                    {"corte": corte, "limite": limite},
                ).scalars()
            )


class TransaccionReservas:
    def __init__(self, persistencia, uow):
        self.persistencia = persistencia
        self.uow = uow
        self.sql = uow.conexion if persistencia.deps.motor is not None else None
        self.inventario = persistencia.deps.inventario

    def _guardar_memoria(self, registros, clave, valor):
        anterior = registros.get(clave)

        def revertir():
            if anterior is None:
                registros.pop(clave, None)
            else:
                registros[clave] = anterior

        self.uow.al_revertir(revertir)
        registros[clave] = valor

    def listar(self, receptora, estado, inicio, limite):
        if self.sql is None:
            filas = sorted(
                (
                    r
                    for r in list(self.persistencia.reservas.values())
                    if r.receptora == receptora and (estado is None or r.estado == estado)
                ),
                key=lambda r: (r.vence, r.id),
                reverse=True,
            )
            return filas[inicio : inicio + limite], len(filas)
        # Una sola instantánea también para páginas vacías.
        fila = self.sql.execute(
            text("""
            WITH propias AS (
                SELECT datos, vence_en, id FROM res.reserva
                WHERE datos->>'receptora' = :receptora
                  AND (CAST(:estado AS text) IS NULL OR estado = :estado)
            ), pagina AS (
                SELECT * FROM propias ORDER BY vence_en DESC, id DESC
                LIMIT :limite OFFSET :inicio
            )
            SELECT (SELECT count(*) FROM propias) AS total,
                   jsonb_agg(datos ORDER BY vence_en DESC, id DESC) AS elementos FROM pagina
        """),
            dict(receptora=receptora, estado=estado, inicio=inicio, limite=limite),
        ).one()
        return [_RESERVA.validate_python(d) for d in fila.elementos or []], fila.total

    def leer_reserva(self, reserva_id):
        if self.sql is None:
            reserva = self.persistencia.reservas.get(reserva_id)
        else:
            datos = self.sql.execute(
                text("SELECT datos FROM res.reserva WHERE id = :id FOR UPDATE"),
                {"id": reserva_id},
            ).scalar_one_or_none()
            reserva = _RESERVA.validate_python(datos) if datos is not None else None
        if reserva is None:
            raise NoEncontrado("reserva_no_encontrada")
        return reserva

    def guardar(self, reserva):
        if self.sql is None:
            self._guardar_memoria(self.persistencia.reservas, reserva.id, reserva)
            return
        self.sql.execute(
            text("""
                INSERT INTO res.reserva (id, estado, vence_en, datos)
                VALUES (:id, :estado, :vence, CAST(:datos AS jsonb))
                ON CONFLICT (id) DO UPDATE SET estado = EXCLUDED.estado, datos = EXCLUDED.datos
            """),
            {
                "id": reserva.id,
                "estado": reserva.estado.value,
                "vence": reserva.vence,
                "datos": _RESERVA.dump_json(reserva).decode(),
            },
        )

    def leer_reintento(self, alcance):
        if self.sql is None:
            return self.persistencia.reintentos.get(alcance)
        clave = json.dumps(alcance)
        self.sql.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:clave, 0))"), {"clave": clave}
        )
        fila = self.sql.execute(
            text("SELECT solicitud, resultado FROM res.reintento WHERE alcance = :clave"),
            {"clave": clave},
        ).one_or_none()
        if fila is None:
            return None
        return fila.solicitud, _RESERVA.validate_python(fila.resultado)

    def guardar_reintento(self, alcance, solicitud, resultado):
        resultado = replace(resultado, codigo_hash=None)
        if self.sql is None:
            self._guardar_memoria(self.persistencia.reintentos, alcance, (solicitud, resultado))
            return
        self.sql.execute(
            text("""
                INSERT INTO res.reintento (alcance, solicitud, resultado)
                VALUES (:clave, :solicitud, CAST(:resultado AS jsonb))
            """),
            {
                "clave": json.dumps(alcance),
                "solicitud": solicitud,
                "resultado": _RESERVA.dump_json(resultado).decode(),
            },
        )

    def comprometer(self, lote, reserva_id, cantidad, clave):
        asignacion = self.inventario.comprometer(self.uow, lote, reserva_id, cantidad, clave)
        return Asignacion(
            asignacion.asignacion_id,
            asignacion.donante_id,
            asignacion.unidad,
            asignacion.inicio_recogida,
            asignacion.fin_recogida,
            asignacion.plazo_aprovechamiento,
        )

    def liberar(self, asignacion_id):
        self.inventario.liberar(self.uow, asignacion_id)

    def consumir(self, asignacion_id, entregada: Decimal):
        return self.inventario.consumir(self.uow, asignacion_id, entregada)

    def emitir(self, evento: EventoDominio):
        self.uow.registrar_evento(evento)
