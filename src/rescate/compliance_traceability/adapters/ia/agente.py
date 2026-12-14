"""Agente de prevalidación con LangGraph (ADR-004, E3): extraer → recuperar normativa →
redactar hallazgos citados → validar citas.

Implementa el puerto `AgentePrevalidacion`. El grafo tiene un tiempo límite global; ante
cualquier falla (de un nodo, del grafo o por tiempo) lanza una subclase de `FallaIA`, y el
caso de uso responde con reglas (RN-09). LangGraph solo se importa aquí: el dominio y la
aplicación no lo conocen (ADR-001).
"""

import logging
from concurrent.futures import ThreadPoolExecutor
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from rescate.compliance_traceability.adapters.ia.limite import llamar_con_limite
from rescate.compliance_traceability.application.puertos import (
    AnalisisIA,
    ExtractorEtiquetas,
    RecuperadorNormativo,
    RedactorHallazgos,
)
from rescate.compliance_traceability.domain.corpus import (
    FragmentoNormativo,
    HallazgoPropuesto,
    validar_citas,
)
from rescate.compliance_traceability.domain.prevalidacion import (
    DatosExtraidos,
    Hallazgo,
    LoteDeclarado,
)

log = logging.getLogger(__name__)

TIEMPO_LIMITE_S = 20.0  # NFR-CUM-01: si la IA tarda más de 20 s, se responde con reglas
FRAGMENTOS_POR_CONSULTA = 4


class Estado(TypedDict, total=False):
    lote: LoteDeclarado
    imagen: bytes
    mime: str
    extraidos: DatosExtraidos
    fragmentos: tuple[FragmentoNormativo, ...]
    version_corpus: str | None
    propuestos: list[HallazgoPropuesto]
    hallazgos: list[Hallazgo]
    descartados: int


def armar_consulta(lote: LoteDeclarado, extraidos: DatosExtraidos) -> str:
    """Consulta para el RAG: lo declarado, lo leído y el tema fijo de la prevalidación."""
    partes = [
        f"Donación de alimentos: {lote.descripcion[:200]}",
        f"fecha límite de tipo {lote.tipo_fecha.value}",
    ]
    if extraidos.producto:
        partes.append(f"producto en la etiqueta: {extraidos.producto[:200]}")
    if extraidos.tipo_fecha:
        partes.append(f"la etiqueta indica fecha de tipo {extraidos.tipo_fecha.value}")
    if lote.conservacion:
        partes.append(f"conservación: {lote.conservacion[:200]}")
    partes.append(
        "requisitos para donar alimentos antes de la fecha de vencimiento y rotulado de la "
        "fecha de vencimiento o de duración mínima"
    )
    return "; ".join(partes)


class AgentePrevalidacionLangGraph:
    def __init__(
        self,
        extractor: ExtractorEtiquetas,
        recuperador: RecuperadorNormativo,
        redactor: RedactorHallazgos,
        tiempo_limite_s: float = TIEMPO_LIMITE_S,
        fragmentos_por_consulta: int = FRAGMENTOS_POR_CONSULTA,
    ):
        self._extractor, self._recuperador, self._redactor = extractor, recuperador, redactor
        self._tiempo_limite_s = tiempo_limite_s
        self._k = fragmentos_por_consulta
        self.modelo = extractor.modelo
        self.version_prompt = f"{extractor.version_prompt}+{redactor.version_prompt}"
        self._hilos = ThreadPoolExecutor(max_workers=4, thread_name_prefix="cum-agente")
        self._grafo = self._construir()

    # --- Nodos ------------------------------------------------------------------------

    def _extraer(self, estado: Estado) -> Estado:
        return {"extraidos": self._extractor.extraer(estado["imagen"], estado["mime"])}

    def _recuperar(self, estado: Estado) -> Estado:
        recuperacion = self._recuperador.recuperar(
            armar_consulta(estado["lote"], estado["extraidos"]), self._k
        )
        return {
            "fragmentos": recuperacion.fragmentos,
            "version_corpus": recuperacion.version_corpus,
        }

    def _redactar(self, estado: Estado) -> Estado:
        propuestos = self._redactor.redactar(
            estado["lote"], estado["extraidos"], estado["fragmentos"]
        )
        return {"propuestos": propuestos}

    def _validar(self, estado: Estado) -> Estado:
        hallazgos, descartados = validar_citas(
            estado.get("propuestos", []), estado.get("fragmentos", ())
        )
        return {"hallazgos": hallazgos, "descartados": descartados}

    @staticmethod
    def _hay_normativa(estado: Estado) -> str:
        # Sin fragmentos no hay qué citar: no se llama al redactor.
        return "redactar" if estado.get("fragmentos") else "validar"

    def _construir(self):
        grafo = StateGraph(Estado)
        grafo.add_node("extraer", self._extraer)
        grafo.add_node("recuperar", self._recuperar)
        grafo.add_node("redactar", self._redactar)
        grafo.add_node("validar", self._validar)
        grafo.add_edge(START, "extraer")
        grafo.add_edge("extraer", "recuperar")
        grafo.add_conditional_edges("recuperar", self._hay_normativa, ["redactar", "validar"])
        grafo.add_edge("redactar", "validar")
        grafo.add_edge("validar", END)
        return grafo.compile()

    # --- Puerto -----------------------------------------------------------------------

    def analizar(self, lote: LoteDeclarado, imagen: bytes, mime: str) -> AnalisisIA:
        final: Estado = llamar_con_limite(
            self._hilos,
            lambda: self._grafo.invoke({"lote": lote, "imagen": imagen, "mime": mime}),
            self._tiempo_limite_s,
        )
        log.info(
            "agente_prevalidacion_terminado",
            extra={
                "fragmentos": [f.id for f in final.get("fragmentos", ())],
                "hallazgos": len(final["hallazgos"]),
                "descartados": final["descartados"],
            },
        )
        return AnalisisIA(
            datos_extraidos=final["extraidos"],
            hallazgos=tuple(final["hallazgos"]),
            descartados=final["descartados"],
            version_corpus=final.get("version_corpus"),
        )
