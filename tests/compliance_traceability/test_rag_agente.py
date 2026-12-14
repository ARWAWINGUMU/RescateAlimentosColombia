"""RAG normativo y agente de prevalidación (E3) con dobles deterministas, sin red ni clave."""

import json
import subprocess
import sys
import threading
from datetime import UTC, date, datetime
from decimal import Decimal
from types import SimpleNamespace

import pytest

from rescate.compliance_traceability.adapters.ia.agente import (
    AgentePrevalidacionLangGraph,
    armar_consulta,
)
from rescate.compliance_traceability.adapters.ia.corpus_markdown import cargar_corpus, trocear
from rescate.compliance_traceability.adapters.ia.embeddings import (
    EmbeddingsDeterministas,
    EmbeddingsGemini,
)
from rescate.compliance_traceability.adapters.ia.gemini import ConCortocircuito
from rescate.compliance_traceability.adapters.ia.redactor import (
    RedactorHallazgosGemini,
    interpretar_hallazgos,
)
from rescate.compliance_traceability.adapters.persistence.corpus import (
    RepositorioCorpusEnMemoria,
)
from rescate.compliance_traceability.adapters.persistence.prevalidaciones import (
    RepositorioPrevalidacionesEnMemoria,
    prevalidacion_a_dict,
    prevalidacion_desde_dict,
)
from rescate.compliance_traceability.application.corpus import (
    IndexadorCorpus,
    RecuperadorVectorial,
)
from rescate.compliance_traceability.application.prevalidacion import (
    Imagen,
    ServicioPrevalidacion,
)
from rescate.compliance_traceability.application.puertos import (
    IAErrorProveedor,
    IASalidaInvalida,
    IATiempoAgotado,
    Recuperacion,
)
from rescate.compliance_traceability.domain.corpus import (
    FragmentoNormativo,
    HallazgoPropuesto,
    validar_citas,
)
from rescate.compliance_traceability.domain.prevalidacion import (
    DatosExtraidos,
    Estado,
    LoteDeclarado,
    Modo,
    MotivoDegradacion,
    Origen,
    Severidad,
    TipoFecha,
)
from rescate.compliance_traceability.domain.reglas import CITA_RN_10, aplicar_reglas
from rescate.shared.contratos.autorizacion import Actor, Perfil
from rescate.shared.fakes import AutorizacionFake
from rescate.shared.uow import AlmacenEnMemoria, UnidadDeTrabajoEnMemoria

AHORA = datetime(2026, 12, 6, 20, 0, tzinfo=UTC)
DONANTE = Actor("u-pan", "panaderia", Perfil.DONANTE)
IMAGEN = Imagen(b"\x89PNG...", "image/png")
LOTE = LoteDeclarado(
    categoria="CAT-01",
    descripcion="Pan tajado",
    cantidad=Decimal("20"),
    unidad="paquete",
    fecha_limite=date(2026, 12, 20),
    tipo_fecha=TipoFecha.VENCIMIENTO,
)
EXTRAIDOS = DatosExtraidos("Pan tajado", date(2026, 12, 20), TipoFecha.VENCIMIENTO)
ART_8_NUM_2 = "normativa/ley-1990-2019/art-8-num-2"
INVENTADO = "normativa/ley-9999-2030/art-1"


def fragmento(id_, texto="texto"):
    return FragmentoNormativo(id_, "normativa", "Ley 1990 de 2019", "Art. 1", texto, "https://x")


# --- Corpus y troceo -------------------------------------------------------------------


def test_el_corpus_tiene_ids_estables_unicos_y_con_url_oficial():
    corpus = cargar_corpus()
    ids = [f.id for f in corpus]
    assert len(ids) == len(set(ids)) >= 15
    assert ART_8_NUM_2 in ids
    assert "fechas-consumo/resolucion-5109-2005/art-5-num-5-6" in ids
    assert all(f.url.startswith("https://") and f.texto for f in corpus)
    # Nada marcado como no verificado entra como norma citable fuera de su texto.
    assert not any(f.seccion.startswith("[POR VERIFICAR]") for f in corpus)


