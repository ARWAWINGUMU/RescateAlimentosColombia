# PL-IAM-34 — Calificación recibida y límite de sensibilidad

2026-12-14 · Yeiner · Codex (modelo específico no verificado).

El usuario comparte una evaluación con justificaciones: T-IAM-01/02/03 5/5/5,
T-IAM-04 4/5/3 y T-IAM-05 5/4/3. Señala que en 04 y 05 el fallo de sensibilidad
es de importación, no de aserción del comportamiento. Se comprueban directamente
los dos logs: ImportError de normalizar_nombre y _PATRON_CORREO, respectivamente.

Se registran los valores y justificaciones recibidos, con evaluador humano Yeiner
y las huellas existentes. No se sustituyen por calificaciones de la IA. El
promedio 69/75 = 4,6 no hace aprobar las dos tareas con no engañosa inferior a 4.

Se ejecuta calibración con humano y Gemini: cinco pares; acuerdos 0,8 / 0,8 / 0,6
y 0,6 en dictamen; kappa 0 en los cuatro. Gemini constante en 5 explica la
degeneración de sus marginales, no una demostración de acuerdo robusto.

Corrección del reporte anterior: restaurar src de la base en una regla nueva o
refactorización demuestra ausencia de los símbolos nuevos; no demuestra que el
test detecte una implementación semánticamente incorrecta. Se preservan reportes,
parches y notas originales. No se declara mejora o nueva mutación no ejecutada.
La Skill edge-case-tests conserva su validación separada de tres mutantes reales.

Validación: calibración acepta roles, huellas y valores; git diff --check correcto.
El informe externo se actualiza con resultados y discrepancias. No se usa la clave
ni se repite Gemini en esta iteración.
