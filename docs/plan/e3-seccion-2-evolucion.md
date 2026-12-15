# 2. Evolución y estado final

## Qué cambió desde E2

E2 cerró con un prototipo funcional de los cuatro contextos (DON, IAM, RES, CUM) sobre
`src/rescate/`, sin interfaz web ni verificación formal del propio proceso de IA. E3 no
agregó funcionalidad de negocio nueva: se centró en **verificación, evals del proceso de
generación con IA, seguridad del código generado, gobierno mediante Skills, y una interfaz
web** sobre ese mismo prototipo.

- **Golden Dataset y graders (`evals/`):** pipeline común (liderado por Jose, PR #32, revisado por David)
  más 5 tareas por contexto (DON, IAM, RES — 6 en su caso —, CUM), cada una con parche de
  referencia, grader determinista (compilación, Ruff, arquitectura, esquemas OpenAPI,
  contratos de API, suite y cobertura) y juez LLM-as-a-Judge (Gemini) calibrado contra
  calificación humana con kappa de Cohen.
- **Seguridad:** cuatro vectores de amenazas, uno por contexto (V1 IAM, V2 DON, V3 RES,
  V4 CUM), cada uno con comparación reproducible antes (`19d098d`, base de E2) / después.
- **Skills nuevas de gobierno de IA:** cuatro, una por integrante: `test-quality-judge`
  (Kelly), `edge-case-tests` (Yeiner), `security-auditor` (Jose) y `eval-task-writer`
  (David). Se suman a las de E2 (`hexagonal-guard`, `contract-checker`, `spec-to-tests`,
  `ai-code-reviewer`). Cada hallazgo de la IA detectado y corregido por el equipo queda
  en `skills/revision-humana.md` (22 entradas de E3).
- **Módulo de IA mínimo (CUM):** RAG normativo con pgvector + servidor MCP de solo lectura +
  agente de prevalidación (LangGraph) con fallback a reglas cuando no hay clave de Gemini,
  sin que su indisponibilidad bloquee el flujo manual (RN-09). La extracción de la fecha
  límite se midió sobre 34 etiquetas sintéticas (NFR-CUM-03): 97,06 % de exactitud.
- **Interfaz web (`web/`):** React + Vite + TypeScript, antes inexistente. Acceso y sesión
  real contra IAM (ya no autenticación `fake`), selección de organización, vistas de
  Reservas (RES, ya existente antes de este incremento), Organizaciones/revisión
  administrativa (IAM), y las nuevas vistas de Donaciones (DON): publicar donación con
  lotes, resultado de prevalidación propia por lote (Publicado/Borrador y motivos), mis
  lotes, avisos de vencimiento, y catálogo con filtros para la receptora. CUM agregó el
  expediente de auditoría y la prevalidación (PR #41, #43 y #45), DON puede prevalidar un
  lote antes de publicarlo (PR #48) y la web tiene fotos, logo, tipografía y pie propios
  (PR #51). Documentado en `web/README.md`, con Docker/nginx/CI propios.

## Estado final

Verificado el 15-dic-2026 sobre `develop` (`8d3329d`, con los PR #32 a #52 fusionados),
levantando el sistema desde cero con `docker compose up --build` en un proyecto aislado:

- Sistema: base de datos, API y web arrancan sanos; `GET /salud` y `GET /salud/lista`
  responden 200, también a través del proxy de la web.
- Backend: 573 pruebas en verde sin base de datos (`uv run pytest`; se omiten 87 que
  requieren PostgreSQL o la API en ejecución). Integración con PostgreSQL: 48 en verde.
  Seguridad por HTTP con `AUTENTICACION=iam`: 60 en verde, 1 fallo esperado (SEG-CUM-08,
  riesgo residual declarado) y ninguna omitida.
- Cobertura de dominio/aplicación: 1.551 de 1.615 líneas, 96,04 % (IAM 94,02 %, DON
  97,76 %, RES 94,87 %, CUM 96,55 %).
- Frontend: build y 35 pruebas en verde (`npm run build`, `npm test`).
- `ruff check`/`ruff format` limpios, `hexagonal-guard` sin violaciones (4 avisos
  conocidos y aceptados) y grader determinista aprobado.
- Evals: 21 tareas en el Golden Dataset; detalle por contexto en la sección 3.
- Repositorio: rama
  [`entregable-3`](https://github.com/kellysolanomt/RescateAlimentosColombia/tree/entregable-3)
  y tag [`v1.0.0`](https://github.com/kellysolanomt/RescateAlimentosColombia/releases/tag/v1.0.0),
  creados desde el commit verificado de `develop` (ver `docs/plan/plan-entrega-3.md`).
