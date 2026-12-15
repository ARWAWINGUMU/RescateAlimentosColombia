# Golden Dataset IAM — 14 de diciembre de 2026

Responsable: Yeiner. Cinco tareas, con soluciones de referencia generadas durante
la sesión interactiva de Codex. Los parches son ejercicios de evaluación: no se
aplican al código productivo de esta rama.

## Base y método

Base reproducible: `77f8b168f73fb7a1e7090e198a8a95afd4abbbcd` (develop con
pipeline E3 y UI integrada). La comparación de seguridad V1 conserva por separado
su base E2 `19d098d`; no se mezclan ambas mediciones.

Se aplica la Skill eval-task-writer. Validador estático: **0 errores y 0 avisos**.
Contra la base: **0 errores y 5 avisos**, uno por nodo nuevo ausente. Ninguna tarea
queda aprobada sin hacer cambios.

| Tarea | Tipo | Control de sensibilidad |
|---|---|---|
| T-IAM-01 | Casos borde | Quitar el límite inferior de creación de sesión |
| T-IAM-02 | Casos borde | Hacer inclusiva la fecha de expiración |
| T-IAM-03 | Casos borde | Omitir la coincidencia del rol de membresía |
| T-IAM-04 | Regla nueva | Restaurar src de la base, manteniendo la prueba nueva |
| T-IAM-05 | Refactorización | Restaurar src de la base, manteniendo la prueba nueva |

En las cinco referencias: aceptación pasa, control alterado falla y referencia
restaurada pasa. En T-IAM-01/02/03 el fallo es de comportamiento; en T-IAM-04/05
es ImportError por la función/constante ausente al restaurar src de la base.
Estos dos últimos controles prueban dependencia del cambio, no sensibilidad
semántica: falta mutar el comportamiento manteniendo importables esos símbolos.
Los logs y parches están en [artefactos-iam](artefactos-iam/);
el resumen está en [referencia-iam.json](referencia-iam.json).

La normalización NFC de T-IAM-04 es una regla nueva del ejercicio, no una decisión
de negocio incorporada al producto. No se atribuye a un defecto existente.

## Reproducción del grader

```powershell
python -m evals.pipeline --reproducir --base 77f8b168f73fb7a1e7090e198a8a95afd4abbbcd --tarea T-IAM-01 --tarea T-IAM-02 --tarea T-IAM-03 --tarea T-IAM-04 --tarea T-IAM-05 --salida .git/evals-iam-nueva-ejecucion --cobertura evals/reports/cobertura-base-iam-77f8b16.json
```

El directorio de salida debe ser nuevo. Entorno: Python 3.12.10, dependencias de
uv.lock y coverage 7.8.2. El grader verifica compilación, Ruff, arquitectura,
esquemas OpenAPI, contratos de API, suite sin integración PostgreSQL, cobertura
comparada y ejecución efectiva del nodo de aceptación de cada tarea.

La cobertura base de lógica de negocio es **96,04 % global y 94,02 % IAM**.
Los reportes individuales incluyen cobertura y regresiones por contexto.
El resultado consolidado se conserva en [reproduccion-iam.json](reproduccion-iam.json).

## Revisión cualitativa

Esta ejecución reproduce parches de referencia; no mide una generación nueva
con Codex CLI, su costo ni su tasa de éxito.
[revision-iam-humana.json](revision-iam-humana.json) registra las notas y
justificaciones compartidas por Yeiner en esta conversación, vinculadas a la
huella SHA-256 de cada parche. Se conserva su valoración crítica sin ajustarla
para coincidir con Gemini.

### Evaluación Gemini ejecutada

El 2026-12-14 se evaluaron las cinco referencias con `gemini-3.5-flash-lite`,
temperatura 0 y la rúbrica de Kelly cuya SHA-256 coincide con la usada en RES:
`db63af4d08a3b79c6aefe5ccf3ededbba5babf4e0f1fb97614713b9017d6da7e`.
Procedencia: rama `feature/donations-inventory-e3`, ruta
`evals/rubricas/calidad-pruebas.md`. Se envió tarea y parche, no el archivo local
de configuración ni otras credenciales.