def test_esc_cum_09_la_cita_de_r_pre_3_existe_en_el_corpus():
    """@RF-CUM-04 @RN-10 @ESC-CUM-09: R-PRE-3 cita "Ley 1990 de 2019, art. 8 num. 2"."""
    por_id = {f.id: f for f in cargar_corpus()}
    assert por_id[CITA_RN_10.fragmento_id].cita() == CITA_RN_10
    [r_pre_3] = aplicar_reglas(
        LoteDeclarado("CAT-01", "Pan", Decimal(1), "unidad", date(2026, 12, 8), LOTE.tipo_fecha),
        AHORA,
    )
    assert r_pre_3.codigo == "R-PRE-3" and r_pre_3.citas == (CITA_RN_10,)


def test_el_id_no_depende_del_orden_ni_de_lo_que_no_es_articulo():
    md = (
        "## 1. Normas\n\n### Ley 1990 de 2019: x\n\nTexto: [N](https://n/1990)\n\n"
        "- **Art. 9:** nueve\n- **No se encontró** nada\n- **Art. 8, num. 2 (donación):** dos\n"
        "  - subviñeta\n\n  Párrafo con sangría.\n\n## 2. Otra\n- **Art. 1:** fuera\n"
    )
    fragmentos = trocear(md, "normativa", "## 1. Normas")
    assert [f.id for f in fragmentos] == [
        "normativa/ley-1990-2019/art-9",
        ART_8_NUM_2,
    ]
    assert fragmentos[1].seccion == "Art. 8, num. 2"
    assert fragmentos[1].texto == "Art. 8, num. 2 (donación): dos subviñeta Párrafo con sangría."


# --- Validación de citas (I-PRE-3) -----------------------------------------------------


def test_validar_citas_descarta_sin_cita_inventada_o_con_severidad_de_regla():
    recuperados = [fragmento(ART_8_NUM_2)]
    validos, descartados = validar_citas(
        [
            HallazgoPropuesto("Advertencia", "Done 5 días antes", (ART_8_NUM_2,)),
            HallazgoPropuesto("Informativo", "Sin cita", ()),
            HallazgoPropuesto("Advertencia", "Mezcla", (ART_8_NUM_2, INVENTADO)),
            HallazgoPropuesto("IncumpleRegla", "La IA no bloquea", (ART_8_NUM_2,)),
            HallazgoPropuesto("Informativo", "   ", (ART_8_NUM_2,)),
        ],
        recuperados,
    )
    assert descartados == 4
    [h] = validos
    assert (h.codigo, h.origen, h.severidad) == ("IA-NORMA", Origen.IA, Severidad.ADVERTENCIA)
    assert [c.fragmento_id for c in h.citas] == [ART_8_NUM_2]


# --- Indexación idempotente y recuperación ---------------------------------------------


class EmbeddingsContados(EmbeddingsDeterministas):
    def __init__(self):
        super().__init__()
        self.documentos = 0

    def embeber_documentos(self, textos):
        self.documentos += len(textos)
        return super().embeber_documentos(textos)


def corpus_en_memoria(embeddings=None):
    almacen = AlmacenEnMemoria()
    uow = lambda: UnidadDeTrabajoEnMemoria(almacen)  # noqa: E731
    repo = RepositorioCorpusEnMemoria()
    embeddings = embeddings or EmbeddingsDeterministas()
    return IndexadorCorpus(uow, repo, embeddings), RecuperadorVectorial(uow, repo, embeddings)


