# language: es
Característica: Reservas y logística de recogida directa

  @RF-RES-01 @RN-01 @RN-02 @RN-05 @RN-08 @ESC-RES-01
  Escenario: Reserva parcial aceptada
    Dado un lote elegible con 40 unidades disponibles
    Cuando una receptora verificada reserva 30 unidades
    Entonces se registra una reserva activa por 30 unidades y quedan 10 disponibles

  @RF-RES-01 @RN-01 @RN-02 @RN-05 @RN-08 @ESC-RES-02
  Escenario: Receptora sin verificación
    Dado un lote elegible con 40 unidades y una receptora sin verificación vigente en IAM
    Cuando la receptora intenta reservar 30 unidades
    Entonces se rechaza la solicitud y el lote conserva sus 40 unidades disponibles

  @RF-RES-02 @RN-02 @RN-07 @RN-08 @ESC-RES-03
  Escenario: Competencia por inventario
    Dado un lote elegible con 10 unidades disponibles
    Cuando dos receptoras verificadas solicitan concurrentemente 7 unidades cada una con claves distintas
    Entonces solo se confirma una reserva, quedan 3 unidades disponibles y se emite un único evento ReservaCreada para la solicitud aceptada

  @RF-RES-02 @RN-02 @RN-07 @RN-08 @ESC-RES-04
  Escenario: Reintento de reserva
    Dado un lote elegible con 10 unidades disponibles
    Cuando una receptora verificada envía dos veces la misma solicitud de 6 unidades con la misma clave
    Entonces ambas respuestas identifican la misma reserva, quedan 4 unidades disponibles y se emite un único evento ReservaCreada

  @RF-RES-02 @RN-02 @RN-07 @RN-08 @ESC-RES-05
  Escenario: Reutilización de clave con otra cantidad
    Dado que una receptora reservó 6 de 10 unidades con la clave r-01
    Cuando envía una solicitud por 5 unidades con la misma clave r-01
    Entonces se informa un conflicto y quedan 4 unidades disponibles

  @RF-RES-03 @RN-04 @RN-05 @RN-08 @ESC-RES-06
  Escenario: Expiración con lote vigente
    Dado un lote elegible con 4 unidades disponibles y una reserva activa de 6 que vence a las 15:00 UTC
    Cuando se procesa la expiración a las 15:00 UTC
    Entonces la reserva queda expirada y el lote muestra 10 unidades disponibles

  @RF-RES-03 @RN-04 @RN-05 @RN-08 @ESC-RES-07
  Escenario: Expiración con lote inelegible
    Dado un lote inelegible con una reserva activa de 6 unidades que vence a las 15:00 UTC
    Cuando se procesa la expiración a las 15:00 UTC
    Entonces la reserva queda expirada y el lote ofrece 0 unidades para reservar

  @RF-RES-03 @RN-04 @RN-05 @RN-08 @ESC-RES-08
  Escenario: Cancelación repetida
    Dado un lote elegible con 4 unidades disponibles y una reserva activa de 6 de la receptora titular
    Cuando la receptora reintenta la cancelación con la misma clave
    Entonces la reserva queda cancelada y el lote muestra 10 unidades disponibles

  @RF-RES-04 @RN-05 @RN-07 @RN-08 @ESC-RES-09
  Escenario: Recogida con código válido
    Dado una reserva activa de 6 unidades con un código vigente y una ventana de 14:00 a 16:00 UTC
    Cuando el donante titular registra a las 15:00 UTC la recogida con el código correcto y confirma las condiciones del lote
    Entonces la reserva queda recogida y el código se consume

  @RF-RES-04 @RN-05 @RN-07 @RN-08 @ESC-RES-10
  Escenario: Recogida parcial declarada por el donante
    Dado una reserva activa de 30 panes con código vigente dentro de su ventana de recogida
    Cuando el donante titular valida el código y registra que entrega 10 panes
    Entonces se registra la recogida de 10 panes y el faltante de 20 frente a la reserva original de 30 y se emite RecogidaRegistrada con 10 entregados y 20 faltantes

  @RF-RES-04 @RN-05 @RN-07 @RN-08 @ESC-RES-11
  Escenario: Código de otra reserva
    Dado dos reservas activas vigentes con códigos distintos dentro de su ventana de recogida
    Cuando el donante intenta registrar la primera usando el código de la segunda
    Entonces se rechaza la recogida y ambos códigos siguen disponibles

  @RF-RES-05 @RN-06 @RN-07 @RN-08 @ESC-RES-12
  Escenario: Recepción antes de recogida
    Dado una reserva activa sin recogida registrada
    Cuando su receptora intenta confirmar la recepción
    Entonces se rechaza la confirmación y la reserva continúa activa

  @RF-RES-05 @RN-06 @RN-07 @RN-08 @RN-11 @RN-12 @ESC-RES-13
  Escenario: Recepción con faltante y reintento
    Dado una recogida de 6 unidades y el aviso de responsabilidad de la receptora visible
    Cuando su receptora confirma 5 unidades con novedad de faltante, declara 0 COP, acepta el aviso vigente y reintenta con la misma clave
    Entonces se registra una sola confirmación por 5 unidades y un solo evento RecepcionConfirmada con la novedad, el costo de 0 COP y la versión, la identidad y la fecha de aceptación del aviso

  @RF-RES-05 @RN-06 @RN-07 @RN-08 @ESC-RES-14
  Escenario: Faltante sin novedad
    Dado una recogida de 6 unidades
    Cuando su receptora intenta confirmar 5 unidades sin registrar novedad
    Entonces se rechaza la confirmación y la reserva permanece recogida

  @NFR-RES-01 @RN-02 @ESC-RES-15
  Escenario: Rendimiento bajo carga sostenida
    Dado el entorno y la distribución de carga de NFR-RES-01
    Cuando el cliente ejecuta la prueba HTTP durante 10 minutos
    Entonces sostiene al menos 20 solicitudes completadas por segundo con P95 de hasta 300 ms y P99 de hasta 600 ms y al menos 99,5 % de respuestas esperadas

  @NFR-RES-02 @RN-02 @RN-07 @RN-08 @ESC-RES-16
  Escenario: Recuperación ante caída de persistencia
    Dado una reserva confirmada cuya respuesta se perdió y una interrupción de PostgreSQL de 30 segundos
    Cuando el cliente reintenta durante la caída y vuelve a intentarlo al restablecerse la base
    Entonces recibe 503 en hasta 2 segundos durante la caída y recupera el resultado original en hasta 60 segundos desde el restablecimiento sin duplicar movimientos

  @NFR-RES-02 @RN-02 @RN-07 @RN-08 @ESC-RES-17
  Escenario: Disponibilidad mensual de reservas
    Dado un mes calendario completo instrumentado con una sonda de reserva por minuto
    Cuando se consolidan las sondas de ese mes
    Entonces al menos el 99,5 % de las sondas programadas presenta el resultado esperado

  @RF-RES-05 @RN-12 @ESC-RES-18
  Escenario: Confirmación sin aceptar el aviso de responsabilidad
    Dado una recogida de 6 unidades y el aviso de responsabilidad vigente visible
    Cuando la receptora intenta confirmar las 6 unidades sin aceptar el aviso
    Entonces se rechaza la confirmación, la reserva permanece recogida y no se emite RecepcionConfirmada

  @RF-RES-06 @RN-01 @RN-08 @ESC-RES-19
  Escenario: Listado de reservas propias
    Dado que una receptora verificada tiene dos reservas activas y otra tiene una
    Cuando la primera consulta sus reservas activas de una en una por página
    Entonces obtiene dos reservas distintas y un total de dos sin códigos ni huellas
    Y la tercera página no contiene reservas
