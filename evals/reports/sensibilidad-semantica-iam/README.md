# Sensibilidad semántica adicional IAM — 2026-12-14

Se aplica edge-case-tests a las mismas referencias y nodos evaluados por Yeiner,
sin cambiar sus parches ni notas. Base `77f8b16`; Python 3.12.10. Los worktrees
de referencia se prepararon aplicando cada parche T-IAM-04/05 de artefactos-iam
sobre copias separadas de esa base. No se modifica el producto de la rama.

| Tarea / mutante | Cambio conservando los símbolos | Fallo observado |
|---|---|---|
| 04 / nfc | normalizar_nombre sigue existiendo; omitir unicodedata.normalize | AssertionError: Cafe descompuesto distinto de Café |
| 04 / longitud | Cambiar máximo de 255 a 256 | DID NOT RAISE DatosInvalidos |
| 05 / patron | _PATRON_CORREO sigue siendo re.Pattern; usar .* | DID NOT RAISE DatosInvalidos |
| 05 / minusculas | Conservar patrón y función, quitar lower() | AssertionError: mayúsculas distintas del correo esperado |

Para cada fila se ejecutó el mismo nodo sin skip: original 0 → mutante 1 →
restaurado 0. Los archivos originales se restauraron byte a byte en finally.
Resultado: **4 detectados, 0 sobrevivientes, 0 fallos de entorno/importación**.
Los doce logs y los cuatro diffs mutantes están en esta carpeta; resultado.json
vincula cada control con el nodo y la SHA-256 del parche de tarea evaluado.

## Reproducir

1. Crear worktree separado de 77f8b16 para cada tarea y aplicar su parche de
   evals/reports/artefactos-iam (no el mutante todavía).
2. Con dependencias de uv.lock, ejecutar el nodo de resultado.json mediante
   `python -m pytest -q -p no:cacheprovider <nodo>` y PYTHONPATH apuntando a src
   de esa copia. Resultado esperado 0.
3. Aplicar uno de los diffs de esta carpeta. Repetir exactamente el mismo nodo;
   debe fallar por la aserción de la tabla, no por importación. Resultado 1.
4. Restaurar solo el diff mutante, conservando el parche de referencia. Repetir
   el nodo y comprobar resultado 0. No encadenar mutaciones sin restaurarlas.

## Relación con la evaluación humana

Los ImportError originales siguen conservados en artefactos-iam. Esta evidencia
resuelve la carencia de sensibilidad semántica, no cambia la crítica histórica:
la revisión humana identificó correctamente un límite del ensayo inicial.
No se reenvían tareas a Gemini ni se recalifican los valores humanos. Promedio
humano 4,6/5, aprobación humana 3/5 y calibración permanecen tal como se registraron.

Suites IAM restauradas (sin integración PostgreSQL): T-IAM-04, 94 passed y 21 deselected en 21,27 s; T-IAM-05, 94 passed y 21 deselected en 20,90 s. No se repite el grader completo porque los parches de referencia no cambiaron; estos controles verifican restauración y ausencia de regresión en IAM.
