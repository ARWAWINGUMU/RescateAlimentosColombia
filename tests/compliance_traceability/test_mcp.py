"""Servidor MCP de solo lectura de CUM, verificado desde el cliente oficial del SDK.

Las pruebas de sesión lanzan el servidor real por stdio (`python -m ...adapters.mcp`) y
hablan con él con `ClientSession`, como lo haría un cliente MCP. El expediente y la
prevalidación se siembran en memoria con `--demo`, por los mismos casos de uso.
"""

import os
import subprocess
import sys

import pytest

from rescate.compliance_traceability.adapters.mcp import servidor as mcp_servidor
from rescate.compliance_traceability.adapters.mcp.arranque import (
    ArranqueInvalido,
    actor_desde_entorno,
    construir_componentes,
)
from rescate.compliance_traceability.adapters.mcp.demo import sembrar
from rescate.shared.contratos.autorizacion import Perfil
from rescate.shared.errores import NoAutorizado, NoDisponible, NoEncontrado

from .mcp_cliente import MODULO, claves, con_sesion, lineas_de_log, texto

# --- Sesión real por stdio --------------------------------------------------------------


async def _recorrido(sesion, errlog):
    [demo] = [linea for linea in lineas_de_log(errlog) if linea["mensaje"] == "cum_mcp_demo"]
    herramientas = (await sesion.list_tools()).tools
    llamar = sesion.call_tool
    return {
        "demo": demo,
        "herramientas": herramientas,
        "expediente": await llamar("consultar_expediente", {"identificador": demo["expediente"]}),
        "donacion": await llamar("consultar_expediente", {"identificador": "donacion-demo-1"}),
        "prevalidacion": await llamar(
            "consultar_prevalidacion", {"prevalidacion_id": demo["prevalidacionId"]}
        ),
        "id_invalido": await llamar("consultar_expediente", {"identificador": "lote-1'; DROP"}),
        "uuid_invalido": await llamar(
            "consultar_prevalidacion", {"prevalidacion_id": "no-es-un-uuid"}
        ),
        "inexistente": await llamar("consultar_expediente", {"identificador": "lote-fantasma"}),
        "prevalidacion_inexistente": await llamar(
            "consultar_prevalidacion",
            {"prevalidacion_id": "00000000-0000-4000-8000-000000000000"},
        ),
        "no_expuesta": await llamar("prevalidar_lote", {"categoria": "CAT-01"}),
        "expediente_despues": await llamar(
            "consultar_expediente", {"identificador": demo["expediente"]}
        ),
    }


@pytest.fixture(scope="module")
def sesion_demo():
    return con_sesion(_recorrido, demo=True)


def test_solo_expone_herramientas_de_lectura(sesion_demo):
    herramientas = sesion_demo["herramientas"]
    assert {h.name for h in herramientas} == set(mcp_servidor.HERRAMIENTAS)
    for h in herramientas:
        assert h.annotations.read_only_hint is True
        assert h.annotations.destructive_hint is False
        assert not h.name.startswith(("prevalidar", "crear", "registrar", "asentar", "borrar"))


def test_los_ids_se_validan_en_el_esquema_de_entrada(sesion_demo):
    esquemas = {h.name: h.input_schema for h in sesion_demo["herramientas"]}
    expediente = esquemas["consultar_expediente"]["properties"]["identificador"]
    prevalidacion = esquemas["consultar_prevalidacion"]["properties"]["prevalidacion_id"]
    assert expediente["pattern"] == mcp_servidor.PATRON_IDENTIFICADOR
    assert prevalidacion["pattern"] == mcp_servidor.PATRON_UUID


def test_consulta_el_expediente_con_su_integridad(sesion_demo):  # ESC-CUM-03 (administrador)
    resultado = sesion_demo["expediente"]
    assert resultado.is_error is False
    cuerpo = resultado.structured_content
    assert cuerpo["identificador"] == "lote-demo-1"
    assert [r["tipo"] for r in cuerpo["registros"]] == ["LotePublicado", "ReservaCreada"]
    assert cuerpo["integridad"] == {"integra": True, "primerRegistroRoto": None, "verificados": 2}
    assert cuerpo["registros"][1]["datos"]["cantidadReservada"] == "12"
    assert cuerpo["registros"][1]["huellaAnterior"] == cuerpo["registros"][0]["huella"]


def test_el_expediente_de_la_donacion_se_busca_por_su_id(sesion_demo):
    cuerpo = sesion_demo["donacion"].structured_content
    assert [r["tipo"] for r in cuerpo["registros"]] == ["LotePublicado"]


def test_consulta_la_prevalidacion_por_id(sesion_demo):
    resultado = sesion_demo["prevalidacion"]
    assert resultado.is_error is False
    cuerpo = resultado.structured_content
    assert cuerpo["prevalidacionId"] == sesion_demo["demo"]["prevalidacionId"]
    assert (cuerpo["modo"], cuerpo["estado"]) == ("Reglas", "Completada")
    assert [h["codigo"] for h in cuerpo["hallazgos"]] == ["R-PRE-3"]
    assert "RN-12" in cuerpo["aviso"]


