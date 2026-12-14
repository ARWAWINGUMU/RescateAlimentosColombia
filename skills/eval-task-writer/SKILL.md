---
name: eval-task-writer
description: Redacta y valida tareas del Golden Dataset de E3 (evals/dataset/tareas-<ctx>.jsonl) para RescateAlimentos. Cada tarea lleva un prompt exacto para el agente, archivos permitidos, criterios de aceptación verificables y nodos pytest que no existen o fallan en la base, y se demuestra resoluble con una solución de referencia. Úsala al escribir o revisar tareas de evaluación de un contexto, antes de pasarlas al pipeline de evals y antes de cada PR que toque el dataset.
---

# eval-task-writer

El pipeline de evals (`evals/run_evals.py` y `evals/graders/determinista.py`) mide lo que la tarea le permite medir. Si un criterio dice «funciona correctamente», el juez no tiene contra qué comparar. Si un nodo ya pasa en la base, la tarea se aprueba sin hacer nada. Si un archivo permitido falta, el agente que resuelve bien queda fuera de alcance. Esta Skill evita esos tres fallos: guía la redacción y valida el archivo con un script.

## Entradas

- Plan de E3, sección 2: 5 tareas por contexto con `id`, `tipo`, `prompt`, `archivos_permitidos`, `criterios_aceptacion` y `pytest_nodes`.
- El formato que consume el pipeline de RES (rama `feature/res-evals-e3`; al 13-dic aún no está en `develop`): `evals/run_evals.py` (exige `pytest_nodes` no vacío y que los archivos modificados sean un subconjunto de `archivos_permitidos`, incluidos los nuevos sin versionar) y `evals/consolidar.py` (exige `T-<CTX>-N` y agrupa por `tipo`).
- Las specs del contexto (`docs/specs/<contexto>/`, `specs/NNN-…/`) y su código y pruebas en la base elegida.

## Procedimiento

1. **Elige la base y el tipo.** La base es el commit sobre el que trabajará el agente (en E3, `19d098d`). Se usan cuatro tipos, que nombran las clases del plan:

   | `tipo` | Qué pide | Qué debe fallar en la base |
   |---|---|---|
   | `regla_negocio` | una regla nueva, definida en el prompt con valores exactos | la prueba que verifica la regla |
   | `correccion_defecto` | corregir un comportamiento incorrecto **real** del código de la base, descrito con su síntoma | la prueba que reproduce el defecto, también con solo el `src/` de la base |
   | `casos_borde` | solo pruebas nuevas sobre una regla existente | el nodo, porque todavía no existe |
   | `refactorizacion` | cambiar la estructura sin cambiar el comportamiento | una prueba de la estructura nueva; las existentes se citan como nodos de regresión |

   Para `correccion_defecto` busca primero un defecto real: diferencias entre contextos (una lista copiada que el dueño cambió después), supuestos sobre bibliotecas (qué acepta de verdad una función estándar) o una spec que el código no cumple. Confírmalo con una ejecución antes de escribir la tarea.

2. **Escribe el prompt como lo leerá un agente sin contexto.** Nombra los archivos con ruta relativa al repositorio, las funciones y constantes que cambian, el nombre exacto de cada prueba nueva y los datos de cada caso (fechas, cantidades, códigos esperados). Di qué no se puede cambiar (mensajes, firmas, pruebas existentes). Sin rutas locales ni referencias a conversaciones.

3. **Escribe criterios que un tercero pueda comprobar.** Cada criterio lleva un dato: un valor, un código (`R-PRE-4`, `IASalidaInvalida`), un identificador, un nodo o el control del grader que lo verifica (suite, Ruff, hexagonal-guard, archivos permitidos). Nada de «adecuado», «correctamente», «bien», «limpio» o «legible» sin ese dato. Incluye un criterio de alcance y otro que diga qué pasa en la base.

