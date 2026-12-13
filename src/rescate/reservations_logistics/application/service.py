"""Casos de uso RES. La unidad de trabajo aportada por el adaptador es atómica."""

import json
import logging
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import replace
from datetime import datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from hmac import compare_digest
from typing import Protocol
from uuid import uuid4

from rescate.reservations_logistics.domain.reserva import Asignacion as Asignacion
from rescate.reservations_logistics.domain.reserva import EstadoReserva, Reserva
from rescate.shared.contratos.autorizacion import Actor as Actor
from rescate.shared.errores import Conflicto, DatosInvalidos, NoAutorizado, NoDisponible
from rescate.shared.eventos import EventoDominio

log = logging.getLogger(__name__)


class Transaccion(Protocol):
    """Bloquea las lecturas de escritura hasta salir del contexto transaccional."""

    def listar(
        self, receptora: str, estado: str | None, inicio: int, limite: int
    ) -> tuple[list[Reserva], int]: ...
    def leer_reserva(self, reserva_id: str) -> Reserva: ...
    def guardar(self, reserva: Reserva) -> None: ...
    def leer_reintento(self, alcance: tuple[str, str, str]) -> tuple | None: ...
    def guardar_reintento(
        self, alcance: tuple[str, str, str], solicitud: str, resultado: Reserva
    ) -> None: ...
    def comprometer(
        self, lote: str, reserva_id: str, cantidad: Decimal, clave: str
    ) -> Asignacion: ...
    def liberar(self, asignacion_id: str) -> None: ...
    def consumir(self, asignacion_id: str, entregada: Decimal) -> None: ...
    def emitir(self, evento: EventoDominio) -> None: ...


def _huella_solicitud(solicitud):
    def decimal(valor):
        if not valor.is_finite():
            raise DatosInvalidos("cantidad_invalida")
        if valor == 0:
            return "0"
        signo, digitos, exponente = valor.as_tuple()
        cifras = "".join(map(str, digitos))
        significativas = cifras.rstrip("0")
        return f"{signo}:{significativas}:{exponente + len(cifras) - len(significativas)}"

    forma = json.dumps(solicitud, default=decimal, separators=(",", ":"))
    return sha256(forma.encode()).hexdigest()


def _cantidad(valor: Decimal, minimo: Decimal, maximo: Decimal | None = None):
    if not valor.is_finite() or valor < minimo or (maximo is not None and valor > maximo):
        raise DatosInvalidos("cantidad_invalida")


class AutorizarOperacion(Protocol):
    def __call__(
        self, actor: Actor, operacion: str, referencia: str, *, receptora_id: str | None = None
    ) -> bool: ...


