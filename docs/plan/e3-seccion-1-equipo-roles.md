# 1. Equipo y roles

**Grupo 2 — RescateAlimentos Colombia.** Cuatro integrantes, cada uno dueño de un contexto
acotado desde E1/E2; en E3 cada uno lideró además un componente de pruebas, evals o
seguridad sobre su propio contexto.

| Integrante | Correo | Contexto (bounded context) | Lideró en E3 |
|---|---|---|---|
| Kelly Johana Solano Calderón | ksolanoc@unal.edu.co | `donations-inventory` (DON) | Skill `test-quality-judge` + rúbrica de calidad de pruebas (usada también por IAM); Golden Dataset de DON (5 tareas, calibración humana/LLM-juez, kappa de Cohen con sonda de calibración); vector de seguridad V2 (manipulación de parámetros/IDOR); vistas web de DON (publicar donación, mis lotes, avisos, catálogo). |
| Yeiner Arwawingumu Zapata Vallejo | yezapatav@unal.edu.co | `identity-access` (IAM) | Esqueleto web compartido (React/Vite/TypeScript, acceso IAM, integración de Reservas y Organizaciones, Docker/nginx/CI); vector de seguridad V1 (identidad, suplantación, control de acceso); Golden Dataset de IAM (5 tareas); Skill `edge-case-tests` (pruebas de frontera por mutación manual); acuerdo de continuidad IAM–RES ante suspensión de organizaciones; rediseño de la web por rol y estado con las lecturas de IAM que lo sostienen (organizaciones y solicitudes propias, bandeja de revisión administrativa; PR #63); consolidación del modelo de amenazas (sección 4 del informe). |
| Jose David Anacona Pira | joedavids10@gmail.com | `reservations-logistics` (RES) | Pipeline de evals, grader determinista y su ejecución en CI (PR #32); Golden Dataset de RES (6 tareas: casos borde y una refactorización de normalización decimal); calibración humano–Gemini de RES; Skill `security-auditor`; vector de seguridad V3 (integridad de reservas); integración de la sesión IAM en la vista de Reservas; correcciones de la revisión cruzada del rediseño de la web (PR #62); medición de NFR de carga/latencia; sección 3 del informe. |
| Julián David Rodríguez Serrato ("David") | jurodriguezse@unal.edu.co | `compliance-traceability` (CUM) | Módulo de IA mínimo: RAG normativo + servidor MCP + agente de prevalidación con fallback a reglas; medición de NFR-CUM-03 (exactitud de extracción de fecha límite, ≥ 90 %); vector de seguridad V4; Golden Dataset de CUM (5 tareas, revisión humana con mutaciones y juez Gemini); Skill `eval-task-writer`; vistas web de CUM (expediente de auditoría y prevalidación) e imagen de la web; consolidación de la sección 5 del informe (construcción con IA y revisión humana). |

**Revisión cruzada de E3** (autor → revisor, según convención del equipo): Yeiner → Kelly →
Jose → David → Yeiner. Aprobaciones registradas en los PR de E3 fusionados a `develop`
(#32 a #62):

| Revisor | PR aprobados |
|---|---|
| Kelly | #33 (CUM), #34 (IAM/UI), #35 (seguridad V1), #37 (Golden Dataset IAM), #38 (Skill `edge-case-tests` y acuerdo IAM–RES), #40 y #44 (cierre de IAM) |
| Jose | #39 (DON: Golden Dataset, V2, Skill `test-quality-judge` y UI de donaciones) y #54 (cierre del informe y consolidado de evals) |
| David | #32 (pipeline de evals y tareas RES), #36 (Reservas con IAM), #42 (balance y calibración RES), #47, #48 y #50 (DON), #53 (balance de IAM), #55 y #56 (expediente, recepción y datos de demostración de RES) y #62 (correcciones del rediseño de la web) |
| Yeiner | #41, #43, #45 y #51 (web de CUM), #46 (unidades de CUM), #49 (revisión de referencias de CUM), #52 (sesiones de IA), #55 y #56 (RES) |

