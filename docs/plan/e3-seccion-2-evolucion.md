# 2. Evolución y estado final

## Qué cambió desde E2

E2 cerró con un prototipo funcional de los cuatro contextos (DON, IAM, RES, CUM) sobre
`src/rescate/`, sin interfaz web ni verificación formal del propio proceso de IA. E3 no
agregó funcionalidad de negocio nueva: se centró en **verificación, evals del proceso de
generación con IA, seguridad del código generado, gobierno mediante Skills, y una interfaz
web** sobre ese mismo prototipo.

- **Golden Dataset y graders (`evals/`):** pipeline común (liderado por Jose/Julian, PR #32)
  más 5 tareas por contexto (DON, IAM, RES — 6 en su caso —, CUM), cada una con parche de
  referencia, grader determinista (compilación, Ruff, arquitectura, esquemas OpenAPI,
  contratos de API, suite y cobertura) y juez LLM-as-a-Judge (Gemini) calibrado contra
  calificación humana con kappa de Cohen.
- **Seguridad:** cuatro vectores de amenazas, uno por contexto (V1 IAM, V2 DON, V3 RES,
  V4 CUM), cada uno con comparación reproducible antes (`19d098d`, base de E2) / después.
- **Skills nuevas de gobierno de IA:** `test-quality-judge` (Kelly), `edge-case-tests`
  (Yeiner), además de las ya existentes de E2 (`security-auditor`, `hexagonal-guard`,
  etc.). Cada hallazgo de la IA detectado y corregido por el equipo queda en
  `skills/revision-humana.md`.
- **Módulo de IA mínimo (CUM):** RAG normativo con pgvector + servidor MCP de solo lectura +
  agente de prevalidación (LangGraph) con fallback a reglas cuando no hay clave de Gemini,
  sin que su indisponibilidad bloquee el flujo manual (RN-09).
- **Interfaz web (`web/`):** React + Vite + TypeScript, antes inexistente. Acceso y sesión
  real contra IAM (ya no autenticación `fake`), selección de organización, vistas de
  Reservas (RES, ya existente antes de este incremento), Organizaciones/revisión
  administrativa (IAM), y las nuevas vistas de Donaciones (DON): publicar donación con
  lotes, resultado de prevalidación propia por lote (Publicado/Borrador y motivos), mis
  lotes, avisos de vencimiento, y catálogo con filtros para la receptora. Documentado en
  `web/README.md`, con Docker/nginx/CI propios.

## Estado final

- Backend: 567 pruebas en verde (`uv run pytest`), cobertura de dominio/aplicación
  96,04 % global (DON 97,76 %, el más alto de los cuatro contextos).
- Frontend: build y 21 pruebas en verde (`npm run build`, `npm test`).
- `ruff check`/`ruff format` limpios y `hexagonal-guard` sin violaciones (4 avisos
  conocidos y aceptados, ninguno en DON).
- Pull requests de E3 fusionados a `develop` a la fecha de este borrador: #32 (infra
  evals), #33 (CUM), #34 (IAM/UI), #35 (seguridad V1 IAM), #36 (RES/UI), #37 (Golden
  Dataset IAM). Pendientes de fusión: #38 (Skill `edge-case-tests`, aprobado), #39
  (Kelly/DON: Skill `test-quality-judge`, Golden Dataset DON, seguridad V2, UI de
  donaciones — aprobación de Jose en curso).
- Rama `entregable-3` y tag `v1.0.0`: **[PENDIENTE]** — se crean desde el commit de
  `develop` que pase la prueba de punta a punta, una vez fusionados los PR anteriores
  (ver `docs/plan/plan-entrega-3.md`). Enlace a completar aquí cuando exista.

*(Nota para David/el equipo: esta sección describe el estado al 14-dic-2026. Antes de
cerrar el informe hay que revisar si #39 ya se fusionó y actualizar los números/enlace de
`entregable-3` y `v1.0.0`.)*
