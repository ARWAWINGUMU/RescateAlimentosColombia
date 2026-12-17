# Requisitos de Identidad y acceso — IAM

Responsable: Yeiner · Revisor: Kelly · Fecha: 2026-11-30 · Estado: propuesta para revisión.
Base: [dominio](./domain.md), [reglas del proyecto](../../plan/propuesta.md) y [plan E1](../../plan/plan-entrega-1.md).

Los criterios siguientes son especificaciones, no pruebas ejecutadas. Documentos aceptados, autoridad certificadora y vigencia siguen por verificar según el dominio. Para donantes se concreta el mínimo MVP de identidad y representación revisadas por administrador, propuesto por Kelly. Los ejemplos usan expedientes sintéticos con resultados documentales conocidos; no resuelven esas políticas. Los criterios administrativos nuevos son propuestas de IAM sujetas a revisión.

## RF-IAM-01 — Registrar usuarios y solicitar una organización

**Enunciado:** registrar usuario con correo, nombre y credencial; usuario autenticado solicita organización con nombre, identificación, municipio, contacto y perfil Donante o Receptora. El registro crea estado Pendiente; no verifica ni otorga rol Administrador. Un ID ajeno nunca permite crear una membresía por autorregistro. En el MVP las membresías que habilitan representación se asignan por procedimiento administrativo controlado pendiente de acuerdo, no por declarar conocer la identificación.
**Justificación:** evitar suplantación y separar identidad de habilitación (I-IAM-01, 02, 07).
**Reglas:** RN-01.
**Prioridad:** MVP.
**Criterios:** ESC-IAM-01 (alta pendiente), ESC-IAM-02 (correo duplicado concurrente), ESC-IAM-03 (escalamiento), ESC-IAM-04 (organización ajena).
Ampliación E2 propuesta para revisión de Kelly: ESC-IAM-38/39 cubren la inicialización administrativa local de una cuenta Activa ya registrada, una sola vez por base de datos. El marcador durable evita reutilizar el mecanismo aun si después se deshabilita al administrador. No hay endpoint público ni promoción por autorregistro. Detalle: [administración inicial](../../../specs/001-identity-access/administracion-inicial.md).
ESC-IAM-40/41 concretan la asignación controlada inicial: administrador activo ajeno asigna usuario Activo con identidad y representación aceptadas del usuario exacto, motivo y versión. Rol derivado del perfil de organización; sin autoasignación, duplicados ni verificación automática. Auditoría local durable en la misma transacción. Es propuesta IAM autorizada para implementar y revisar, no política jurídica ratificada ni gestión ampliada/reactivación de membresías.
Correo: eliminar espacios exteriores y comparar sin distinción de mayúsculas como política de producto propuesta; rechazar duplicado sin sobrescribir la cuenta. El correo normalizado es único incluso bajo concurrencia. Los tipos de identificación y su normalización quedan pendientes; una identificación ya registrada no crea otra organización ni concede acceso.

## RF-IAM-02 — Autenticar, expirar y cerrar sesiones

**Enunciado:** una credencial válida de usuario Activo crea sesión con expiración absoluta de 30 minutos desde su emisión; cierre de sesión revoca esa sesión inmediatamente. Cada operación protegida comprueba expiración, revocación y estado actual del usuario. Correo inexistente o contraseña incorrecta devuelve 401 y el mismo mensaje “Credenciales inválidas”, sin sesión.
**Justificación:** limitar sesiones y no revelar existencia de cuentas en errores de acceso; especificación de seguridad propuesta, no norma legal.
**Reglas:** no aplica.
**Prioridad:** MVP.
**Criterios:** ESC-IAM-05 (inicio), ESC-IAM-06 (error uniforme), ESC-IAM-07 (límite exacto), ESC-IAM-08 (revocación), ESC-IAM-09 (usuario deshabilitado).
Instantes UTC: sesión válida solo si ahora < expiraEn. No usar contraseñas legibles en persistencia, eventos, logs ni respuestas; almacenamiento mediante hash no reversible con sal y biblioteca mantenida, parámetros a definir y medir en E2. Recuperación de contraseña y autenticación multifactor quedan fuera de esta especificación MVP. La sesión no se renueva automáticamente: al cumplirse 30 minutos, incluso llenando un formulario, se requiere nueva autenticación. Esta es una decisión consciente del MVP; no se garantiza recuperar el formulario. Control de intentos de acceso: RF-IAM-06, Posterior.

## RF-IAM-03 — Autorizar acciones por usuario y organización

