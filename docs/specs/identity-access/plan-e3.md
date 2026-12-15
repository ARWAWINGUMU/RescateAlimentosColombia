# Yeiner — secuencia de trabajo E3

Fecha de revisión: 2026-12-13. Base sincronizada: `develop` en `7e05888`. Rama de trabajo: `feature/iam-e3`. E2 ya dispone de `entregable-2` y tag `v0.2.0`; no se modifican esos puntos de entrega.

Fuente del reparto: [plan E3](../../plan/plan-entrega-3.md). La fecha objetivo del plan es 15-dic-2026 y el informe tiene seis secciones, máximo 25 páginas. En E3 Yeiner consolida **seguridad (sección 4)**; no conserva automáticamente la responsabilidad de limitaciones de E2, que ahora consolida Kelly.

## Estado histórico comprobado al iniciar E3 (no representa pendientes actuales)

- Jose ya integró pipeline, grader determinista, CI, seis tareas RES, mediciones y componentes de reservas. Reutilizarlo; no crear otro pipeline ni otro cliente de reservas.
- `web/src/reservas/Reservas.tsx` espera sesión en memoria y proxy `/api`. No hay todavía esqueleto Vite, inicio de sesión compartido ni servicio web en Compose en esta base.
- Las entradas HTTP IAM ya incorporan la validación de textos de #32. No presentar el byte nulo como un fallo todavía abierto ni duplicar esa remediación.
- Falta dataset IAM, vector V1, Skill `edge-case-tests` y evidencia E3 propia.
- El ensayo de solapamiento RES ya existe: una recogida autorizada puede terminar después de confirmar una suspensión. En aquel corte faltaba el acuerdo. Cierre E3: autorización previa permite finalizar; aceptación de Jose y ensayo test_solape documentados en acuerdo-suspension-res-e3.md. No se promete serialización global.
- #33 (CUM) tiene cambios solicitados por Kelly y respuesta del autor. No fusionarlo sin comprobar su revisión actualizada.

## Commits propuestos, en orden

| Orden / commit | Entregable acotado | Validación para cerrarlo |
|---|---|---|
| 0. `docs(iam): organiza actividades de E3 por commits` | Este plan y bitácora de arranque | Correspondencia con plan y avance actual del equipo |
| 1. `feat(web): agrega esqueleto y sesión IAM` | React/Vite/TypeScript, registro/login, sesión en memoria, selección de organización, logout y montaje compatible de reservas | Build, tipos y humo de sesión; leer contrato de propiedades existente, sin editar lógica RES |
| 2. `feat(web): integra proxy y arranque en Compose` | Build estático y nginx `/api` → API, servicio web y guía de uso; contratos tipados IAM y configuración demo coordinada | Compose válido y humo HTTP web/API; ningún secreto real en frontend; semilla solo local y explícita |
| 3. `test(iam): verifica vector V1 contra API real` | Amenazas V1 y pruebas JWT manipulado/vencido, escalamiento y organización no habilitada; antes/después sobre `19d098d` y versión actual | API real con IAM y PostgreSQL; comprobar rechazo y ausencia de efectos. Si ya estaba mitigado, registrarlo como tal |
| 4. `test(evals): agrega tareas y ejecuciones IAM` | Al menos cinco tareas `T-IAM-NN` con prompt, archivos permitidos y aceptación verificable; salida por tarea sobre el pipeline existente | Esquema compatible, ejecuciones aisladas, diff, resultados determinista/juez. Calificación humana la aporta Yeiner, no se genera como si fuera suya |
| 5. `feat(skills): agrega edge-case-tests con evidencia` | Skill nueva y pruebas borde IAM, reporte de escenarios MVP pendientes | Casos frontera e inyección de mutación temporal que deba fallar; restaurar fuente y repetir control; ampliar BDD donde falte evidencia |
| 6. `test(iam): documenta y verifica política de suspensión concurrente` | Acuerdo explícito con RES y prueba de solapamiento existente ampliada o corrección por contrato, según acuerdo (cerrado en acuerdo-suspension-res-e3.md) | PostgreSQL y orden controlado de operaciones. No asumir atomicidad intercontexto que la implementación no ofrece |
| 7. `docs(security): consolida evidencias y cierre IAM E3` | Vector IAM, aportes V2/V3/V4, tabla antes/después, revisión humana y fuentes para sección 4; informe fuera del repo | Trazabilidad de cada cifra a ejecución, revisión cruzada y pruebas/graders pertinentes |

Los commits 3–6 pueden avanzar después del esqueleto sin esperar a que estén todas las vistas. Un mismo PR puede contener varios commits coherentes; configuración compartida y seguridad se pueden revisar por separado. Cada commit incluye su registro de evidencia, no un único registro reconstruido al final.

## Coordinación y límites de alcance

Avance de esta rama: commits de base, cliente/acceso, sesión/RES y revisión administrativa subidos por separado. Servicio web/proxy y guía añadidos. Build y 13 pruebas frontend pasan; humo nginx/API/PostgreSQL real pasa para registro, login, solicitud y logout; 470 pruebas backend pasan. El build multi-stage sigue bloqueado por DNS de Docker al descargar Node. Falta revisar e integrar este PR y conectar las vistas DON/CUM y el aviso de recepción con sus dueños. No marcar V1, dataset, Skill ni carrera concurrente como completados por este incremento.

- Kelly revisa cambios propios de Yeiner; los dueños integran sus vistas sobre una sola SPA. No duplicar DON/CUM ni modificar su lógica sin coordinación.
- Cambios necesarios en `shared/`, Compose o contratos compartidos se mantienen identificados en PR y con revisión de consumidores.
- Reutilizar mediciones de Jose para IAM cuando corresponda, contrastando entorno/carga y resultados; no repetir por defecto más de una hora de carga ya documentada.
- El informe se prepara fuera del repositorio. La sección 4 se consolida con evidencias del equipo, no solo pruebas IAM.
- No desplegar en la nube ni introducir gastos en esta secuencia: el plan deja despliegue para después del cierre y la UI.
- No reutilizar conteos históricos de E2 como resultado actual E3. Verificar la base y ejecutar controles adecuados al cambio.

## Criterio de cierre propio

UI compartida arrancable, acceso IAM funcional, dataset IAM ejecutado, vector V1 probado por HTTP, Skill nueva con sensibilidad acreditada y aporte consolidado de seguridad. Permanecen explícitas las decisiones que necesiten acuerdo con RES y la calificación humana del dataset.
