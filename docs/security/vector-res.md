# V3. Integridad de las reservas y recogidas

El contexto RES administra el inventario comprometido, el estado de la reserva y los eventos de entrega. Los controles deben mantener asociados la organización titular, la asignación de inventario y el evento registrado, incluso ante reintentos y operaciones simultáneas. El registro pierde valor como soporte de entrega si esos datos dejan de corresponder a una misma operación.

| Riesgo | Control observado en `19d098d` | Validación y seguimiento |
| --- | --- | --- |
| Cambio de estado sin autorización sobre el recurso | El servicio verifica la organización titular antes de efectuar la transición. La recogida consulta a IAM con la organización receptora asociada. | Verificar los resultados y la ausencia de efectos persistentes en el entorno integrado. |
| Código de recogida inválido o uso posterior a la transición | Se compara la huella del código y la transición exitosa elimina la huella de la reserva. | Obtener evidencia de que el estado, el inventario y los eventos se preservan cuando se rechaza una operación. |
| Duplicación de efectos por un reintento | El reintento se asocia a organización, operación y clave. Una solicitud con huella diferente produce conflicto. | Comprobar que una repetición válida devuelve el resultado previo y conserva el número de eventos. |
| Autorización desactualizada durante una recogida | IAM autoriza en una unidad de trabajo y RES escribe en otra. La revisión del código identifica un intervalo entre ambas operaciones. | Solapamiento verificado con PostgreSQL. Pendiente acordar con IAM si se exige una garantía más fuerte. |

## Evidencia de ejecución

| Control y ubicación | Resultado e impacto | Siguiente decisión |
| --- | --- | --- |
| RES, ServicioReservas._operar, 43899c6 | El [ensayo PostgreSQL](../../tests/reservations_logistics/diagnostico_res.py) detuvo la recogida después de autorizar y antes de escribir. La suspensión confirmó con 201 y la recogida previa finalizó con 200. Otra recogida y otra reserva dieron 403. Se permite terminar una operación ya autorizada. | Acuerdo IAM/RES del 14 de diciembre de 2026. La autorización fija el orden para esta recogida. Puede terminar si fue autorizada antes de la suspensión. El contrato actual no garantiza serialización entre contextos. |
| RES, ServicioReservas.confirmar, misma corrida | Cierre 200, estado cerrada. De 10 unidades quedaron 6 disponibles, 2 comprometidas y 2 entregadas. Expediente íntegro con recogida y recepción. | El saldo se conserva en este orden. No se probó todo orden concurrente ni se verificó la cardinalidad exacta de cada evento. |
| RES, crear_router, cambios locales sobre 43899c6 | [Prueba HTTP](../../tests/reservations_logistics/test_contrato_e3.py) en memoria. Creación 201, repetición 200 sin código, conflicto 409 y cantidad inválida 422. Disponible 8 tras reservar 2 de 10, y 10 tras cancelar. | El ajuste de OpenAPI documenta errores. No modifica autorización ni constituye remediación de la carrera. |

Reproducir el solapamiento solo con DATABASE_URL de prueba y permiso de crear bases temporales mediante
`uv run pytest tests/reservations_logistics/diagnostico_res.py -q`. Reescribe el JSON de diagnóstico.
Las pruebas HTTP de contrato se ejecutan con `uv run pytest tests/reservations_logistics/test_contrato_e3.py -q`.

## Comparación V3 reproducible

Ejecutar `uv run python evals/verificar_res.py` desde la raíz con el commit
19d098d disponible. El verificador extrae src, tests y pyproject.toml a una carpeta
temporal, copia exclusivamente la prueba nueva y selecciona los mismos siete nodos
en ambas versiones. [Salida de pytest](../../evals/reports/v3-res.txt).

| Invariante | 19d098d | Copia local sobre 43899c6 |
| --- | --- | --- |
| Autorización previa y titularidad | 2 pasan | 2 pasan |
| Código vinculado a la reserva y límite temporal | 2 pasan | 2 pasan |
| Sin sobreventa y reversión ante fallo de evento | 2 pasan | 2 pasan |
| Reintento HTTP sin duplicar efectos | 1 pasa | 1 pasa |

La nueva prueba de regresión parte de diez unidades, reserva dos y registra la
recogida dos veces con la misma clave. El saldo disponible, comprometido y entregado
pasa de (8, 2, 0) a (8, 0, 2). Al repetir, la respuesta coincide, el saldo y los
eventos permanecen iguales y solo hay una RecogidaRegistrada. La repetición de la
creación omite el código y marca no-store.

