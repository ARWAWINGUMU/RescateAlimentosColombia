# Revisión estática de RES

Se revisó `ServicioReservas._operar` en `19d098d` frente al [vector de integridad de reservas](../../../docs/security/vector-res.md).

| Control esperado | Evidencia observada | Acción pendiente |
| --- | --- | --- |
| La recogida se limita al donante titular y considera la elegibilidad de la receptora asociada. | El servicio verifica titularidad y llama a IAM con el identificador de la receptora antes de escribir la transición. | Corroborar el comportamiento en la prueba integrada acordada con IAM. |
| Las transiciones concurrentes preservan el estado, el inventario y la auditoría. | La consulta a IAM y la escritura de RES ocurren en unidades de trabajo distintas. | Acordar la regla de orden para solicitudes solapadas. Validar el resultado y los efectos persistentes con PostgreSQL. |
| El código de recogida tiene un uso acotado al estado vigente de la reserva. | El servicio compara la huella, comprueba el estado activo y elimina la huella al registrar la recogida. | Mantener pruebas de integridad del estado y de los eventos ante rechazos. |

Esta revisión aporta evidencia estática. La clasificación del intervalo entre transacciones queda pendiente de validación y de revisión por el equipo.

## Seguimiento E3

El [vector RES](../../../docs/security/vector-res.md) incorpora el ensayo controlado sobre 43899c6 y el seguimiento de idempotencia. El resultado delimita la ventana entre autorización y escritura. Continúa abierta la decisión de negocio con IAM. No se atribuye una corrección de seguridad a un cambio de documentación HTTP.

La comparación de [siete invariantes de RES](../../../evals/reports/v3-res.txt)
pasó en ambas versiones. El [vector V3](../../../docs/security/vector-res.md)
describe alcance, saldo y eventos observados. No se requiere modificar el dominio
para que estos siete casos pasen.
