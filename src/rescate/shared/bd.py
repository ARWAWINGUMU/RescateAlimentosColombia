"""Conexión a PostgreSQL con tiempos acotados, para responder 503 rápido si la base cae
(NFR-RES-02, NFR-DON-02, NFR-IAM-02: 503 en ≤ 2 s)."""

import logging
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as TiempoAgotado
from threading import BoundedSemaphore

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.exc import TimeoutError as EsperaAgotada

from rescate.shared.config import Configuracion

log = logging.getLogger(__name__)


def crear_motor(cfg: Configuracion) -> Engine:
    if not cfg.database_url:
        raise ValueError("DATABASE_URL no está configurada")
    motor = create_engine(
        cfg.database_url,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=10,
        pool_timeout=cfg.bd_timeout_conexion_s,
        connect_args={
            # Conectar: libpq trata valores menores de 2 s como 2 s.
            "connect_timeout": max(2, int(cfg.bd_timeout_conexion_s)),
            # Conexión ya abierta con un servidor colgado: sin esto, el ping del pool y las
            # consultas esperan indefinidamente (statement_timeout corre en el servidor).
            "tcp_user_timeout": int(cfg.bd_timeout_conexion_s * 1000),
            "keepalives": 1,
            "keepalives_idle": 5,
            "keepalives_interval": 1,
            "keepalives_count": 2,
            "options": f"-c statement_timeout={cfg.bd_timeout_sentencia_ms}",
        },
    )

    limite = min(1.25, cfg.bd_timeout_conexion_s)

    @event.listens_for(motor, "do_connect")
    def abrir(dialecto, registro, argumentos, opciones):
        return _abrir_acotado(dialecto.connect, argumentos, opciones, limite)

    return motor


# Solo se delega el establecimiento de conexiones nuevas, nunca una transaccion.
# El limite incluye DNS, que libpq deja fuera de connect_timeout.
_conexiones = ThreadPoolExecutor(max_workers=20, thread_name_prefix="abrir-bd")
_cupos = BoundedSemaphore(20)


def _cerrar_tardia(futuro):
    if not futuro.cancelled() and futuro.exception() is None:
        futuro.result().close()


def _abrir_acotado(conectar, argumentos, opciones, limite):
    if not _cupos.acquire(blocking=False):
        raise EsperaAgotada("Sin cupo para abrir conexion")
    try:
        futuro = _conexiones.submit(conectar, *argumentos, **opciones)
    except BaseException:
        _cupos.release()
        raise
    futuro.add_done_callback(lambda _: _cupos.release())
    try:
        return futuro.result(timeout=limite)
    except TiempoAgotado as exc:
        futuro.cancel()
        futuro.add_done_callback(_cerrar_tardia)
        raise EsperaAgotada("Tiempo de conexion agotado") from exc


_sondas = ThreadPoolExecutor(max_workers=2, thread_name_prefix="sonda-bd")


def _consultar(motor: Engine) -> None:
    with motor.connect() as conexion:
        conexion.execute(text("SELECT 1"))


def bd_disponible(motor: Engine, limite_s: float = 1.5) -> bool:
    """Sonda con tiempo límite propio: un servidor colgado que sigue aceptando TCP no
    dispara los timeouts de libpq, y la sonda no debe esperar indefinidamente."""
    try:
        _sondas.submit(_consultar, motor).result(timeout=limite_s)
        return True
    except TiempoAgotado:
        log.warning("bd_no_disponible", extra={"causa": "tiempo_agotado"})
        return False
    except SQLAlchemyError:
        log.warning("bd_no_disponible", extra={"causa": "error_conexion"})
        return False
