# Validación de la Skill sobre los datasets de CUM y RES (13-dic-2026)

Base de las tareas: `develop` en `19d098d`. Script: `skills/eval-task-writer/scripts/validar_tareas.py`. Herramienta con la que se redactaron las tareas, las referencias y el script: Claude Code. Las salidas de esta página son copias de ejecuciones reales; los comandos se corren desde la raíz del repositorio.

## 1. Borrador de las tareas de CUM

`borrador-tareas-cum.jsonl` es la primera versión de las cinco tareas, antes de pasar por el validador y por la revisión. Se conserva para que la corrida se pueda repetir.

```text
python skills/eval-task-writer/scripts/validar_tareas.py skills/eval-task-writer/evidence/borrador-tareas-cum.jsonl --contexto CUM
```

Primera versión del script (sin el ajuste de la sección 3):

```text
AVISO-CRITERIO-VAGO  T-CUM-01  criterio 2: «adecuado»
AVISO-CRITERIO-SIN-DATO  T-CUM-01  criterio 4: sin dato verificable
CRITERIO-VAGO  T-CUM-01  criterio 5: «funcionando» sin dato
AVISO-CRITERIO-SIN-DATO  T-CUM-02  criterio 4: sin dato verificable
AVISO-CRITERIO-SIN-DATO  T-CUM-02  criterio 5: sin dato verificable
CRITERIO-VAGO  T-CUM-03  criterio 1: «bien» sin dato
AVISO-CRITERIO-SIN-DATO  T-CUM-03  criterio 2: sin dato verificable
AVISO-CRITERIO-SIN-DATO  T-CUM-03  criterio 3: sin dato verificable
CRITERIO-VAGO  T-CUM-04  criterio 2: «limpio» sin dato
AVISO-NODO-EXISTE  T-CUM-04  tests/compliance_traceability/test_reglas.py::test_las_reglas_se_acumulan ya existe en la copia revisada
AVISO-CRITERIO-SIN-DATO  T-CUM-05  criterio 4: sin dato verificable
3 errores, 8 avisos
```

Versión final del script: `3 errores, 4 avisos` (desaparecen los cuatro avisos de criterios que nombran los nodos de aceptación o la suite).

| Hallazgo | Criterio del borrador | Corrección en la versión final |
|---|---|---|
| `CRITERIO-VAGO` T-CUM-01 | «La suite existente de CUM sigue funcionando correctamente.» | Criterio de alcance común: archivos permitidos, Ruff y hexagonal-guard sin violaciones y la suite sin integración con el mismo resultado |
| `AVISO-CRITERIO-VAGO` T-CUM-01 | «el resultado es un hallazgo R-PRE-4 adecuado» | Exactamente `['R-PRE-4']`, severidad `IncumpleRegla` y el mensaje con la unidad |
| `CRITERIO-VAGO` T-CUM-03 | «Cada prueba cubre bien su caso borde.» | Un criterio por caso con la `Integridad` esperada, p. ej. `[r1, r3, r2]` da `Integridad(False, 3, 1)`, y otro que exige que las pruebas maten dos mutantes concretos de `verificar_cadena` |
| `CRITERIO-VAGO` T-CUM-04 | «El código queda más limpio y legible.» | Se quita: la legibilidad la califica el juez LLM con su rúbrica. En su lugar, la tupla `REGLAS_PREVALIDACION` y lo que devuelve cada función |
| `AVISO-CRITERIO-SIN-DATO` T-CUM-02 | «La prevalidación con etiqueta vencida es Completada en modo IA y no bloquea.» | Modo, estado, códigos de hallazgos y el `resultado` del evento `PrevalidacionCompletada` (`Advertencia: 2`) |
| `AVISO-NODO-EXISTE` T-CUM-04 | `test_las_reglas_se_acumulan` | Se acepta: es un nodo de regresión de la refactorización y la tarea tiene otro nodo nuevo |

La revisión a mano del mismo borrador encontró problemas que el script no ve, porque el prompt y los criterios eran coherentes en forma pero no en contenido:

