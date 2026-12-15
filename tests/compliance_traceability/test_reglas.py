"""Dominio puro de CUM: reglas R-PRE, comparación con lo extraído y huellas."""

from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from rescate.compliance_traceability.domain.auditoria import (
    HUELLA_GENESIS,
    calcular_huella,
    contenido_canonico,
    registro_de_evento,
    verificar_cadena,
)
from rescate.compliance_traceability.domain.prevalidacion import (
    DatosExtraidos,
    LoteDeclarado,
    Severidad,
    TipoFecha,
)
from rescate.compliance_traceability.domain.reglas import (
    aplicar_reglas,
    comparar_extraidos,
    fin_del_dia,
)
from rescate.shared.eventos import EventoDominio

# 6 de diciembre de 2026, 15:00 en Colombia
AHORA = datetime(2026, 12, 6, 20, 0, tzinfo=UTC)


def lote(**cambios) -> LoteDeclarado:
    base = LoteDeclarado(
        categoria="CAT-02",
        descripcion="Arroz",
        cantidad=Decimal("10"),
        unidad="kg",
        fecha_limite=date(2027, 3, 1),
        tipo_fecha=TipoFecha.DURACION_MINIMA,
    )
    return replace(base, **cambios)


def codigos(hallazgos) -> list[str]:
    return [h.codigo for h in hallazgos]


# --- R-PRE ---------------------------------------------------------------------------


def test_lote_correcto_no_tiene_hallazgos():
    assert aplicar_reglas(lote(), AHORA) == []


def test_esc_cum_12_fecha_limite_vencida_incumple_r_pre_1():
    """@RF-CUM-05 @ESC-CUM-12: las reglas señalan un lote con la fecha límite ya pasada."""
    hallazgos = aplicar_reglas(lote(fecha_limite=date(2026, 12, 5)), AHORA)
    assert codigos(hallazgos) == ["R-PRE-1"]
    assert hallazgos[0].severidad is Severidad.INCUMPLE_REGLA
    assert hallazgos[0].regla == "RN-03"


def test_la_fecha_limite_vale_hasta_el_final_del_dia_en_colombia():
    # 23:30 del 6-dic en Colombia = 04:30 UTC del 7-dic: la fecha 6-dic sigue vigente
    noche = datetime(2026, 12, 7, 4, 30, tzinfo=UTC)
    assert "R-PRE-1" not in codigos(aplicar_reglas(lote(fecha_limite=date(2026, 12, 6)), noche))
    assert fin_del_dia(date(2026, 12, 6)) == datetime(2026, 12, 7, 4, 59, 59, 999999, tzinfo=UTC)
    despues = datetime(2026, 12, 7, 5, 0, tzinfo=UTC)
    assert "R-PRE-1" in codigos(aplicar_reglas(lote(fecha_limite=date(2026, 12, 6)), despues))


@pytest.mark.parametrize("tipo", [TipoFecha.VENCIMIENTO, TipoFecha.DURACION_MINIMA])
def test_esc_cum_09_menos_de_5_dias_advierte(tipo):
    """@RF-CUM-04 @ESC-CUM-09: R-PRE-3 advierte a menos de 5 días (vencimiento, duración mínima)."""
    hallazgos = aplicar_reglas(lote(fecha_limite=date(2026, 12, 9), tipo_fecha=tipo), AHORA)
    assert codigos(hallazgos) == ["R-PRE-3"]
    assert hallazgos[0].severidad is Severidad.ADVERTENCIA


def test_esc_cum_30_fecha_estimada_no_genera_la_advertencia():
    """@RF-CUM-05 @ESC-CUM-30: una fecha límite estimada no genera la advertencia de los 5 días."""
    hallazgos = aplicar_reglas(
        lote(fecha_limite=date(2026, 12, 7), tipo_fecha=TipoFecha.ESTIMADA), AHORA
    )
    assert hallazgos == []


def test_a_5_dias_o_mas_no_advierte():
    assert aplicar_reglas(lote(fecha_limite=date(2026, 12, 11)), AHORA) == []


def test_r_pre_2_categoria_no_admitida():
    assert codigos(aplicar_reglas(lote(categoria="CAT-99"), AHORA)) == ["R-PRE-2"]


@pytest.mark.parametrize(
    "cambios", [{"cantidad": Decimal("0")}, {"cantidad": Decimal("-1")}, {"unidad": "toneladas"}]
)
def test_r_pre_4_cantidad_o_unidad_invalida(cambios):
    hallazgos = aplicar_reglas(lote(**cambios), AHORA)
    assert codigos(hallazgos) == ["R-PRE-4"]
    assert hallazgos[0].severidad is Severidad.INCUMPLE_REGLA


def test_r_pre_4_unidad_litro_admitida_por_don_no_genera_hallazgo():
    """DON admite unidad, kg, litro y paquete: la prevalidación no debe contradecirlo."""
    assert aplicar_reglas(lote(unidad="litro"), AHORA) == []


