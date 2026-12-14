# PL-IAM-31 — Skill de casos borde y continuidad IAM–RES

2026-12-14 · Yeiner · Codex (modelo específico no verificado).

Solicitud literal: «listo, entonce actualiza y sigamos a ver».

Se actualizan referencias remotas, sin sobrescribir el plan local sin seguimiento.
PR #35 y #37 sin comentarios/revisiones; PR #36 aprobado. Su rama contiene
evaluación Gemini de RES, no un reporte equivalente IAM.

Se aplica skill-creator y se crea edge-case-tests con control original → mutante
→ restaurado, distinción entre aserción fallida y entorno roto, reloj inyectado y
estado que no debe mutar. Se prueba con tres referencias IAM aisladas: 3 mutantes
detectados, 0 sobrevivientes y 0 ejecuciones inválidas. Se conservan parches y logs.
El validador estructural aprueba la Skill. No se incorporan los mutantes a src.

Se registra el acuerdo propuesto por Jose: autorizar antes de suspender permite
terminar esa operación; nuevas operaciones bloqueadas y recepción permitida solo
para cerrar lo recogido por su titular. La evidencia PostgreSQL es de Jose; no se
presenta como nueva ejecución propia.
