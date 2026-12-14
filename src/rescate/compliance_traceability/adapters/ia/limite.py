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

# La API de Gemini rechaza con 400 INVALID_ARGUMENT un plazo de servidor menor de 10 s
# ("Minimum allowed deadline is 10s"); el SDK lo envía en la cabecera X-Server-Timeout.
PLAZO_MINIMO_SERVIDOR_S = 10.0


def plazo_http_ms(limite_s: float) -> int:
    """Plazo para el cliente HTTP del SDK: nunca menor que el mínimo del servidor. El límite
    real del paso lo impone `llamar_con_limite`, que puede ser menor."""
    return int(max(limite_s, PLAZO_MINIMO_SERVIDOR_S) * 1000)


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
