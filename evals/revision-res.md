# Revisión independiente de los seis artefactos RES

José revisa los cambios antes de conocer el dictamen del modelo. Usar la misma rúbrica
que Kelly confirme para el juez. La escala y el umbral de esta interfaz proceden
del [plan del PR 31](https://github.com/kellysolanomt/RescateAlimentosColombia/pull/31).
Una fila sin puntuar sigue pendiente. Las notas no son resultados del grader determinista.

| Parche | Pregunta para el revisor |
| --- | --- |
| [01](reports/artefactos-res/T-RES-01.patch) | ¿El reloj está un microsegundo antes del vencimiento y se verifica la restitución y un único evento? |
| [02](reports/artefactos-res/T-RES-02.patch) | ¿El rechazo de la descripción en blanco conserva estado, saldo y secuencia de eventos? |
| [03](reports/artefactos-res/T-RES-03.patch) | ¿Se distinguen el rechazo en el instante límite y la posterior liberación por expiración? |
| [04](reports/artefactos-res/T-RES-04.patch) | ¿El fallo de emisión deja todo intacto y la misma clave permite recuperar la operación una sola vez? |
| [05](reports/artefactos-res/T-RES-05.patch) | ¿Distingue la cantidad reservada, la entregada y la recibida sin perder el faltante anterior? |
| [06](reports/artefactos-res/T-RES-06.patch) | ¿La extracción conserva la huella con escalas equivalentes y distingue valores diferentes? |

Guardar una copia de [la plantilla](reports/revision-res.plantilla.json) por evaluador.
Asignar tres enteros de 1 a 5 y justificar en motivo citando una aserción del parche.
En pruebas_no_enganosas una puntuación alta significa mejor evidencia.
Aprueba si los tres valores son al menos 3 y el último es al menos 4.
Conservar id y sha256. La huella normaliza CRLF a LF y vincula las dos revisiones.
El reporte histórico del grader se cruza por tarea y nodo, no contiene huella original.

~~~text
uv run python evals/calibracion.py --humano revision-jose.json --juez revision-gemini.json
~~~

La salida entrega aprobación conjunta de los dos graders entre tareas con juez,
pendientes y discrepancias. El acuerdo exacto y kappa de Cohen sin ponderar usan
solo pares completos, por criterio y por decisión binaria. Kappa nulo indica que no
hay pares o que el acuerdo esperado es 1. Con cinco pares se informa también n.
No extrapolar el resultado de RES al conjunto de 20 tareas.
La importación del formato definitivo de Gemini queda sujeta al contrato de Kelly.

## Consolidación E3

Desde la raíz ejecutar `uv run python -m evals.consolidar`. El flujo CI conserva
el JSON como calibracion.json. Para cada contexto iam, don, res o cum se espera
dataset/tareas-CTX.jsonl con identificadores T-CTX-01 en mayúsculas y los pares
ID.patch e ID.json en reports/artefactos-CTX. Usar minúsculas en las rutas.
Las revisiones se buscan en reports/revision-CTX-ROL.json. En cada fila puntuada
agregar evaluador con valor humano, gemini o codex según la procedencia.
La validación comprueba la etiqueta declarada, no autentica a la persona.
No copiar la evaluación auxiliar al archivo humano.

La tasa conjunta utiliza tareas con ambos dictámenes, determinista y Gemini.
La calibración cruza notas humanas y Gemini del mismo parche. Un dictamen ausente
queda pendiente. Las tareas que faltan para el mínimo de 20 se cuentan aparte.
Un reporte aprobado sin controles completos o sin nodo de aceptación detiene
la generación. Los reportes históricos se consumen sin ejecutar sus parches.
