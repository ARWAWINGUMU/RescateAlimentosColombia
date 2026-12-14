---
name: edge-case-tests
description: Genera y comprueba pruebas de frontera de reglas RN y escenarios BDD de RescateAlimentos mediante mutación manual aislada. Úsala al ampliar casos borde o comprobar que una prueba detecta la ruptura de una regla; no sustituye las mediciones de rendimiento ni una auditoría de seguridad.
---

# Pruebas de frontera sensibles a la regla

## Entrada y selección

Lee el requisito, la RN y el escenario del contexto dueño de la prueba. Identifica
la decisión observable y su frontera: instante exacto, cantidad cero, cambio de
estado o titularidad. Si la spec no resuelve una carrera concurrente, no inventes
una política para conseguir una prueba verde: documenta el acuerdo pendiente.

Elige datos que distingan ambos lados de la frontera. Para sesiones IAM, la
vigencia es `creada_en <= ahora < expira_en`: prueba antes de creación, creación,
último instante válido y expiración exacta. Usa reloj inyectado, no sleep.

## Generación y control

1. Reutiliza los fixtures del contexto. Escribe una aserción del resultado y otra
   del estado que no debe cambiar (sesiones ajenas, inventario o eventos). No
   derives el valor esperado ejecutando la misma función bajo prueba.
2. Ejecuta el nodo exacto en la implementación original. Debe pasar sin skip,
   xfail ni mocks que reemplacen la decisión de negocio que se quiere comprobar.
3. En una copia de trabajo aislada del commit original, rompe una sola decisión
   de la regla. Ejemplos: cambiar `<` por `<=`, eliminar el límite inferior o
   ignorar el rol de membresía. Conserva las pruebas y registra el diff mutante.
4. Ejecuta el mismo nodo: exige una aserción fallida por la decisión alterada.
   Un error de sintaxis, importación, fixture o entorno no demuestra sensibilidad.
   Si sobrevive, mejora los datos o la aserción, sin cambiar la regla original.
5. Restaura los bytes originales en un bloque finally y vuelve a ejecutar el
   nodo. Debe pasar. Confirma que ningún mutante entra al commit o al PR.
6. Con la implementación restaurada, ejecuta las verificaciones pertinentes del
   repositorio (suite del contexto, Ruff, arquitectura; integración PostgreSQL si
   la regla exige transacciones o concurrencia real).

Trabaja solo en el contexto autorizado. Para probar un contrato entre contextos,
usa su API pública y conserva los controles de saldo y trazabilidad. No cambies
producción únicamente para que una prueba nueva falle en la base del dataset.

## Evidencia mínima

Registra commit base, requisito/escenario, nodo, cambio mutante exacto, resultado
original → mutante → restaurado y explicación de la aserción que detectó el fallo.
Conserva los tres logs y el parche de la prueba. Informa por separado mutantes
detectados, sobrevivientes y ejecuciones inválidas; tres controles manuales no
equivalen a un porcentaje de mutation testing de todo el sistema.

Para tareas de Golden Dataset, conserva los parches como artefactos de evaluación
sin aplicarlos al producto. Para una ampliación de BDD productiva, actualiza los
IDs de escenario y su trazabilidad según AGENTS.md.

La demostración IAM está en [evidence/validacion-iam.md](evidence/validacion-iam.md).
