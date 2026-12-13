# Revisión de RES para la sustentación

Material de trabajo. No atribuir estas observaciones a un revisor humano sin su confirmación.

| Evidencia | Decisión que requiere revisión |
| --- | --- |
| En 99bf4e4 el verificador buscaba dropped_http_reqs y el controlador leía dropped_iterations. | Verificar que el contador coincide con las muestras de k6 y que una omisión se contabiliza. |
| En Eventos el cálculo 30000/600 ignoraba un intervalo real de 1646 s. | Contrastar primera y última respuesta y excluir la corrida como prueba de 50/s sostenidas. |
| El contrato RES declaraba respuestas ausentes del OpenAPI generado. | Comparar contrato, documentación y respuestas HTTP observadas antes de afirmar que hubo un defecto funcional. |

Registrar en skills/revision-humana.md únicamente los casos revisados, con persona,
fecha, evidencia, decisión y comprobación. Calificar los cinco parches por separado
con la rúbrica común. Declarar que existe una valoración auxiliar previa de Codex.

## Guion de demostración

1. Mostrar el PR y los dos trabajos de CI. Distinguir la cobertura de negocio de la cobertura de escenarios.
2. En la demo, reservar 2 de 10 kg. Guardar el código y comprobar que la lista no lo expone. Registrar la recogida y cerrar la recepción. Aclarar que son datos simulados.
3. Abrir la evidencia V3. Explicar por qué siete pruebas que pasan en ambas versiones demuestran conservación de controles y no siete defectos corregidos.
4. Mostrar el piloto y el consolidado. Explicar por qué cinco aprobaciones deterministas no equivalen a aprobación conjunta con Gemini.
5. Mostrar la anomalía de Eventos y la limitación de las mediciones con carga competidora.
