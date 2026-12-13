# V3. Integridad de las reservas y recogidas

El contexto RES administra el inventario comprometido, el estado de la reserva y los eventos de entrega. Los controles deben mantener asociados la organización titular, la asignación de inventario y el evento registrado, incluso ante reintentos y operaciones simultáneas. El registro pierde valor como soporte de entrega si esos datos dejan de corresponder a una misma operación.

| Riesgo | Control observado en `19d098d` | Evidencia pendiente |
| --- | --- | --- |
| Cambio de estado sin autorización sobre el recurso | El servicio verifica la organización titular antes de efectuar la transición. La recogida consulta a IAM con la organización receptora asociada. | Verificar los resultados y la ausencia de efectos persistentes en el entorno integrado. |
| Código de recogida inválido o uso posterior a la transición | Se compara la huella del código y la transición exitosa elimina la huella de la reserva. | Obtener evidencia de que el estado, el inventario y los eventos se preservan cuando se rechaza una operación. |
| Duplicación de efectos por un reintento | El reintento se asocia a organización, operación y clave. Una solicitud con huella diferente produce conflicto. | Comprobar que una repetición válida devuelve el resultado previo y conserva el número de eventos. |
| Autorización desactualizada durante una recogida | IAM autoriza en una unidad de trabajo y RES escribe en otra. La revisión del código identifica un intervalo entre ambas operaciones. | Acordar con IAM el orden esperado cuando ambas operaciones se solapan y verificarlo con PostgreSQL. |

El análisis corresponde a una revisión estática de `ServicioReservas` y sus pruebas existentes. La carrera suspensión/recogida permanece pendiente de validación integrada. La evidencia antes/después debe distinguir los controles presentes en la línea base de los cambios introducidos en E3.
