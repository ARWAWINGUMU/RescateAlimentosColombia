# Ejecución de E3

Desde la raíz con dependencias de desarrollo instaladas. Cada corrida requiere
una salida nueva. Se usan clones temporales locales sin enlaces duros, uno por tarea.
La base debe incluir los controles del grader. Los cambios sin commit quedan fuera.

~~~text
uv run python -m evals.pipeline --reproducir --base 43899c6 --salida .venv/e3-replay
uv run python -m evals.pipeline --generar --base HEAD --tarea T-RES-01 --salida .venv/e3-nueva
~~~

Sin --tarea se consideran todos los datasets disponibles. La generación requiere
Codex CLI autenticado. El modo reproducir aplica los parches guardados únicamente
en las copias. Se comprueba HEAD, alcance y aceptación con run_evals.py.
Para comparar cobertura agregar --cobertura con un JSON de referencia compatible
y coverage instalado. El aislamiento Git evita mezclar cambios, pero no es una
barrera de ejecución para código ajeno. Utilizar tareas y artefactos revisados.

El juez opcional usa --juez RUTA_EJECUTABLE --rubrica RUTA_TEXTO. Recibe por
entrada estándar JSON UTF-8 con tarea, parche y rubrica. Debe devolver solo
un objeto JSON con id, evaluador Gemini, calidad_legibilidad, casos_borde,
pruebas_no_enganosas y motivo. El pipeline calcula la huella del parche.
Solo se invoca tras aprobar el determinista. No incluir claves en argumentos.
Este adaptador queda pendiente de prueba con el proveedor. Sin juez el éxito
del comando certifica únicamente la fase determinista. Ver resultado.json y
reports/artefactos-CTX. Una tarea rechazada o un error devuelve estado no cero.
El reporte separa ausencia de juez, rechazo y fallos técnicos.

Cada ejecución conserva el subconjunto seleccionado en dataset/tareas.jsonl.
resultado.json incluye segundos de ejecución por tarea (incluida preparación),
tipo y tasas por tipo, modo y uso de comparación de cobertura. Costo nulo indica
que el proveedor no reportó el importe. En reproducción no se infiere el modelo.

## Integración de los cuatro contextos

Usar dataset/tareas-<ctx>.jsonl y reports/artefactos-<ctx>/ con iam, don, res o cum en minúsculas. Cada línea requiere id T-CTX-NN, tipo, prompt, archivos_permitidos, criterios_aceptacion y pytest_nodes. El pipeline produce dataset/tareas.jsonl en la salida de cada ejecución. Para reproducir la cobertura de 19d098d usar coverage==7.8.2. Con 7.18.0 cambió el denominador de 1.455 a 1.405 líneas y la comparación marcó una regresión en IAM.

El juez admite también un archivo .py ejecutado con el intérprete del pipeline. La prueba test_contrato_juez_sin_proveedor usa un doble sin red y no genera calificaciones reales. Para el corte final conservar dataset, parches, reportes por tarea y cobertura, revisiones emparejadas, consolidado y mediciones citadas. Mantener pilotos y reproducciones en el historial hasta acordar el archivo de evidencias.

## Adaptador opcional de Gemini

Una vez acordados el modelo y la rúbrica, definir GEMINI_JUEZ_MODELO y GEMINI_API_KEY en el entorno local. Mantener la clave fuera de Git. El siguiente comando envía al proveedor la tarea, su parche y la rúbrica. Revisar esos tres insumos antes de ejecutarlo. El archivo de rúbrica lo aporta el equipo.

~~~text
uv run --locked --with coverage==7.8.2 python -m evals.pipeline --reproducir --base 43899c6 --tarea T-RES-06 --salida .venv/juez-res06 --cobertura evals/reports/cobertura-base-19d098d.json --juez evals/juez_gemini.py --rubrica RUTA_RUBRICA
~~~

La prueba con cliente simulado valida formato y rechazo de notas inválidas. La aprobación conjunta sigue pendiente hasta obtener respuestas reales. El adaptador no calcula el coste ni sustituye la revisión humana.

## Calificar los seis parches existentes de RES

Completar primero la [revisión independiente](revision-res.md). En PowerShell, para
usar la versión de la rúbrica comprobada antes de integrar DON, desde la raíz:

~~~powershell
uv run --locked python -c "import pathlib, subprocess; pathlib.Path('.venv/rubrica-res.md').write_bytes(subprocess.check_output(['git','show','2bed06e:evals/rubricas/calidad-pruebas.md']))"
uv run --locked python -m evals.juzgar_res --rubrica .venv/rubrica-res.md
~~~

El primer comando copia los bytes de Git sin pasar por la codificación de la
consola. Si falta el commit en la copia local, obtener primero la rama DON con
`git fetch origin feature/donations-inventory-e3`. El segundo comando valida la
huella SHA-256 de E3 antes de cualquier llamada, incluso sin notas guardadas.
Solo normaliza CRLF a LF. La huella esperada es
`db63af4d08a3b79c6aefe5ccf3ededbba5babf4e0f1fb97614713b9017d6da7e`.
Tras integrar DON se puede omitir `--rubrica` si el contenido coincide.
Una rúbrica nueva requiere un corte separado y revisar la huella fijada en
`juzgar_res.py`. El ensayo local no llama al proveedor. Para una corrida
real, configurar GEMINI_API_KEY y GEMINI_JUEZ_MODELO en el entorno local y agregar
`--enviar` al segundo comando. Esto transmite la tarea, el parche y la rúbrica
a Gemini y puede generar cargos. Ejecutar una sola instancia por vez.

Cada respuesta validada se guarda en `evals/reports/revision-res-gemini.json`.
Repetir con el mismo modelo y rúbrica omite las notas ya guardadas. Si se
interrumpe antes de guardar una respuesta, el proveedor podría cobrar el reintento.
Un cambio de tarea, parche, modelo o rúbrica exige revisar la procedencia antes
de continuar. Con ambas revisiones, ejecutar `uv run --locked python -m evals.consolidar`.
No sumar el corte `--referencias` al del agente.

### Integración con DON

Al combinar la base de RES de 949ed1c con DON 2bed06e, Git integró
`web/src/App.tsx` automáticamente. En `.env.example` hay que conservar
`GEMINI_JUEZ_MODELO` de DON y las opciones de CUM `CUM_AGENTE`,
`CUM_AGENTE_TIEMPO_LIMITE_S`, `CUM_RAG_FRAGMENTOS` y
`GEMINI_MODELO_EMBEDDINGS`. Mantener una sola definición de cada variable
y dejar la clave de API vacía en el ejemplo.
