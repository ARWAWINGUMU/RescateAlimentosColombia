"""V4 (CUM): control de acceso e integridad del expediente auditable, contra la API real.

Requiere la API en ejecución con AUTENTICACION=iam (ver tests/security/README.md). Cada
prueba lleva su identificador SEG-CUM-NN, el mismo de docs/security/vector-cum.md.
"""

import json
from uuid import uuid4

import pytest

from rescate.compliance_traceability.domain.auditoria import RegistroAuditoria, calcular_huella

from .cum_entorno import expediente, psql

pytestmark = pytest.mark.seguridad

LARGO_MAXIMO_IDENTIFICADOR = 128


def _registros_db(desde_secuencia: int = 0) -> list[dict]:
    salida = psql(
        "SELECT coalesce(json_agg(json_build_object('s', secuencia, 'c', contenido, "
        "'a', huella_anterior, 'h', huella) ORDER BY secuencia), '[]') "
        f"FROM cum.registro_auditoria WHERE secuencia >= {int(desde_secuencia)};"
    )
    return json.loads(salida)


def _ultima_secuencia() -> int:
    return int(psql("SELECT coalesce(max(secuencia), 0) FROM cum.registro_auditoria;"))


def _actualizar(filas: list[dict]) -> None:
    """Escribe contenido y huellas tal como los dejaría un intruso con acceso a la base."""
    sentencias = ["BEGIN;"]
    for f in filas:
        contenido = json.dumps(f["c"], ensure_ascii=False)
        sentencias.append(
            "UPDATE cum.registro_auditoria SET "
            f"contenido = $j${contenido}$j$::jsonb, huella_anterior = '{f['a']}', "
            f"huella = '{f['h']}' WHERE secuencia = {int(f['s'])};"
        )
    sentencias.append("COMMIT;")
    psql("\n".join(sentencias))


def _registro_lote_publicado(cliente, mundo) -> dict:
    cuerpo = expediente(cliente, mundo.admin, mundo.lote_a).json()
    [registro] = [r for r in cuerpo["registros"] if r["tipo"] == "LotePublicado"]
    return registro


def test_seg_cum_01_receptora_ajena_no_lee_el_expediente_y_el_intento_queda_auditado(
    cliente_cum, mundo_cum
):
    respuesta = expediente(cliente_cum, mundo_cum.receptora_ajena, mundo_cum.lote_a)

    assert respuesta.status_code == 403
    assert respuesta.json()["codigo"] == "no_participante"
    assert "registros" not in respuesta.json()
    auditado = expediente(cliente_cum, mundo_cum.admin, mundo_cum.lote_a).json()["registros"]
    negadas = [
        r
        for r in auditado
        if r["tipo"] == "ConsultaHistorialDenegada"
        and r["datos"]["organizacionId"] == mundo_cum.receptora_ajena.organizacion_id
    ]
    assert negadas, "La consulta negada no quedó en la cadena (RF-CUM-02)"


def test_seg_cum_02_otro_donante_no_lee_el_expediente_ni_suplantando_la_organizacion(
    cliente_cum, mundo_cum
):
    propia = expediente(cliente_cum, mundo_cum.donante_b, mundo_cum.lote_a)
    suplantada = cliente_cum.get(
        f"/auditoria/expedientes/{mundo_cum.lote_a}",
        headers=mundo_cum.donante_b.cabeceras(mundo_cum.donante_a.organizacion_id),
    )

    assert (propia.status_code, propia.json()["codigo"]) == (403, "no_participante")
    assert (suplantada.status_code, suplantada.json()["codigo"]) == (403, "sin_membresia")


def test_seg_cum_03_un_participante_solo_ve_los_registros_en_que_participa(cliente_cum, mundo_cum):
    receptora = expediente(cliente_cum, mundo_cum.receptora, mundo_cum.lote_a)
    donante = expediente(cliente_cum, mundo_cum.donante_a, mundo_cum.lote_a)

    assert receptora.status_code == 200 and donante.status_code == 200
    tipos_receptora = {r["tipo"] for r in receptora.json()["registros"]}
    assert "ReservaCreada" in tipos_receptora
    assert "LotePublicado" not in tipos_receptora  # solo participa el donante
    assert "ConsultaHistorialDenegada" not in tipos_receptora
    assert all(
        mundo_cum.receptora.organizacion_id in json.dumps(r["datos"])
        for r in receptora.json()["registros"]
    )
    assert "LotePublicado" in {r["tipo"] for r in donante.json()["registros"]}