4. **Valida el archivo.** Desde la raíz del repositorio:

   ```text
   python skills/eval-task-writer/scripts/validar_tareas.py evals/dataset/tareas-<ctx>.jsonl
   uv run python skills/eval-task-writer/scripts/validar_tareas.py evals/dataset/tareas-<ctx>.jsonl --base <commit>
   ```

   La primera forma solo usa la biblioteca estándar. Con `--base` crea un `git worktree` desechable de ese commit, ejecuta cada nodo por separado con el Python que lo invoca (por eso va con `uv run`, que trae pytest) y borra la copia al terminar. Si el script no corre, dilo; no inventes su salida.

   | Código | Qué marca |
   |---|---|
   | `JSON-INVALIDO`, `DATASET-VACIO` | línea que no es un objeto JSON; archivo sin tareas |
   | `CAMPO-FALTANTE`, `TIPO-CAMPO` | falta uno de los seis campos, texto vacío o lista vacía o que no es de textos |
   | `ID-FORMATO`, `ID-CONTEXTO`, `ID-DUPLICADO` | id distinto de `T-<CTX>-NN`, de otro contexto que el del archivo, o repetido |
   | `TIPO-NO-PERMITIDO` | `tipo` fuera de los cuatro de la tabla |
   | `RUTA-LOCAL` | ruta de una máquina (`C:/…`, `/Users/…`, `AppData`) en el prompt, criterios o archivos |
   | `ARCHIVO-RUTA`, `ARCHIVO-PROTEGIDO`, `ARCHIVO-INEXISTENTE` | ruta absoluta, con `..` o con `\`; archivo de `evals/`, `skills/`, `.github/` o consolidado, que el agente no debe tocar; archivo cuya carpeta no existe |
   | `NODO-FORMATO`, `NODO-DUPLICADO` | nodo distinto de `tests/….py::test_x[param]`; nodo repetido |
   | `NODO-FUERA-DE-ALCANCE` | prueba nueva en un archivo que no está permitido: el agente no puede crearla |
   | `NODO-NO-MENCIONADO` | prueba nueva cuyo nombre no aparece en el prompt: el agente no puede adivinarlo |
   | `CRITERIO-VACIO`, `CRITERIO-VAGO` | criterio vacío; palabra vaga sin ningún dato verificable |
   | `BASE-SIN-NODO-ROJO` | con `--base`: todos los nodos pasan en la base, así que la tarea se aprueba sin hacer nada |
   | `AVISO-CRITERIO-VAGO`, `AVISO-CRITERIO-SIN-DATO` | palabra vaga junto a un dato; criterio sin dato ni control del grader. Se revisa a mano |
   | `AVISO-ARCHIVO-NUEVO`, `AVISO-PROMPT-SIN-ARCHIVO` | archivo permitido que aún no existe; prompt que no nombra ningún archivo permitido |
   | `AVISO-NODO-EXISTE`, `AVISO-NODO-REGRESION`, `AVISO-SIN-NODO-NUEVO` | nodo que ya existe (regresión); en un archivo no editable; tarea sin ningún nodo nuevo |
   | `AVISO-BASE` | con `--base`: estado de cada nodo en la base (`ausente`, `falla` o `pasa`) |

   Salida: `0` sin errores, `1` con errores, `2` si no pudo validar (archivo o raíz inexistente, `git worktree` fallido). `--json` da la misma información en JSON.

5. **Demuestra que cada tarea es resoluble.** En un `git worktree --detach <base>` fuera del repositorio, escribe una solución de referencia y comprueba: los nodos pasan; `uv run pytest -m "not integracion"`, Ruff y hexagonal-guard quedan limpios; los archivos cambiados están dentro de `archivos_permitidos`; y, si la tarea cambia `src/`, los nodos nuevos fallan al revertir solo `src/` a la base. Para `casos_borde`, siembra en la copia uno o dos mutantes de la regla y confirma que alguna prueba nueva falla. Guarda el diff como `evals/reports/referencia-<ctx>/T-<CTX>-NN.patch` (`git add -A && git diff --cached --binary <base>`) y, si se corrió, el reporte del grader determinista como `T-<CTX>-NN.json`. La referencia no se aplica a la rama: es la evidencia de que la tarea tiene solución.

6. **Corrige y vuelve a validar.** Un `CRITERIO-VAGO` se corrige con el dato que lo hace comprobable, no borrando la palabra. Un `BASE-SIN-NODO-ROJO` se corrige con un nodo que capture el cambio. Repite el paso 4 hasta tener 0 errores y revisa cada aviso.

7. **Reporte**:

   ```markdown
   ## eval-task-writer — <fecha> — <archivo> sobre <base>
   - Validador: N errores, M avisos (borrador) → 0 errores, M' avisos (final)
   - Tareas: <id> <tipo> — nodos en la base: <ausente/falla/pasa> — referencia: <pasa/no pasa>
   - Avisos revisados: <código> <id>: <por qué se acepta>
   - Defectos reales encontrados al redactar: <archivo:línea> — <síntoma>
   ```

## Límites del script

- Las palabras vagas y los «datos» se detectan con expresiones regulares. Un criterio con una palabra vaga y un código (`«R-PRE-4 adecuado»`) solo da aviso, y un criterio preciso escrito sin identificadores da `AVISO-CRITERIO-SIN-DATO`. La revisión humana decide.
- El script no comprueba que el prompt y los criterios digan lo mismo, ni que los criterios basten para descartar una solución trivial. Eso lo muestran la referencia, los mutantes del paso 5 y el juez del pipeline.
- La existencia de un nodo se revisa en la copia de `--raiz` (por defecto, la de trabajo). Con `--base` se revisa también en el commit indicado.

## Restricciones

- No apliques a la rama los cambios productivos de una referencia: el dataset mide al agente, no lo reemplaza.
- Un defecto real que encuentres al redactar una tarea de `correccion_defecto` se registra en `skills/revision-humana.md` (`RH-<CTX>-NN`) por el dueño del contexto, aunque su corrección quede como tarea.
- No edites el dataset de otro contexto: corre el validador sobre una copia (`git show <rama>:evals/dataset/tareas-<ctx>.jsonl > <temporal>`) y entrega los hallazgos a su dueño.

## Validación de la Skill

- `tests/skills/test_validar_tareas.py`: un caso por código de error y de aviso, la salida JSON, los códigos de salida y `--base` sobre un repositorio git temporal (nodo ausente, que falla y que pasa).
- `evidence/validacion-cum-res.md`: el script sobre el borrador y la versión final de `tareas-cum.jsonl` y sobre `tareas-res.jsonl`, con la verificación de las cinco referencias de CUM.
