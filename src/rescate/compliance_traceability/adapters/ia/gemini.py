"""Extractor de etiquetas con Gemini (ADR-004; research R6, R7).

La IA solo devuelve datos estructurados (producto, fecha límite, tipo de fecha) que se
validan contra un esquema; los hallazgos los genera el dominio. Las fallas se traducen a los
errores del puerto para que la prevalidación responda con reglas (RN-09).
"""

import json
import logging
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturoAgotado
from datetime import date
from typing import Any

from rescate.compliance_traceability.adapters.ia.limite import plazo_http_ms
from rescate.compliance_traceability.application.puertos import (
    AgentePrevalidacion,
    AnalisisIA,
    ExtractorEtiquetas,
    FallaIA,
    IADeshabilitada,
    IAErrorProveedor,
    IASalidaInvalida,
    IATiempoAgotado,
)
from rescate.compliance_traceability.domain.prevalidacion import (
    DatosExtraidos,
    LoteDeclarado,
    TipoFecha,
)

log = logging.getLogger(__name__)

TIEMPO_LIMITE_S = 20.0
VERSION_PROMPT = "etiqueta-v1"

PROMPT = """Eres un lector de etiquetas de alimentos empacados en Colombia.
Lee SOLO lo que está impreso en la imagen y responde en JSON con:
- "producto": nombre del producto tal como aparece, o null si no se lee.
- "fechaLimite": la fecha impresa en formato AAAA-MM-DD, o null si no hay una legible.
  Si solo trae mes y año, usa el último día de ese mes.
- "tipoFecha": "vencimiento" si dice "fecha de vencimiento", "vence" o "fecha límite de
  utilización"; "duracionMinima" si dice "consumir preferentemente antes de" o "best before";
  null si no se puede determinar.
No inventes datos, no evalúes si el alimento es apto y no agregues otros campos."""

ESQUEMA = {
    "type": "object",
    "properties": {
        "producto": {"type": ["string", "null"]},
        "fechaLimite": {"type": ["string", "null"], "description": "AAAA-MM-DD"},
        "tipoFecha": {"type": ["string", "null"], "enum": ["vencimiento", "duracionMinima", None]},
    },
    "required": ["producto", "fechaLimite", "tipoFecha"],
}


def _crear_cliente(api_key: str, tiempo_limite_s: float) -> Any:
    from google import genai
    from google.genai import types

    return genai.Client(
        api_key=api_key, http_options=types.HttpOptions(timeout=plazo_http_ms(tiempo_limite_s))
    )


def interpretar_respuesta(texto: str | None) -> DatosExtraidos:
    """Valida la salida contra el esquema. Cualquier desvío es `IASalidaInvalida`."""
    try:
        datos = json.loads(texto or "")
    except json.JSONDecodeError as error:
        raise IASalidaInvalida("La respuesta no es JSON") from error
    if not isinstance(datos, dict) or set(datos) != {"producto", "fechaLimite", "tipoFecha"}:
        raise IASalidaInvalida("La respuesta no tiene exactamente los campos esperados")
    producto, fecha, tipo = datos["producto"], datos["fechaLimite"], datos["tipoFecha"]
    if producto is not None and not isinstance(producto, str):
        raise IASalidaInvalida("producto no es texto")
    try:
        fecha_limite = date.fromisoformat(fecha) if fecha is not None else None
    except (TypeError, ValueError) as error:
        raise IASalidaInvalida("fechaLimite no es una fecha AAAA-MM-DD") from error
    if tipo not in (None, TipoFecha.VENCIMIENTO.value, TipoFecha.DURACION_MINIMA.value):
        raise IASalidaInvalida("tipoFecha fuera del esquema")
    return DatosExtraidos(
        producto=producto.strip() or None if producto else None,
        fecha_limite=fecha_limite,
        tipo_fecha=TipoFecha(tipo) if tipo else None,
    )


