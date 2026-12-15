# T003 con RES — propuesta E2 y cierre E3

Fuente: propuesta de Jose Anacona del 7-dic compartida por Yeiner el 8-dic. Propuesta de implementación conjunta, sin cambio unilateral a shared ni RES.

- PUBLICAR y nuevas RESERVAR continúan exigiendo organización Verificada (P-DON-01 ya está en RF-IAM-03 y RN-01).
- Receptora suspendida antes de recogida: no registrar recogida; RES deja expirar por su flujo normal. IAM no cancela ni cambia inventario.
- Alimento ya recogido: representante activo de la receptora titular puede confirmar esa recepción aunque la organización esté Suspendida, para cerrar y auditar. RES conserva controles de titularidad y estado Recogida. No habilitar nuevas reservas ni recepción de una reserva aún no recogida.

## Ajuste concreto que debe revisar Jose

El actor de REGISTRAR_RECOGIDA es el **donante**, por lo que actor.organizacion_id no identifica a la receptora suspendida. El contrato actual autorizar(actor, accion, referencia) recibe desde RES una referencia al recurso, no permite que IAM lea una reserva de otro esquema y no aporta la receptora.

Propuesta de cambio compatible de firma, por PR separado a shared: `autorizar(actor, accion, referencia=None, *, receptora_id=None)`. Para REGISTRAR_RECOGIDA, RES obtiene receptora_id de la reserva persistida (nunca del cuerpo HTTP) y lo pasa a IAM. Si falta, IAM conserva NO_DISPONIBLE en lugar de conceder permiso. IAM comprobaría membresía/perfil del donante y estado Verificada de la receptora. El tratamiento de un donante suspendido durante una reserva también debe confirmarse; no asumir que su suspensión habilita recogida.

CONFIRMAR_RECEPCION no necesita otro ID: el actor es la receptora. IAM comprobaría usuario y membresía activos con perfil RECEPTORA; admitiría Verificada/Suspendida para esa acción. RES verifica que la reserva está Recogida y pertenece a esa receptora antes de cerrarla. Rechazada/Pendiente no quedan habilitadas por esta excepción.

Actualización E3: protocolo y consumidor RES integrados. RES aporta receptora_id desde la reserva. Nuevas recogidas se bloquean tras suspensión y las ya autorizadas pueden finalizar; el cierre por recepción mantiene titularidad y representación activa. La prueba test_solape verifica el orden autorizado→suspendido→finalizado, no todos los órdenes concurrentes. El fake local sin catálogo conserva su carácter permisivo, no prueba la política. Mantener Donante Verificada para recoger es una elección conservadora del candidato que Jose debe revisar explícitamente; la propuesta recibida detallaba la suspensión de la receptora, no todos los estados del donante.

El PR se presenta separado de #19 por petición de Yeiner, con Jose como revisor del contrato y Kelly de seguridad. Inicialmente partió de la rama #19 para aislar su diff. Actualización: #19 ya fusionado y PR #20 orientado a develop, con DON real integrado. El seguimiento E3 cierra llamada y continuidad con RES; aceptación escrita de Jose en docs/plan/e3-seccion-6-res.md y evidencia en tests/reservations_logistics/diagnostico_res.py::test_solape. No es un cambio de timeout ni del proveedor IA.
