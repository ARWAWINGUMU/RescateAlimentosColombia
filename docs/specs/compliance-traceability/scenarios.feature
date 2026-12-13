# language: es
# Contexto CUM — Cumplimiento y trazabilidad. Requisitos en requirements.md.
# Cada escenario lleva la etiqueta de su requisito, de sus reglas y un ID estable @ESC-CUM-NN.

Característica: Cumplimiento y trazabilidad de las donaciones
  Para demostrar qué se hizo con cada lote donado y dar soporte al certificado de donación
  Como plataforma de libre acceso
  Quiero auditar las operaciones, emitir soportes y prevalidar los lotes sin que la IA decida por las personas

  Antecedentes:
    Dado que la fecha actual es "2026-12-01"
    Y que existe el donante "Panadería La Espiga" del municipio "Funza"
    Y que existe la organización receptora verificada "Fundación Pan Compartido" del municipio "Funza"

  # ---------- RF-CUM-01: auditoría ----------

  @RF-CUM-01 @RN-08 @ESC-CUM-01
  Escenario: Se audita la creación de una reserva
    Dado que el lote "L-100" tiene 40 unidades disponibles
    Cuando CUM recibe el evento "ReservaCreada" con id "EV-501" de la receptora "Fundación Pan Compartido" por 30 unidades del lote "L-100"
    Entonces existe 1 registro de auditoría con evento de origen "EV-501"
    Y el registro indica entidad "Reserva", actor "Fundación Pan Compartido" y disponible del lote de 40 a 10 unidades
    Y la huella del registro se calcula con la huella del registro anterior

  @RF-CUM-01 @RN-07 @ESC-CUM-02
  Escenario: Un evento recibido dos veces no duplica la auditoría
    Dado que CUM ya registró el evento "RecogidaRegistrada" con id "EV-502"
    Cuando CUM recibe de nuevo el evento con id "EV-502"
    Entonces sigue existiendo 1 solo registro de auditoría con evento de origen "EV-502"
    Y la cadena de huellas no cambia

  # ---------- RF-CUM-02: consulta del historial ----------

  @RF-CUM-02 @RN-08 @ESC-CUM-03
  Escenario: Una receptora no puede consultar el historial de una entrega ajena
    Dado que la entrega "E-200" es entre "Panadería La Espiga" y la receptora "Comedor San José"
    Cuando un usuario de "Fundación Pan Compartido" consulta el historial de la entrega "E-200"
    Entonces la consulta se rechaza por falta de permiso
    Y la consulta rechazada queda registrada en auditoría

  @RF-CUM-02 @RN-08 @ESC-CUM-04
  Escenario: La consulta detecta un registro alterado
    Dado que el lote "L-100" tiene 5 registros de auditoría encadenados
    Y que el registro 3 se modificó directamente en la base de datos
    Cuando el administrador consulta el historial del lote "L-100"
    Entonces la consulta devuelve los 5 registros
    Y indica "cadena no íntegra" a partir del registro 3

  @RF-CUM-02 @RN-08 @ESC-CUM-32
  Escenario: Un identificador mal formado se rechaza sin entrar en la cadena
    Dado que la cadena de auditoría tiene 40 registros
    Cuando un usuario de "Fundación Pan Compartido" consulta el historial con un identificador de 4000 caracteres, con un byte nulo o con un salto de línea
    Entonces la consulta se rechaza como dato inválido, sin error interno
    Y la cadena de auditoría sigue teniendo 40 registros

  # ---------- RF-CUM-03: soporte de donación ----------

  @RF-CUM-03 @RN-11 @RN-12 @ESC-CUM-05
  Escenario: Se emite el soporte al confirmar la recepción completa
    Dado que la entrega "E-300" del lote "L-100" tiene 30 unidades reservadas y 30 entregadas
    Cuando CUM recibe "RecepcionConfirmada" de la entrega "E-300" con 30 unidades recibidas, costo de transporte declarado de 0 COP y aviso de responsabilidad aceptado
    Entonces se emite 1 soporte de donación en estado "Emitido" para la entrega "E-300"
    Y el soporte contiene donante, receptora, lote "L-100", 30 unidades reservadas, 30 entregadas y 30 recibidas
    Y el soporte muestra el costo de transporte de 0 COP en un campo propio
    Y el soporte incluye el aviso de que la plataforma no certifica calidad ni inocuidad

  @RF-CUM-03 @RN-11 @ESC-CUM-06
  Escenario: El soporte refleja una recepción parcial con novedad
    Dado que la entrega "E-301" tiene 30 unidades entregadas
    Cuando CUM recibe "RecepcionConfirmada" de la entrega "E-301" con 27 unidades recibidas, una novedad "Daño" por 3 unidades y costo de transporte declarado de 15000 COP
    Entonces el soporte de la entrega "E-301" registra 30 unidades entregadas y 27 recibidas
    Y el soporte lista la novedad "Daño" por 3 unidades
    Y el soporte muestra el costo de transporte de 15000 COP en un campo propio

  @RF-CUM-03 @RN-07 @RN-06 @ESC-CUM-07
  Escenario: Una confirmación repetida no genera un segundo soporte
    Dado que la entrega "E-300" ya tiene el soporte "SOP-2026-000001" emitido
    Cuando CUM recibe otra vez "RecepcionConfirmada" de la entrega "E-300"
    Entonces la entrega "E-300" sigue teniendo 1 solo soporte, "SOP-2026-000001"
    Y no se emite el evento "SoporteDonacionEmitido"

  # RF-CUM-03 con datos que violan invariantes (PL-CUM-04, Few-Shot).
  # El evento es un hecho ya ocurrido en RES: CUM no lo rechaza; lo audita como anomalía y lo envía a revisión.

  @RF-CUM-03 @RN-06 @ESC-CUM-19
  Escenario: Una recepción confirmada sin recolección previa se registra como anomalía
    Dado que la entrega "E-401" del lote "L-101" tiene 20 unidades reservadas y no tiene una recolección registrada
    Cuando CUM recibe "RecepcionConfirmada" de la entrega "E-401" con 20 unidades recibidas, costo de transporte declarado de 15000 COP y aviso de responsabilidad aceptado
    Entonces no se emite ningún soporte de donación para la entrega "E-401"
    Y no se emite el evento "SoporteDonacionEmitido"
    Y la auditoría registra el evento de la entrega "E-401" con la marca "anomalía" y el invariante "I-SOP-1"
    Y la entrega "E-401" aparece en la bandeja de revisión del administrador

  @RF-CUM-03 @RN-07 @ESC-CUM-20
  Escenario: Una segunda confirmación con datos distintos no genera otro soporte y se registra como anomalía
    Dado que la entrega "E-402" del lote "L-102" tiene 30 unidades reservadas y 30 entregadas
    Y que la entrega "E-402" ya tiene el soporte "SOP-2026-000002" emitido con 30 unidades recibidas
    Cuando CUM recibe "RecepcionConfirmada" de la entrega "E-402" con 25 unidades recibidas, una novedad "Faltante" de 5 unidades, costo de transporte declarado de 0 COP y aviso de responsabilidad aceptado
    Entonces la entrega "E-402" sigue teniendo 1 solo soporte, "SOP-2026-000002", con 30 unidades recibidas
    Y no se emite el evento "SoporteDonacionEmitido"
    Y la auditoría registra el evento de la entrega "E-402" con la marca "anomalía" y el invariante "I-SOP-2"
    Y la entrega "E-402" aparece en la bandeja de revisión del administrador

  @RF-CUM-03 @ESC-CUM-21
  Esquema del escenario: Cantidades inconsistentes en la confirmación se registran como anomalía
    Dado que la entrega "E-403" del lote "L-103" tiene <reservadas> unidades reservadas y <entregadas> entregadas
    Cuando CUM recibe "RecepcionConfirmada" de la entrega "E-403" con <recibidas> unidades recibidas, <novedades>, costo de transporte declarado de 0 COP y aviso de responsabilidad aceptado
    Entonces no se emite ningún soporte de donación para la entrega "E-403"
    Y la auditoría registra el evento de la entrega "E-403" con la marca "anomalía" y el invariante "I-SOP-3"
    Y la entrega "E-403" aparece en la bandeja de revisión del administrador

    Ejemplos:
      | reservadas | entregadas | recibidas | novedades                             |
      | 30         | 30         | 35        | sin novedades                         |
      | 30         | 40         | 30        | una novedad "Faltante" de 10 unidades |
      | 30         | 30         | 26        | sin novedades                         |

  @RF-CUM-03 @RN-11 @ESC-CUM-22
  Escenario: Un costo de transporte negativo se registra como anomalía
    Dado que la entrega "E-404" del lote "L-104" tiene 18 unidades reservadas y 18 entregadas
    Cuando CUM recibe "RecepcionConfirmada" de la entrega "E-404" con 18 unidades recibidas, costo de transporte declarado de -5000 COP y aviso de responsabilidad aceptado
    Entonces no se emite ningún soporte de donación para la entrega "E-404"
    Y la auditoría registra el evento de la entrega "E-404" con la marca "anomalía" y el invariante "I-SOP-6"
    Y la entrega "E-404" aparece en la bandeja de revisión del administrador

  @RF-CUM-03 @RN-12 @ESC-CUM-23
  Escenario: Una confirmación sin aviso de responsabilidad aceptado se registra como anomalía
    Dado que la entrega "E-405" del lote "L-105" tiene 12 unidades reservadas y 12 entregadas
    Cuando CUM recibe "RecepcionConfirmada" de la entrega "E-405" con 12 unidades recibidas, costo de transporte declarado de 8000 COP y aviso de responsabilidad no aceptado
    Entonces no se emite ningún soporte de donación para la entrega "E-405"
    Y la auditoría registra el evento de la entrega "E-405" con la marca "anomalía" y el invariante "I-SOP-5"
    Y la entrega "E-405" aparece en la bandeja de revisión del administrador

  @RF-CUM-03 @RN-11 @ESC-CUM-24
  Escenario: Una pérdida total explicada por una novedad no emite soporte ni es anomalía
    Dado que la entrega "E-406" del lote "L-106" tiene 15 unidades reservadas y 15 entregadas
    Cuando CUM recibe "RecepcionConfirmada" de la entrega "E-406" con 0 unidades recibidas, una novedad "Daño" de 15 unidades, costo de transporte declarado de 0 COP y aviso de responsabilidad aceptado
    Entonces no se emite ningún soporte de donación para la entrega "E-406"
    Y la auditoría registra el evento de la entrega "E-406" sin la marca "anomalía"
    Y la entrega "E-406" no aparece en la bandeja de revisión del administrador

  # RF-CUM-03 ante entregas repetidas y concurrentes (PL-CUM-05, Chain-of-Thought).
  # La cola entrega "al menos una vez" y el consumidor corre en 2 instancias, "C1" y "C2".

  @RF-CUM-03 @RN-07 @ESC-CUM-25
  Esquema del escenario: El mismo evento entregado dos veces emite un solo soporte
    Dado que la cola tiene el evento "RecepcionConfirmada" con id "EV-9001" para la entrega "E-500"
    Y que la entrega "E-500" no tiene soportes
    Cuando el evento "EV-9001" se entrega a "C1" y a "C2" de forma <modo>
    Entonces la entrega "E-500" tiene exactamente 1 soporte en estado "Emitido"
    Y la bandeja de salida registra exactamente 1 evento "SoporteDonacionEmitido" para la entrega "E-500"
    Y ambas entregas del mensaje "EV-9001" quedan confirmadas y ninguna va a la cola de errores

    Ejemplos:
      | modo       |
      | secuencial |
      | simultánea |

  @RF-CUM-03 @RN-07 @ESC-CUM-26
  Esquema del escenario: Dos eventos distintos con los mismos datos de una entrega emiten un solo soporte
    Dado que la cola tiene los eventos "RecepcionConfirmada" con id "EV-9001" y "EV-9002" para la entrega "E-500", con datos idénticos
    Y que la entrega "E-500" no tiene soportes
    Cuando "C1" procesa "EV-9001" y "C2" procesa "EV-9002" de forma <modo>
    Entonces la entrega "E-500" tiene exactamente 1 soporte en estado "Emitido"
    Y la bandeja de salida registra exactamente 1 evento "SoporteDonacionEmitido" para la entrega "E-500"
    Y la entrega "E-500" no aparece en la bandeja de revisión del administrador

    Ejemplos:
      | modo       |
      | secuencial |
      | simultánea |

  @RF-CUM-03 @RN-07 @ESC-CUM-27
  Escenario: Caída del consumidor después de guardar el soporte y antes de confirmar el mensaje
    Dado que "C1" guardó el soporte "SOP-2026-000042" de la entrega "E-500" al procesar el evento "EV-9001"
    Y que "C1" se detuvo antes de confirmar el mensaje "EV-9001"
    Cuando la cola reentrega el evento "EV-9001" a "C2"
    Entonces la entrega "E-500" tiene exactamente 1 soporte en estado "Emitido" y su número es "SOP-2026-000042"
    Y la bandeja de salida registra exactamente 1 evento "SoporteDonacionEmitido" con el número "SOP-2026-000042"

  @RF-CUM-03 @RN-07 @ESC-CUM-28
  Escenario: Dos entregas confirmadas a la vez reciben consecutivos distintos
    Dado que el último consecutivo emitido en 2026 es "SOP-2026-000041"
    Y que la cola tiene "RecepcionConfirmada" con id "EV-9101" para la entrega "E-500" y con id "EV-9102" para la entrega "E-501"
    Cuando "C1" procesa "EV-9101" y "C2" procesa "EV-9102" simultáneamente
    Entonces las entregas "E-500" y "E-501" tienen cada una exactamente 1 soporte en estado "Emitido"
    Y los números de los dos soportes son "SOP-2026-000042" y "SOP-2026-000043", en cualquier orden

  @RF-CUM-03 @RN-07 @ESC-CUM-29
  Esquema del escenario: Una confirmación que llega después de anular el soporte no emite uno nuevo
    Dado que la entrega "E-500" tiene el soporte "SOP-2026-000042" en estado "Anulado", emitido por el evento "EV-9001"
    Cuando "C2" procesa "RecepcionConfirmada" con id "<id>" para la entrega "E-500"
    Entonces la entrega "E-500" sigue teniendo solo el soporte "SOP-2026-000042" en estado "Anulado"
    Y no se publica ningún evento "SoporteDonacionEmitido"
    Y no se asigna ningún consecutivo nuevo

    Ejemplos:
      | id      |
      | EV-9001 |
      | EV-9003 |

  @RF-CUM-03 @RN-07 @ESC-CUM-31
  Escenario: Caída del publicador después de enviar el evento y antes de marcarlo como enviado
    Dado que la bandeja de salida tiene el evento "SoporteDonacionEmitido" con id "EV-S-042" del soporte "SOP-2026-000042"
    Y que el publicador envió "EV-S-042" a la cola y se detuvo antes de marcarlo como enviado
    Cuando el publicador se reinicia y reenvía los eventos pendientes
    Entonces la cola recibe otra vez el evento con el mismo id "EV-S-042"
    Y la bandeja de salida sigue teniendo exactamente 1 evento para el soporte "SOP-2026-000042"
    Y un consumidor que ya procesó "EV-S-042" lo descarta como duplicado sin repetir su efecto

  # ---------- RF-CUM-04: prevalidación con IA ----------

  @RF-CUM-04 @RN-03 @ESC-CUM-08
  Escenario: La IA detecta que la fecha declarada no coincide con la etiqueta
    Dado que la IA está disponible
    Y que el donante declara un lote de "Pan tajado" con fecha límite de tipo "vencimiento" "2026-12-10" y adjunta la imagen de la etiqueta
    Y que la etiqueta muestra la fecha límite de tipo "vencimiento" "2026-12-02"
    Cuando el donante solicita la prevalidación del lote
    Entonces la prevalidación termina en estado "Completada" con modo "IA"
    Y contiene el dato extraído "fecha límite" = "2026-12-02" marcado "por confirmar"
    Y contiene un hallazgo "Advertencia" de discrepancia entre la fecha declarada y la de la etiqueta
    Y la fecha declarada del lote sigue siendo "2026-12-10" hasta que el donante la confirme o la corrija

  @RF-CUM-04 @RN-10 @ESC-CUM-09
  Escenario: La prevalidación advierte que faltan menos de 5 días para la fecha límite
    Dado que la IA está disponible
    Y que el donante declara un lote de "Pan tajado" con fecha límite de tipo "duracionMinima" "2026-12-04"
    Cuando el donante solicita la prevalidación del lote
    Entonces la prevalidación contiene un hallazgo "Advertencia" de la regla "R-PRE-3" asociada a "RN-10"
    Y el hallazgo cita "Ley 1990 de 2019, art. 8 num. 2"

  @RF-CUM-04 @RN-12 @ESC-CUM-10
  Escenario: Un hallazgo de la IA sin cita del corpus se descarta y nunca hay aprobación
    Dado que la IA está disponible
    Y que el agente propone 2 hallazgos para el lote, uno con cita del corpus y otro que cita una norma que no está en el corpus
    Cuando termina la prevalidación del lote
    Entonces el resultado contiene solo el hallazgo con cita del corpus
    Y la traza de IA registra 1 hallazgo descartado por cita inválida
    Y el resultado no tiene estado "aprobado" ni "rechazado"

  @RF-CUM-04 @RN-12 @ESC-CUM-33
  Escenario: Un texto declarado con caracteres de control o desmedido se rechaza sin error interno
    Dado que el donante declara un lote de "Pan tajado" cuya descripción tiene un byte nulo o más de 500 caracteres
    Cuando el donante solicita la prevalidación del lote
    Entonces la solicitud se rechaza como dato inválido, sin error interno
    Y no se guarda ninguna prevalidación

  # ---------- RF-CUM-05: fallback a reglas ----------

  @RF-CUM-05 @RN-09 @RN-10 @ESC-CUM-11
  Escenario: Si la IA no responde, la prevalidación sigue con reglas y no bloquea
    Dado que el proveedor de IA no responde en 20 segundos
    Y que el donante declara un lote de "Arepas" con fecha límite de tipo "duracionMinima" "2026-12-03"
    Cuando el donante solicita la prevalidación del lote
    Entonces la prevalidación termina en estado "Degradada" con modo "Reglas" y motivo "Timeout"
    Y contiene un hallazgo "Advertencia" de la regla "R-PRE-3" asociada a "RN-10"
    Y el donante puede continuar con la publicación del lote

  @RF-CUM-05 @RN-03 @ESC-CUM-12
  Escenario: Las reglas señalan un lote con la fecha límite ya pasada
    Dado que la IA está deshabilitada por configuración
    Y que el donante declara un lote de "Galletas" con fecha límite de tipo "duracionMinima" "2026-11-30"
    Cuando el donante solicita la prevalidación del lote
    Entonces la prevalidación contiene un hallazgo "IncumpleRegla" de la regla "R-PRE-1" asociada a "RN-03"
    Y la prevalidación termina en estado "Degradada" con motivo "IADeshabilitada"

  @RF-CUM-05 @RN-10 @ESC-CUM-30
  Escenario: Una fecha límite estimada no genera la advertencia de los 5 días
    Dado que la IA está deshabilitada por configuración
    Y que el donante declara un lote de "Pan artesanal" con fecha límite de tipo "estimada" "2026-12-03"
    Cuando el donante solicita la prevalidación del lote
    Entonces la prevalidación no contiene hallazgos de la regla "R-PRE-3"
    Y la prevalidación termina en estado "Degradada" con motivo "IADeshabilitada"

  # ---------- RF-CUM-06: indicadores ----------

  @RF-CUM-06 @RN-11 @ESC-CUM-13
  Escenario: Los indicadores suman solo los soportes emitidos y cuentan cada lote una vez
    Dado que en "Funza" en diciembre de 2026 hay estos soportes:
      | soporte         | lote  | estado  | unidades recibidas | kg por unidad |
      | SOP-2026-000001 | L-201 | Emitido | 30                 | 0.5           |
      | SOP-2026-000002 | L-201 | Emitido | 27                 | 0.5           |
      | SOP-2026-000003 | L-202 | Emitido | 10                 | 1.0           |
      | SOP-2026-000004 | L-203 | Anulado | 8                  | 1.0           |
    Cuando se consultan los indicadores de "Funza" para diciembre de 2026
    Entonces los kg rescatados son 38.5
    Y los lotes rescatados son 2

  # ---------- RF-CUM-07: anulación (Posterior) ----------

  @RF-CUM-07 @RN-08 @RN-11 @ESC-CUM-14
  Escenario: El administrador anula un soporte con motivo y lo reemite
    Dado que la entrega "E-301" tiene el soporte "SOP-2026-000002" emitido con 15000 COP de transporte
    Cuando el administrador anula "SOP-2026-000002" con el motivo "Costo de transporte mal digitado; el correcto es 12000 COP"
    Y emite un nuevo soporte para la entrega "E-301" con 12000 COP de transporte
    Entonces "SOP-2026-000002" queda en estado "Anulado" con su motivo
    Y la entrega "E-301" tiene 1 soporte "Emitido" con 12000 COP de transporte
    Y la anulación y la nueva emisión quedan registradas en auditoría

  # ---------- NFR-CUM-01: prevalidación ----------

  @NFR-CUM-01 @RN-09 @ESC-CUM-15
  Escenario: Latencia de la prevalidación bajo la carga objetivo
    Dado el entorno de medición acordado con la IA disponible
    Cuando se ejecutan prevalidaciones con imagen a 2 RPS durante 10 minutos
    Y prevalidaciones en modo "Reglas" a 20 RPS durante 10 minutos
    Entonces en modo "IA" el P95 es como máximo 8000 ms y el P99 como máximo 15000 ms
    Y en modo "Reglas" el P95 es como máximo 300 ms y el P99 como máximo 800 ms
    Y la tasa de error es menor que 1 %

  @NFR-CUM-01 @RN-09 @ESC-CUM-16
  Escenario: El cortocircuito envía a reglas tras fallos consecutivos de la IA
    Dado que las últimas 5 llamadas al proveedor de IA fallaron
    Cuando el donante solicita una prevalidación
    Entonces la prevalidación responde en modo "Reglas" sin llamar al proveedor de IA
    Y a los 60 segundos la siguiente prevalidación vuelve a intentar el modo "IA"

  # ---------- NFR-CUM-02: auditoría ----------

  @NFR-CUM-02 @RN-08 @ESC-CUM-17
  Escenario: No se pierden eventos si la base de auditoría cae
    Dado que la base de auditoría deja de estar disponible
    Cuando los contextos emisores generan 300 eventos durante la caída
    Y la base de auditoría se recupera
    Entonces en máximo 5 minutos existen 300 registros de auditoría nuevos
    Y ningún evento queda registrado dos veces
    Y la cadena de huellas está íntegra

  # ---------- NFR-CUM-03: calidad de la IA ----------

  @NFR-CUM-03 @RN-12 @ESC-CUM-18
  Escenario: La IA cumple los umbrales en el conjunto de evaluación
    Dado el conjunto de evaluación versionado con al menos 30 lotes anotados
    Cuando se ejecuta la prevalidación en modo "IA" sobre todo el conjunto
    Entonces la fecha límite extraída coincide en al menos el 90 % de los lotes
    Y se detecta al menos el 90 % de las discrepancias de fecha sembradas
    Y ningún hallazgo publicado carece de cita válida en el corpus
    Y ningún resultado tiene estado "aprobado" ni "rechazado"
