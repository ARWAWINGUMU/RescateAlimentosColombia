# Reservas en la SPA compartida · contrato de integración

El [plan 31](https://github.com/kellysolanomt/RescateAlimentosColombia/pull/31)
asigna el catálogo a DON y las acciones de reserva a RES. Usar la sesión de IAM
y el cliente generado desde [OpenAPI](../architecture/openapi/reservations-logistics.json).
El esqueleto de web aún no está en la rama. No introducir un segundo cliente.

## Recorrido de aceptación

| Pantalla y acción | Llamada o condición | Resultado visible |
| --- | --- | --- |
| Catálogo, lote con 10 unidades | Elegir 2. Validar cantidad positiva en la unidad del lote. | Confirmación con alimento, cantidad, unidad y plazo. |
| Confirmar reserva parcial | crearReserva con loteId, cantidad y una clave por intención. Desactivar envío en curso. | 201 muestra identificador, estado, vencimiento en Colombia y código. Refrescar catálogo, saldo esperado 8 si no hay otra operación. |
| Reintentar tras corte de red | Conservar clave y cuerpo idénticos. | 200 recupera la reserva sin código. No generar otra reserva ni mostrar un código inventado. |
| Cancelar una reserva activa | Confirmación explícita, cancelarReserva con nueva clave. | Mostrar cancelada y actualizar catálogo. Saldo esperado 10 en el ejemplo. |
| Registrar recogida, donante | registrarRecogida con código, cantidad entregada y condiciones confirmadas. | Mostrar recogida y distinguir faltante de lo recibido posteriormente. |
| Confirmar recepción, receptora | confirmarRecepcion con cantidad recibida, costo, versión del aviso y novedad si corresponde. | Mostrar cerrada. Mantener esta acción sobre una recogida existente si IAM permite el cierre tras suspensión. |

Conservar el código solo en memoria durante la vista inicial. No incluirlo en el listado,
almacenamiento local, parámetros de navegación o telemetría. Al cambiar de organización
vaciar la vista. En 409 refrescar el estado disponible, en 422 corregir el formulario,
en 401 renovar sesión y en 403 mostrar la restricción sin reintento automático.
En 503 ofrecer reintentar la misma intención sin cambiar la clave.

## Integración disponible

El componente exportado en web/src/reservas/Reservas.tsx recibe sesion (organizacion,
perfil y token en memoria), lote opcional desde DON, aviso con texto y versión vigente
y alCambiar para invalidar el catálogo. Desmontar al cerrar sesión. El listado usa
GET /api/reservas a través del proxy de la SPA. FastAPI recibe GET /reservas.
Requiere autorización RESERVAR. La recepción independiente mantiene su política IAM.
La vista del donante solicita identificador de reserva y código. No hay recuperación
del código tras perder un 201. No se incluyó el texto legal sin aprobación del equipo.

Los tipos se generan desde la raíz con
`npx openapi-typescript@7.13.0 docs/architecture/openapi/reservations-logistics.json -o web/src/reservas/contrato.ts`.
El componente usa React 18 y TypeScript 5.9. La prueba de interfaz aislada simuló
HTTP y validó reintento tras fallo de red, cancelación y limpieza al cambiar de
organización. Falta conectar el enrutador, sesión y proxy de la SPA compartida.
