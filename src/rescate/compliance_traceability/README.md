# Cumplimiento y trazabilidad (CUM)

Spec, plan y tareas: `specs/004-compliance-traceability/`. Dominio de E1: `docs/specs/compliance-traceability/`. Contrato HTTP: `docs/architecture/openapi/compliance-traceability.json`.

## Qué hace en la Entrega 2

- **Auditoría (RF-CUM-01):** `composicion.py` suscribe CUM a todos los eventos del bus. Los de `domain.md` §5.1 se asientan una sola vez por `idEvento` en una cadena global SHA-256 (`cum.registro_auditoria`). Si CUM falla, el evento queda pendiente en el *outbox* del emisor y se reintenta.
- **Expediente (RF-CUM-02):** `GET /auditoria/expedientes/{id}`, con cualquier identificador (lote, reserva, organización, asignación). El administrador ve todo; una organización ve solo los registros en que participa. Una consulta negada también queda en la cadena. La respuesta dice si la cadena está íntegra y, si no, desde qué registro.
- **Prevalidación (RF-CUM-04, RF-CUM-05):** `POST /prevalidaciones`. Las reglas R-PRE-1..4 corren siempre. Si se adjunta la imagen de la etiqueta y hay `GEMINI_API_KEY`, Gemini extrae producto, fecha y tipo de fecha, y CUM los compara con lo declarado. Ante cualquier falla de la IA, la respuesta es `Degradada` en modo `Reglas`, con código 201: nunca bloquea y nunca aprueba ni rechaza.

## Qué agrega la Entrega 3: RAG normativo y agente

- **Corpus:** `adapters/ia/corpus_markdown.py` trocea `docs/research/normativa.md` (§1) y la Res. 5109 de `docs/research/fechas-consumo.md` (§3): un fragmento por artículo, con id estable de cita, p. ej. `normativa/ley-1990-2019/art-8-num-2`.
- **Indexación:** `python -m rescate.compliance_traceability.adapters.ia.indexar`, idempotente. Usa `gemini-embedding-001` con 768 dimensiones y guarda los vectores en `cum.fragmento_normativo` (pgvector, migración 002).
- **Agente:** `adapters/ia/agente.py` (LangGraph) recorre `extraer → recuperar → redactar → validar`, con un límite global de 20 s y detrás de `ConCortocircuito`. Los hallazgos `IA-NORMA` citan fragmentos recuperados. El dominio (`domain/corpus.py`, `validar_citas`) descarta los que no tienen una cita válida y los cuenta en `traza.descartados` (I-PRE-3). Ante cualquier falla, la prevalidación sigue con reglas (RN-09).
- R-PRE-3 cita el art. 8 num. 2 de la Ley 1990 (ESC-CUM-09).
- Decisión y límites: ADR-004 §3.1 y §4.1. Cómo indexar y probar con clave: `specs/004-compliance-traceability/quickstart.md` §4.

## Servidor MCP (Entrega 3)

`adapters/mcp/` expone por MCP, solo lectura, el expediente (RF-CUM-02) y la consulta de una prevalidación (RF-CUM-04, RF-CUM-05), sobre los mismos casos de uso. Está deshabilitado por defecto (`CUM_MCP_HABILITADO=1`) y consulta como un administrador fijo que IAM autoriza. Uso, autorización y modelo de amenaza: `docs/architecture/mcp-cum.md`.

## Cómo probar

```bash
uv run pytest -q tests/compliance_traceability
docker compose up -d db
DATABASE_URL=postgresql+psycopg://rescate:rescate@localhost:5432/rescate uv run pytest -q -m integracion
```

Las pruebas no usan red ni clave de Gemini: el adaptador se prueba con un cliente simulado. El flujo manual está en `specs/004-compliance-traceability/quickstart.md`.

## Políticas provisionales y límites conocidos

- Categorías CAT-01..06 y unidades admitidas son listas fijas hasta que DON exponga su catálogo (research R8).
- Las fechas se comparan en hora de Colombia, al final del día, como DON.
- Los eventos traen el estado o la cantidad nueva, no siempre el valor anterior; el registro guarda los datos del evento (research R2).
- Los eventos de inventario no traen organizaciones: solo el administrador los ve en un expediente (contracts/eventos.md).
- En E2 no había RAG ni corpus, así que la IA no emitía hallazgos normativos: solo datos que CUM comparaba (research R6). Desde E3 lo hace el agente, siempre con cita validada. El soporte de donación, los indicadores y la reemisión siguen pendientes.
- El corpus de E3 usa el texto de `docs/research/`, que mezcla citas y resumen, y aún no cumple I-NOR-1 ni I-NOR-2 (`domain.md` §3.4).