class ExtractorEtiquetasGemini:
    """`cliente` se inyecta en las pruebas; en producción se crea con la clave."""

    version_prompt = VERSION_PROMPT

    def __init__(
        self,
        api_key: str | None,
        modelo: str,
        cliente: Any = None,
        tiempo_limite_s: float = TIEMPO_LIMITE_S,
    ):
        self.modelo = modelo
        self._tiempo_limite_s = tiempo_limite_s
        self._cliente = cliente
        if self._cliente is None and api_key:
            self._cliente = _crear_cliente(api_key, tiempo_limite_s)
        self._hilos = ThreadPoolExecutor(max_workers=4, thread_name_prefix="cum-ia")

    def _llamar(self, imagen: bytes, mime: str) -> str | None:
        from google.genai import types

        respuesta = self._cliente.models.generate_content(
            model=self.modelo,
            contents=[types.Part.from_bytes(data=imagen, mime_type=mime), PROMPT],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_json_schema=ESQUEMA,
                temperature=0,
            ),
        )
        return respuesta.text

    def extraer(self, imagen: bytes, mime: str) -> DatosExtraidos:
        if self._cliente is None:
            raise IADeshabilitada("Sin GEMINI_API_KEY")
        # El límite se impone aquí también, por si el SDK no corta la conexión a tiempo.
        futuro = self._hilos.submit(self._llamar, imagen, mime)
        try:
            texto = futuro.result(timeout=self._tiempo_limite_s)
        except FuturoAgotado as error:
            raise IATiempoAgotado(f"Más de {self._tiempo_limite_s} s") from error
        except FallaIA:
            raise
        except Exception as error:  # SDK: errores de API, red o tiempo agotado del cliente
            if "timeout" in type(error).__name__.lower():
                raise IATiempoAgotado(type(error).__name__) from error
            raise IAErrorProveedor(type(error).__name__) from error
        return interpretar_respuesta(texto)


class ConCortocircuito:
    """Tras `umbral` fallas seguidas, responde de inmediato durante `pausa_s` sin llamar a
    la IA (NFR-CUM-01, ESC-CUM-16). Luego deja pasar una llamada de prueba.

    Envuelve un `ExtractorEtiquetas` (`extraer`) o, desde E3, un `AgentePrevalidacion`
    (`analizar`): con el agente, cualquier falla del grafo cuenta para abrir el circuito."""

    def __init__(
        self,
        extractor: ExtractorEtiquetas | AgentePrevalidacion,
        umbral: int = 5,
        pausa_s: float = 60.0,
        reloj: Callable[[], float] = time.monotonic,
    ):
        self._extractor = extractor
        self._umbral, self._pausa_s, self._reloj = umbral, pausa_s, reloj
        self._fallas = 0
        self._abierto_hasta: float | None = None
        self._candado = threading.Lock()
        self.modelo = extractor.modelo
        self.version_prompt = extractor.version_prompt

    def _proteger(self, llamada: Callable[[], Any]) -> Any:
        with self._candado:
            if self._abierto_hasta is not None and self._reloj() < self._abierto_hasta:
                raise IATiempoAgotado("Cortocircuito abierto")
        try:
            resultado = llamada()
        except IADeshabilitada:
            raise
        except FallaIA:
            with self._candado:
                self._fallas += 1
                if self._fallas >= self._umbral:
                    self._abierto_hasta = self._reloj() + self._pausa_s
                    log.warning("ia_cortocircuito_abierto", extra={"fallas": self._fallas})
            raise
        with self._candado:
            self._fallas, self._abierto_hasta = 0, None
        return resultado

    def extraer(self, imagen: bytes, mime: str) -> DatosExtraidos:
        return self._proteger(lambda: self._extractor.extraer(imagen, mime))  # type: ignore[union-attr]

    def analizar(self, lote: LoteDeclarado, imagen: bytes, mime: str) -> AnalisisIA:
        return self._proteger(lambda: self._extractor.analizar(lote, imagen, mime))  # type: ignore[union-attr]
