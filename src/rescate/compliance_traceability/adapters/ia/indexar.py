"""Indexa el corpus normativo en `cum.fragmento_normativo` (pgvector). Idempotente.

    python -m rescate.shared.migraciones            # una vez: crea la tabla (002)
    python -m rescate.compliance_traceability.adapters.ia.indexar
    python -m rescate.compliance_traceability.adapters.ia.indexar --determinista

Lee `DATABASE_URL`, `GEMINI_API_KEY` y `GEMINI_MODELO_EMBEDDINGS` del entorno o de `.env`.
Solo embebe los fragmentos nuevos o cambiados; borra los que ya no están en el corpus.
`--determinista` usa embeddings sin red (para probar el flujo; no sirve para medir calidad).
"""

import argparse
import json
import sys
from pathlib import Path

from rescate.compliance_traceability.adapters.ia.configuracion import ConfiguracionIACUM
from rescate.compliance_traceability.adapters.ia.corpus_markdown import RAIZ_REPO, cargar_corpus
from rescate.compliance_traceability.adapters.ia.embeddings import (
    EmbeddingsDeterministas,
    EmbeddingsGemini,
)
from rescate.compliance_traceability.adapters.persistence.corpus import RepositorioCorpusSql
from rescate.compliance_traceability.application.corpus import IndexadorCorpus
from rescate.shared.bd import crear_motor
from rescate.shared.config import configuracion
from rescate.shared.logs import configurar_logs
from rescate.shared.uow import UnidadDeTrabajoSql


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--determinista", action="store_true", help="embeddings sin red")
    parser.add_argument("--raiz", type=Path, default=RAIZ_REPO, help="raíz del repositorio")
    args = parser.parse_args(argv)

    cfg = configuracion()
    configurar_logs(cfg.nivel_log)
    if args.determinista:
        embeddings = EmbeddingsDeterministas()
    elif cfg.gemini_api_key:
        embeddings = EmbeddingsGemini(
            cfg.gemini_api_key, ConfiguracionIACUM().gemini_modelo_embeddings
        )
    else:
        print("Falta GEMINI_API_KEY (o use --determinista)", file=sys.stderr)
        return 2
    motor = crear_motor(cfg)
    try:
        indexador = IndexadorCorpus(
            lambda: UnidadDeTrabajoSql(motor), RepositorioCorpusSql(), embeddings
        )
        resumen = indexador.indexar(cargar_corpus(args.raiz))
    finally:
        motor.dispose()
    print(json.dumps({"modelo": embeddings.modelo, **resumen.__dict__}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
