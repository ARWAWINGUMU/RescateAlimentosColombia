# Plan de trabajo — Tercera entrega

RescateAlimentos Colombia · UNAL ISIA 2026-II

**Fecha oficial:** martes 15 de diciembre de 2026, antes de las 23:59 COT. **Cierre interno propuesto:** 20:00 del mismo día.

**Grupo 2** → informe `grupo-2-e3.pdf` (máximo estricto 25 páginas, 6 secciones), rama pública `entregable-3` y tag `v1.0.0`.

## Objetivo
Consolidar el prototipo de E2 con una estrategia formal de verificación, validación y aseguramiento de calidad: pruebas del sistema, evaluación de los propios flujos de generación con IA (Golden Dataset + Graders), seguridad del código generado y control sobre la IA (Skills + revisión humana). Igual que en E2, **todo el código, las pruebas y la configuración los genera la IA** bajo revisión del equipo, y cada integrante declara su herramienta y modelo en su evidencia.

E3 es la última entrega escrita (`v1.0.0`), así que también cierra lo que el curso exige al proyecto completo y lo que el equipo dejó comprometido para E3:
- **Módulo de IA (RAG + MCP + agente):** el enunciado de E1 exige que el proyecto integre GenAI, agentes del lado del servidor, RAG y MCP. Hoy solo hay GenAI (prevalidación con Gemini), y ADR-004 dejó RAG, MCP y el conjunto de evaluación de NFR-CUM-03 «para E3». Entra en versión mínima (sección 5).
- **Interfaz web (prioridad del equipo):** una UI completa para mostrar las funcionalidades en la sustentación (sección 6). Tiene prioridad sobre el despliegue.
- **Despliegue público con AWS Amplify:** último paso, después de entregar (sección 7). Es lo primero que se recorta si falta tiempo.

## Punto de partida (develop, 12-dic)
- 406 pruebas pasan sin base de datos (más 42 de integración con PostgreSQL); **cobertura 91 %** de `src/rescate` (`uv run --with pytest-cov pytest -m "not integracion" --cov=src/rescate`). Sobre la lógica de negocio (`domain/` + `application/`), que es lo que mide el enunciado, la cobertura es **96,7 %** (IAM 93,8 %, RES 94,5 %, CUM 98,5 %, DON 98,9 %). La meta de 80 % ya se cumple: el trabajo es mantenerla, no subirla.
- Skills E2 en `/skills`: `hexagonal-guard`, `contract-checker`, `spec-to-tests`, `ai-code-reviewer` y `revision-humana.md`. Sirven como piezas del grader determinista, pero **no cuentan** como Skills nuevas de E3.
- No existen `/evals`, interfaz web, pruebas de seguridad negativas, RAG ni servidor MCP.
- Pendientes que el informe de E2 (§6) dejó para E3: medir carga y latencia (sección 1), probar la carrera entre una suspensión de organización y una recogida concurrentes (Jose y Yeiner), evaluar la extracción real con Gemini (sección 5) y ampliar la automatización BDD de IAM, que ejecuta 5 de 47 escenarios con pytest-bdd (Yeiner).

## 1. Pruebas del sistema
- **Cobertura:** agregar `pytest-cov` al grupo `dev` y un reporte por contexto; umbral `--cov-fail-under=80` sobre `domain/` y `application/` de los cuatro contextos.
- **Escenarios Gherkin:** cada escenario MVP de `docs/specs/<contexto>/scenarios.feature` con al menos una prueba que lo verifique (unitaria, BDD o de integración); `spec-to-tests` reporta los que falten.
- **Contrato/API:** validar respuestas contra `docs/architecture/openapi/*.json` (`openapi-spec-validator` ya está en `dev`; `contract-checker` compara rutas).
- **Metas de rendimiento de E1 (P95/P99):** script de carga reproducible (p. ej. `locust` o `httpx` asíncrono) contra `docker compose up`, sobre los NFR con P95/P99 de los **cuatro** contextos (`docs/specs/*/requirements.md`): elegibilidad e inicio de sesión (IAM), publicación y catálogo (DON), reserva (RES), registro de eventos, consulta de historial y prevalidación en modo reglas e IA (CUM). Método de E1: 60 s de calentamiento y 10 min de medición por escenario, así que la corrida completa toma más de una hora: se lanza el lunes temprano. Se reporta como medición de laboratorio con su entorno (2 vCPU / 2 GiB).

