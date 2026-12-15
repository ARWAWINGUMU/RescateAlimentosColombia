# Continuidad tras suspensión — IAM y RES

Acuerdo de cierre E3, 2026-12-14: propuesta de Jose compartida con Yeiner y
aceptada para mantener el comportamiento actual.

- Una recogida cuya autorización se obtuvo antes de la suspensión puede terminar.
  La suspensión no invalida retroactivamente esa operación ya autorizada.
- Las nuevas solicitudes de recogida posteriores a la suspensión se rechazan;
  las nuevas reservas continúan bloqueadas. No se reutiliza una autorización
  anterior para otra operación.
- Si ya se recogieron los alimentos, el representante activo de la receptora
  titular puede confirmar la recepción para cerrar esa reserva. RES comprueba
  titularidad y estado; IAM no habilita reservas nuevas mediante esta excepción.
- Una reserva aún sin autorización de recogida no queda exenta por haber sido
  creada antes de la suspensión: sigue su flujo normal de expiración.

El corte es la autorización de la operación, no la creación de la reserva ni el
inicio de sesión. Esta precisión sustituye el pendiente de continuidad con RES
del modelo histórico de E1/E2; no define la política de retiro de lotes en DON.

Jose reportó validación con PostgreSQL, integridad del inventario y trazabilidad
en el PR #36. Esta nota registra el acuerdo y la procedencia de esa evidencia;
no atribuye una nueva ejecución local a Yeiner. La revisión del PR #36 está
aprobada al consultar GitHub durante esta actualización; su integración se
coordina con el equipo.

Referencia: https://github.com/kellysolanomt/RescateAlimentosColombia/pull/36
