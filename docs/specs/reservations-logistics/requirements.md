# Especificación SDD de Reservas y logística

## RF-RES-01 — Reserva parcial por receptora verificada

**Prioridad:** MVP. **Reglas:** RN-01, RN-02, RN-05, RN-08.

La reserva compromete una cantidad positiva en la unidad del lote. Al confirmar la operación, la cantidad se descuenta de la disponibilidad en la misma transacción. IAM proporciona la condición de receptora verificada.

**Criterios de aceptación:** «Reserva parcial aceptada» (`ESC-RES-01`); «Receptora sin verificación» (`ESC-RES-02`).

## RF-RES-02 — Concurrencia y reintentos

**Prioridad:** MVP. **Reglas:** RN-02, RN-07, RN-08.

Cada operación de escritura acepta una clave de idempotencia por organización y tipo de operación. La misma clave con igual contenido devuelve el resultado registrado. Con contenido distinto se rechaza como conflicto. Las validaciones de inventario se ejecutan dentro de la transacción.

**Criterios de aceptación:** «Competencia por inventario» (`ESC-RES-03`); «Reintento de reserva» (`ESC-RES-04`); «Reutilización de clave con otra cantidad» (`ESC-RES-05`).

## RF-RES-03 — Cancelación y expiración

**Prioridad:** MVP. **Reglas:** RN-04, RN-05, RN-08.

La receptora titular puede cancelar una reserva activa. A partir de venceEn, la reserva activa expira. En ambos casos se libera una sola vez la asignación. Solo un lote elegible vuelve a mostrar unidades disponibles. Las operaciones verifican la vigencia aunque el proceso de expiración aún no haya corrido.

**Criterios de aceptación:** «Expiración con lote vigente» (`ESC-RES-06`); «Expiración con lote inelegible» (`ESC-RES-07`); «Cancelación repetida» (`ESC-RES-08`).

## RF-RES-04 — Recogida directa

**Prioridad:** MVP. **Reglas:** RN-05, RN-07, RN-08.

El donante titular registra la recogida tras validar el código asociado a la reserva activa y vigente, dentro de la ventana del lote y con confirmación de las condiciones registradas. El donante registra la cantidad entregada, mayor que cero y hasta el total reservado. El sistema conserva la cantidad original de la reserva y registra el faltante si la entrega fue parcial. En la misma transacción, DON cierra la asignación por la cantidad comprometida, registra lo entregado y acumula la diferencia como faltante. El faltante queda fuera del catálogo y del indicador de desperdicio. El código se consume atómicamente al registrar la recogida.

**Criterios de aceptación:** «Recogida con código válido» (`ESC-RES-09`); «Recogida parcial declarada por el donante» (`ESC-RES-10`); «Código de otra reserva» (`ESC-RES-11`).

## RF-RES-05 — Confirmación de recepción

**Prioridad:** MVP. **Reglas:** RN-06, RN-07, RN-08, RN-11, RN-12.

La receptora titular confirma una recogida registrada, indicando cantidad recibida entre cero y la recogida. Una diferencia requiere una novedad. RES conserva la confirmación y emite una referencia estable para el soporte en CUM. La receptora titular debe declarar el costo de transporte como un monto no negativo en COP (0 si no incurrió en costo) y aceptar el aviso vigente de RN-12. El evento RecepcionConfirmada incluye costoTransporte y avisoResponsabilidad (versión, identidad de quien aceptó y fecha de aceptación).

**Criterios de aceptación:** «Recepción antes de recogida» (`ESC-RES-12`); «Recepción con faltante y reintento» (`ESC-RES-13`); «Faltante sin novedad» (`ESC-RES-14`); «Confirmación sin aceptar el aviso de responsabilidad» (`ESC-RES-18`).

## NFR-RES-01 — Rendimiento de reservas

**Prioridad:** MVP. **Reglas:** RN-02.

Objetivo propuesto en Docker Compose con FastAPI y PostgreSQL, API con 2 vCPU y 2 GiB, BD con 2 vCPU y 2 GiB. Medir desde cliente por HTTP, tras 60 s de calentamiento, durante 10 min con lotes suficientes, 80 % solicitudes sobre lotes distintos y 20 % sobre lotes compartidos. Objetivos para la prueba: al menos 20 solicitudes completadas por segundo, P95 ≤ 300 ms, P99 ≤ 600 ms y al menos 99,5 % de respuestas esperadas durante los 10 minutos de medición.

**Criterios de aceptación:** «Rendimiento bajo carga sostenida» (`ESC-RES-15`).

## NFR-RES-02 — Disponibilidad y recuperación

**Prioridad:** MVP. **Reglas:** RN-02, RN-07, RN-08.

Objetivo propuesto de disponibilidad mensual de 99,5 %, medido con sondas HTTP cada minuto sobre el flujo de reserva en un lote de prueba. Se contabilizan como fallidas las sondas ausentes o con respuesta inesperada. Ante pérdida de PostgreSQL, responder 503 en hasta 2 s y recuperar el servicio en hasta 60 s desde el restablecimiento de la BD. Verificar atomicidad e idempotencia en Docker Compose.

**Criterios de aceptación:** «Recuperación ante caída de persistencia» (`ESC-RES-16`); «Disponibilidad mensual de reservas» (`ESC-RES-17`).

## RF-RES-06 — Mis reservas

**Prioridad:** MVP E3. **Reglas:** RN-01, RN-08.

La receptora verificada consulta únicamente las reservas de la organización activa, con autorización IAM RESERVAR. La consulta admite estado opcional, páginas desde 1 y tamaños de 1 a 100 (20 por defecto). Orden descendente por vencimiento y luego identificador. Se devuelve el estado almacenado sin ejecutar transiciones. La respuesta no expone código ni huella. La lectura usa el permiso existente de reserva. La política de consulta para organizaciones suspendidas queda por acordar con IAM, sin cambiar el permiso de confirmar entregas previas.

**Criterio:** «Listado de reservas propias» (ESC-RES-19).
