# RescateAlimentos Colombia

Plataforma web para redistribuir excedentes alimentarios entre donantes y organizaciones sociales verificadas, con reservas, coordinación logística y trazabilidad.

Proyecto final de *Fundamentos de Ingeniería de Software asistida por IA*, Universidad Nacional de Colombia, 2026-II.

**Equipo:** Yeiner, Kelly, Jose y David (nombres completos y correos en el informe).

## Estado

- **Entrega 1** (30-nov): especificación (DDD, SDD, BDD, RTM, bitácora de prompts y Skills). Tag `v0.1.0`.
- **Entrega 2:** arquitectura y prototipo funcional, publicados en `entregable-2` y `v0.2.0`.
- **Entrega 3:** verificación, seguridad, evals, módulo de IA de CUM (RAG, agente y MCP) y SPA compartida, publicados en `entregable-3` y `v1.0.0`. Plan en [plan E3](docs/plan/plan-entrega-3.md).

## Levantar el proyecto desde cero

Requisitos: Docker con Docker Compose. Para desarrollar y correr las pruebas fuera de Docker, [uv](https://docs.astral.sh/uv/) (instala Python 3.12 si hace falta).

```bash
cp .env.example .env
docker compose up --build
```

- API: http://localhost:8000. La documentación interactiva está en http://localhost:8000/docs.
- Web: http://localhost:8080, con acceso IAM y las vistas de los cuatro contextos: organizaciones (IAM), donaciones y catálogo (DON), reservas (RES), y expediente de auditoría y prevalidación (CUM). Guía de cuentas, proxy e integración en [web/README.md](web/README.md).
- `GET /salud`: el proceso responde. `GET /salud/lista`: la base de datos responde (503 si no).
- Al arrancar, el contenedor aplica las migraciones de cada esquema (`shared`, `iam`, `don`, `res`, `cum`).
- Compose y `.env.example` usan `AUTENTICACION=iam` para la UI: sesión Bearer y representación comprobada. Un `.env` anterior debe actualizarse explícitamente si aún usa `fake`.
- `AUTENTICACION=fake` queda disponible solo para pruebas explícitas con cabeceras `X-Actor-Usuario`, `X-Actor-Organizacion` y `X-Actor-Perfil`; no usarlo para demostrar controles de acceso de la web. Las organizaciones y lotes del modo real se preparan por sus contratos, no mediante el lote del fake.
- Cada respuesta trae `X-Request-ID`, y los logs JSON de la API llevan ese mismo `requestId`.

## Pruebas

```bash
uv sync                      # instala dependencias y el proyecto
uv run pytest                # pruebas sin base de datos (las de PostgreSQL se omiten)
uv run ruff check src tests  # estilo
```

Con PostgreSQL (pruebas `@pytest.mark.integracion`):

```bash
docker compose up -d db
DATABASE_URL=postgresql+psycopg://rescate:rescate@localhost:5432/rescate uv run pytest
```

Las pruebas de integración vacían tablas de la base a la que apuntan (por ejemplo, las de auditoría de CUM). Usar una base de ensayo, no una con datos que se quieran conservar ni la de una demostración en curso.

Pruebas de seguridad (negativas, contra la API en ejecución con `AUTENTICACION=iam`). Sin `RESCATE_API_URL` se omiten. Usar un proyecto Compose aislado y con volumen nuevo, nunca una base con datos reales; el detalle y el vector de cada contexto están en [tests/security/README.md](tests/security/README.md) y `docs/security/`:

```bash
export POSTGRES_PUERTO=127.0.0.1:55510 API_PUERTO=127.0.0.1:18010 AUTENTICACION=iam \
  IAM_JWT_KEY=seguridad-clave-sintetica-no-real-0123456789abcdef OUTBOX_INTERVALO_S=1 GEMINI_API_KEY=
docker compose -p seguridad up -d --build --wait
RESCATE_API_URL=http://127.0.0.1:18010 RESCATE_DOCKER_PROYECTO=seguridad \
  IAM_SECURITY_JWT_KEY=seguridad-clave-sintetica-no-real-0123456789abcdef \
  DATABASE_URL=postgresql+psycopg://rescate:rescate@127.0.0.1:55510/rescate \
  uv run pytest tests/security -v
docker compose -p seguridad down -v
```

Pruebas de la web (Node 24):

```bash
cd web && npm ci && npm test && npm run build
```

## Evaluación de artefactos generados

El grader determinista valida compilación, Ruff, arquitectura, contratos OpenAPI y
pruebas. La cobertura se calcula sobre `domain/` y `application/` de los cuatro
contextos y debe alcanzar el 80 %.

```bash
uv sync --locked
uv run --locked --with coverage==7.8.2 python evals/graders/determinista.py \
  --reporte evals/reports/grader.json \
  --reporte-cobertura evals/reports/cobertura.json
```

Para calificar una tarea, preparar el artefacto en un worktree con el mismo
commit de partida. Usar el SHA completo de la base y ejecutar desde el
repositorio que contiene el grader y el dataset.

```bash
uv run --locked --with coverage==7.8.2 python evals/run_evals.py \
  --tarea T-RES-01 --raiz ../candidato --commit-base "$BASE_SHA" \
  --reporte evals/reports/T-RES-01.json \
  --reporte-cobertura evals/reports/cobertura-T-RES-01.json \
  --base-cobertura evals/reports/cobertura-base-19d098d.json
```

Definir `BASE_SHA` con el SHA completo de la base antes de ejecutar el comando.
El worktree candidato debe contener también los scripts del grader. El reporte
base de cobertura debe corresponder a la revisión contra la que se evalúa el
artefacto. Los resultados anteriores corresponden al grader determinista. La
evaluación con Gemini y la calibración humana se registran por separado.

## Dónde está cada cosa

| Ruta | Contenido |
|---|---|
| `AGENTS.md` | Convenciones del proyecto y reglas para asistentes de IA |
| `docs/plan/` | Propuesta, plan general, planes por entrega y responsabilidades |
| `docs/research/` | Problema en Colombia, soluciones existentes y normativa |
| `docs/architecture/` | Diagramas C4, contratos entre contextos (`contratos-frontera.md`), ADR y OpenAPI |
| `docs/specs/` | Especificaciones por Bounded Context, RTM y bitácora de prompts |
| `src/rescate/` | Código: `shared/` (base común y contratos) y un paquete por contexto |
| `tests/` | Pruebas automáticas; `tests/security/` son las pruebas negativas por HTTP ([guía](tests/security/README.md)) |
| `evals/` | Golden Dataset, graders, rúbricas y reportes de E3 ([pipeline](evals/PIPELINE.md)) |
| `web/` | SPA compartida ([guía](web/README.md)) |
| `docs/security/` | Vector de amenaza de cada contexto |
| `skills/` | Skills de E2 (arquitectura y programación) y E3 (calidad y seguridad), y registro de revisión humana |
| `.opencode/skills/` | Skills de E1 (especificación) |

## Entrega 3 · verificación reproducible

Desde la raíz, con Python 3.12, uv y Docker Desktop. Usar una base de pruebas
aislada y un puerto libre. Para iniciar los servicios seguir la configuración
de PostgreSQL de este README. No usar datos de producción.

~~~sh
uv sync --locked
docker compose up --build -d --wait
uv run --locked python -m pytest -m "not integracion" -q
uv run --locked python -m pytest evals/test_calibracion.py evals/test_trazabilidad.py -q
uv run --locked python evals/verificar_res.py
uv run --locked python -m evals.consolidar
~~~

Para integración configurar DATABASE_URL en la terminal según la sección de PostgreSQL.
La cuenta de pruebas debe poder crear bases temporales. Ejecutar
`uv run --locked python -m pytest -m integracion --strict-markers -q`.
El contraste V3 requiere el historial con 19d098d. Ejecuta los mismos siete
controles en memoria en dos copias y actualiza evals/reports/v3-res.txt.
Consultar [límites de la evidencia de seguridad](docs/security/vector-res.md)
y [trazabilidad de Reservas](docs/specs/reservations-logistics/evidencia-e3.md).

Para reproducir los artefactos RES en clones temporales con comparación de cobertura:

~~~sh
uv run --locked --with coverage==7.8.2 python -m evals.pipeline --reproducir --base 43899c6 --salida .venv/corrida-res --cobertura evals/reports/cobertura-base-19d098d.json
~~~

Usar un directorio de salida nuevo en cada ejecución. Revisar resultado.json y reports/.
El [pipeline](evals/PIPELINE.md) distingue generación, reproducción y juez externo.
Sin juez solo se valida el grader determinista. Ver [calibración](evals/revision-res.md),
[mediciones de carga](evals/nfr/README.md) e [integración de las vistas](docs/plan/e3-vistas-res.md).
Compose levanta la base, la API y la web.

### Sustentación local

Para crear un entorno independiente con tres perfiles, donaciones y reservas de prueba,
seguir la [guía de la semilla](scripts/SEMILLA.md).
