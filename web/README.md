# SPA compartida — IAM y conexión de contextos

React 18 + TypeScript 5.9 + Vite, sobre la API FastAPI existente. No hay un backend web adicional. Se preserva el componente de Reservas que Jose ya integró.

## Arranque local

Desde la raíz: copiar `.env.example` a `.env`, mantener `AUTENTICACION=iam` y ejecutar `docker compose up --build`. Abrir **http://localhost:8080** (o `WEB_PUERTO`). nginx sirve la SPA y reenvía `/api/...` a `api:8000/...`; el navegador no necesita CORS ni conocer otra URL de backend. `/salud-web` comprueba el servidor web; `/api/salud/lista` comprueba preparación de la API.

No poner claves Gemini, contraseñas de BD ni IAM_JWT_KEY en variables VITE ni en archivos frontend. La clave IAM pertenece exclusivamente al contenedor API. El valor vacío conserva la clave efímera de desarrollo; si se requiere continuidad entre reinicios, inyectar una clave privada de al menos 32 bytes.

Para desarrollo sin construir el servicio web: API en `127.0.0.1:8000` con autenticación real; desde `web/`, `npm ci` y `npm run dev`. Vite reenvía `/api` a esa API. Requisitos: Node LTS 24 y npm. `npm run build` verifica tipos y produce `dist/`; `npm test` ejecuta las pruebas frontend.

## Acceso y aprovisionamiento

1. Registrar cuenta desde la web. La confirmación muestra su identificador para la gestión de representación. Registrarse no otorga rol administrativo ni membresía.
2. Una cuenta autenticada puede solicitar una organización sin adjuntar archivos. Su estado queda en Mis solicitudes; no necesita introducir el identificador para consultarlo.
3. Para el **primer administrador**, usar el procedimiento IAM existente, fuera de HTTP: `docker compose exec api python -m rescate.identity_access.adapters.bootstrap --correo correo-de-la-cuenta`. Requiere una cuenta registrada y solo funciona una vez por base. No promueve automáticamente cuentas demo ni sustituye la revisión del equipo.
4. Ingresar por el único formulario: el permiso confirmado por IAM abre directamente la revisión administrativa cuando corresponde. La bandeja es una lista con búsqueda por nombre, filtros de estado y orden por fecha. Revisar abre el expediente para gestionar evidencias, representación y decisión. Incluye total de coincidencias, páginas de 50 y recorrido anterior/siguiente entre los expedientes de la página. La consulta por código queda como opción secundaria. No existe aprobación de administradores desde la web: aquí se verifican organizaciones. La API aplica los criterios y rechaza conflicto de interés.
5. Antes de verificar la organización, preparar identidad y representación aceptadas para el usuario que actuará por ella. «Asignar representante» envía las dos evidencias y el usuario, sin permitir editar roles desde el formulario. IAM valida vínculo, versión y autorización.
6. Al ingresar, la web consulta **Mis organizaciones**: tarjetas con nombre, participación y estado, únicamente para membresías activas de rol compatible. Con una sola se revalida su detalle y se entra automáticamente; con varias se elige una. Sin membresías se ofrece registrar o pedir representación. Cambiar organización se ofrece con varias organizaciones o para volver al selector desde una cuenta administradora. El administrador entra por Mis organizaciones y vuelve a Revisión administrativa desde el menú del selector. El UUID queda en una opción secundaria, no es necesario copiarlo para el recorrido habitual. El perfil visible se deriva del servidor, no de un selector de roles.

La API ofrece **`GET /iam/organizaciones/propias`**, autenticado, sin caché y sin aceptar un usuario o rol del navegador como criterio. Solo devuelve id, nombre, perfil y estado de las organizaciones con membresía activa y compatible. La bandeja administrativa es una lectura separada: **`GET /iam/revision/solicitudes?pagina=0`**, exclusiva de administración global activa, sin caché y con páginas de 50 resúmenes. Admite busqueda literal por nombre, estado y orden (recientes/antiguas); devuelve total y fechaSolicitud derivada del movimiento de creación, o null si no existe. Los filtros se aplican antes de paginar. Para distinguir la administración, **`GET /iam/sesiones/actual`** devuelve el usuario actual, su nombre y `administradorGlobal`, también sin caché. La SPA solo muestra entradas administrativas cuando el servidor confirma el permiso. El formulario de ingreso no pide elegir roles ni modalidad administrativa: las opciones se activan desde la identidad verificada. Cada operación vuelve a autorizarse en el servidor. Desplegar API y web juntas: ante lectura ausente o inválida no se presuponen permisos. El alta demo existente se realiza con `scripts/semilla.py`, no con cuentas ocultas en la SPA.