- T-CUM-01 y T-CUM-05: el prompt no decía con qué valores parametrizar las pruebas ni qué mensaje esperar. Un agente podía cumplir el nombre del nodo con un solo valor. La versión final los fija en el prompt.
- T-CUM-03: el prompt no daba el resultado esperado de cada caso. Una prueba que solo afirmara `not integra` habría pasado el grader determinista. La versión final fija los tres campos de `Integridad`.
- T-CUM-04: el prompt no prohibía modificar las pruebas existentes, así que una «refactorización» que cambiara el comportamiento podía ajustar las pruebas para pasar. La versión final lo prohíbe y lo pone como criterio.
- T-CUM-02: no decía qué `resultado` debía llevar el evento ni que las llamadas existentes solo cambian para pasar `AHORA`.

## 2. Versión final de `evals/dataset/tareas-cum.jsonl`

```text
uv run python skills/eval-task-writer/scripts/validar_tareas.py evals/dataset/tareas-cum.jsonl --base 19d098d
```

```text
AVISO-NODO-EXISTE  T-CUM-04  tests/compliance_traceability/test_reglas.py::test_las_reglas_se_acumulan ya existe en la copia revisada
AVISO-BASE  T-CUM-01  …::test_r_pre_4_unidad_litro_admitida_por_don_no_genera_hallazgo: ausente en 19d098d
AVISO-BASE  T-CUM-01  …::test_r_pre_4_unidades_que_don_rechaza_incumplen: ausente en 19d098d
AVISO-BASE  T-CUM-02  …::test_fecha_extraida_vencida_con_declarada_vigente_advierte: ausente en 19d098d
AVISO-BASE  T-CUM-02  …::test_fecha_extraida_del_mismo_dia_no_es_vencida: ausente en 19d098d
AVISO-BASE  T-CUM-02  …::test_fecha_extraida_vencida_con_declarada_vencida_no_duplica: ausente en 19d098d
AVISO-BASE  T-CUM-02  …::test_prevalidacion_con_etiqueta_vencida_advierte_y_no_bloquea: ausente en 19d098d
AVISO-BASE  T-CUM-03  …::test_verificar_cadena_vacia_es_integra: ausente en 19d098d
AVISO-BASE  T-CUM-03  …::test_verificar_cadena_con_el_primer_registro_alterado: ausente en 19d098d
AVISO-BASE  T-CUM-03  …::test_verificar_cadena_detecta_registros_reordenados: ausente en 19d098d
AVISO-BASE  T-CUM-03  …::test_verificar_cadena_rechaza_un_registro_resellado_desde_la_genesis: ausente en 19d098d
AVISO-BASE  T-CUM-04  …::test_aplicar_reglas_compone_las_reglas_en_orden: ausente en 19d098d
AVISO-BASE  T-CUM-04  …::test_las_reglas_se_acumulan: pasa en 19d098d
AVISO-BASE  T-CUM-05  …::test_gemini_fecha_fuera_de_aaaa_mm_dd_es_salida_invalida: ausente en 19d098d
AVISO-BASE  T-CUM-05  …::test_gemini_fecha_en_semana_iso_degrada_la_prevalidacion: ausente en 19d098d
0 errores, 15 avisos
```

(`…` abrevia la ruta del archivo de prueba, que el script imprime completa.)

### Las referencias resuelven las tareas

Cada referencia (`evals/reports/referencia-cum/T-CUM-NN.patch`) se escribió en un `git worktree` desechable de `19d098d`, se aplicó con `git apply --ignore-space-change` sobre una copia limpia y se comprobó así:

| Tarea | Tipo | Nodos con la referencia | Nodos con el `src/` de la base | Suite sin integración | Grader determinista de RES |
|---|---|---|---|---|---|
| T-CUM-01 | `correccion_defecto` | 6 pasan (1 + 5 parámetros) | 6 fallan | 412 pasan | aprobado |
| T-CUM-02 | `regla_negocio` | 4 pasan | 4 fallan | 410 pasan | aprobado |
| T-CUM-03 | `casos_borde` | 4 pasan | — (no cambia `src/`); mutantes abajo | 410 pasan | aprobado |
| T-CUM-04 | `refactorizacion` | 2 pasan | el módulo de pruebas no importa (`REGLAS_PREVALIDACION` no existe) | 407 pasan | aprobado |
| T-CUM-05 | `correccion_defecto` | 5 pasan (4 parámetros + 1) | 5 fallan | 411 pasan | aprobado |