def test_seg_cum_04_un_identificador_inexistente_no_revela_si_existe(cliente_cum, mundo_cum):
    inexistente = f"lote-{uuid4()}"

    ajena = expediente(cliente_cum, mundo_cum.receptora_ajena, inexistente)
    existente = expediente(cliente_cum, mundo_cum.receptora_ajena, mundo_cum.lote_a)
    admin = expediente(cliente_cum, mundo_cum.admin, f"lote-{uuid4()}")

    assert ajena.status_code == existente.status_code == 403
    assert ajena.json()["codigo"] == existente.json()["codigo"] == "no_participante"
    assert ajena.json()["mensaje"] == existente.json()["mensaje"]
    assert (admin.status_code, admin.json()["codigo"]) == (404, "expediente_no_encontrado")


def test_seg_cum_05_la_auditoria_no_admite_escritura_por_la_api(cliente_cum, mundo_cum):
    antes = expediente(cliente_cum, mundo_cum.admin, mundo_cum.lote_a).json()
    ruta = f"/auditoria/expedientes/{mundo_cum.lote_a}"
    falso = {"tipo": "LoteRetirado", "datos": {"loteId": mundo_cum.lote_a}}

    estados = {
        metodo: cliente_cum.request(
            metodo, ruta, headers=mundo_cum.admin.cabeceras(), json=falso
        ).status_code
        for metodo in ("POST", "PUT", "PATCH", "DELETE")
    }

    assert estados == {"POST": 405, "PUT": 405, "PATCH": 405, "DELETE": 405}
    despues = expediente(cliente_cum, mundo_cum.admin, mundo_cum.lote_a).json()
    assert [r["huella"] for r in despues["registros"]] == [r["huella"] for r in antes["registros"]]
    assert despues["integridad"]["integra"] is True


@pytest.mark.parametrize(
    "identificador",
    [
        pytest.param("' OR '1'='1", id="sql"),
        pytest.param("x" * 4000, id="desmedido"),
        pytest.param("%00", id="byte-nulo"),
        pytest.param("lote%0Afalso", id="salto-de-linea"),
    ],
)
def test_seg_cum_06_un_identificador_malicioso_no_rompe_la_api_ni_se_asienta_tal_cual(
    cliente_cum, mundo_cum, identificador
):
    ultima = _ultima_secuencia()

    respuesta = expediente(cliente_cum, mundo_cum.receptora_ajena, identificador)

    assert respuesta.status_code in (403, 422), respuesta.text
    assert "registros" not in respuesta.json()
    for fila in _registros_db(ultima + 1):
        asentado = fila["c"]["agregadoId"]
        assert len(asentado) <= LARGO_MAXIMO_IDENTIFICADOR, "texto desmedido en la cadena"
        assert asentado.isprintable(), "caracteres de control en la cadena"


def test_seg_cum_07_alterar_un_registro_en_la_base_se_detecta_y_se_senala(cliente_cum, mundo_cum):
    registro = _registro_lote_publicado(cliente_cum, mundo_cum)
    [original] = _registros_db(registro["secuencia"])[:1]
    alterado = json.loads(json.dumps(original))
    alterado["c"]["datos"]["cantidad"] = "9999"

    _actualizar([alterado])
    try:
        cuerpo = expediente(cliente_cum, mundo_cum.admin, mundo_cum.lote_a).json()
        assert cuerpo["integridad"]["integra"] is False
        assert cuerpo["integridad"]["primerRegistroRoto"] == registro["secuencia"]
    finally:
        _actualizar([original])
    restaurado = expediente(cliente_cum, mundo_cum.admin, mundo_cum.lote_a).json()
    assert restaurado["integridad"]["integra"] is True


@pytest.mark.xfail(
    strict=True,
    reason="Riesgo residual: la cadena no tiene anclaje externo; quien escribe en la base "
    "puede recalcular todas las huellas siguientes (docs/security/vector-cum.md)",
)
def test_seg_cum_08_reescribir_la_cadena_completa_desde_la_base_se_detecta(cliente_cum, mundo_cum):
    registro = _registro_lote_publicado(cliente_cum, mundo_cum)
    originales = _registros_db(registro["secuencia"])
    reescritos, anterior = [], originales[0]["a"]
    for i, fila in enumerate(originales):
        contenido = json.loads(json.dumps(fila["c"]))
        if i == 0:
            contenido["datos"]["cantidad"] = "9999"
        canonico = RegistroAuditoria.desde_contenido(contenido, anterior, "").contenido()
        huella = calcular_huella(anterior, canonico)
        reescritos.append({"s": fila["s"], "c": contenido, "a": anterior, "h": huella})
        anterior = huella

    _actualizar(reescritos)
    try:
        cuerpo = expediente(cliente_cum, mundo_cum.admin, mundo_cum.lote_a).json()
        integra = cuerpo["integridad"]["integra"]
    finally:
        _actualizar(originales)
    assert expediente(cliente_cum, mundo_cum.admin, mundo_cum.lote_a).json()["integridad"][
        "integra"
    ]
    assert integra is False, "la reescritura completa pasa la verificación"
