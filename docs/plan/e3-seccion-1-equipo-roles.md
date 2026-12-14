# 1. Equipo y roles

**Grupo 2 — RescateAlimentos Colombia.** Cuatro integrantes, cada uno dueño de un contexto
acotado desde E1/E2; en E3 cada uno lideró además un componente de pruebas, evals o
seguridad sobre su propio contexto.

| Integrante | Correo | Contexto (bounded context) | Lideró en E3 |
|---|---|---|---|
| Kelly Johana Solano Calderón | ksolanoc@unal.edu.co | `donations-inventory` (DON) | Skill `test-quality-judge` + rúbrica de calidad de pruebas (usada también por IAM); Golden Dataset de DON (5 tareas, calibración humana/LLM-juez, kappa de Cohen con sonda de calibración); vector de seguridad V2 (manipulación de parámetros/IDOR); vistas web de DON (publicar donación, mis lotes, avisos, catálogo). |
| Yeiner Arwawingumu Zapata Vallejo | yezapatav@unal.edu.co | `identity-access` (IAM) | Esqueleto web compartido (React/Vite/TypeScript, acceso IAM, integración de Reservas y Organizaciones, Docker/nginx/CI); vector de seguridad V1 (identidad, suplantación, control de acceso); Golden Dataset de IAM (5 tareas); Skill `edge-case-tests` (pruebas de frontera por mutación manual); acuerdo de continuidad IAM–RES ante suspensión de organizaciones. |
| Jose David Anacona Pira | joedavids10@gmail.com | `reservations-logistics` (RES) | Golden Dataset de RES (6 tareas: casos borde y una refactorización de normalización decimal); calibración humano–Gemini de RES; integración de la sesión IAM en la vista de Reservas; medición de NFR de carga/latencia. |
| Julián David Rodríguez Serrato ("David") | jurodriguezse@unal.edu.co | `compliance-traceability` (CUM) | Módulo de IA mínimo: RAG normativo + servidor MCP + agente de prevalidación con fallback a reglas; medición de NFR-CUM-03 (exactitud de extracción de fecha límite, ≥ 90 %); vector de seguridad V4; consolidación de la sección 5 del informe (construcción con IA y revisión humana). |

**Revisión cruzada de E3** (autor → revisor, según convención del equipo): Yeiner → Kelly →
Jose → David → Yeiner. Kelly revisó y aprobó en E3 los PR #33 (CUM), #34 (IAM/UI), #35
(seguridad V1 IAM), #37 (Golden Dataset IAM) y #38 (Skill `edge-case-tests` + acuerdo
IAM–RES).