def test_indexar_es_idempotente_y_solo_embebe_lo_que_cambia():
    embeddings = EmbeddingsContados()
    indexador, _ = corpus_en_memoria(embeddings)
    corpus = cargar_corpus()
    primera = indexador.indexar(corpus)
    assert (primera.nuevos, primera.sin_cambios) == (len(corpus), 0)
    segunda = indexador.indexar(corpus)
    assert (segunda.nuevos, segunda.actualizados, segunda.sin_cambios) == (0, 0, len(corpus))
    assert embeddings.documentos == len(corpus)  # la segunda vez no llamó al proveedor
    assert segunda.version_corpus == primera.version_corpus

    cambiado = [*corpus[1:], FragmentoNormativo(**{**corpus[0].__dict__, "texto": "nuevo"})]
    tercera = indexador.indexar(cambiado[1:] + cambiado[:1])
    assert (tercera.actualizados, tercera.eliminados) == (1, 0)
    assert tercera.version_corpus != primera.version_corpus
    cuarta = indexador.indexar(cambiado[:-1])
    assert cuarta.eliminados == 1


def test_indexar_rechaza_ids_repetidos():
    indexador, _ = corpus_en_memoria()
    with pytest.raises(ValueError, match="repetidos"):
        indexador.indexar([fragmento("a"), fragmento("a")])


def test_recupera_la_ley_1990_para_una_consulta_de_donacion_cerca_del_vencimiento():
    indexador, recuperador = corpus_en_memoria()
    resumen = indexador.indexar(cargar_corpus())
    recuperacion = recuperador.recuperar(armar_consulta(LOTE, EXTRAIDOS), 4)
    assert len(recuperacion.fragmentos) == 4
    assert ART_8_NUM_2 in [f.id for f in recuperacion.fragmentos]
    assert recuperacion.version_corpus == resumen.version_corpus


def test_corpus_vacio_no_recupera_nada_y_no_tiene_version():
    _, recuperador = corpus_en_memoria()
    assert recuperador.recuperar("donación", 4) == Recuperacion((), None)


# --- Agente LangGraph con dobles -------------------------------------------------------


class ExtractorDoble:
    modelo, version_prompt = "extractor-doble", "etiqueta-v1"

    def __init__(self, falla=None):
        self.falla = falla

    def extraer(self, imagen, mime):
        if self.falla:
            raise self.falla
        return EXTRAIDOS


class RecuperadorDoble:
    def __init__(self, fragmentos=None, falla=None):
        fragmentos = (fragmento(ART_8_NUM_2),) if fragmentos is None else fragmentos
        self.fragmentos, self.falla, self.consultas = tuple(fragmentos), falla, []

    def recuperar(self, consulta, k):
        self.consultas.append((consulta, k))
        if self.falla:
            raise self.falla
        return Recuperacion(self.fragmentos[:k], "v-corpus")


class RedactorDoble:
    modelo, version_prompt = "redactor-doble", "hallazgos-v1"

    def __init__(self, propuestos=(), falla=None, espera=None):
        self.propuestos, self.falla, self.espera, self.llamadas = list(propuestos), falla, espera, 0

    def redactar(self, lote, extraidos, fragmentos):
        self.llamadas += 1
        if self.espera:
            self.espera.wait(5)
        if self.falla:
            raise self.falla
        return self.propuestos


CON_CITA = HallazgoPropuesto("Advertencia", "Se dona preferentemente 5 días antes", (ART_8_NUM_2,))
CITA_INVENTADA = HallazgoPropuesto("Informativo", "Norma que no existe", (INVENTADO,))


def agente(extractor=None, recuperador=None, redactor=None, tiempo_limite_s=5.0):
    return AgentePrevalidacionLangGraph(
        extractor or ExtractorDoble(),
        recuperador or RecuperadorDoble(),
        redactor or RedactorDoble([CON_CITA]),
        tiempo_limite_s=tiempo_limite_s,
    )


def sistema(ia):
    almacen = AlmacenEnMemoria()
    repo = RepositorioPrevalidacionesEnMemoria()
    servicio = ServicioPrevalidacion(
        lambda: UnidadDeTrabajoEnMemoria(almacen),
        repo,
        AutorizacionFake(),
        lambda: AHORA,
        None,
        ia,
    )
    return servicio, almacen