## 2. Golden Dataset y Graders (`/evals`)
**Golden Dataset:** `evals/dataset/tareas.jsonl` con **≥ 20 tareas** de ingeniería sobre nuestro propio sistema, **5 por contexto**, cada una con: id (`T-<CTX>-NN`), tipo (regla de negocio nueva, corrección de defecto, pruebas de casos borde, refactorización), prompt exacto para el agente, archivos permitidos y **criterios de aceptación verificables** (qué pruebas deben pasar, qué no puede cambiar).

**Pipeline** (`evals/run_evals.py`, un comando; lo construye Jose, dueño de CI/CD): por cada tarea, un agente de IA (OpenCode o Claude Code en modo no interactivo) trabaja en una copia aislada del repo (`git worktree`), produce un diff y este pasa por dos graders antes de que nada llegue al repositorio:

| Grader | Qué verifica | Implementación |
|---|---|---|
| Determinista | Ruff, pytest (incluidas las pruebas de aceptación de la tarea), arquitectura por capas (`hexagonal-guard`), contratos OpenAPI (`contract-checker`), cobertura no disminuye | Script Python; resultado pass/fail por criterio |
| LLM-as-a-Judge | Rúbrica 1–5 en: calidad y legibilidad, cobertura real de casos borde, **pruebas engañosas** (mocks triviales, aserciones vacías, pruebas que pasan sin verificar nada) | Gemini con rúbrica explícita en `evals/rubricas/`; salida JSON validada. **Aprueba** si ningún criterio queda por debajo de 3 y «pruebas engañosas» tiene 4 o más; así se obtiene una tasa de aprobación comparable con la del grader determinista |

Una tarea aprueba solo si pasa los dos graders. Además, el grader determinista corre en CI (GitHub Actions) en cada PR a `develop`, de modo que también filtra el trabajo real de E3 antes de integrarlo, no solo las tareas del dataset.

**Calibración humano vs. juez:** cada integrante califica a mano con la misma rúbrica las salidas de sus 5 tareas; se reporta acuerdo y kappa de Cohen, y qué ajustes de rúbrica se hicieron.

**Reportes:** `evals/reports/` con la ejecución (tasa de aprobación por grader y por tipo de tarea, tiempos, costo si aplica). MLflow es opcional; no se requiere.

## 3. Seguridad
**Modelado de amenazas (STRIDE / OWASP Top 10, y OWASP LLM para la IA):** `docs/security/modelo-amenazas.md` con **≥ 4 vectores** críticos aplicados a nuestro dominio en Colombia: datos personales de donantes, receptoras y representantes legales bajo la Ley 1581 de 2012 (habeas data), documentos de verificación de organizaciones (RUT, existencia y representación) e integridad de los soportes de entrega que sirven de insumo al certificado de donación (Ley 2380 de 2024, RN-11). Propuesta inicial, uno por dueño:

| Vector | Contexto | Riesgo |
|---|---|---|
| V1 Control de acceso roto / suplantación | IAM | JWT manipulado o vencido, escalamiento de rol (receptora → administrador), organización no verificada que reserva |
| V2 Manipulación de parámetros e IDOR | DON | Editar o consultar donaciones y lotes de otro donante, cantidades negativas o mayores al lote, inyección en filtros del catálogo |
| V3 Integridad de reservas | RES | Reservar sobre inventario de otra receptora, reutilizar o adivinar el código de recogida, carreras e idempotencia abusada |
| V4 Prompt injection, RAG y MCP | CUM | Instrucciones en la descripción de la donación que alteran la prevalidación de Gemini; envenenamiento indirecto del corpus del RAG; herramientas MCP que escriben o filtran datos (el servidor se expone solo lectura); secretos o datos personales en logs y eventos |
| (V5 transversal) Dependencias alucinadas o vulnerables | Todos | Paquetes inexistentes o con CVE sugeridos por la IA (`pip-audit` + verificación de que cada dependencia existe) |

