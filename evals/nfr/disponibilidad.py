"""Disponibilidad mensual en hora de Colombia, una sonda por minuto."""

from calendar import monthrange
from datetime import datetime, timedelta, timezone

COT = timezone(timedelta(hours=-5))


def consolidar(anio, mes, sondas, ahora):
    inicio = datetime(anio, mes, 1, tzinfo=COT)
    minutos = monthrange(anio, mes)[1] * 1440
    fin = inicio + timedelta(minutes=minutos)
    if ahora.tzinfo is None or ahora < fin:
        raise ValueError("Se requiere un mes cerrado y hora con zona")
    vistas = {}
    for fecha, esperada in sondas:
        if fecha.tzinfo is None or not inicio <= fecha < fin or not isinstance(esperada, bool):
            raise ValueError("Sonda fuera de rango o sin resultado booleano")
        indice = (fecha - inicio) // timedelta(minutes=1)
        if indice in vistas:
            raise ValueError("Minuto duplicado")
        vistas[indice] = esperada
    exitos = sum(vistas.values())
    return dict(
        programadas=minutos,
        ausentes=minutos - len(vistas),
        exitos=exitos,
        porcentaje=100 * exitos / minutos,
        cumple=1000 * exitos >= 995 * minutos,
    )
