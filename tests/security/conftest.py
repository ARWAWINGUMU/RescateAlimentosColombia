"""Pruebas negativas contra la API en ejecución (Entrega 3, `docs/security/`).

Las pruebas marcadas `seguridad` atacan por HTTP la API levantada con
`docker compose up` y `AUTENTICACION=iam`. La URL base llega por `RESCATE_API_URL`
(p. ej. `http://127.0.0.1:18010`); sin ella se omiten con un aviso. Cada contexto agrega
sus propios archivos `test_<ctx>_*.py` y, si necesita fixtures propias, las define en un
módulo con su prefijo para no chocar con las de los demás.
"""

import os

import pytest


@pytest.fixture(scope="session")
def api_url() -> str:
    url = os.environ.get("RESCATE_API_URL")
    if not url:
        pytest.skip(
            "Pruebas de seguridad por HTTP: defina RESCATE_API_URL con la API en ejecución "
            "(ver tests/security/README.md)"
        )
    return url.rstrip("/")


# --- CUM (test_cum_*.py) -------------------------------------------------------------------


@pytest.fixture(scope="session")
def cliente_cum(api_url):
    import httpx

    with httpx.Client(base_url=api_url, timeout=30) as cliente:
        yield cliente


@pytest.fixture(scope="session")
def mundo_cum(cliente_cum):
    from .cum_entorno import construir_mundo

    return construir_mundo(cliente_cum)