@pytest.mark.parametrize("unidad", ["g", "l", "ml", "caja", "pan"])
def test_r_pre_4_unidades_que_don_rechaza_incumplen(unidad):
    hallazgos = aplicar_reglas(lote(unidad=unidad), AHORA)
    assert codigos(hallazgos) == ["R-PRE-4"]
    assert hallazgos[0].severidad is Severidad.INCUMPLE_REGLA
    assert repr(unidad) in hallazgos[0].mensaje


def test_las_reglas_se_acumulan():
    hallazgos = aplicar_reglas(
        lote(categoria="X", cantidad=Decimal(0), fecha_limite=date(2026, 1, 1)), AHORA
    )
    assert codigos(hallazgos) == ["R-PRE-1", "R-PRE-2", "R-PRE-4"]


# --- Comparación con lo extraído por la IA -------------------------------------------


def test_esc_cum_08_fecha_extraida_distinta_genera_hallazgo_ia():
    """@RF-CUM-04 @ESC-CUM-08: la IA detecta que la fecha declarada no coincide con la etiqueta."""
    extraidos = DatosExtraidos("Arroz", date(2027, 2, 1), TipoFecha.DURACION_MINIMA)
    hallazgos = comparar_extraidos(lote(), extraidos)
    assert codigos(hallazgos) == ["IA-FECHA"]
    assert "2027-02-01" in hallazgos[0].mensaje and "2027-03-01" in hallazgos[0].mensaje


def test_datos_coincidentes_no_generan_hallazgos():
    extraidos = DatosExtraidos("Arroz", date(2027, 3, 1), TipoFecha.DURACION_MINIMA)
    assert comparar_extraidos(lote(), extraidos) == []


def test_tipo_de_fecha_distinto_y_sin_fecha_son_informativos():
    distinto = comparar_extraidos(
        lote(), DatosExtraidos("Arroz", date(2027, 3, 1), TipoFecha.VENCIMIENTO)
    )
    assert codigos(distinto) == ["IA-TIPO-FECHA"]
    sin_fecha = comparar_extraidos(lote(), DatosExtraidos("Arroz", None, None))
    assert codigos(sin_fecha) == ["IA-SIN-FECHA"]
    assert all(h.severidad is Severidad.INFORMATIVO for h in distinto + sin_fecha)


def test_ningun_hallazgo_de_ia_cita_normas_ni_aprueba():
    """FR-010 por diseño: los hallazgos de IA los genera el dominio, sin citas normativas."""
    extraidos = DatosExtraidos(None, date(2026, 1, 1), TipoFecha.VENCIMIENTO)
    for h in comparar_extraidos(lote(), extraidos):
        assert "aprob" not in h.mensaje.lower() and "rechaz" not in h.mensaje.lower()


# --- Huellas -------------------------------------------------------------------------


def evento(tipo="ReservaCreada", **datos) -> EventoDominio:
    return EventoDominio(
        tipo,
        "RES",
        "reserva-1",
        {
            "reservaId": "reserva-1",
            "loteId": "lote-1",
            "donanteId": "panaderia",
            "receptoraId": "fundacion",
            "cantidadReservada": Decimal("5.50"),
            "unidad": "pan",
            "venceEn": AHORA,
            **datos,
        },
        actor_id="u-1",
        ocurrido_en=AHORA,
    )


def test_contenido_canonico_es_estable_ante_el_orden_de_las_claves():
    assert contenido_canonico({"b": 1, "a": {"y": 2, "x": 1}}) == contenido_canonico(
        {"a": {"x": 1, "y": 2}, "b": 1}
    )


def test_registro_encadena_desde_la_huella_genesis():
    registro = registro_de_evento(evento(), AHORA, HUELLA_GENESIS)
    assert registro.huella_anterior == HUELLA_GENESIS
    assert registro.huella == calcular_huella(HUELLA_GENESIS, registro.contenido())
    assert registro.datos["cantidadReservada"] == "5.50"  # Decimal en texto, sin pérdida
    assert registro.referencias == ("reserva-1", "lote-1")
    assert registro.participantes == ("panaderia", "fundacion")


def test_verificar_cadena_detecta_alteracion_y_borrado():
    r1 = registro_de_evento(evento(), AHORA, HUELLA_GENESIS).con_secuencia(1)
    r2 = registro_de_evento(evento("ReservaCancelada"), AHORA, r1.huella).con_secuencia(2)
    r3 = registro_de_evento(evento("ReservaExpirada"), AHORA, r2.huella).con_secuencia(3)
    assert verificar_cadena([r1, r2, r3]).integra

    alterado = replace(r2, datos={**r2.datos, "cantidadReservada": "999"})
    roto = verificar_cadena([r1, alterado, r3])
    assert (roto.integra, roto.primer_registro_roto, roto.verificados) == (False, 2, 1)

    sin_r2 = verificar_cadena([r1, r3])
    assert (sin_r2.integra, sin_r2.primer_registro_roto) == (False, 3)
