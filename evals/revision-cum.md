# Revisión humana de las cinco referencias de CUM

David revisa cada parche antes de conocer las notas del juez Gemini, con la misma
rúbrica: [rubricas/calidad-pruebas.md](rubricas/calidad-pruebas.md). Las notas no son
resultados del grader determinista, que ya aprobó las cinco referencias.

| Parche | Tipo | Pregunta para el revisor |
| --- | --- | --- |
| [01](reports/referencia-cum/T-CUM-01.patch) | corrección de defecto | ¿Las pruebas fallarían si `litro` volviera a rechazarse o si `g`, `l`, `ml`, `caja` o `pan` volvieran a admitirse? ¿Se comprueba el código, la severidad y que el mensaje nombre la unidad? |
| [02](reports/referencia-cum/T-CUM-02.patch) | regla de negocio | ¿Se distinguen los tres casos de la fecha extraída (vencida, del mismo día, y vencida cuando la declarada también lo está)? ¿Se verifica que el hallazgo no bloquea ni aprueba? |
| [03](reports/referencia-cum/T-CUM-03.patch) | casos borde | ¿Cada prueba fija la `Integridad` exacta (posición del registro roto y cuántos se verificaron) y no solo que la cadena «no es íntegra»? ¿El registro resellado desde la génesis tiene una huella válida por sí solo? |
| [04](reports/referencia-cum/T-CUM-04.patch) | refactorización | ¿La prueba detectaría un cambio en el orden de las reglas o que `aplicar_reglas` dejara de componerlas? ¿Las pruebas existentes quedaron intactas? |
| [05](reports/referencia-cum/T-CUM-05.patch) | corrección de defecto | ¿Los cuatro formatos de fecha rechazados son los del defecto, y se sigue aceptando `AAAA-MM-DD`? ¿Se comprueba que la prevalidación termina degradada, sin datos extraídos ni hallazgos? |

## Cómo llenarla

Editar [reports/referencia-cum/juez-humano.json](reports/referencia-cum/juez-humano.json).
En cada tarea, asignar tres enteros de 1 a 5 (`calidad_legibilidad`, `casos_borde`,
`pruebas_no_enganosas`) y escribir en `motivo` la justificación, citando una aserción
del parche. En `pruebas_no_enganosas` una nota alta significa mejor evidencia. Una tarea
aprueba si los tres valores son al menos 3 y el último es al menos 4. Conservar `id`,
`sha256` y `evaluador`. Una fila con los tres valores en `null` sigue pendiente.

Comprobar el archivo y ver el corte de referencias:

~~~text
uv run --locked python -m evals.consolidar --referencias
~~~

El juez Gemini se corre después y sus notas van en
`reports/referencia-cum/juez-gemini.json`. El corte de referencias no se suma al del
agente.