**Enunciado:** las consultas de expediente y decisiones de publicación/reserva evalúan usuario, membresía activa, rol/perfil y organización titular. PUBLICAR exige Donante Verificada; RESERVAR exige Receptora Verificada. Una membresía de otra organización, inactiva o de perfil incompatible no habilita. Administrador de plataforma puede revisar expedientes según su rol global, sin fingir membresía.
**Justificación:** aplicar RN-01 sin confundir autenticación con autorización (I-IAM-02, 03, 09).
**Reglas:** RN-01.
**Prioridad:** MVP.
**Criterios:** ESC-IAM-10 (consulta cruzada), ESC-IAM-11 (publicación permitida), ESC-IAM-12 (donante pendiente), ESC-IAM-13 (reserva permitida), ESC-IAM-14 (membresía inactiva), ESC-IAM-15 (perfil incompatible).
Decisiones de los puertos: PERMITIDO o DENEGADO con códigos del dominio; NO_DISPONIBLE ante evaluación imposible. Identidad y estado de usuario proceden de sesión validada, nunca de un usuarioId libre enviado por el cliente. El consumidor no modifica inventario por una consulta; las condiciones de lote siguen en DON/RES.

## RF-IAM-04 — Revisar la verificación de organizaciones

**Enunciado:** solo Administrador revisa una organización Pendiente y registra aprobación o rechazo con motivo no vacío, referencias de evidencia, actor e instante. Para Receptora deben constar revisados los tres criterios de RN-01: ESAL constituida, objeto social de distribución gratuita y logística certificada. La falta de alguno impide aprobar. Para Donante, el mínimo MVP es evidencia de identidad del establecimiento y evidencia de representación del usuario, ambas aceptadas por un administrador ajeno. La decisión referencia las dos evidencias con tipo, emisor, fecha y usuario representado; si falta o no se acepta cualquiera, la aprobación devuelve EVIDENCIA_INCOMPLETA y no cambia estado. Documentos específicos admitidos siguen por acordar. No se exige condición ESAL por analogía.
**Justificación:** revisión humana y separación por perfil (I-IAM-04, 05, 06, 10).
**Reglas:** RN-01; RN-08.
**Prioridad:** MVP.
**Criterios:** ESC-IAM-16 (receptora aprobada), ESC-IAM-17 (logística faltante), ESC-IAM-18 (no administrador), ESC-IAM-19 (conflicto de interés), ESC-IAM-27 (rechazo), ESC-IAM-28 (corrección y reenvío), ESC-IAM-31 (ESAL faltante), ESC-IAM-32 (objeto social faltante), ESC-IAM-33 (donante aprobado), ESC-IAM-34 (identidad de donante faltante), ESC-IAM-35 (representación de donante faltante).
Un administrador miembro de la organización no aprueba su propia organización (propuesta de separación de funciones). Rechazar decisión no autorizada no cambia estado ni crea evento de verificación. Aprobación/rechazo se conserva con el hecho auditable en la misma transacción; aprobación emite OrganizacionVerificada y rechazo emite OrganizacionRechazada, con el esquema de §7 del dominio. No hay aprobación automática por IA ni por subir archivos. Rechazada admite corrección y reenvío a Pendiente, sin habilitación automática.

## RF-IAM-05 — Suspender y exponer la habilitación vigente

**Enunciado:** Administrador suspende organización Verificada con motivo no vacío. Tras confirmarse la suspensión, toda nueva evaluación PUBLICAR/RESERVAR devuelve DENEGADO por ORGANIZACION_NO_VERIFICADA aun con sesión anterior. Una consulta IAM fallida devuelve NO_DISPONIBLE, nunca PERMITIDO.
**Justificación:** evitar usar permisos antiguos y conservar la auditoría (I-IAM-06, 08, 09).
**Reglas:** RN-01; RN-08.
**Prioridad:** MVP.
**Criterios:** ESC-IAM-20 (suspensión), ESC-IAM-21 (consulta sin persistencia), ESC-IAM-22 (fallo al registrar evento), ESC-IAM-29 (publicación tras suspensión).
OrganizacionVerificada, OrganizacionRechazada y OrganizacionSuspendida llevan los campos propuestos en el dominio; ningún secreto ni documento completo. Estado y registro durable del evento cambian juntos; si falla uno, se revierte todo. La entrega a CUM puede reintentarse conservando el idEvento. No afirmar entrega exactamente una vez. Acuerdo E3 con RES: no se cancelan reservas desde IAM; la recogida autorizada antes de suspensión puede terminar, las nuevas operaciones se bloquean y se permite cerrar recepción ya recogida por su titular activo. No se afirma serialización global; ver acuerdo-suspension-res-e3.md.

## RF-IAM-06 — Limitar intentos fallidos de autenticación