**Pruebas negativas:** `tests/security/` con **≥ 15 pruebas** automatizadas (≈ 4 por contexto), **generadas y ejecutadas con agentes de IA** como exige el enunciado.
- **Contra el sistema en ejecución:** las pruebas atacan la API levantada con `docker compose up` por HTTP (`httpx`), con `AUTENTICACION=iam` (JWT real). En modo `fake` el actor sale de cabeceras y los ataques de V1 no significan nada. El agente genera las pruebas, las ejecuta y propone la remediación; el equipo revisa.
- **Antes y después:** el «antes» es el commit de `develop` al iniciar E3 (`19d098d`). Cada prueba se corre ahí (fase RED, se guarda la salida) y después con los controles nuevos (GREEN); la tabla antes/después va al informe. Si un ataque ya estaba mitigado desde E2, la tabla lo dice así, sin escenificar una falla.
- Análisis estático complementario: reglas `S` (bandit) de Ruff y `pip-audit`.

## 4. Skills nuevas y revisión humana
Mínimo oficial: 2 Skills nuevas distintas de E1 y E2. Meta del equipo: una por persona, en `/skills` con `SKILL.md`, script si aplica y `evidence/`.

| Skill | Responsable | Qué hace |
|---|---|---|
| `edge-case-tests/` | Yeiner | Genera pruebas de casos borde a partir de RN y escenarios, y exige que cada una falle si se rompe la regla (mutación manual) |
| `test-quality-judge/` | Kelly | Rúbrica de LLM-as-a-Judge para pruebas: detecta pruebas engañosas; es la rúbrica que usa el pipeline de evals |
| `security-auditor/` | Jose | Audita código generado frente al modelo de amenazas (OWASP, secretos, autorización por recurso) y propone pruebas negativas |
| `eval-task-writer/` | David | Redacta tareas del Golden Dataset con criterios de aceptación verificables y valida su formato |

Si falta tiempo se priorizan `test-quality-judge` y `security-auditor`, porque alimentan directamente las secciones 3 y 4 del informe.

**Revisión humana:** se sigue usando `skills/revision-humana.md` con entradas nuevas `RH-<CTX>-NN` de E3: defectos ocultos, pruebas falsas, vulnerabilidades que la IA generó y cómo se corrigieron. Se anotan mientras se trabaja.

## 5. Módulo de IA mínimo: RAG + MCP + agente (David)
Cumple el requisito de E1 y lo comprometido en ADR-004, sin competir con lo obligatorio de E3: cada pieza alimenta también los evals o la seguridad.
- **Conjunto de evaluación de NFR-CUM-03:** etiquetas anotadas a mano y exactitud de la extracción con Gemini frente a la meta de ≥ 90 %. Es un eval más del pipeline y va a la sección 3 del informe.
- **RAG:** corpus normativo de `docs/research/normativa.md` con embeddings en pgvector (ya está en la imagen de la base); los hallazgos de la prevalidación citan su fuente y se descartan si no la tienen (RN-12).
- **Agente:** LangGraph detrás del puerto existente de prevalidación, con *timeout* y *fallback* a las reglas actuales; la IA nunca bloquea (RN-09).
- **MCP:** servidor de solo lectura que expone el expediente de una donación y la prevalidación, verificado desde un cliente MCP.
- Se actualizan ADR-004 (consecuencias) y el C4 de contenedores.

Si el lunes al mediodía no está estable, se entrega lo que funcione con su *fallback* y el informe dice qué quedó pendiente y por qué.

## 6. UI web
Prioridad del equipo sobre el despliegue: entra completa en E3. Una sola aplicación para los tres perfiles, no una por módulo (decisión del 29-nov). Yeiner arma el esqueleto (`web/`, inicio de sesión, servicio en compose) el domingo; cada dueño genera después las vistas de su contexto.

