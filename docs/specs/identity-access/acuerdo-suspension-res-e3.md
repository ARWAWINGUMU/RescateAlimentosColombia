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

La aceptación escrita de Jose está en [su balance E3](../../plan/e3-seccion-6-res.md):
«Con IAM acordamos que una recogida autorizada antes de la suspensión puede finalizar».
El PR #36 no se usa como prueba de aceptación: su descripción aún la listaba pendiente.

La evidencia técnica está separada del acuerdo:
[diagnostico_res.py::test_solape](../../../tests/reservations_logistics/diagnostico_res.py)
usa barreras después de autorizar, suspende antes de continuar la escritura y
comprueba recogida 200, nuevas operaciones 403, recepción cerrada, saldo exacto
y expediente íntegro. Ejecución y alcance reportados por Jose en
[bitácora RES](../reservations-logistics/prompt-logbook.md), entrada del ensayo
de solapamiento, y [vector V3](../../security/vector-res.md).
No se atribuye una nueva corrida PostgreSQL a Yeiner ni serialización global.
