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
- Reservas ya está montado con sus propiedades originales. DON puede pasarle `lote` al seleccionar catálogo y usar `alCambiar` para actualizar saldos. El texto/versión de `aviso` debe provenir del acuerdo funcional, no inventarse; sin él, RES no permite confirmar recepción desde esa vista.
- DON y CUM pueden añadir sus componentes y tipos en sus carpetas dentro de `src/`. Coordinar el cambio de menú/composición en App para evitar conflictos; no crear otra sesión, SPA ni otro servicio backend.
- Al cambiar organización o cerrar sesión se desmontan las vistas. Token solo en memoria; recargar exige ingresar de nuevo. IAM limpia la sesión visible al recibir 401 en su cliente; RES emite el mismo evento al recibir 401 en consultas o acciones. Un 403 conserva la sesión.
- Tipos IAM: `npm run generar:iam`, desde el OpenAPI versionado. Tipos RES: `npm run generar:res`. CI verifica ambos contratos. Regenerar tipos no modifica el contrato del servidor.

## Validación y alcance

Las pruebas de UI usan HTTP simulado y verifican credenciales, errores, timeout, sesión, limpieza de contexto y decisiones con control de versión. No se presentan como pruebas de seguridad de V1 contra una API desplegada. La pantalla de acceso se comprobó en navegador local. El recorrido real API/PostgreSQL y los vectores HTTP tienen su propia evidencia; V1 y demo completa siguen en el plan E3 de Yeiner.

Este incremento desbloquea la integración de vistas. El catálogo/publicación DON, expediente/prevalidación CUM y el aviso de recepción se conectan con sus dueños; no se anuncian como pantallas terminadas por la existencia del esqueleto.
