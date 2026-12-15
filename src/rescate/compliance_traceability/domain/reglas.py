"""Reglas deterministas de la prevalidación y comparación con lo extraído por la IA.

R-PRE-1..4 (domain.md §4) se ejecutan siempre, en cualquier modo (I-PRE-2). Las fechas se
comparan como en DON: en hora de Colombia (UTC−5), al final del día (research R8).
"""

from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from rescate.compliance_traceability.domain.prevalidacion import (
    CitaNormativa,
    DatosExtraidos,
    Hallazgo,
    LoteDeclarado,
    Origen,
    Severidad,
    TipoFecha,
)

HORA_COLOMBIA = timezone(timedelta(hours=-5))
DIAS_ADVERTENCIA = 5

# Provisionales hasta que DON exponga su catálogo (research R8).
CATEGORIAS_ADMITIDAS = frozenset({"CAT-01", "CAT-02", "CAT-03", "CAT-04", "CAT-05", "CAT-06"})
# Incluye las cuatro con las que DON publica (unidad, kg, litro, paquete): un lote que DON
# acepta no puede salir de la prevalidación con «unidad no reconocida».
UNIDADES_ADMITIDAS = frozenset(
    {"unidad", "kg", "g", "l", "litro", "ml", "paquete", "caja", "bolsa", "lata", "botella", "pan"}
)

# Fuente de RN-10 en el corpus normativo (ESC-CUM-09). Una prueba comprueba que el
# fragmento existe en el corpus troceado con este mismo id, norma, sección y URL.
CITA_RN_10 = CitaNormativa(
    "normativa/ley-1990-2019/art-8-num-2",
    "Ley 1990 de 2019",
    "Art. 8, num. 2",
    "https://normograma.invima.gov.co/compilacion/docs/ley_1990_2019.htm",
)


def fin_del_dia(fecha: date) -> datetime:
    """Último instante del día en hora de Colombia: la fecha límite vale todo ese día."""
    return datetime.combine(fecha + timedelta(days=1), time(), HORA_COLOMBIA) - timedelta(
        microseconds=1
    )


def aplicar_reglas(lote: LoteDeclarado, ahora: datetime) -> list[Hallazgo]:
    hallazgos: list[Hallazgo] = []
    limite = fin_del_dia(lote.fecha_limite)

    if limite < ahora:
        hallazgos.append(
            Hallazgo(
                "R-PRE-1",
                Origen.REGLA,
                Severidad.INCUMPLE_REGLA,
                f"La fecha límite {lote.fecha_limite.isoformat()} ya pasó; "
                "la publicación será rechazada",
                "RN-03",
            )
        )
    elif lote.tipo_fecha is not TipoFecha.ESTIMADA and limite - ahora < timedelta(
        days=DIAS_ADVERTENCIA
    ):
        hallazgos.append(
            Hallazgo(
                "R-PRE-3",
                Origen.REGLA,
                Severidad.ADVERTENCIA,
                f"Faltan menos de {DIAS_ADVERTENCIA} días para la fecha límite",
                "RN-10",
                citas=(CITA_RN_10,),
            )
        )

    if lote.categoria not in CATEGORIAS_ADMITIDAS:
        hallazgos.append(
            Hallazgo(
                "R-PRE-2",
                Origen.REGLA,
                Severidad.INCUMPLE_REGLA,
                f"La categoría {lote.categoria!r} no está admitida en el piloto",
                "RN-03",
            )
        )

    if not lote.cantidad.is_finite() or lote.cantidad <= Decimal(0):
        hallazgos.append(
            Hallazgo(
                "R-PRE-4",
                Origen.REGLA,
                Severidad.INCUMPLE_REGLA,
                "La cantidad debe ser mayor que cero",
            )
        )
    elif lote.unidad not in UNIDADES_ADMITIDAS:
        hallazgos.append(
            Hallazgo(
                "R-PRE-4",
                Origen.REGLA,
                Severidad.INCUMPLE_REGLA,
                f"La unidad {lote.unidad!r} no se reconoce",
            )
        )
    return hallazgos


def comparar_extraidos(lote: LoteDeclarado, extraidos: DatosExtraidos) -> list[Hallazgo]:
    """Hallazgos de origen IA, generados de forma determinista (research R6).

    La IA solo aporta datos; nunca escribe el hallazgo ni cita normas, así que no hay
    afirmaciones normativas que descartar (FR-010).
    """
    if extraidos.fecha_limite is None:
        return [
            Hallazgo(
                "IA-SIN-FECHA",
                Origen.IA,
                Severidad.INFORMATIVO,
                "No se encontró una fecha límite legible en la etiqueta",
            )
        ]
    hallazgos: list[Hallazgo] = []
    if extraidos.fecha_limite != lote.fecha_limite:
        hallazgos.append(
            Hallazgo(
                "IA-FECHA",
                Origen.IA,
                Severidad.ADVERTENCIA,
                f"La etiqueta dice {extraidos.fecha_limite.isoformat()} y se declaró "
                f"{lote.fecha_limite.isoformat()}; confirme la fecha",
                "RN-03",
            )
        )
    if extraidos.tipo_fecha is not None and extraidos.tipo_fecha is not lote.tipo_fecha:
        hallazgos.append(
            Hallazgo(
                "IA-TIPO-FECHA",
                Origen.IA,
                Severidad.INFORMATIVO,
                f"La etiqueta parece indicar el tipo {extraidos.tipo_fecha.value} y se "
                f"declaró {lote.tipo_fecha.value}",
            )
        )
    return hallazgos