La base tiene 406 pruebas sin integración. En las cinco, Ruff (`check` y `format --check` sobre `src tests`) y hexagonal-guard (0 violaciones, los mismos 4 avisos de la base) quedan limpios, y los archivos cambiados son un subconjunto de `archivos_permitidos`.

La última columna es `evals/graders/determinista.py` de la rama `feature/res-evals-e3` (`877ac13`), extraído sin versionar en cada copia y ejecutado con los `pytest_nodes` de la tarea. Sus reportes son `evals/reports/referencia-cum/T-CUM-NN.json`: los seis controles comunes (`compilacion`, `lint`, `arquitectura`, `esquemas_openapi`, `contratos_api`, `pruebas_y_contratos`) y el de cada nodo de aceptación terminan con código 0.

Mutantes de `verificar_cadena` para T-CUM-03, sembrados en la copia y revertidos:

| Mutante | Pruebas nuevas que fallan |
|---|---|
| A: no compara `huella_anterior` con la huella del registro previo | 2 de 4 (reordenados y resellado desde la génesis) |
| B: no recalcula la huella del contenido | 1 de 4 (primer registro alterado) |

## 3. Dataset de RES (`tareas-res.jsonl` de Jose)

Sobre una copia temporal, sin editar el archivo de Jose:

```text
git show origin/feature/res-evals-e3:evals/dataset/tareas-res.jsonl > <temporal>/tareas-res.jsonl
uv run python skills/eval-task-writer/scripts/validar_tareas.py <temporal>/tareas-res.jsonl --contexto RES --base 19d098d
```

Primera versión del script: `0 errores, 5 avisos`, todos `AVISO-CRITERIO-SIN-DATO … criterio 3` («El cambio se limita a agregar la prueba y los imports necesarios. La suite existente de RES conserva su resultado.»). Ese criterio sí es verificable: lo comprueban el control de alcance de `run_evals.py` y la suite del grader. Era un falso positivo del script, que se corrigió aceptando como dato las menciones a los controles del grader (nodos, suite, archivos permitidos, Ruff, hexagonal-guard). Con la versión final:

```text
AVISO-BASE  T-RES-01  tests/reservations_logistics/test_service.py::test_cancelacion_un_microsegundo_antes_del_vencimiento: ausente en 19d098d
AVISO-BASE  T-RES-02  tests/reservations_logistics/test_service.py::test_recepcion_con_novedad_incompleta_conserva_recogida: ausente en 19d098d
AVISO-BASE  T-RES-03  tests/reservations_logistics/test_service.py::test_cancelacion_en_el_instante_de_vencimiento_conserva_saldo: ausente en 19d098d
AVISO-BASE  T-RES-04  tests/reservations_logistics/test_service.py::test_emisor_de_codigo_vacio_revierte_y_permite_reintento: ausente en 19d098d
AVISO-BASE  T-RES-05  tests/reservations_logistics/test_service.py::test_recepcion_igual_a_entrega_parcial_sin_novedad: ausente en 19d098d
0 errores, 5 avisos
```

Sobre una copia de la punta de su rama (`877ac13`, `--raiz` en esa copia, sin `--base`): `0 errores, 0 avisos`; los nodos tampoco existen allí, porque sus soluciones están guardadas como parches en `evals/reports/artefactos-res/` y no aplicadas.

Observaciones para el dueño de RES (no son errores del script):

- Las cinco tareas son `casos_borde`. El plan de E3 pide los cuatro tipos; `consolidar.py` reporta la tasa por tipo, así que RES aportará una sola clase.
- El primer criterio de cada tarea repite literalmente la última parte del prompt. No es incorrecto, pero el juez no recibe un criterio independiente del enunciado.

## 4. Límites observados

- El aviso de «palabra vaga con dato» deja pasar criterios como «un hallazgo R-PRE-4 adecuado»: el código `R-PRE-4` cuenta como dato aunque «adecuado» sigue sin definir qué se espera del hallazgo. Por eso los avisos se revisan a mano.
- Los cuatro problemas de la revisión a mano de la sección 1 no los detecta el script. Los detectan la solución de referencia, los mutantes y la lectura del prompt como lo leería el agente.
