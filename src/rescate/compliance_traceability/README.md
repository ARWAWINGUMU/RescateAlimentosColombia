# Cumplimiento y trazabilidad (CUM)

Spec, plan y tareas: `specs/004-compliance-traceability/`. Dominio de E1: `docs/specs/compliance-traceability/`. Contrato HTTP: `docs/architecture/openapi/compliance-traceability.json`.

## Qué hace en la Entrega 2

- **Auditoría (RF-CUM-01):** `composicion.py` suscribe CUM a todos los eventos del bus. Los de `domain.md` §5.1 se asientan una sola vez por `idEvento` en una cadena global SHA-256 (`cum.registro_auditoria`). Si CUM falla, el evento queda pendiente en el *outbox* del emisor y se reintenta.
- **Expediente (RF-CUM-02):** `GET /auditoria/expedientes/{id}`, con cualquier identificador (lote, reserva, organización, asignación). El administrador ve todo; una organización ve solo los registros en que participa. Una consulta negada también queda en la cadena. La respuesta dice si la cadena está íntegra y, si no, desde qué registro.
- **Prevalidación (RF-CUM-04, RF-CUM-05):** `POST /prevalidaciones`. Las reglas R-PRE-1..4 corren siempre. Si se adjunta la imagen de la etiqueta y hay `GEMINI_API_KEY`, Gemini extrae producto, fecha y tipo de fecha, y CUM los compara con lo declarado. Ante cualquier falla de la IA, la respuesta es `Degradada` en modo `Reglas`, con código 201: nunca bloquea y nunca aprueba ni rechaza.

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
- Sin RAG ni corpus en E2, la IA no emite hallazgos normativos: solo datos que CUM compara (research R6). El soporte de donación, los indicadores y la reemisión quedan para E3.