- **Tecnología:** SPA en React + Vite + TypeScript, carpeta `web/`, cliente tipado generado desde `docs/architecture/openapi/*.json`. Sin backend propio: todo va a la API FastAPI existente.
- **Vistas por perfil** (cada dueño genera las de su contexto):
  - Acceso (IAM): registro, inicio de sesión; administrador: verificar organizaciones.
  - Donante (DON + CUM): publicar donación con lotes, ver el resultado de la prevalidación, mis donaciones.
  - Receptora (DON + RES): catálogo con filtros, reserva parcial, mis reservas, código de recogida, cancelar.
  - Administrador (CUM): auditoría y expediente de una donación.
- **Local:** servicio `web` en `docker-compose.yml` (build estático servido por nginx, que reenvía `/api` a `api`), así `docker compose up` sigue levantando todo con un solo comando.
- **Datos demo:** script de semilla con una cuenta por perfil (donante, receptora ya verificada, administrador) y algunas donaciones, para recorrer el flujo completo sin esperar verificaciones.
- **Pruebas:** la UI no cuenta para la cobertura de la lógica de negocio; basta una prueba de humo del flujo de punta a punta.

Flujo para la sustentación: receptora verificada → donante publica (prevalidación) → receptora reserva parte del lote → recogida con código → auditoría consultable desde la UI.

## 7. Despliegue público (último paso)
Se hace **después** de cerrar la E3 y la UI, en la fase «Final» del plan general (antes de la sustentación del 19-dic), y es lo primero que se recorta si falta tiempo. Si queda listo antes del martes, el enlace se incluye en el informe; si no, la E3 no depende de él.

- **UI:** AWS Amplify Hosting conectado a la rama `entregable-3` (sitio estático, HTTPS y vista previa por PR).
- **API y base de datos:** una VM pequeña (Lightsail o EC2) con el mismo `docker compose` más un proxy Caddy que obtiene el certificado HTTPS (dominio propio o `sslip.io`). Costo estimado USD 5–10/mes.
- **Cambios necesarios:** variable `VITE_API_URL`, CORS en FastAPI limitado al dominio de Amplify, `AUTENTICACION` real (no `fake`), secretos solo en el entorno de la VM, cuentas demo en lugar de registro abierto si preocupa el abuso.
- Alternativa descartada por ahora: App Runner + RDS (más piezas y riesgo para el plazo); se puede migrar después.

## Consolidación del informe (estructura oficial, 25 páginas)
| Sección | Responsable | Páginas aprox. |
|---|---|---|
| 1. Equipo y roles (componente de pruebas, evals o seguridad que lideró cada uno) | Kelly | 1 |
| 2. Evolución y estado final: ajustes sobre E2 (módulo de IA, UI), enlace a `entregable-3` y `v1.0.0` | Kelly | 2 |
| 3. Pruebas y pipeline de evals: cobertura, Golden Dataset, graders, tabla de resultados (aprobación, P95/P99, calibración humano vs. juez, exactitud NFR-CUM-03) | Jose (con datos de todos) | 7 |
| 4. Modelado de amenazas y seguridad: ≥ 4 vectores, hallazgos, remediaciones, tabla de ≥ 15 pruebas antes/después | Yeiner (cada dueño su vector) | 6 |
| 5. Construcción con IA y revisión humana: Skills nuevas, pruebas engañosas y vulnerabilidades detectadas y corregidas | David | 5 |
| 6. Balance final, limitaciones y lecciones del ciclo E1–E3 | Todos (consolida Kelly) | 3 |

## Repositorio (lo nuevo)
```text
web/                         # UI (React + Vite)
evals/
  dataset/tareas.jsonl       # ≥ 20 tareas con criterios de aceptación
  graders/                   # determinista y LLM-as-a-Judge
  rubricas/
  reports/                   # salidas de cada ejecución
  run_evals.py
tests/security/              # ≥ 15 pruebas negativas
src/rescate/compliance_traceability/adapters/ia/   # agente LangGraph + RAG
src/rescate/compliance_traceability/adapters/mcp/  # servidor MCP de solo lectura
docs/security/modelo-amenazas.md
skills/<skills E3>/          # + revision-humana.md actualizado
```
El `README.md` explica, paso a paso: levantar el sistema (`docker compose up`), correr pruebas de software y de seguridad, y ejecutar el pipeline de evals.