Resultado: **5/5 aprobadas por Gemini**, cada una con notas 5/5/5. Respuestas
originales y huellas de tarea, parche y rúbrica en
[revision-iam-gemini.json](revision-iam-gemini.json). T-IAM-03 contiene entidades
y caracteres mal codificados en su justificación original; se conservan sin
reescribir la respuesta del modelo. El juicio cualitativo no reemplaza las
pruebas de sensibilidad ni las verificaciones deterministas.

[calibracion-iam.json](calibracion-iam.json) verifica las huellas y registra
**5/5 aprobadas por doble grader determinista/Gemini**. Esto no equivale a
aprobación humana: según el umbral no engañosa ≥ 4, Yeiner aprueba **3/5**.
El consolidado reproduccion-iam.json conserva la ejecución determinista anterior
al llamado de Gemini, como registro histórico separado.

### Calificación humana y discrepancias

| Tarea | Legibilidad | Casos borde | No engañosa | Dictamen humano |
|---|---:|---:|---:|---|
| T-IAM-01 | 5 | 5 | 5 | Aprueba |
| T-IAM-02 | 5 | 5 | 5 | Aprueba |
| T-IAM-03 | 5 | 5 | 5 | Aprueba |
| T-IAM-04 | 4 | 5 | 3 | No aprueba |
| T-IAM-05 | 5 | 4 | 3 | No aprueba |

Promedios: 4,8 / 4,8 / 4,2; total 69/75 = **4,6/5**. El promedio no sustituye
el umbral por criterio. Acuerdo exacto humano/Gemini: 80 % en legibilidad,
80 % en borde y 60 % en no engañosa y dictamen. Kappa es 0 en los cuatro ejes:
Gemini usa una sola categoría (todo 5/aprobado), de modo que el acuerdo observado
coincide con el esperado por las marginales. Con cinco pares no se extrapola a
la fiabilidad general del juez.

La revisión detectó una limitación de la evidencia que el grader determinista y
Gemini no penalizaron: un import roto no demuestra que la prueba detecte una
regla mal implementada. Se conservan los logs originales y las calificaciones;
una futura validación semántica se añadirá como nueva evidencia, sin reescribir
esta evaluación histórica ni subir sus notas automáticamente.

### Seguimiento: sensibilidad semántica ejecutada

Después de esa valoración se ejecutaron cuatro mutantes conservando los símbolos:
omitir NFC y ampliar a 256 el límite de nombre; aceptar cualquier correo con un
patrón compilado y quitar lower(). Los cuatro fallan por aserción y vuelven a
pasar al restaurar, sin ImportError. Evidencia y reproducción:
[sensibilidad-semantica-iam](sensibilidad-semantica-iam/README.md).
Los parches de referencia y sus huellas no cambiaron. Las notas humanas y los
resultados de calibración siguen intactos; una reevaluación corresponde a Yeiner.

### Procedencia reproducible y aclaración NFC

Seguimiento de la revisión de David en #37: las filas humanas ya incluyen
`evaluador: humano Yeiner`. Se normaliza tarea_sha256 al algoritmo compartido de
RES: SHA-256 de `json.dumps(tarea, sort_keys=True)` codificado UTF-8, con escape
ASCII predeterminado. El valor anterior se conserva en tarea_sha256_utf8_original;
no se reescriben motivos o notas por un cambio de serialización.

Las respuestas previas a esta normalización están archivadas en
[revision-iam-gemini-inicial.json](revision-iam-gemini-inicial.json). El prompt y
criterio de T-IAM-04 se aclaran para que el agente reciba el escape literal
Python `Cafe\u0301` y la explicación U+0065 seguido de U+0301. Se reevaluó solo
esa tarea con el mismo Gemini y rúbrica: mantiene 5/5/5. Las otras cuatro
respuestas se reutilizan sin llamadas adicionales. Parche de referencia y
valoración humana no cambian; la calibración se comprobó y conserva sus valores.

Verificación reproducible, sin clave ni red:

```text
python evals/verificar_procedencia_iam.py
```

Comprueba cinco tareas, cinco parches y escape NFC literal. `--normalizar` solo
adapta metadatos reconocidos de la variante anterior; rechaza huellas desconocidas
y nunca vuelve a llamar al modelo ni asigna calificaciones.