**Enunciado:** como objetivo Posterior, por pareja (identificador normalizado, dirección de origen), cinco fallos en una ventana móvil de 15 minutos activan un bloqueo temporal de 15 minutos desde el quinto fallo. El quinto intento devuelve el error genérico de credenciales; los siguientes, hasta terminar el bloqueo, devuelven 429 y no crean sesión, incluso con contraseña correcta. Los intentos durante el bloqueo no prolongan su duración. Se aplica también a identificadores inexistentes, sin revelar su existencia.
**Justificación:** registrar el riesgo de fuerza bruta identificado por David sin afirmar una protección aún implementada. No constituye defensa integral contra ataques distribuidos.
**Reglas:** no aplica.
**Prioridad:** Posterior.
**Criterios:** ESC-IAM-36 (bloqueo), ESC-IAM-37 (fin exacto).
Este control técnico utiliza marcas temporales y una clave de conteo, sin registrar contraseñas. Tras expirar el bloqueo se descarta ese episodio de fallos y se permite reevaluar credenciales. Una autenticación correcta anterior al quinto fallo reinicia el conteo de esa pareja. Renovación de sesión no está incluida en este requisito.

## NFR-IAM-01 — Rendimiento de acceso y autorización

**Enunciado:** objetivo de consultas autorizadas de habilitación a 20 solicitudes/s durante 10 min: P95 ≤ 100 ms, P99 ≤ 200 ms. Inicio de sesión, en prueba separada a 2 solicitudes/s durante 10 min: P95 ≤ 500 ms, P99 ≤ 1000 ms. En cada prueba completar ≥ 99,5 % de solicitudes con respuesta esperada en hasta 2 s; respuestas tardías (más de 2 s), ausentes o 5xx cuentan como fallo.
**Justificación:** dar presupuesto a IAM dentro de la reserva completa de RES, sin confundir usuarios del piloto con RPS. Son metas propuestas sujetas a acuerdo de integración, no resultados medidos.
**Reglas:** no aplica.
**Prioridad:** MVP.
**Criterios:** ESC-IAM-23 (habilitación), ESC-IAM-24 (inicio de sesión).
Entorno propuesto alineado con DON/RES: Docker Compose, API FastAPI limitada a 2 vCPU/2 GiB y PostgreSQL a 2 vCPU/2 GiB, mismo host y sin cargas competidoras; cliente de carga externo a esas cuotas. Calentamiento 60 s; 1000 usuarios y 100 organizaciones sintéticas con membresías activas; sin proveedor externo. Registrar versiones, hardware anfitrión, latencia y tamaño de datos. Pruebas separadas, tasa de llegada constante y sin limitarse a concurrencia fija: 12000 consultas y 1200 inicios después del calentamiento. Consultas repartidas entre organizaciones verificadas; autenticación usa credenciales correctas. Medir desde cliente HTTP completo, sin incluir calentamiento. Calcular percentiles por rango más próximo sobre respuestas recibidas; informar además todas las ausencias y fallos para que no se oculten tras los percentiles. Esta meta no incluye registro ni revisión documental, y no es el presupuesto del flujo completo de reserva.

## NFR-IAM-02 — Disponibilidad y recuperación de persistencia

**Enunciado:** disponibilidad mensual de consulta de habilitación ≥ 99,5 %, con sonda autenticada cada minuto. Ante pérdida de PostgreSQL, retornar HTTP 503/NO_DISPONIBLE en ≤ 2 s, sin conceder permisos por defecto; restablecer respuestas correctas en ≤ 60 s desde que la BD vuelva a aceptar consultas.
**Justificación:** una falla técnica no puede transformarse en autorización; distinguir disponibilidad de autorización denegada.
**Reglas:** RN-01.
**Prioridad:** MVP.
**Criterios:** ESC-IAM-25 (mes de sondas), ESC-IAM-26 (caída y recuperación), ESC-IAM-30 (mes por debajo del objetivo).
Entorno de recuperación: el mismo de NFR-IAM-01, fallos inyectados con cuentas sintéticas; la verificación de recuperación no debe mutar inventario ni expedientes. En operación: sonda de usuario activo, membresía activa y organización verificada que obtiene una nueva sesión mediante autenticación antes de expirar; PERMITIDO correcto y ≤ 2 s cuenta como éxito. Sondas ausentes, 5xx, decisión incorrecta o duración > 2 s cuentan como falla; sin excluir mantenimiento. Denominador: todas las sondas programadas del mes UTC. Un mes de 30 días contiene 43200 sondas y permite como máximo 216 fallas. Error de sesión también cuenta como falla. Tras restaurar BD, sondear cada segundo hasta primera respuesta correcta dentro del plazo y verificar continuidad durante 60 s. Las transacciones interrumpidas no dejan estado/evento parcialmente persistidos (RF-IAM-05).

## Límites y seguimiento

