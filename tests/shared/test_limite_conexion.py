"""La espera termina incluso si el controlador sigue resolviendo el host."""

from threading import BoundedSemaphore, Event

import pytest
from sqlalchemy.exc import TimeoutError as EsperaAgotada

from rescate.shared import bd


def test_conexion_tardia_se_cierra_y_recupera_cupo(monkeypatch):
    cupos = BoundedSemaphore(1)
    monkeypatch.setattr(bd, "_cupos", cupos)
    liberar = Event()
    cerrada = Event()

    class Tardia:
        def close(self):
            cerrada.set()

    def conectar():
        liberar.wait(5)
        return Tardia()

    try:
        with pytest.raises(EsperaAgotada, match="Tiempo"):
            bd._abrir_acotado(conectar, (), {}, 0.1)
        with pytest.raises(EsperaAgotada, match="cupo"):
            bd._abrir_acotado(conectar, (), {}, 0.1)
    finally:
        liberar.set()
    assert cerrada.wait(2)
    assert bd._abrir_acotado(lambda: 42, (), {}, 1) == 42


def test_error_del_controlador_se_conserva():
    def fallar():
        raise OSError("fallo controlado")

    with pytest.raises(OSError, match="fallo controlado"):
        bd._abrir_acotado(fallar, (), {}, 1)
