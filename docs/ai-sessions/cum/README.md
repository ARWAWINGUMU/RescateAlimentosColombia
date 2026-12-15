# Sesiones de David: CUM, base común y `ai-code-reviewer`

Sesiones de Claude Code de las Entregas 2 y 3 en las que David delegó a la IA la construcción de CUM, la base común, la Skill `ai-code-reviewer`, el módulo de IA y las vistas web, y revisó, decidió y aprobó lo generado. Siguen la propuesta del equipo para `docs/ai-sessions/`, con extensión `.md`.

| Archivo | Herramienta y modelo | Fechas | Bitácora y registro que cubre | Cómo se obtuvo | Redacción |
|---|---|---|---|---|---|
| [2026-12-05-al-06-plan-e2-y-base-comun.md](2026-12-05-al-06-plan-e2-y-base-comun.md) | Claude Code (Claude Opus 5.5) | 5 y 6 dic | Plan de E2 (`docs/plan/plan-entrega-2.md`), fase 0 de la base común; RH-SHA-01 | Conversión del registro de la sesión (ver abajo) | Sí (ver abajo) |
| [2026-12-06-al-07-implementacion-cum-y-adr-004-007.md](2026-12-06-al-07-implementacion-cum-y-adr-004-007.md) | Claude Code (Claude Opus 5.5) | 6 y 7 dic | PL-CUM-07, PL-CUM-08; RH-CUM-01 a 05, RH-SHA-02 a 04 | Conversión del registro de la sesión (ver abajo) | Sí (ver abajo) |
| [2026-12-07-al-08-cierre-cum-y-ai-code-reviewer.md](2026-12-07-al-08-cierre-cum-y-ai-code-reviewer.md) | Claude Code (Claude Opus 5.5) | 7 y 8 dic | Cierre de `/speckit-analyze` (#15); RH-CUM-06, RH-SHA-05; revisiones de #16 y #19 | Conversión del registro de la sesión (ver abajo) | Sí (ver abajo) |
| [2026-12-13-al-14-evals-seguridad-rag-y-mcp.md](2026-12-13-al-14-evals-seguridad-rag-y-mcp.md) | Claude Code (Claude Opus 5.5) | 13 y 14 dic | PL-CUM-09 a PL-CUM-13; RH-CUM-07 a 15; revisiones de #32 y #33 | Conversión del registro de la sesión (ver abajo) | Sí (ver abajo) |
| [2026-12-14-vistas-web-de-cum-y-revisiones.md](2026-12-14-vistas-web-de-cum-y-revisiones.md) | Claude Code (Claude Fable 5.2) | 14 dic | PL-CUM-14 y PL-CUM-15; RH-CUM-16 a 18; revisiones de PR del equipo | Conversión del registro de la sesión (ver abajo) | Sí (ver abajo) |
| [2026-12-14-imagen-de-la-web.md](2026-12-14-imagen-de-la-web.md) | Claude Code (Claude Fable 5.2) | 14 dic | PL-CUM-16 | Conversión del registro de la sesión (ver abajo) | Sí (ver abajo) |

## Qué se cambió frente a la sesión

- **Datos sensibles:** correos, tokens, la cuenta y la empresa personales, la ruta de la carpeta del usuario, la contraseña de la cuenta local de prueba de la sesión 6, y los usuarios y horas de los mensajes del grupo pegados en la conversación se reemplazaron por `[REDACTADO]`.
- **Intercambios de coordinación:** se omiten los de pura coordinación (mensajes al grupo, cuentas o herramientas locales). Cada uno deja en su lugar la marca "[Se omite un intercambio de coordinación (mensajes al grupo, cuentas o herramientas locales).]". Son 6 en la primera sesión, 5 en la segunda, 3 en la tercera, 3 en la cuarta y 2 en la quinta (uno de ellos es de otro trabajo del curso); la sexta no tiene.
- **Inicio y fin de las sesiones:** las sesiones 1, 3 y 6 terminan en el último intercambio del trabajo de la entrega, y la sesión 5 empieza en el primero; lo anterior y lo posterior, sin relación con la construcción, no se incluye.
- **Sesiones que no están:** solo se exportan las sesiones de construcción de las entregas. No se incluyen las de otros trabajos del curso ni las que el autor decidió no publicar.
- **Subagentes:** cuando la IA repartió trabajo entre subagentes (sesión 4), de cada uno queda la línea de la herramienta con su encargo; su conversación interna no se incluye.
- **Formato:** las seis sesiones se convirtieron a Markdown desde el registro JSONL que guarda Claude Code, con el mismo formato. La sesión 2 no podía exportarse completa con `/export`: Claude Code la compactó tres veces por límite de contexto, y al reanudarla `/export` solo exporta el último tramo. Los mensajes del usuario y las respuestas de la IA están completos y literales; de cada herramienta queda una línea con su nombre y su descripción, sin la salida; los resúmenes de compactación, que son notas internas de la herramienta, quedan marcados como "Continuación tras el límite de contexto".

Los horarios de las sesiones están en UTC; las fechas de la tabla y de los nombres de archivo son las de Colombia.

El resto de cada sesión está tal como la generó la herramienta.
