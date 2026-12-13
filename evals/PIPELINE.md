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
