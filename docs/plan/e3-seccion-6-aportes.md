# 6. Balance final — aportes por integrante

Cada integrante agrega su parte en su propia sección; Kelly consolida al final en el
documento de 3 páginas. No editar la sección de otro sin que lo pida.

## Aporte de Kelly (DON)

**Limitaciones:**
- El kappa de Cohen quedó indefinido en la calibración oficial de las 5 tareas de DON
  (6/6 y 5/6 de acuerdo según el criterio, sin variación de categoría suficiente para la
  fórmula). Se resolvió agregando una sonda de calibración deliberadamente engañosa
  (`SONDA-DON-01`, fuera del dataset oficial) para generar un caso de rechazo real y poder
  calcular kappa=1,0 sobre 6 puntos — ver `docs/specs/donations-inventory/evidencia-e3.md`.
- El pipeline de generación (`evals/pipeline.py --generar`) depende de Codex CLI, no
  disponible en este entorno; Kelly generó las 5 soluciones de referencia actuando ella
  misma como agente generador, con verificación manual replicando los controles oficiales
  del grader determinista.
- 9 falsos positivos de Ruff S608 en `sql.py` (SQL armado por concatenación de constantes,
  con parámetros ligados correctamente) se refactorizaron a literales estáticos; sin
  cambio de comportamiento, verificado contra PostgreSQL real.

**Lecciones:**
- La rúbrica original del juez LLM tenía un sesgo de indulgencia hacia la legibilidad de
  pruebas superficialmente bien escritas mnemónicamente, pero que no verificaban el caso
  borde real (ver propuesta de mejora a la rúbrica en `evidencia-e3.md`); un juez LLM solo
  detecta "reward hacking" obvio si la rúbrica lo pide explícitamente con ejemplos.
- La regla de conflicto de interés de IAM (quien aprueba una organización no puede ser
  quien la solicitó ni tener membresía en ella, y el bootstrap de "primer administrador"
  solo puede ejecutarse una vez por base de datos) obligó a usar cuentas de prueba
  separadas para administrar vs. representar una organización al probar la UI de DON de
  punta a punta — una restricción de separación de funciones correcta, pero no documentada
  de forma visible para quien prueba un contexto distinto al propio; vale la pena
  mencionarla en el README de integración web para los próximos que prueben IAM desde otro
  contexto.

## Aporte de Yeiner (IAM)

[PENDIENTE: Yeiner completa su parte]

## Aporte de Jose (RES)

[PENDIENTE: Jose completa su parte]

## Aporte de David (CUM)

[PENDIENTE: David completa su parte]