def assert_nunca_aprueba_ni_rechaza(p):
    """@ESC-CUM-10 (I-PRE-1): ni estado ni clave con "aprob" o "rechaz"."""
    texto = json.dumps(list(_claves(prevalidacion_a_dict(p)))).lower()
    assert "aprob" not in texto and "rechaz" not in texto
    assert p.estado in (Estado.COMPLETADA, Estado.DEGRADADA)


def _claves(valor):
    if isinstance(valor, dict):
        for clave, interno in valor.items():
            yield clave
            yield from _claves(interno)
    elif isinstance(valor, list):
        for interno in valor:
            yield from _claves(interno)


def test_camino_feliz_el_hallazgo_de_la_ia_cita_el_fragmento_recuperado():
    """@RF-CUM-04: extraer → recuperar → redactar → validar; el hallazgo trae su cita."""
    recuperador = RecuperadorDoble()
    analisis = agente(recuperador=recuperador).analizar(LOTE, b"img", "image/png")
    assert analisis.datos_extraidos == EXTRAIDOS
    [h] = analisis.hallazgos
    assert h.citas == (fragmento(ART_8_NUM_2).cita(),)
    assert (analisis.descartados, analisis.version_corpus) == (0, "v-corpus")
    [(consulta, k)] = recuperador.consultas
    assert "Pan tajado" in consulta and k == 4


def test_esc_cum_10_cita_invalida_se_descarta_y_se_cuenta_en_la_traza():
    """@RF-CUM-04 @RN-12 @ESC-CUM-10: 2 propuestos, 1 con cita del corpus y 1 inventada."""
    servicio, almacen = sistema(agente(redactor=RedactorDoble([CON_CITA, CITA_INVENTADA])))
    p = servicio.prevalidar(DONANTE, LOTE, imagen=IMAGEN)
    assert (p.modo, p.estado) == (Modo.IA, Estado.COMPLETADA)
    assert [h.mensaje for h in p.hallazgos if h.codigo == "IA-NORMA"] == [CON_CITA.mensaje]
    assert all(h.citas for h in p.hallazgos if h.codigo == "IA-NORMA")
    assert (p.traza.descartados, p.traza.version_corpus) == (1, "v-corpus")
    assert p.traza.version_prompt == "etiqueta-v1+hallazgos-v1"
    assert_nunca_aprueba_ni_rechaza(p)
    assert prevalidacion_desde_dict(json.loads(json.dumps(prevalidacion_a_dict(p)))) == p
    assert almacen.outbox[0].evento.tipo == "PrevalidacionCompletada"


def test_sin_fragmentos_no_se_llama_al_redactor():
    redactor = RedactorDoble([CON_CITA])
    analisis = agente(recuperador=RecuperadorDoble(()), redactor=redactor).analizar(
        LOTE, b"img", "image/png"
    )
    assert (analisis.hallazgos, analisis.descartados, redactor.llamadas) == ((), 0, 0)


def test_timeout_global_del_grafo_vuelve_a_reglas():
    """@RF-CUM-05 @RN-09 @ESC-CUM-11: el grafo excede su límite → Degradada por Timeout."""
    soltar = threading.Event()
    lento = agente(redactor=RedactorDoble([CON_CITA], espera=soltar), tiempo_limite_s=0.1)
    try:
        servicio, almacen = sistema(lento)
        p = servicio.prevalidar(DONANTE, LOTE, imagen=IMAGEN)
    finally:
        soltar.set()
    assert (p.modo, p.estado, p.motivo_degradacion) == (
        Modo.REGLAS,
        Estado.DEGRADADA,
        MotivoDegradacion.TIMEOUT,
    )
    assert p.datos_extraidos is None and not [h for h in p.hallazgos if h.origen is Origen.IA]
    assert almacen.outbox[0].evento.tipo == "PrevalidacionDegradada"
    assert_nunca_aprueba_ni_rechaza(p)