**Mis solicitudes:** después de registrar una organización se muestran tarjetas con nombre, participación y estado, sin pedir códigos. `GET /iam/solicitudes/propias` lista únicamente las creadas por la persona autenticada; al pulsar Ver detalles, `GET /iam/solicitudes/propias/{id}` devuelve los datos presentados y el último motivo de decisión. Ambas lecturas son autenticadas y sin caché. No se muestran documentos internos ni datos de revisores. Una solicitud ajena devuelve 404, incluso si se conoce su UUID. El seguimiento no asigna representación: la consulta operativa de la organización conserva sus permisos anteriores. El código queda opcionalmente disponible para compartirlo con la revisión administrativa.

**Una sesión, varias representaciones:** el modelo admite que un usuario represente más de una organización. Se trabaja con una sola organización activa por contexto; cambiarla desmonta y limpia los paneles, y las peticiones usan su `X-Organizacion-Id`. Conocer un UUID no habilita una operación: se validan membresía, perfil y estado. No se limita a una organización por cuenta ni se modifica esa política desde la interfaz.

## Experiencia de trabajo y controles funcionales

- Barra lateral contextual y cabecera adaptan la composición del prototipo exportado, sin su almacén ficticio, cambios de perfil simulados ni códigos de recogida calculados.
- Sin organizaciones asignadas se abre Mis solicitudes; con una se entra directamente y con varias se elige. El borrador permanece en memoria al alternar opciones. El tipo de identificación es una lista con alternativa Otro.
- Mi organización muestra los datos del contexto ya consultado y prellena su código: no exige volver a pegarlo para verlos. Los UUID públicos se pueden copiar; no se copian tokens ni contraseñas.
- La revisión administrativa separa datos de la solicitud y verificaciones externas. No pide archivos al solicitante ni muestra adjuntos vacíos. Las validaciones se registran bajo demanda, la asignación prellena al solicitante y Aprobar/Rechazar exigen justificación. Los conflictos y requisitos pendientes bloquean acciones; el servidor conserva su autorización.
- Los errores conocidos se traducen a instrucciones concretas sin presentar mensajes arbitrarios del servidor. Un 403 no cierra la sesión ni confirma una operación rechazada.
- Los módulos DON/RES/CUM conservan sus contratos. Elegir un lote abre la reserva y Ver expediente abre CUM; navegar dentro del contexto no desmonta borradores. Cerrar sesión o cambiar de organización sí los limpia.

Experiencia por rol y límites del piloto: [Diseño de producto](../docs/specs/identity-access/ux-producto.md). Matriz y alcance verificados: [UX y acciones IAM](../docs/specs/identity-access/ux-flujos.md). No se declara que todo el producto esté probado por una captura ni que exista una bandeja/listado no implementado.

## Integración para Kelly, Jose y David

- `src/App.tsx` es la composición de pantallas; `src/iam/sesion.tsx` exporta `useSesion()` y `SesionTrabajo` (`token`, `expiraEn`, `organizacion`, `perfil`). Consumirlo solo dentro de `ProveedorSesion`, después de elegir contexto.
- Donante/receptora reciben el identificador consultado. La vista administrativa usa organización vacía; no convertir ese valor a UUID ni interpretarlo como permiso sobre recursos. El backend es siempre la autoridad.
- Solicitudes de los módulos: URL relativa `/api/...`, cabeceras `Authorization: Bearer ...` y `X-Organizacion-Id` cuando la operación exige representación. No usar las cabeceras fake ni persistir token o códigos.
- Reservas ya está montado con sus propiedades originales. DON puede pasarle `lote` al seleccionar catálogo y usar `alCambiar` para actualizar saldos. Para confirmar la recepción, la aplicación usa el [aviso v1](src/reservas/aviso.ts) de RN-12. La receptora debe aceptarlo en cada reserva. El texto solo está en la web. La API valida la versión y el evento registra esa versión, quién aceptó y cuándo, sin guardar una copia del texto. Para cambiar el contenido, conservar el historial en Git y actualizar la versión junto con la política de la API en `src/rescate/reservations_logistics/composicion.py` y las pruebas. Nunca reutilizar una versión para un contenido distinto.
- DON y CUM pueden añadir sus componentes y tipos en sus carpetas dentro de `src/`. Coordinar el cambio de menú/composición en App para evitar conflictos; no crear otra sesión, SPA ni otro servicio backend.
- Al cambiar organización o cerrar sesión se desmontan las vistas. Token solo en memoria; recargar exige ingresar de nuevo. IAM limpia la sesión visible al recibir 401 en su cliente; RES emite el mismo evento al recibir 401 en consultas o acciones. Un 403 conserva la sesión.
- Tipos IAM: `npm run generar:iam`, desde el OpenAPI versionado. Tipos RES: `npm run generar:res`. Tipos CUM: `npm run generar:cum`. CI verifica los tres contratos. Regenerar tipos no modifica el contrato del servidor.

