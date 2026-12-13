"""Proveedores de embeddings para el RAG normativo: Gemini y uno determinista sin red.

Modelo por defecto: `gemini-embedding-001`, solo texto. Admite `task_type`
(`RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY`) y `output_dimensionality`; con una dimensión
distinta de 3072 los vectores vienen sin normalizar y hay que normalizarlos aquí.
`gemini-embedding-2` no acepta `task_type`, y con él el SDK junta una lista de textos en un
solo contenido (`t_is_multimodal_embedding_model`): por eso se embebe un texto por llamada.
"""

import hashlib
import math
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from rescate.compliance_traceability.adapters.ia.limite import llamar_con_limite, plazo_http_ms
from rescate.compliance_traceability.application.puertos import (
    IADeshabilitada,
    IASalidaInvalida,
)

MODELO_EMBEDDINGS = "gemini-embedding-001"
DIMENSION = 768  # la de la columna cum.fragmento_normativo.embedding
TIEMPO_LIMITE_S = 8.0


def normalizar(vector: list[float]) -> list[float]:
    norma = math.sqrt(sum(x * x for x in vector))
    if norma == 0 or not math.isfinite(norma):
        raise IASalidaInvalida("Vector de embedding nulo o no finito")
    return [x / norma for x in vector]


class EmbeddingsGemini:
    def __init__(
        self,
        api_key: str | None,
        modelo: str = MODELO_EMBEDDINGS,
        dimension: int = DIMENSION,
        cliente: Any = None,
        tiempo_limite_s: float = TIEMPO_LIMITE_S,
    ):
        self.modelo, self.dimension = modelo, dimension
        self._tiempo_limite_s = tiempo_limite_s
        self._cliente = cliente
        if self._cliente is None and api_key:
            from google import genai
            from google.genai import types

            self._cliente = genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(timeout=plazo_http_ms(tiempo_limite_s)),
            )
        self._hilos = ThreadPoolExecutor(max_workers=2, thread_name_prefix="cum-emb")

    def _llamar(self, texto: str, tarea: str) -> list[float]:
        from google.genai import types

        opciones: dict[str, Any] = {"output_dimensionality": self.dimension}
        if self.modelo.startswith("gemini-embedding-001"):
            opciones["task_type"] = tarea
        config = types.EmbedContentConfig(**opciones)
        respuesta = self._cliente.models.embed_content(
            model=self.modelo, contents=[texto], config=config
        )
        if not respuesta.embeddings or respuesta.embeddings[0].values is None:
            raise IASalidaInvalida("Respuesta de embeddings vacía")
        valores = list(respuesta.embeddings[0].values)
        if len(valores) != self.dimension:
            raise IASalidaInvalida(f"Dimensión {len(valores)}, se esperaba {self.dimension}")
        return normalizar(valores)

    def _embeber(self, texto: str, tarea: str) -> list[float]:
        if self._cliente is None:
            raise IADeshabilitada("Sin GEMINI_API_KEY")
        return llamar_con_limite(
            self._hilos, lambda: self._llamar(texto, tarea), self._tiempo_limite_s
        )

    def embeber_documentos(self, textos: list[str]) -> list[list[float]]:
        return [self._embeber(t, "RETRIEVAL_DOCUMENT") for t in textos]

    def embeber_consulta(self, texto: str) -> list[float]:
        return self._embeber(texto, "RETRIEVAL_QUERY")


def _palabras(texto: str) -> list[str]:
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return [p for p in re.findall(r"[a-z0-9]+", sin_tildes.lower()) if len(p) > 2]


class EmbeddingsDeterministas:
    """Doble sin red: bolsa de palabras con *hashing* a `dimension` componentes.

    Solo captura coincidencias léxicas; sirve para probar el flujo (indexar, buscar en
    pgvector, citar) y no dice nada de la calidad de la recuperación con Gemini."""

    modelo = "determinista-bolsa-palabras-v1"

    def __init__(self, dimension: int = DIMENSION):
        self.dimension = dimension

    def _vector(self, texto: str) -> list[float]:
        vector = [0.0] * self.dimension
        for palabra in _palabras(texto):
            resumen = hashlib.sha256(palabra.encode()).digest()
            indice = int.from_bytes(resumen[:4], "big") % self.dimension
            vector[indice] += 1.0 if resumen[4] % 2 else -1.0
        if not any(vector):
            vector[0] = 1.0
        return normalizar(vector)

    def embeber_documentos(self, textos: list[str]) -> list[list[float]]:
        return [self._vector(t) for t in textos]

    def embeber_consulta(self, texto: str) -> list[float]:
        return self._vector(texto)