## Cronograma
| Cuándo | Actividad |
|---|---|
| Sáb. 12 dic., noche | Ratificar este plan; cada uno arranca sus 5 tareas del Golden Dataset y su vector de amenaza |
| Dom. 13 dic. | Pipeline de evals, graders y CI (Jose); RAG, agente y conjunto NFR-CUM-03 (David); esqueleto de `web/` y servicio `web` en compose (Yeiner); pruebas negativas RED por contexto y Skills E3 (todos) |
| Lun. 14 dic. | Medición P95/P99 temprano; controles de seguridad y fase GREEN; servidor MCP; ejecución completa de evals y calibración; vistas de la UI por contexto y semilla demo |
| Mar. 15 dic., hasta 14:00 | `docker compose up` desde cero en máquina limpia, README, prueba de punta a punta desde la UI |
| Mar. 15 dic., 14:00–20:00 | Informe `grupo-2-e3` y PDF (cierre interno 20:00) |
| Mar. 15 dic., antes de 23:59 | Rama `entregable-3`, tag `v1.0.0`, repo público verificado y envío único |
| 16–18 dic. | Despliegue público (Amplify + VM) y ensayo de la sustentación con la UI |

Ramas: igual que en E2 (`feature/*` → PR a `develop` con revisión cruzada Yeiner → Kelly → Jose → David → Yeiner; `entregable-3` desde el commit validado de `develop`).

## Checklist final
- [ ] Pruebas unitarias, de integración y de contrato que verifican los escenarios Gherkin; cobertura ≥ 80 % sobre la lógica de negocio.
- [ ] Medición P95/P99 de las metas de E1 con su entorno.
- [ ] Golden Dataset con ≥ 20 tareas y criterios de aceptación exactos.
- [ ] Pipeline con grader determinista y LLM-as-a-Judge; calibración humano vs. juez.
- [ ] Modelo de amenazas con ≥ 4 vectores; ≥ 15 pruebas negativas con IA, antes y después.
- [ ] ≥ 2 Skills nuevas de calidad/seguridad con evidencia; `revision-humana.md` con entradas E3.
- [ ] `/tests`, `/evals`, `/skills` y `README.md` actualizados; todo se levanta con `docker compose up`.
- [ ] RAG con citas verificables, agente con *fallback* y servidor MCP de solo lectura; exactitud de NFR-CUM-03 medida.
- [ ] UI completa con el flujo de punta a punta.
- [ ] Rama `entregable-3`, tag `v1.0.0`, PDF `grupo-2-e3.pdf` ≤ 25 páginas.

## Pendientes y supuestos
- Este plan es una propuesta: asignaciones, Skills, vectores y cronograma se ratifican en equipo.
- **Orden de prioridad si falta tiempo:** (1) lo obligatorio de E3, (2) el módulo de IA mínimo (exigido para el proyecto desde E1), (3) la UI, (4) el despliegue. El despliegue es lo primero que se recorta.
- El enunciado de E3 no pide UI ni despliegue; son decisiones del equipo. RAG, MCP y agentes sí los exige el curso para el proyecto completo (enunciado de E1).
- **Claves y cuotas de IA (por definir):** el pipeline corre ≥ 20 tareas con un agente y el juez Gemini varias veces por la calibración. Supuesto: como en E2, cada integrante corre sus 5 tareas con su propia herramienta y clave; si alguien no tiene cuota suficiente, otro integrante ejecuta sus tareas y lo declara en la evidencia.
- Al cerrar, actualizar `AGENTS.md` (fase actual, estructura, ramas y tag) y `plan-general.md`.
- Fuente: PDF oficial «Proyecto Entregable 3 - Fundamentos de Ingeniería de Software asistida por IA», 2026-II.