@pytest.mark.parametrize(
    ("piezas", "motivo"),
    [
        ({"extractor": ExtractorDoble(IAErrorProveedor("503"))}, "ErrorProveedor"),
        ({"recuperador": RecuperadorDoble(falla=IAErrorProveedor("bd"))}, "ErrorProveedor"),
        ({"redactor": RedactorDoble(falla=ConnectionError("caído"))}, "ErrorProveedor"),
        ({"redactor": RedactorDoble(falla=IASalidaInvalida("x"))}, "SalidaInvalida"),
    ],
)
def test_proveedor_caido_en_cualquier_nodo_vuelve_a_reglas(piezas, motivo):
    """@RF-CUM-05 @RN-09: ninguna falla del grafo bloquea; la respuesta queda con reglas."""
    servicio, _ = sistema(agente(**piezas))
    p = servicio.prevalidar(DONANTE, LOTE, imagen=IMAGEN)
    assert (p.modo, p.estado, p.motivo_degradacion.value) == (Modo.REGLAS, Estado.DEGRADADA, motivo)
    assert p.traza.descartados == 0
    assert_nunca_aprueba_ni_rechaza(p)


def test_el_cortocircuito_cuenta_las_fallas_del_agente():
    """@NFR-CUM-01 @ESC-CUM-16 con el agente: tras 5 fallas no se invoca el grafo."""
    extractor = ExtractorDoble(IAErrorProveedor("caído"))
    circuito = ConCortocircuito(agente(extractor=extractor), umbral=5, pausa_s=60)
    servicio, _ = sistema(circuito)
    motivos = [
        servicio.prevalidar(DONANTE, LOTE, imagen=IMAGEN).motivo_degradacion for _ in "123456"
    ]
    assert motivos == [MotivoDegradacion.ERROR_PROVEEDOR] * 5 + [MotivoDegradacion.TIMEOUT]


def test_ia_deshabilitada_sigue_con_reglas_aunque_haya_agente_configurable():
    """@RN-09: sin agente ni extractor (sin clave) la imagen no bloquea."""
    servicio, _ = sistema(None)
    p = servicio.prevalidar(DONANTE, LOTE, imagen=IMAGEN)
    assert p.motivo_degradacion is MotivoDegradacion.IA_DESHABILITADA


def test_una_prevalidacion_de_e2_sin_citas_ni_version_de_corpus_se_sigue_leyendo():
    servicio, _ = sistema(agente())
    forma = prevalidacion_a_dict(servicio.prevalidar(DONANTE, LOTE, imagen=IMAGEN))
    for h in forma["hallazgos"]:
        del h["citas"]
    del forma["traza"]["versionCorpus"]
    leida = prevalidacion_desde_dict(forma)
    assert all(h.citas == () for h in leida.hallazgos) and leida.traza.version_corpus is None


# --- Adaptadores de Gemini con cliente simulado ----------------------------------------


@pytest.mark.parametrize(
    "texto",
    [
        "no es json",
        "{}",
        '{"hallazgos": [{"severidad": "Advertencia", "mensaje": "x"}]}',
        '{"hallazgos": [{"severidad": "Advertencia", "mensaje": "x", "citas": "a"}]}',
        '{"hallazgos": [], "aprobado": true}',
        json.dumps({"hallazgos": [{"severidad": "Informativo", "mensaje": "x", "citas": []}] * 4}),
    ],
)
def test_redactor_salida_fuera_de_esquema(texto):
    with pytest.raises(IASalidaInvalida):
        interpretar_hallazgos(texto)


def test_redactor_gemini_envia_fragmentos_con_id_y_no_datos_del_donante():
    peticiones = []

    def generar(model, contents, config):
        peticiones.append((model, contents, config))
        return SimpleNamespace(
            text=json.dumps(
                {
                    "hallazgos": [
                        {"severidad": "Advertencia", "mensaje": "m", "citas": [ART_8_NUM_2]}
                    ]
                }
            )
        )

    cliente = SimpleNamespace(models=SimpleNamespace(generate_content=generar))
    redactor = RedactorHallazgosGemini(None, "gemini-prueba", cliente=cliente)
    [propuesto] = redactor.redactar(LOTE, EXTRAIDOS, (fragmento(ART_8_NUM_2),))
    assert propuesto == HallazgoPropuesto("Advertencia", "m", (ART_8_NUM_2,))
    model, [entrada], config = peticiones[0]
    datos = json.loads(entrada)
    assert model == "gemini-prueba" and config.temperature == 0
    assert datos["fragmentos"][0]["id"] == ART_8_NUM_2
    assert "u-pan" not in entrada and "panaderia" not in entrada


