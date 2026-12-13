"""Llamada a un proveedor de IA con tiempo límite propio y fallas traducidas al puerto."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturoAgotado
from typing import Any

from rescate.compliance_traceability.application.puertos import (
    FallaIA,
    IAErrorProveedor,
    IATiempoAgotado,
)


def llamar_con_limite(
    hilos: ThreadPoolExecutor, llamada: Callable[[], Any], limite_s: float
) -> Any:
    """El límite se impone aquí también, por si el SDK no corta la conexión a tiempo. Una
    llamada abandonada sigue ocupando su hilo hasta que el SDK la corta (ADR-004)."""
    futuro = hilos.submit(llamada)
    try:
        return futuro.result(timeout=limite_s)
    except FuturoAgotado as error:
        raise IATiempoAgotado(f"Más de {limite_s} s") from error
    except FallaIA:
        raise
    except Exception as error:  # SDK: errores de API, red o tiempo agotado del cliente
        if "timeout" in type(error).__name__.lower():
            raise IATiempoAgotado(type(error).__name__) from error
        raise IAErrorProveedor(type(error).__name__) from error