class ServicioReservas:
    def __init__(
        self,
        transaccion: Callable[[], AbstractContextManager[Transaccion]],
        autorizado: AutorizarOperacion,
        reloj: Callable[[], datetime],
        emitir_codigo: Callable[[], str],
        duracion: timedelta,
        version_aviso: Callable[[], str],
    ):
        if duracion <= timedelta(0):
            raise ValueError("La duración debe ser positiva")
        self.transaccion = transaccion
        self.autorizado = autorizado
        self.reloj = reloj
        self.emitir_codigo = emitir_codigo
        self.duracion = duracion
        self.version_aviso = version_aviso

    def _exigir_autorizacion(self, actor, operacion, referencia, **contexto):
        if not self.autorizado(actor, operacion, referencia, **contexto):
            raise NoAutorizado("actor_no_habilitado")

    def listar(self, actor: Actor, estado, pagina: int, tamano: int):
        self._exigir_autorizacion(actor, "listar", actor.organizacion_id)
        with self.transaccion() as tx:
            return tx.listar(actor.organizacion_id, estado, (pagina - 1) * tamano, tamano)

    def _operar(self, actor, operacion, clave, solicitud, cambio, *, emite_codigo=False):
        if not clave:
            raise DatosInvalidos("clave_invalida")
        referencia = solicitud[0]
        if operacion == "recoger":
            # IAM abre su propia unidad de trabajo. Liberar la de RES antes de llamarlo.
            with self.transaccion() as tx:
                reserva = tx.leer_reserva(referencia)
                self._titular(actor, reserva.asignacion.donante)
            self._exigir_autorizacion(actor, operacion, referencia, receptora_id=reserva.receptora)
        else:
            self._exigir_autorizacion(actor, operacion, referencia)
        alcance = (actor.organizacion_id, operacion, clave)
        huella = _huella_solicitud(solicitud)
        with self.transaccion() as tx:
            previo = tx.leer_reintento(alcance)
            if previo is not None:
                if previo[0] != huella:
                    raise Conflicto("conflicto_idempotencia")
                return (previo[1], None) if emite_codigo else previo[1]
            cambio_aplicado = cambio(tx, self.reloj())
            resultado, codigo = cambio_aplicado if emite_codigo else (cambio_aplicado, None)
            tx.guardar_reintento(alcance, huella, resultado)
        log.info(
            "reserva_operacion_confirmada",
            extra={"operacion": operacion, "reservaId": resultado.id},
        )
        return (resultado, codigo) if emite_codigo else resultado

    @staticmethod
    def _registrar(tx, reserva, actor, ahora, tipo, **datos):
        tx.guardar(reserva)
        tx.emitir(
            EventoDominio(
                tipo,
                "RES",
                reserva.id,
                {
                    "reservaId": reserva.id,
                    "loteId": reserva.lote,
                    "donanteId": reserva.asignacion.donante,
                    "receptoraId": reserva.receptora,
                    "unidad": reserva.asignacion.unidad,
                    "cantidadReservada": reserva.cantidad,
                    **datos,
                },
                actor_id=actor.usuario_id if actor else None,
                ocurrido_en=ahora,
            )
        )
        return reserva

    @staticmethod
    def _vigente(reserva, ahora):
        if reserva.estado != EstadoReserva.ACTIVA or ahora >= reserva.vence:
            raise Conflicto("reserva_no_activa")

    @staticmethod
    def _titular(actor, organizacion):
        if actor.organizacion_id != organizacion:
            raise NoAutorizado("actor_no_titular")

    def crear(self, actor: Actor, clave: str, lote: str, cantidad: Decimal):
        _cantidad(cantidad, Decimal(0))
        if not lote or cantidad == 0:
            raise DatosInvalidos("reserva_invalida")

        def cambio(tx, ahora):
            reserva_id = str(uuid4())
            asignacion = tx.comprometer(lote, reserva_id, cantidad, clave)
            inicio_vigencia = max(ahora, asignacion.inicio)
            vence = min(inicio_vigencia + self.duracion, asignacion.fin, asignacion.aprovechamiento)
            if vence <= inicio_vigencia:
                raise Conflicto("lote_fuera_de_plazo")
            codigo = self.emitir_codigo()
            if not codigo:
                raise NoDisponible("codigo_no_disponible")
            reserva = Reserva(
                reserva_id,
                lote,
                actor.organizacion_id,
                asignacion,
                cantidad,
                vence,
                sha256(codigo.encode()).hexdigest(),
            )
            return self._registrar(
                tx, reserva, actor, ahora, "ReservaCreada", venceEn=vence
            ), codigo

        return self._operar(actor, "crear", clave, (lote, cantidad), cambio, emite_codigo=True)

    def cancelar(self, actor: Actor, clave: str, reserva_id: str):
        def cambio(tx, ahora):
            reserva = tx.leer_reserva(reserva_id)
            self._titular(actor, reserva.receptora)
            self._vigente(reserva, ahora)
            tx.liberar(reserva.asignacion.id)
            return self._registrar(
                tx,
                replace(reserva, estado=EstadoReserva.CANCELADA, codigo_hash=None),
                actor,
                ahora,
                "ReservaCancelada",
            )

        return self._operar(actor, "cancelar", clave, (reserva_id,), cambio)

    def expirar(self, reserva_id: str):
        with self.transaccion() as tx:
            reserva = tx.leer_reserva(reserva_id)
            ahora = self.reloj()
            if reserva.estado != EstadoReserva.ACTIVA or ahora < reserva.vence:
                return reserva
            tx.liberar(reserva.asignacion.id)
            return self._registrar(
                tx,
                replace(reserva, estado=EstadoReserva.EXPIRADA, codigo_hash=None),
                None,
                ahora,
                "ReservaExpirada",
            )

    def expirar_lote(
        self,
        buscar_vencidas: Callable[[datetime, int], list[str]],
        limite: int = 100,
    ) -> list[Reserva]:
        """Procesa candidatas de una consulta acotada; expirar verifica cada estado."""
        if limite < 1:
            raise ValueError("El límite debe ser positivo")
        candidatas = buscar_vencidas(self.reloj(), limite)
        return [self.expirar(reserva_id) for reserva_id in candidatas[:limite]]

    def recoger(
        self,
        actor: Actor,
        clave: str,
        reserva_id: str,
        codigo: str,
        entregada: Decimal,
        condiciones_confirmadas: bool,
    ):
        def cambio(tx, ahora):
            reserva = tx.leer_reserva(reserva_id)
            self._titular(actor, reserva.asignacion.donante)
            self._vigente(reserva, ahora)
            if not reserva.asignacion.inicio <= ahora < reserva.asignacion.fin:
                raise Conflicto("fuera_de_ventana")
            if (
                not condiciones_confirmadas
                or reserva.codigo_hash is None
                or not compare_digest(huella_codigo, reserva.codigo_hash)
            ):
                raise DatosInvalidos("recogida_invalida")
            _cantidad(entregada, Decimal(0), reserva.cantidad)
            if entregada == 0:
                raise DatosInvalidos("cantidad_invalida")
            tx.consumir(reserva.asignacion.id, entregada)
            return self._registrar(
                tx,
                replace(
                    reserva, estado=EstadoReserva.RECOGIDA, codigo_hash=None, entregada=entregada
                ),
                actor,
                ahora,
                "RecogidaRegistrada",
                cantidadEntregada=entregada,
                cantidadFaltante=reserva.cantidad - entregada,
            )

        huella_codigo = sha256(codigo.encode()).hexdigest()
        return self._operar(
            actor,
            "recoger",
            clave,
            (reserva_id, huella_codigo, entregada, condiciones_confirmadas),
            cambio,
        )

    def confirmar(
        self,
        actor: Actor,
        clave: str,
        reserva_id: str,
        recibida: Decimal,
        costo: Decimal,
        version: str,
        novedad: tuple[str, str] | None = None,
    ):
        def cambio(tx, ahora):
            reserva = tx.leer_reserva(reserva_id)
            self._titular(actor, reserva.receptora)
            if reserva.estado != EstadoReserva.RECOGIDA:
                raise Conflicto("recogida_requerida")
            _cantidad(recibida, Decimal(0), reserva.entregada)
            _cantidad(costo, Decimal(0))
            if not version or version != self.version_aviso():
                raise DatosInvalidos("aviso_no_aceptado")
            if (novedad is None and recibida != reserva.entregada) or (
                novedad is not None and not all(parte.strip() for parte in novedad)
            ):
                raise DatosInvalidos("novedad_requerida")
            return self._registrar(
                tx,
                replace(reserva, estado=EstadoReserva.CERRADA, recibida=recibida),
                actor,
                ahora,
                "RecepcionConfirmada",
                cantidadEntregada=reserva.entregada,
                cantidadRecibida=recibida,
                costoTransporte=costo,
                avisoResponsabilidad={
                    "version": version,
                    "actorId": actor.usuario_id,
                    "aceptadoEn": ahora.isoformat(),
                },
                novedades=[{"tipo": novedad[0], "descripcion": novedad[1]}] if novedad else [],
            )

        return self._operar(
            actor, "confirmar", clave, (reserva_id, recibida, costo, version, novedad), cambio
        )
