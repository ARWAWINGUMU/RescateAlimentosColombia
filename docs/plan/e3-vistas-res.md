# Reservas en la SPA compartida · contrato de integración

El [plan 31](https://github.com/kellysolanomt/RescateAlimentosColombia/pull/31)
asigna el catálogo a DON y las acciones de reserva a RES. Usar la sesión de IAM
y el cliente generado desde [OpenAPI](../architecture/openapi/reservations-logistics.json).
El PR #34 incorporó la base web. App monta Reservas con el perfil y la organización de IAM. El catálogo DON se validó en una copia temporal.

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
organización. La sesión y el proxy están conectados. Las [pruebas del panel](../../web/src/reservas/Reservas.test.tsx) usan HTTP simulado y las [pruebas de API](../../tests/security/test_res_listado.py) verifican inventario y auditoría con PostgreSQL. La vista integrada presenta el [aviso v1](../../web/src/reservas/aviso.ts) de RN-12 a la receptora y exige aceptación expresa por reserva.

## Demostración reproducible sin cuentas

Desde web, ejecutar `npm ci` y `npm run dev`. Abrir la ruta `/demo-reservas/` en la dirección local que muestra Vite. Es una página de desarrollo con datos ficticios y HTTP simulado. El build normal de la aplicación conserva su entrada independiente.

1. Como receptora, reservar 2 kg de los 10 disponibles. Guardar el identificador y el código de seis cifras.
2. Cambiar a Donante, ingresar ambos valores, entregar 2 kg y confirmar las condiciones.
3. Volver a Receptora, aceptar el aviso de prueba y confirmar la recepción. Verificar 8 kg disponibles y una entrega completada.
4. Reiniciar para borrar los datos en memoria. Para comprobar la cancelación, reservar de nuevo y cancelar antes de la recogida.

La prueba `npm test -- demo-reservas/demo.test.tsx` recorre los pasos 1 a 3 en jsdom. La sesión IAM y la auditoría real se verifican por separado.