Estos controles ya funcionaban en E2. La comparación usa persistencia en memoria
y actores de prueba. El ensayo PostgreSQL de solapamiento es evidencia aparte.
No se acredita protección contra intentos repetidos de adivinar códigos ni se
atribuye una fase RED a los controles preexistentes.

## Comparación HTTP con IAM

Codex generó y ejecutó [cuatro pruebas](../../tests/security/test_res_iam.py) en copias aisladas de [E2](../../evals/reports/seguridad-res/19d098d.txt) y [E3](../../evals/reports/seguridad-res/877ac13.txt). La segunda línea de cada salida identifica el archivo por SHA-256 con finales LF. Ejecutar con python -m pytest tests/security/test_res_iam.py -v --no-header tras copiar el mismo archivo en cada revisión.

| Control en POST /reservas | E2 | E3 |
|---|---:|---:|
| Sesión cerrada | 401 | 401 |
| Sin membresía | 403 | 403 |
| Cantidad cero | 422 | 422 |
| Misma clave con cantidad diferente | 409 | 409 |

Todos conservaron el inventario previo al rechazo. Son controles preexistentes. FastAPI TestClient ejecutó la ruta y autenticación IAM en proceso con sesiones emitidas por el servicio y persistencia en memoria. Esta comparación no cubre el transporte de red, PostgreSQL ni el ciclo completo de recogida.

## Control HTTP persistente sobre e1df55b

[Resultados](../../evals/reports/seguridad-res/http-postgres-e1df55b.json) de [control_res.py](../../evals/nfr/control_res.py) sobre la API local de rep13, con IAM y PostgreSQL. La API devolvió 401 sin sesión, 422 con cantidad cero y 409 al cambiar la cantidad bajo la misma clave. La creación respondió 201 y el reintento 200 con el mismo identificador sin volver a exponer el código. Tras cancelar, la consulta de don.lote confirmó 100 unidades disponibles y cero comprometidas. don.asignacion pasó de cero a un registro histórico para nfr-24. Los otros controles de sesión revocada y membresía conservan su alcance en memoria.

## Validación de texto tras la revisión de David

[Prueba de regresión](../../tests/security/test_textos_http.py) ejecutada con FastAPI TestClient, actores de prueba y PostgreSQL temporal. La comparación usa el mismo ensayo de U+0000 antes y después. La columna de 1 MiB corresponde únicamente al ajuste.

| POST y campo | U+0000 en ca5a5f4 | U+0000 corregido | 1 MiB corregido |
|---|---:|---:|---:|
| /reservas · loteId | 500 | 422 | 422 |
| /iam/usuarios · nombre | 500 | 422 | 422 |
| /donaciones · lotes[0].alimento | 500 | 422 | 422 |

Los tres campos admiten de 1 a 255 caracteres sin controles C0, DEL ni C1. El máximo es una decisión de implementación para estos campos de una línea. Se comprueba el campo, datos_invalidos y la concordancia de requestId con la cabecera. En el manejador común, los errores de longitud y representación de texto con SQLSTATE 22001 y 22021 reciben 422 sin exponer detalles de persistencia. Se conservan los 503 de conexión y el tratamiento de otros errores internos.

## Segunda revisión de texto en IAM, DON y RES

En 16cc277 la validación inicial cubría tres campos. Se amplió la misma [prueba HTTP](../../tests/security/test_textos_http.py) antes de modificar los modelos. Se usaron FastAPI TestClient, actores de prueba y una base PostgreSQL temporal en cada ejecución.

| Entrada con U+0000 | 16cc277 | Con validación común |
|---|---:|---:|
| IAM registro y sesión, correo | 500 | 422 |
| DON dirección, categoría, unidad y conservación | 500 | 422 |
| DON municipio, alimento, IAM nombre y RES loteId | 422 | 422 |

Las diez combinaciones de ruta y campo también devolvieron 422 con texto de al menos 1 MiB. La prueba verifica el campo y el requestId. Los casos de correo desconocido o vacío sin caracteres de control siguen devolviendo 401 en login.

La validación ocurre antes de la persistencia y no depende de que el controlador entregue un SQLSTATE. Se conserva el manejo previo para errores de BD sin clasificación. Los textos de una línea, claves de idempotencia y reservaId admiten hasta 255 caracteres. Las referencias admiten 2048. Motivos y descripciones admiten 2048 y conservan tabulaciones y saltos de línea. Son límites de implementación. Las contraseñas conservan su contrato independiente de 1024 caracteres. La prueba de esquemas recorre 14 modelos de entrada y es complementaria a las diez comprobaciones HTTP.
