# Pruebas de seguridad (`tests/security/`)

Pruebas negativas de la Entrega 3 que atacan la API en ejecución por HTTP (`httpx`), con
`AUTENTICACION=iam` y JWT reales. Cada contexto agrega sus archivos `test_<ctx>_*.py` y su
sección en este README. El modelo de amenazas de cada vector está en `docs/security/`.

- Las pruebas por HTTP llevan el marcador `seguridad` y leen la URL base de
  `RESCATE_API_URL`. Sin esa variable se omiten con un aviso, así que la suite por defecto
  (`uv run pytest -m "not integracion"`) no las ejecuta contra nada.
- En CI las ejecuta el job `Seguridad HTTP` (`.github/workflows/seguridad-http.yml`): levanta
  la API con Compose y `AUTENTICACION=iam`, define `RESCATE_API_URL`,
  `RESCATE_DOCKER_PROYECTO` y `DATABASE_URL`, y falla si alguna prueba se omite. Las
  variables de Compose (`AUTENTICACION`, `IAM_JWT_KEY`) solo van en el paso que levanta la
  API: las pruebas en proceso de `tests/security` no deben heredarlas.
- Las pruebas sin red (p. ej. `test_cum_ia_inyeccion.py`) no llevan el marcador y corren
  siempre.
- Todas las identidades, organizaciones y claves que crean las pruebas son sintéticas.
  No ejecutarlas contra una base con datos reales.

## CUM (vector V4, `docs/security/vector-cum.md`)

Archivos: `test_cum_expediente.py` (acceso e integridad del expediente),
`test_cum_prevalidacion.py` (prompt injection, manipulación de parámetros, logs y eventos),
`test_cum_ia_inyeccion.py` (salida inyectada del modelo, sin red) y `cum_entorno.py`
(construye el escenario por la API: administrador, dos donantes y dos receptoras
verificadas, un lote publicado y una reserva).

Además de `RESCATE_API_URL`, las pruebas de CUM usan `RESCATE_DOCKER_PROYECTO`, el nombre
del proyecto Compose, para tres cosas que la API no expone: habilitar el administrador
inicial con el comando de IAM (`python -m rescate.identity_access.adapters.bootstrap`),
leer los logs del contenedor `api` y simular a un intruso con acceso a la base (`psql` en
el contenedor `db`) en SEG-CUM-06, 07, 08 y 15. Requieren el cliente `docker` en el `PATH`.

Reproducción en un proyecto Compose aislado, con volumen nuevo y puertos solo locales (Git
Bash, desde la raíz del repositorio; la clave JWT es de prueba, no se usa en otro lugar):

```bash
export POSTGRES_PUERTO=127.0.0.1:55510 API_PUERTO=127.0.0.1:18010 AUTENTICACION=iam \
  IAM_JWT_KEY=seguridad-cum-clave-sintetica-no-real-0123456789abcdef \
  OUTBOX_INTERVALO_S=1 GEMINI_API_KEY=
docker compose -p segcum up -d --build --wait

RESCATE_API_URL=http://127.0.0.1:18010 RESCATE_DOCKER_PROYECTO=segcum \
  uv run pytest tests/security -k cum -v --tb=short

docker compose -p segcum down -v
```

Sin `GEMINI_API_KEY` la prevalidación corre en modo reglas: las pruebas HTTP verifican
invariantes que valen con o sin IA (nunca hay aprobación ni rechazo, el texto declarado no
se refleja ni llega a logs o eventos, el flujo no se bloquea). La respuesta manipulada del
modelo se prueba sin red en `test_cum_ia_inyeccion.py`.

La fase «antes» se corrió con la imagen construida desde `19d098d` y la fase «después» con
la de esta rama; las salidas están en `evals/reports/seguridad-cum/`. SEG-CUM-08 está
marcada `xfail(strict=True)`: documenta un riesgo residual (reescritura completa de la
cadena desde la base) y fallará en cuanto exista un control que la detecte, para que se
actualice la prueba.

## IAM (V1)

`test_iam_http.py` ejecuta siete escenarios (nueve casos parametrizados) contra IAM real:
registro con campo administrativo, JWT alterado, cabeceras fake, revocación, expediente
ajeno, organización Pendiente y sesión firmada vencida. No usa TestClient.

Además de RESCATE_API_URL, los dos casos de preparación SQL requieren DATABASE_URL de
la misma API de pruebas. La expiración requiere IAM_SECURITY_JWT_KEY sintética de esa
API; el test comprueba primero la firma original y que se actualice una sesión. Nunca
usar servidor, datos ni claves de producción. Las identidades son únicas por corrida.

Ejemplo sobre una API aislada que ya se haya levantado con IAM (variables de prueba):

```bash
RESCATE_API_URL=http://127.0.0.1:18010 \
DATABASE_URL=postgresql+psycopg://rescate:rescate@127.0.0.1:55510/rescate \
IAM_SECURITY_JWT_KEY=la-misma-clave-sintetica-del-contenedor \
uv run pytest tests/security/test_iam_http.py -v --strict-markers --tb=short
```

El job Seguridad HTTP ya suministra esos valores para su API efímera. Antes/después,
controles positivos y alcance: [vector IAM](../../docs/security/vector-iam.md). En E2 y
la API posterior pasan los nueve casos; son controles existentes verificados, no nueve
vulnerabilidades nuevas. El lector debe distinguir estas corridas de la ejecución del
CI sobre la rama completa con CUM/pgvector.