## Cumplimiento y trazabilidad (CUM)

`src/cumplimiento/Cumplimiento.tsx` se monta debajo de la vista de cada perfil y usa las tres rutas del contrato de CUM, sin endpoints nuevos:

- **Expediente de auditoría** (`GET /api/auditoria/expedientes/{id}`): historial encadenado de una donación, lote o reserva, con el estado de integridad de la cadena. El administrador ve todo; donante y receptora, solo los registros en los que participa su organización. Si no participa, la API responde 404 sin revelar si el identificador existe.
- **Prevalidación** (`POST /api/prevalidaciones`, `GET /api/prevalidaciones/{id}`): el donante la solicita con los datos del lote y, opcionalmente, la foto de la etiqueta (JPEG, PNG o WebP, máximo 5 MB); el dueño o un administrador la consultan por identificador. El resultado es consultivo: muestra modo (IA o Reglas), hallazgos con su regla y fuente normativa, y nunca aprueba ni rechaza (RN-12). Sin clave de Gemini responde en modo Reglas.

El identificador se escribe a mano porque CUM no expone listados. Para integrarlo en la publicación de DON: `Prevalidacion` acepta `lote` (prellenar el formulario) y `alPrevalidar` (recibir el resultado), y `ResultadoPrevalidacion` solo presenta una respuesta ya obtenida. `Cumplimiento` reenvía `lote` a la prevalidación y acepta `expediente` (un identificador de donación, lote o reserva) para abrir su historial sin que el usuario lo copie: sirve para un botón «Ver expediente» en las tarjetas de DON y RES. Las categorías y unidades del formulario son las provisionales de CUM hasta que DON exponga su catálogo.

## Validación y alcance

Las pruebas de UI usan HTTP simulado y verifican credenciales, errores, timeout, sesión, limpieza de contexto y decisiones con control de versión. No se presentan como pruebas de seguridad de V1 contra una API desplegada. La pantalla de acceso se comprobó en navegador local. El recorrido real API/PostgreSQL y los vectores HTTP tienen su propia evidencia; V1 y demo completa siguen en el plan E3 de Yeiner.

Este incremento desbloquea la integración de vistas. El catálogo/publicación DON y el aviso de recepción se conectan con sus dueños; no se anuncian como pantallas terminadas por la existencia del esqueleto.

## Rediseño por rol y verificación administrativa

La guía actual de experiencia está en [ux-producto.md](../docs/specs/identity-access/ux-producto.md). La barra lateral contiene hasta cuatro destinos principales por rol; cuenta sin organización aterriza en Mis solicitudes. Pendiente/Rechazada no montan nuevas operaciones; Suspendida conserva los cierres autorizados. Los tipos de categoría se muestran con los nombres reales del piloto, enviando sus códigos originales.

`GET /iam/revision/solicitudes/{id}` devuelve una proyección administrativa de solo lectura con datos de la organización, nombre/ID del solicitante, conflicto de interés del dominio y existencia de representación activa. No cambia ninguna escritura ni concede representación. El nuevo componente VerificacionSolicitud separa los datos enviados del registro de comprobaciones externas; no muestra adjuntos vacíos, no genera respaldos y no permite sustituirlos por una nota.

La prevalidación sigue disponible dentro de Publicar donación. Administradores y donantes verificados también pueden abrir Prevalidación de lotes desde el menú de cuenta. Un donante suspendido conserva Mis lotes y los avisos sin formulario de publicación. La sección de Trazabilidad muestra el historial sin mezclar el formulario genérico de prevalidación. Los lotes propios ofrecen Ver trazabilidad; las reservas conservan Ver expediente. El código de recogida permanece disponible solo en su creación; se destaca junto al identificador correspondiente, sin persistirlo ni recuperar hashes.