Contrato IAM–RES (propuesta E2 actualizada por acuerdo E3 2026-12-14): RF-IAM-05 cubre ESC-IAM-44 (recogida bloqueada por receptora suspendida) y ESC-IAM-45 (representante activo cierra recepción ya recogida aun Suspendida). RF-IAM-03 cubre ESC-IAM-46 (membresía inactiva sigue denegada) y ESC-IAM-47 (sin receptora_id no se autoriza recogida). RES sigue validando titularidad y estado; no se amplía permiso de nueva reserva ni se cancela desde IAM. El puerto recibe receptora_id de la reserva de RES; la llamada del consumidor RES está integrada y el punto de corte de la recogida es su autorización previa, según acuerdo-suspension-res-e3.md.

Actualización de revisión (2026-12-08): RF-IAM-04/ESC-IAM-42 conserva solicitanteId y trata al solicitante como interesado aunque no tenga membresía; no puede revisar evidencia ni decidir su expediente. RF-IAM-03/ESC-IAM-43 deniega PUBLICAR/RESERVAR a administrador global sin organización antes de consultar una columna UUID. RF-IAM-01/02 limitan la contraseña HTTP a 1024 caracteres antes del hash; es un límite de entrada, no política de fortaleza ni requisito legal.

Incremento UX (2026-12-17): RF-IAM-04/ESC-IAM-52 permite al solicitante autenticado listar sus solicitudes y abrir su estado, datos presentados y último motivo de decisión, sin membresía. RF-IAM-03/ESC-IAM-53 restringe estas lecturas por solicitanteId: una solicitud ajena y una inexistente responden 404, sin ampliación por administración global. Las respuestas no se almacenan en caché ni incluyen evidencias o datos internos de revisores. No se conceden representación, autorización operativa ni potestad de decisión; la consulta operativa anterior conserva sus permisos.

- Diseño completo de política documental, altas de membresía, cambios sensibles, snapshots y límites de serialización: [seguimiento del dominio](./domain.md).
- BDD en [scenarios.feature](./scenarios.feature), trazabilidad en [traceability.csv](./traceability.csv).
- Las etiquetas RN se usan solo cuando la regla global aplica. NFR y autenticación no reciben una RN inventada para satisfacer un formato.

## Incremento de visibilidad administrativa (RF-IAM-02/03)

`GET /iam/sesiones/actual` permite consultar exclusivamente `usuarioId`, `nombre`
y `administradorGlobal` de la sesión Bearer vigente, sin credenciales y sin caché.
ESC-IAM-48/49 concretan la lectura y el rechazo de sesión revocada. La SPA debe
usar ese permiso para mostrar entradas administrativas, no un correo ni una
elección de vista. No se modifican bootstrap, membresías o decisiones; la API
conserva la autorización vigente de cada operación.

## Mis organizaciones (RF-IAM-03)

ESC-IAM-50/51 añaden la lectura autenticada de organizaciones con membresía
activa y rol compatible, en `GET /iam/organizaciones/propias`. Devuelve solo id,
nombre, perfil y estado. Administración global no amplía la lista propia. La
selección reconsulta el detalle; sin permisos vigentes no abre el contexto.
La lista no crea representación ni equivale a una bandeja administrativa.

Incremento administrativo (2026-12-17): RF-IAM-04/ESC-IAM-54 añade una bandeja de solo lectura, paginada a 50, para administración global activa. El acceso se verifica en cada petición y no depende del modo de ingreso elegido en la SPA. La selección abre la consulta administrativa existente; no modifica los requisitos de evidencia, representación, versión o conflicto de interés. Una cuenta común recibe 403; las sesiones ausentes o revocadas, 401.
Incremento UX de revisión extensa (2026-12-17): RF-IAM-04/ESC-IAM-55 incorpora búsqueda literal por nombre, filtros de estado, total de coincidencias y orden reciente/antiguo por SolicitudCreada, antes de paginar. Las fechas ausentes se muestran explícitamente y se ordenan al final. RF-IAM-02/ESC-IAM-56 unifica el ingreso según la identidad confirmada por IAM y agrupa las acciones existentes en el desplegable del perfil, con navegación por teclado y cierre por Escape/clic fuera. No se modifican permisos, decisiones ni duración de sesión.
Incremento de producto (2026-12-17): RF-IAM-03/ESC-IAM-57 restringe la presentación por rol y estado sin sustituir autorización del servidor. RF-IAM-04/ESC-IAM-58 separa datos enviados y comprobaciones administrativas externas, sin adjuntos ficticios ni aprobación por una nota sola. El GET administrativo de expediente proyecta únicamente datos existentes (solicitante y conflicto de interés del dominio) y no cambia reglas de escritura. RF-IAM-01/ESC-IAM-59 dirige cuentas sin membresía a Mis solicitudes sin interrumpir una elección manual durante la carga.