# SPA compartida — IAM y conexión de contextos

React 18 + TypeScript 5.9 + Vite, sobre la API FastAPI existente. No hay un backend web adicional. Se preserva el componente de Reservas que Jose ya integró.

## Arranque local

Desde la raíz: copiar `.env.example` a `.env`, mantener `AUTENTICACION=iam` y ejecutar `docker compose up --build`. Abrir **http://localhost:8080** (o `WEB_PUERTO`). nginx sirve la SPA y reenvía `/api/...` a `api:8000/...`; el navegador no necesita CORS ni conocer otra URL de backend. `/salud-web` comprueba el servidor web; `/api/salud/lista` comprueba preparación de la API.

No poner claves Gemini, contraseñas de BD ni IAM_JWT_KEY en variables VITE ni en archivos frontend. La clave IAM pertenece exclusivamente al contenedor API. El valor vacío conserva la clave efímera de desarrollo; si se requiere continuidad entre reinicios, inyectar una clave privada de al menos 32 bytes.

Para desarrollo sin construir el servicio web: API en `127.0.0.1:8000` con autenticación real; desde `web/`, `npm ci` y `npm run dev`. Vite reenvía `/api` a esa API. Requisitos: Node LTS 24 y npm. `npm run build` verifica tipos y produce `dist/`; `npm test` ejecuta las pruebas frontend.

## Acceso y aprovisionamiento

1. Registrar cuenta desde la web. La confirmación muestra su identificador para la gestión de representación. Registrarse no otorga rol administrativo ni membresía.
2. Una cuenta autenticada puede solicitar una organización. Guardar el identificador que devuelve el expediente.
3. Para el **primer administrador**, usar el procedimiento IAM existente, fuera de HTTP: `docker compose exec api python -m rescate.identity_access.adapters.bootstrap --correo correo-de-la-cuenta`. Requiere una cuenta registrada y solo funciona una vez por base. No promueve automáticamente cuentas demo ni sustituye la revisión del equipo.
4. Entrar con el administrador y abrir «Revisión administrativa». Consultar expediente, registrar las evidencias revisadas y motivar la decisión. La API aplica los criterios y rechaza conflicto de interés.
5. Antes de verificar la organización, preparar identidad y representación aceptadas para el usuario que actuará por ella. «Asignar representante» envía las dos evidencias y el usuario, sin permitir editar roles desde el formulario. IAM valida vínculo, versión y autorización.
6. Con la organización verificada y la membresía asignada, el representante ingresa y selecciona su organización por UUID. El perfil visible se deriva de la consulta, no de un selector de roles.

La API actual no expone un listado general de membresías ni una bandeja administrativa: se consulta por identificador. Este incremento usa ese contrato vigente y no inventa endpoints. El alta de demo con cuentas precargadas queda como incremento posterior coordinado; no hay cuentas ni contraseñas ocultas en la SPA.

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