def test_embeddings_gemini_normaliza_y_pide_la_tarea_y_la_dimension():
    peticiones = []

    def embeber(model, contents, config):
        peticiones.append((model, contents, config))
        return SimpleNamespace(embeddings=[SimpleNamespace(values=[3.0, 4.0] + [0.0] * 766)])

    cliente = SimpleNamespace(models=SimpleNamespace(embed_content=embeber))
    embeddings = EmbeddingsGemini(None, cliente=cliente)
    vector = embeddings.embeber_consulta("donación")
    assert vector[:2] == pytest.approx([0.6, 0.8]) and len(vector) == 768
    model, contents, config = peticiones[0]
    assert (model, contents) == ("gemini-embedding-001", ["donación"])
    assert (config.task_type, config.output_dimensionality) == ("RETRIEVAL_QUERY", 768)
    embeddings.embeber_documentos(["a", "b"])  # un texto por llamada
    assert [p[1] for p in peticiones[1:]] == [["a"], ["b"]]
    assert peticiones[1][2].task_type == "RETRIEVAL_DOCUMENT"


def test_embeddings_gemini_dimension_inesperada_o_caida():
    corto = SimpleNamespace(embeddings=[SimpleNamespace(values=[1.0, 0.0])])
    cliente = SimpleNamespace(models=SimpleNamespace(embed_content=lambda **_: corto))
    with pytest.raises(IASalidaInvalida):
        EmbeddingsGemini(None, cliente=cliente).embeber_consulta("x")

    def caido(**_):
        raise OSError("red")

    cliente = SimpleNamespace(models=SimpleNamespace(embed_content=caido))
    with pytest.raises(IAErrorProveedor):
        EmbeddingsGemini(None, cliente=cliente).embeber_consulta("x")


def test_embeddings_gemini_respeta_su_tiempo_limite():
    soltar = threading.Event()

    def colgado(**_):
        soltar.wait(5)

    cliente = SimpleNamespace(models=SimpleNamespace(embed_content=colgado))
    try:
        with pytest.raises(IATiempoAgotado):
            EmbeddingsGemini(None, cliente=cliente, tiempo_limite_s=0.05).embeber_consulta("x")
    finally:
        soltar.set()


# --- Capas (ADR-001) ---------------------------------------------------------------------


def test_dominio_y_aplicacion_no_cargan_langgraph_ni_el_sdk():
    modulos = [
        "rescate.compliance_traceability.domain.corpus",
        "rescate.compliance_traceability.domain.reglas",
        "rescate.compliance_traceability.application.puertos",
        "rescate.compliance_traceability.application.corpus",
        "rescate.compliance_traceability.application.prevalidacion",
    ]
    codigo = (
        "import importlib, sys\n"
        f"for m in {modulos!r}: importlib.import_module(m)\n"
        "print(','.join(f for f in ('langgraph', 'langchain_core', 'google.genai', "
        "'sqlalchemy') if f in sys.modules))\n"
    )
    salida = subprocess.run(
        [sys.executable, "-c", codigo], capture_output=True, text=True, check=True
    ).stdout.strip()
    assert salida == ""


def test_plazo_http_nunca_es_menor_que_el_minimo_del_servidor():
    """Gemini rechaza con 400 un plazo de servidor menor de 10 s; el límite real del paso
    lo impone llamar_con_limite."""
    from rescate.compliance_traceability.adapters.ia.limite import plazo_http_ms

    assert plazo_http_ms(8.0) == 10_000
    assert plazo_http_ms(10.0) == 10_000
    assert plazo_http_ms(20.0) == 20_000
