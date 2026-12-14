"""Configuración de la IA de CUM que no es común a la aplicación (no toca `shared/`).

La clave y el modelo generativo siguen en `shared.config` (`GEMINI_API_KEY`,
`GEMINI_MODELO`); aquí van los ajustes del RAG y del agente de E3.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict

from rescate.compliance_traceability.adapters.ia.embeddings import MODELO_EMBEDDINGS


class ConfiguracionIACUM(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Con clave: True usa el agente (extraer → RAG → redactar → validar citas);
    # False vuelve al extractor solo de E2.
    cum_agente: bool = True
    cum_agente_tiempo_limite_s: float = 20.0
    cum_rag_fragmentos: int = 4
    gemini_modelo_embeddings: str = MODELO_EMBEDDINGS
