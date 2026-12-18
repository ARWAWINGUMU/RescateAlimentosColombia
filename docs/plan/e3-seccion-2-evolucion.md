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
  V4 CUM), cada uno con comparación reproducible antes (base de E2) / después.
- **Skills nuevas de gobierno de IA:** cuatro, una por integrante: `test-quality-judge`
  (Kelly), `edge-case-tests` (Yeiner), `security-auditor` (Jose) y `eval-task-writer`
  (David). Se suman a las de E2 (`hexagonal-guard`, `contract-checker`, `spec-to-tests`,
  `ai-code-reviewer`). Cada hallazgo de la IA detectado y corregido por el equipo queda
  en `skills/revision-humana.md` (27 entradas de E3).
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
  (PR #51). El cierre reorganizó la web por rol y estado de la organización (PR #62 y
  #63): navegación lateral, «Mis organizaciones» y «Mis solicitudes» sin copiar
  identificadores, bandeja de revisión administrativa con búsqueda, filtros y orden,
  donaciones recientes en el inicio del donante y prevalidación desde el menú de cuenta.
  Lo sostienen seis lecturas nuevas de IAM, autenticadas y sin caché, que no cambian las
  reglas de verificación ni las escrituras. Documentado en `web/README.md`, con
  Docker/nginx/CI propios.

## Estado final

Verificado sobre el commit de cierre de `develop`, con todos los ajustes de E3 integrados,
en la integración continua del cambio que lo produjo, que construye y levanta el sistema
desde cero con `docker compose up --build`:

- Sistema: base de datos, API y web se construyen y arrancan; la API supera su
  comprobación de salud antes de recibir las pruebas por HTTP.
- Backend: 580 pruebas en verde sin base de datos (`uv run pytest`; se omiten 90 que
  requieren PostgreSQL o la API en ejecución). Integración con PostgreSQL: 51 en verde.
  Seguridad por HTTP con `AUTENTICACION=iam`: 60 en verde, 1 fallo esperado (SEG-CUM-08,
  riesgo residual declarado) y ninguna omitida.
- Cobertura de dominio/aplicación: 1.594 de 1.658 líneas, 96,14 % (IAM 94,56 %, DON
  97,76 %, RES 94,87 %, CUM 96,55 %).
- Frontend: build y 87 pruebas en verde (`npm run build`, `npm test`).
- `ruff check`/`ruff format` limpios, `hexagonal-guard` sin violaciones (4 avisos
  conocidos y aceptados) y grader determinista aprobado.
- Evals: 21 tareas en el Golden Dataset; detalle por contexto en la sección 3.
- Repositorio: rama
  [`entregable-3`](https://github.com/kellysolanomt/RescateAlimentosColombia/tree/entregable-3)
  y tag [`v1.0.0`](https://github.com/kellysolanomt/RescateAlimentosColombia/releases/tag/v1.0.0),
  creados desde el commit verificado de `develop`.
