# language: es
Característica: Identidad y acceso de organizaciones
  Las decisiones de IAM separan identidad, pertenencia y habilitación.
  Los expedientes son sintéticos; las políticas documentales pendientes no se dan por acordadas.

  @RF-IAM-01 @RN-01 @ESC-IAM-01
  Escenario: Solicitar organización sin aprobarla
    Dado el usuario activo "U-01" autenticado y la identificación sintética "ORG-001" no registrada
    Cuando solicita la organización "Panadería Funza" con perfil "Donante", municipio "Funza" y contacto "contacto@example.test"
    Entonces se crea una organización "Pendiente"
    Y no se concede habilitación para publicar ni rol "Administrador"

  @RF-IAM-01 @ESC-IAM-02
  Escenario: Impedir duplicados concurrentes de correo
    Dado que no existe el correo "yeiner@example.test"
    Cuando se procesan simultáneamente dos registros con "yeiner@example.test" y " YEINER@example.test "
    Entonces existe exactamente un usuario con ese correo normalizado
    Y una solicitud crea el usuario y la otra informa "CORREO_DUPLICADO" sin sobrescribirlo

  @RF-IAM-01 @ESC-IAM-03
  Escenario: Rechazar autoasignación administrativa
    Dado un solicitante sin rol global
    Cuando registra un usuario solicitando el rol "Administrador"
    Entonces se rechaza la solicitud con "ROL_NO_ASIGNABLE"
    Y no se crea una cuenta con ese rol

  @RF-IAM-01 @ESC-IAM-04
  Escenario: Impedir adhesión por conocer la identificación
    Dado la organización "O-01" existente y el usuario "U-02" sin membresía
    Cuando "U-02" intenta registrarse como miembro indicando la identificación de "O-01"
    Entonces no se crea una membresía activa para "U-02"
    Y no se crea una organización duplicada

  @RF-IAM-02 @ESC-IAM-05
  Escenario: Crear sesión con credenciales correctas
    Dado el usuario "U-01" activo con credenciales válidas
    Cuando inicia sesión a las "2026-11-30T15:00:00Z"
    Entonces obtiene una sesión que expira a las "2026-11-30T15:30:00Z"
    Y la respuesta no contiene contraseña ni hash de credencial

  @RF-IAM-02 @ESC-IAM-06
  Escenario: No revelar existencia de cuenta en errores
    Dado una cuenta existente "yeiner@example.test" y un correo inexistente "nadie@example.test"
    Cuando se intenta iniciar sesión con contraseña incorrecta para ambos correos
    Entonces ambas respuestas tienen código 401 y mensaje "Credenciales inválidas"
    Y no se crea ninguna sesión

  @RF-IAM-02 @ESC-IAM-07
  Escenario: Rechazar sesión en el límite de expiración
    Dado una sesión que expira a las "2026-11-30T15:30:00Z"
    Cuando se solicita una operación protegida a las "2026-11-30T15:30:00Z"
    Entonces se responde 401 sin ejecutar la operación

  @RF-IAM-02 @ESC-IAM-08
  Escenario: Revocar sesión al cerrarla
    Dado la sesión vigente "S-01" del usuario "U-01"
    Cuando "U-01" cierra "S-01" y vuelve a usarla
    Entonces la nueva operación protegida responde 401
    Y no se ejecuta la operación protegida

  @RF-IAM-02 @ESC-IAM-09
  Escenario: Denegar sesión de usuario deshabilitado
    Dado una sesión sin expirar del usuario "U-01"
    Y "U-01" fue deshabilitado después de emitirla
    Cuando usa la sesión para una operación protegida
    Entonces se responde 401 sin ejecutar la operación

  @RF-IAM-03 @ESC-IAM-10
  Escenario: Aislar expedientes de organizaciones
    Dado el usuario "U-01" miembro únicamente de "O-01" sin rol Administrador
    Cuando consulta el expediente de "O-02"
    Entonces se responde 403 sin revelar sus documentos

  @RF-IAM-03 @RN-01 @ESC-IAM-11
  Escenario: Habilitar publicación de donante verificado
    Dado el usuario activo "U-01" con membresía Donante activa en "O-01"
    Y "O-01" está "Verificada" con perfil "Donante"
    Cuando DON consulta la habilitación "PUBLICAR" para "U-01" y "O-01"
    Entonces IAM devuelve "PERMITIDO" para esa organización y acción
    Y IAM no modifica ningún lote

  @RF-IAM-03 @RN-01 @ESC-IAM-12
  Escenario: Denegar publicación de donante pendiente
    Dado el usuario activo "U-01" miembro Donante activo de "O-01"
    Y "O-01" está "Pendiente"
    Cuando DON consulta la habilitación "PUBLICAR"
    Entonces IAM devuelve "DENEGADO" con motivo "ORGANIZACION_NO_VERIFICADA"

  @RF-IAM-03 @RN-01 @ESC-IAM-13
  Escenario: Habilitar reserva de receptora verificada
    Dado el usuario activo "U-02" con membresía Receptora activa en "O-02"
    Y "O-02" está "Verificada" con perfil "Receptora"
    Cuando RES consulta la habilitación "RESERVAR"
    Entonces IAM devuelve "PERMITIDO" con "O-02" e instante de evaluación
    Y la consulta no compromete inventario

  @RF-IAM-03 @RN-01 @ESC-IAM-14
  Escenario: Denegar membresía inactiva
    Dado "O-02" Receptora Verificada y "U-02" activo con membresía inactiva
    Cuando RES consulta "RESERVAR" para "U-02" en "O-02"
    Entonces IAM devuelve "DENEGADO" con motivo "SIN_MEMBRESIA"

  @RF-IAM-03 @RN-01 @ESC-IAM-15
  Escenario: Denegar perfil incompatible
    Dado "O-01" Donante Verificada y "U-01" con membresía Donante activa
    Cuando se consulta "RESERVAR" para "U-01" en "O-01"
    Entonces IAM devuelve "DENEGADO" con motivo "PERFIL_INCOMPATIBLE"

  @RF-IAM-04 @RN-01 @RN-08 @ESC-IAM-16
  Escenario: Aprobar receptora con evidencias revisadas
    Dado "O-02" Receptora Pendiente con evidencias sintéticas revisadas de ESAL, objeto social de distribución gratuita y logística certificada
    Y el administrador "A-01" no es miembro de "O-02"
    Cuando "A-01" aprueba "O-02" con motivo "Tres criterios revisados" a las "2026-11-30T16:00:00Z"
    Entonces "O-02" queda "Verificada"
    Y se conserva la decisión y un evento "OrganizacionVerificada" con actor, fecha UTC y estados anterior y nuevo en la misma transacción

  @RF-IAM-04 @RN-01 @ESC-IAM-17
  Escenario: Impedir aprobación sin logística certificada
    Dado "O-02" Receptora Pendiente con ESAL y objeto social revisados pero sin evidencia de logística certificada
    Cuando un administrador intenta aprobar "O-02"
    Entonces se informa "EVIDENCIA_INCOMPLETA"
    Y "O-02" permanece "Pendiente" sin evento "OrganizacionVerificada"

  @RF-IAM-04 @RN-01 @ESC-IAM-18
  Escenario: Impedir verificación por un miembro ordinario
    Dado "U-02" miembro de "O-02" sin rol Administrador
    Cuando "U-02" intenta verificar "O-02"
    Entonces se responde 403 sin modificar su estado ni emitir "OrganizacionVerificada"

  @RF-IAM-04 @RN-01 @ESC-IAM-19
  Escenario: Separar revisión de pertenencia
    Dado el administrador "A-01" también miembro de "O-02" Pendiente
    Cuando "A-01" intenta aprobar "O-02"
    Entonces se rechaza con "CONFLICTO_DE_INTERES"
    Y la organización permanece "Pendiente"

  @RF-IAM-05 @RN-01 @RN-08 @ESC-IAM-20
  Escenario: Aplicar suspensión pese a sesión previa
    Dado "U-02" con sesión vigente y membresía Receptora activa en "O-02" Verificada
    Cuando un administrador confirma su suspensión con motivo "Revisión requerida"
    Y después RES solicita una nueva habilitación "RESERVAR"
    Entonces IAM devuelve "DENEGADO" con motivo "ORGANIZACION_NO_VERIFICADA"
    Y se conserva "OrganizacionSuspendida" con actor, motivo y fecha UTC

  @RF-IAM-05 @RN-01 @ESC-IAM-21
  Escenario: No conceder permisos al fallar persistencia
    Dado una sesión validada y PostgreSQL inaccesible al consultar la organización
    Cuando se solicita habilitación "PUBLICAR"
    Entonces se devuelve "NO_DISPONIBLE"
    Y no se devuelve "PERMITIDO" ni se usa una aprobación guardada en la sesión

  @RF-IAM-05 @RN-08 @ESC-IAM-22
  Escenario: Revertir suspensión si no se registra su evento
    Dado "O-02" Verificada y un fallo inyectado al persistir el hecho auditable
    Cuando un administrador intenta suspender "O-02" con motivo "Revisión requerida"
    Entonces la operación falla sin confirmar la suspensión
    Y tras revertir la transacción "O-02" sigue "Verificada" sin decisión ni evento parciales

  @NFR-IAM-01 @ESC-IAM-23
  Escenario: Medir consultas de habilitación a veinte solicitudes por segundo
    Dado el entorno y datos de NFR-IAM-01 con 60 segundos de calentamiento
    Cuando se ofrecen 12000 consultas válidas de habilitación a 20 solicitudes por segundo durante 600 segundos
    Entonces el P95 es como máximo 100 ms y el P99 como máximo 200 ms
    Y al menos 11940 solicitudes obtienen la respuesta esperada
    Y el reporte incluye percentiles, solicitudes ausentes, tardías y fallidas

  @NFR-IAM-01 @ESC-IAM-24
  Escenario: Medir inicio de sesión en prueba separada
    Dado el entorno de NFR-IAM-01 con credenciales correctas y 60 segundos de calentamiento
    Cuando se ofrecen 1200 inicios de sesión a 2 solicitudes por segundo durante 600 segundos
    Entonces el P95 es como máximo 500 ms y el P99 como máximo 1000 ms
    Y al menos 1194 solicitudes obtienen la respuesta esperada
    Y el reporte identifica el algoritmo de hash y sus parámetros sin revelar contraseñas ni hashes de credenciales

  @NFR-IAM-02 @RN-01 @ESC-IAM-25
  Escenario: Calcular disponibilidad con sondas ausentes
    Dado un mes UTC de 30 días con 43200 sondas de habilitación programadas
    Y 43000 sondas correctas en hasta 2 segundos y 200 fallidas o ausentes
    Cuando se calcula disponibilidad sin excluir mantenimiento
    Entonces la disponibilidad es "99,537037 %" redondeada a 6 decimales
    Y se cumple el objetivo de al menos "99,5 %"

  @NFR-IAM-02 @RN-01 @ESC-IAM-26
  Escenario: Responder y recuperarse ante caída de PostgreSQL
    Dado el entorno de NFR-IAM-02 y una cuenta de sonda correctamente autorizada
    Cuando PostgreSQL deja de responder durante 30 segundos y después vuelve a aceptar consultas
    Entonces durante la falla cada consulta devuelve 503 y "NO_DISPONIBLE" en hasta 2 segundos
    Y la primera sonda correcta ocurre en hasta 60 segundos desde la restauración
    Y se mantienen respuestas correctas durante los 60 segundos siguientes

  @RF-IAM-04 @RN-01 @RN-08 @ESC-IAM-27
  Escenario: Rechazar expediente dejando motivo auditable
    Dado "O-02" Receptora Pendiente y "A-01" administrador ajeno a la organización
    Cuando "A-01" rechaza el expediente con motivo "Falta evidencia de logística certificada"
    Entonces "O-02" queda "Rechazada"
    Y se conserva decisión y evento "OrganizacionRechazada" con motivo, actor, instante UTC y estados anterior y nuevo en la misma transacción
    Y no se emite "OrganizacionVerificada"

  @RF-IAM-04 @RN-01 @ESC-IAM-28
  Escenario: Reenviar expediente rechazado sin autoaprobarlo
    Dado "O-02" Rechazada y "U-02" miembro activo autorizado a corregir su expediente
    Cuando "U-02" corrige las evidencias y solicita nueva revisión
    Entonces "O-02" vuelve a "Pendiente"
    Y no obtiene habilitación para reservar

  @RF-IAM-05 @RN-01 @ESC-IAM-29
  Escenario: Denegar publicación tras suspensión confirmada
    Dado "O-01" Donante cuya suspensión ya fue confirmada
    Y "U-01" conserva una sesión y membresía Donante activas
    Cuando DON solicita una nueva habilitación "PUBLICAR"
    Entonces IAM devuelve "DENEGADO" con motivo "ORGANIZACION_NO_VERIFICADA"

  @NFR-IAM-02 @RN-01 @ESC-IAM-30
  Escenario: Detectar un mes que incumple disponibilidad
    Dado un mes UTC de 30 días con 43200 sondas programadas y 217 fallas
    Cuando se calcula disponibilidad incluyendo sondas ausentes y mantenimiento
    Entonces el porcentaje es "99,497685 %" redondeado a 6 decimales
    Y el objetivo de al menos "99,5 %" no se cumple

  @RF-IAM-04 @RN-01 @ESC-IAM-31
  Escenario: Impedir aprobación sin constitución ESAL revisada
    Dado "O-02" Receptora Pendiente con objeto social y logística certificada revisados
    Y no existe evidencia revisada de constitución ESAL
    Cuando un administrador ajeno a "O-02" intenta aprobarla
    Entonces se informa "EVIDENCIA_INCOMPLETA"
    Y "O-02" permanece "Pendiente" sin evento "OrganizacionVerificada"

  @RF-IAM-04 @RN-01 @ESC-IAM-32
  Escenario: Impedir aprobación sin objeto social de distribución gratuita
    Dado "O-02" Receptora Pendiente con constitución ESAL y logística certificada revisadas
    Y no existe evidencia revisada del objeto social de distribución gratuita de alimentos
    Cuando un administrador ajeno a "O-02" intenta aprobarla
    Entonces se informa "EVIDENCIA_INCOMPLETA"
    Y "O-02" permanece "Pendiente" sin evento "OrganizacionVerificada"

  @RF-IAM-04 @RN-01 @RN-08 @ESC-IAM-33
  Escenario: Aprobar donante con identidad y representación revisadas
    Dado "O-03" Donante Pendiente y el administrador "A-01" ajeno a la organización
    Y el expediente contiene "E-ID-01" de identidad del establecimiento y "E-REP-01" de representación de "U-03", ambas aceptadas tras revisión con tipo, emisor y fecha
    Cuando "A-01" aprueba "O-03" con motivo "Identidad y representación comprobadas"
    Entonces "O-03" queda "Verificada" sin exigir condición ESAL
    Y la decisión referencia "E-ID-01", "E-REP-01" y "U-03"
    Y se conserva "OrganizacionVerificada" en la misma transacción sin documentos completos ni credenciales

  @RF-IAM-04 @RN-01 @ESC-IAM-34
  Escenario: Impedir aprobación de donante sin identidad revisada
    Dado "O-03" Donante Pendiente con representación revisada y sin evidencia aceptada de identidad del establecimiento
    Cuando un administrador ajeno intenta aprobar "O-03"
    Entonces se informa "EVIDENCIA_INCOMPLETA"
    Y "O-03" permanece "Pendiente" sin evento "OrganizacionVerificada"

  @RF-IAM-04 @RN-01 @ESC-IAM-35
  Escenario: Impedir aprobación de donante sin representación revisada
    Dado "O-03" Donante Pendiente con identidad revisada y sin evidencia aceptada de representación de "U-03"
    Cuando un administrador ajeno intenta aprobar "O-03" para "U-03"
    Entonces se informa "EVIDENCIA_INCOMPLETA"
    Y "O-03" permanece "Pendiente" sin evento "OrganizacionVerificada"

  @RF-IAM-01 @ESC-IAM-40
  Escenario: Asignar representación sin verificar la organización
    Dado una organización Donante Pendiente sin miembros y un usuario Activo "U-40"
    Y un administrador ajeno revisó y aceptó la identidad y la representación de "U-40"
    Cuando ese administrador asigna la representación con motivo y versión vigentes
    Entonces "U-40" tiene una membresía activa Donante en esa organización
    Y la organización continúa Pendiente sin permiso para publicar
    Y membresía y auditoría con actor y referencias se confirman en la misma transacción

  @RF-IAM-01 @ESC-IAM-41
  Escenario: Impedir una asignación de representación no controlada
    Dado una organización Pendiente y un usuario sin rol global de administrador
    Cuando ese usuario intenta asignarse la representación aunque declare evidencias
    Entonces se informa "administrador_requerido" sin crear membresía ni registro de alta

  @RF-IAM-01 @ESC-IAM-38
  Escenario: Inicializar una sola vez la administración local
    Dado una base sin administrador ni marcador de inicialización y la cuenta Activa "U-38" registrada
    Cuando el operador local habilita "U-38" con el comando administrativo
    Entonces "U-38" adquiere el rol global sin membresía de organización
    Y queda un marcador durable con su identificador y el instante UTC
    Y un segundo comando no habilita otro administrador aunque el primero se deshabilite

  @RF-IAM-01 @ESC-IAM-39
  Escenario: Dos candidatos compiten por la inicialización administrativa
    Dado una base sin administrador ni marcador y dos cuentas Activas registradas
    Cuando dos comandos locales intentan inicializar la administración concurrentemente
    Entonces una sola cuenta adquiere el rol global y se conserva un solo marcador
    Y el otro comando informa "administracion_ya_inicializada"

  @RF-IAM-06 @Posterior @ESC-IAM-36
  Escenario: Bloquear intentos después de cinco fallos
    Dado que RF-IAM-06 está habilitado y la pareja "donante@example.test" y "192.0.2.10" no tiene fallos previos
    Cuando esa pareja acumula cinco autenticaciones fallidas entre "2026-11-30T16:00:00Z" y "2026-11-30T16:04:00Z"
    Y vuelve a intentar a las "2026-11-30T16:05:00Z" con contraseña correcta
    Entonces el intento posterior devuelve 429 y no crea sesión
    Y el bloqueo termina a las "2026-11-30T16:19:00Z" sin extenderse por ese intento

  @RF-IAM-06 @Posterior @ESC-IAM-37
  Escenario: Permitir autenticación al terminar el bloqueo
    Dado que RF-IAM-06 está habilitado y una pareja quedó bloqueada a las "2026-11-30T16:04:00Z" por cinco fallos
    Cuando presenta credenciales correctas de un usuario Activo a las "2026-11-30T16:19:00Z"
    Entonces se permite evaluar las credenciales y se crea una sesión
    Y la sesión expira a las "2026-11-30T16:49:00Z"

  @RF-IAM-04 @RN-01 @ESC-IAM-42
  Escenario: Impedir revision propia por solicitante sin membresia
    Dado un administrador que solicito una organizacion Pendiente sin membresia
    Cuando intenta aceptar evidencia o decidir su propia solicitud
    Entonces se informa "conflicto_interes" sin modificar evidencia ni estado

  @RF-IAM-03 @ESC-IAM-43
  Escenario: Denegar accion organizacional a administrador sin contexto
    Dado un administrador global autenticado sin organizacion seleccionada
    Cuando intenta PUBLICAR o RESERVAR
    Entonces IAM devuelve DENEGADO por PERFIL_INCOMPATIBLE sin consultar un UUID vacio

  @RF-IAM-05 @RN-01 @ESC-IAM-44
  Escenario: Bloquear recogida por receptora suspendida
    Dado un donante Verificado con membresia activa y una receptora Suspendida
    Cuando IAM evalua REGISTRAR_RECOGIDA con el identificador de esa receptora desde RES
    Entonces devuelve DENEGADO por ORGANIZACION_NO_VERIFICADA sin modificar la reserva

  @RF-IAM-05 @RN-08 @ESC-IAM-45
  Escenario: Permitir solo cierre de recepcion ya recogida tras suspension
    Dado una receptora Suspendida con representante activo y una reserva ya recogida
    Cuando RES solicita CONFIRMAR_RECEPCION para su representante titular
    Entonces IAM devuelve PERMITIDO para esa accion
    Y RES conserva la responsabilidad de comprobar titularidad y estado recogido
    Y una nueva RESERVAR sigue DENEGADA

  @RF-IAM-03 @ESC-IAM-46
  Escenario: No confirmar recepcion con membresia inactiva
    Dado una receptora Suspendida y un usuario cuya membresia fue desactivada
    Cuando IAM evalua CONFIRMAR_RECEPCION para ese usuario
    Entonces devuelve DENEGADO por SIN_MEMBRESIA

  @RF-IAM-03 @ESC-IAM-47
  Escenario: No conceder recogida sin identificar la receptora
    Dado un donante Verificado con membresia activa
    Cuando se solicita REGISTRAR_RECOGIDA sin receptora_id
    Entonces IAM devuelve NO_DISPONIBLE sin conceder permiso

  @RF-IAM-03 @ESC-IAM-48
  Escenario: Mostrar acceso administrativo solo con permiso consultado al servidor
    Dado una sesión vigente de una cuenta sin administración global
    Cuando consulta GET /iam/sesiones/actual indicando un perfil administrativo falso
    Entonces la respuesta informa administradorGlobal falso y no contiene credenciales
    Y la interfaz no muestra entradas administrativas para esa cuenta
    Y elegir revisión antes de ingresar no le permite abrir el panel

  @RF-IAM-02 @ESC-IAM-49
  Escenario: La lectura de permisos requiere una sesión vigente
    Dado una sesión que fue revocada
    Cuando consulta GET /iam/sesiones/actual con ese token
    Entonces recibe 401 y no se presuponen permisos en la interfaz

  @RF-IAM-03 @ESC-IAM-50
  Escenario: Listar solamente las organizaciones que el usuario representa
    Dado un usuario con dos membresías activas de rol compatible
    Y existen organizaciones ajenas y membresías inactivas o de rol incompatible
    Cuando consulta sus organizaciones con una sesión vigente
    Entonces recibe solo las dos organizaciones propias con nombre, perfil y estado
    Y ser administrador global no agrega organizaciones sin membresía a esa lista

  @RF-IAM-03 @ESC-IAM-51
  Escenario: Elegir una organización sin escribir su identificador
    Dado una lista de organizaciones propias consultada al servidor
    Cuando el usuario elige una tarjeta o hay una sola al iniciar sesión
    Entonces se revalida el detalle de la organización antes de abrir su espacio
    Y Cambiar organización permite volver al selector sin forzar una entrada automática
    Y una lista vacía ofrece registrar sin conceder representación

  @RF-IAM-04 @ESC-IAM-52
  Escenario: Seguir una solicitud propia sin escribir su código
    Dado una solicitud creada por un usuario sin membresía en la organización
    Cuando abre Mis solicitudes con una sesión vigente
    Entonces ve una tarjeta con nombre, participación y estado actual
    Y al elegir la tarjeta consulta sus datos y el motivo de la última decisión
    Y no se le concede representación ni acceso operativo

  @RF-IAM-03 @ESC-IAM-53
  Escenario: No revelar solicitudes de otra cuenta
    Dado una solicitud cuyo autor es otro usuario
    Cuando una cuenta ordinaria o administradora usa las rutas de solicitudes propias
    Entonces no aparece en su listado y el detalle devuelve 404
    Y la consulta administrativa existente conserva sus reglas separadas

  @RF-IAM-04 @RN-08 @ESC-IAM-54
  Escenario: Administrador abre solicitudes desde su bandeja
    Dado un administrador global activo y una solicitud de otra cuenta
    Cuando consulta la bandeja administrativa autenticada
    Entonces ve nombre, participación y estado en páginas de hasta 50 registros
    Y puede abrir el expediente con los permisos de revisión existentes
    Pero una cuenta común recibe 403 y una sesión ausente o revocada recibe 401
  @RF-IAM-04 @RN-08 @ESC-IAM-55
  Escenario: Revisar una bandeja extensa sin cargar todas las solicitudes
    Dado un administrador activo y 1001 solicitudes con fechas de creación registradas
    Cuando busca por nombre y filtra un estado y un orden de fecha
    Entonces el servidor aplica los filtros antes de devolver hasta 50 resultados por página y el total
    Y la búsqueda trata los caracteres especiales como texto literal
    Y las solicitudes sin fecha registrada aparecen al final sin inventar su fecha

  @RF-IAM-02 @ESC-IAM-56
  Escenario: Ingreso único y acciones desde el perfil
    Dado un usuario que se autentica por el formulario común
    Cuando IAM confirma su identidad y permisos
    Entonces la interfaz abre el espacio correspondiente sin pedir escoger un tipo de acceso
    Y las acciones de cambiar organización y cerrar sesión se abren desde el perfil
    Y el menú se cierra al elegir una acción, pulsar Escape o hacer clic fuera
  @RF-IAM-03 @RN-08 @ESC-IAM-57
  Escenario: Presentar solo operaciones del rol y estado activos
    Dado un usuario autenticado con organización activa
    Cuando la organización está Pendiente o Rechazada
    Entonces no se montan publicaciones ni reservas nuevas
    Y si está Suspendida conserva cierres autorizados y trazabilidad, y el donante puede consultar lotes y avisos
    Y cambiar organización se ofrece con varias asignadas o para volver al selector desde una cuenta administradora

  @RF-IAM-04 @RN-08 @ESC-IAM-58
  Escenario: Verificar una solicitud sin simular documentos adjuntos
    Dado un administrador y una solicitud que no captura archivos
    Cuando abre su expediente administrativo
    Entonces ve los datos enviados separados de las validaciones externas registradas
    Y una nota no sustituye las evidencias obligatorias para aprobar
    Y el conflicto de interés se obtiene del dominio y bloquea validar, asignar y decidir
    Y las escrituras conservan sus contratos, versiones y reglas existentes

  @RF-IAM-01 @ESC-IAM-59
  Escenario: Guiar una cuenta sin organización asignada
    Dado un usuario autenticado sin membresías activas
    Cuando se completa el listado de organizaciones propias
    Entonces aterriza en Mis solicitudes y puede registrar organización sin adjuntar archivos
    Y una elección manual de registro no se sustituye al terminar la carga automática