def test_las_salidas_no_llevan_identificadores_de_personas(sesion_demo):
    for nombre in ("expediente", "donacion", "prevalidacion"):
        presentes = claves(sesion_demo[nombre].structured_content)
        assert not presentes & {"actorId", "usuarioId"}, nombre
        assert "u-demo-donante" not in texto(sesion_demo[nombre])


def test_un_id_con_formato_invalido_se_rechaza_antes_del_caso_de_uso(sesion_demo):
    for nombre in ("id_invalido", "uuid_invalido"):
        resultado = sesion_demo[nombre]
        assert resultado.is_error is True
        assert "string_pattern_mismatch" in texto(resultado)


def test_un_id_inexistente_devuelve_un_error_tipado(sesion_demo):
    assert sesion_demo["inexistente"].is_error is True
    assert "no_encontrado: expediente_no_encontrado" in texto(sesion_demo["inexistente"])
    otra = sesion_demo["prevalidacion_inexistente"]
    assert otra.is_error is True
    assert "no_encontrado: prevalidacion_no_encontrada" in texto(otra)


def test_una_herramienta_no_expuesta_no_se_ejecuta(sesion_demo):
    resultado = sesion_demo["no_expuesta"]
    assert resultado.is_error is True
    assert "Unknown tool: prevalidar_lote" in texto(resultado)


def test_las_consultas_no_escriben_en_la_cadena(sesion_demo):
    """Ni las consultas válidas ni las fallidas agregan registros a la auditoría."""
    despues = sesion_demo["expediente_despues"].structured_content
    assert despues["integridad"]["verificados"] == 2


def test_con_iam_un_administrador_no_reconocido_es_rechazado():
    """Con AUTENTICACION=iam la autorización es la de IAM: el actor configurado no existe."""

    async def consultar(sesion, _errlog):
        return await sesion.call_tool("consultar_expediente", {"identificador": "lote-1"})

    resultado = con_sesion(consultar, entorno={"AUTENTICACION": "iam"})
    assert resultado.is_error is True
    assert "no_autorizado: usuario_inactivo" in texto(resultado)


def test_el_servidor_esta_deshabilitado_por_defecto():
    proceso = subprocess.run(
        [sys.executable, "-m", MODULO],
        env={"SYSTEMROOT": os.environ.get("SYSTEMROOT", "")},
        capture_output=True,
        timeout=60,
    )
    assert proceso.returncode == 2
    assert proceso.stdout == b""  # stdout es del protocolo: nada se imprime ahí
    assert b"CUM_MCP_HABILITADO" in proceso.stderr


# --- Piezas del adaptador, en proceso ----------------------------------------------------


def test_errores_del_sistema_se_traducen_a_errores_mcp_con_su_codigo():
    casos = {
        NoEncontrado("expediente_no_encontrado", "No hay"): "no_encontrado: expediente_no_",
        NoAutorizado("perfil_incompatible"): "no_autorizado: perfil_incompatible",
        NoDisponible("autorizacion_no_disponible"): "no_disponible: autorizacion_no",
    }
    for error, esperado in casos.items():
        assert str(mcp_servidor.error_mcp(error)).startswith(esperado)


def test_se_omiten_campos_personales_y_secretos_tambien_anidados():
    datos = {
        "loteId": "l-1",
        "actorId": "u-1",
        "codigoRecogida": "123456",
        "novedades": [{"tipo": "faltante", "telefono": "3000000000", "detalle": "2 panes"}],
    }
    assert mcp_servidor.sin_datos_personales(datos) == {
        "loteId": "l-1",
        "novedades": [{"tipo": "faltante", "detalle": "2 panes"}],
    }


def test_el_actor_es_un_administrador_fijo_y_obligatorio(cfg):
    actor = actor_desde_entorno(
        {"CUM_MCP_ADMIN_USUARIO": "u-a", "CUM_MCP_ADMIN_ORGANIZACION": "plataforma"}
    )
    assert actor.perfil is Perfil.ADMINISTRADOR
    with pytest.raises(ArranqueInvalido):
        actor_desde_entorno({"CUM_MCP_ADMIN_USUARIO": "u-a"})
    with pytest.raises(ArranqueInvalido, match="deshabilitado"):
        construir_componentes({"CUM_MCP_HABILITADO": "0"}, cfg)


def test_la_demo_no_siembra_fuera_de_memoria_y_modo_fake(cfg):
    cfg.autenticacion = "iam"
    componentes = construir_componentes(
        {
            "CUM_MCP_HABILITADO": "1",
            "CUM_MCP_ADMIN_USUARIO": "u-a",
            "CUM_MCP_ADMIN_ORGANIZACION": "plataforma",
        },
        cfg,
    )
    with pytest.raises(ArranqueInvalido, match="--demo"):
        sembrar(componentes)
