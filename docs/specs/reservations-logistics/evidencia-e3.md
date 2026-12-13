# Evidencia de Reservas · E3

El vínculo identifica la regla ejercitada, no una ejecución literal de cada ejemplo Gherkin. Las cantidades de las pruebas pueden variar. Los casos en memoria no sustituyen una validación HTTP con IAM real.

| Escenario | Evidencia | Alcance |
|---|---|---|
| ESC-RES-01 · Reserva parcial aceptada | [test_reserva_parcial_y_reintento](../../../tests/reservations_logistics/test_service.py) | Prueba automatizada |
| ESC-RES-02 · Receptora sin verificación | [test_autorizacion_precede_al_compromiso](../../../tests/reservations_logistics/test_service.py) | Parcial, autorización simulada |
| ESC-RES-03 · Competencia por inventario | [test_concurrencia_no_sobrevende](../../../tests/reservations_logistics/test_service.py) | Prueba automatizada |
| ESC-RES-04 · Reintento de reserva | [test_reserva_parcial_y_reintento](../../../tests/reservations_logistics/test_service.py) | Prueba automatizada |
| ESC-RES-05 · Reutilización de clave con otra cantidad | [test_reserva_reintento_y_cancelacion](../../../tests/reservations_logistics/test_contrato_e3.py) | Prueba automatizada |
| ESC-RES-06 · Expiración con lote vigente | [test_libera_una_sola_vez](../../../tests/reservations_logistics/test_service.py) | Prueba automatizada |
| ESC-RES-07 · Expiración con lote inelegible | [test_esc_don_15_liberar_con_el_plazo_cumplido](../../../tests/donations_inventory/test_inventario.py) | Parcial, DON prueba el plazo y RES la expiración por separado |
| ESC-RES-08 · Cancelación repetida | [test_libera_una_sola_vez](../../../tests/reservations_logistics/test_service.py) | Prueba automatizada |
| ESC-RES-09 · Recogida con código válido | [test_flujo_con_contratos_compartidos](../../../tests/reservations_logistics/test_composicion.py) | Prueba automatizada |
| ESC-RES-10 · Recogida parcial declarada por el donante | [test_recogida_parcial_y_recepcion_idempotente](../../../tests/reservations_logistics/test_service.py) | Prueba automatizada |
| ESC-RES-11 · Código de otra reserva | [test_codigo_de_otra_reserva_no_modifica_ninguna](../../../tests/reservations_logistics/test_service.py) | Prueba automatizada |
| ESC-RES-12 · Recepción antes de recogida | [test_rechazos_en_recogida_y_recepcion](../../../tests/reservations_logistics/test_service.py) | Prueba automatizada |
| ESC-RES-13 · Recepción con faltante y reintento | [test_recogida_parcial_y_recepcion_idempotente](../../../tests/reservations_logistics/test_service.py) | Prueba automatizada |
| ESC-RES-14 · Faltante sin novedad | [test_rechazos_en_recogida_y_recepcion](../../../tests/reservations_logistics/test_service.py) | Prueba automatizada |
| ESC-RES-15 · Rendimiento bajo carga sostenida | — | Repetir RES sin carga competidora |
| ESC-RES-16 · Recuperación ante caída de persistencia | — | Pendiente corte de BD de 30 s y recuperación medida |
| ESC-RES-17 · Disponibilidad mensual de reservas | — | Pendiente mes completo de sondas |
| ESC-RES-18 · Confirmación sin aceptar el aviso de responsabilidad | [test_rechazos_en_recogida_y_recepcion](../../../tests/reservations_logistics/test_service.py) | Prueba automatizada |
| ESC-RES-19 · Listado de reservas propias | [test_mis_reservas](../../../tests/reservations_logistics/test_mis_reservas.py) | Memoria y test_mis_reservas_postgres |
