# PL-IAM-28 — SPA compartida, incrementos y validación

2026-12-13 · Yeiner · Codex (modelo específico no verificado).

Entrada: el usuario comparte el avance del equipo y que Kelly/Jose dependen de la UI de Yeiner. Precisión literal: «si bien hay prioridades la mideas es trabajar en varios commit».

Decisión de ejecución: separar base web, cliente y acceso IAM, sesión/conexión RES, revisión de organizaciones y Docker/documentación. No modificar el componente de RES ni confundir una vista administrativa con permiso concedido; IAM valida cada operación. Sesión/token/código permanecen en memoria, sin localStorage.

## Incremento 1 — base

Se aplica typescript-setup con React 18 y TypeScript 5.9 por compatibilidad con la vista RES existente. Node no estaba en PATH: se descarga Node LTS 24 portable desde nodejs.org dentro del workspace y se verifica el SHA-256 publicado. La primera instalación npm falla por certificados; se reintenta con NODE_USE_SYSTEM_CA=1, manteniendo TLS verificado. No se instala globalmente ni se cambia la configuración TLS del sistema.

Base React/Vite/TypeScript y lockfile. Node v24.24.0, Vite v8.4.2. npm informa 0 vulnerabilidades en la instalación; build de la base pasa. Esto no es validación de todos los flujos HTTP ni despliegue. El contrato IAM se genera desde OpenAPI local para el incremento siguiente.

## Incremento 2 — cliente y acceso

Contrato TypeScript generado desde identity-access.json. Cliente /api con Bearer, no-store, timeout y manejo de 204/errores; formularios de registro/login sin pedir roles. Token solo en memoria. Siete pruebas frontend de solicitudes, rechazo de credenciales, revocación, 401 y timeout pasan con HTTP simulado; no son ejecución del backend real. La primera corrida bajo sandbox falló antes de ejecutar por spawn EPERM; reejecutada fuera del sandbox, pasa. No se cambia la política del sistema para ocultar el error.

## Incremento 3 — sesión compartida y RES

App monta Acceso y consulta la organización por su API antes de derivar el perfil. El token y el contexto se exportan mediante ProveedorSesion/useSesion; la sesión de RES recibe las mismas propiedades que definió Jose. Cambiar organización desmonta las vistas y el cierre invoca revocación, elimina el contexto incluso sin conexión y distingue el fallo de revocación. El tiempo absoluto se toma de expiraEn con limpieza por timer/foco/visibilidad. Diez pruebas frontend pasan y build correcto; RES se sustituye por un componente de control en las pruebas de ciclo de sesión, sin atribuirlas a un recorrido real de reservas.

## Incremento 4 — expedientes administrativos

Vista propia IAM para solicitar/consultar organización, añadir evidencias, aprobar/rechazar con versión y asignar representante con las dos evidencias requeridas. El backend conserva validación de permisos, suficiencia documental y conflicto de interés; abrir una vista administrativa no concede rol. Sin nuevas rutas backend ni duplicación de dominio. Trece pruebas frontend pasan: incluye 403 sin habilitar decisiones, envío de versión/evidencia y 409 que conserva el expediente; build correcto. Vista de acceso observada en navegador local mediante Vite. La verificación administrativa real se mantiene como validación siguiente, no se confunde con pruebas HTTP simuladas.

## Incremento 5 — Docker, proxy, CI y guía

Servicio web en Compose, build multi-stage y nginx con /api → API, headers de seguridad, healthcheck y fallback SPA. Compose y .env.example pasan a IAM por defecto; un .env previo se debe actualizar explícitamente. API Docker excluye web del contexto; web tiene su propio .dockerignore. Se añade job CI para generación de tipos sin deriva, pruebas y build. El job está escrito pero no se declara ejecutado hasta ver GitHub Actions.

Validaciones locales:
- Compose config correcto con archivo de entorno temporal vacío; no se leen ni imprimen secretos de .env.
- Build local npm correcto; generación de tipos sin diff; 13 pruebas frontend aprobadas.
- Build de imagen web intenta descargar node:24-alpine y falla por DNS de registry-1.docker.io en Docker Desktop. No se acredita build multi-stage completo ni arranque limpio de los tres servicios desde cero.
- Con imágenes locales disponibles se levanta API de prueba + PostgreSQL 16 y nginx sirviendo el mismo dist y nginx.conf. nginx -t correcto; / y /api/salud/lista devuelven 200; CSP presente.
- En navegador real sobre nginx: cuenta sintética registrada, login real, solicitud de organización Pendiente y cierre de sesión. Consulta SQL acotada a esa cuenta confirma una sesión revocada y ninguna activa. No se registran token ni contraseña en la evidencia. No se hizo todavía todo el recorrido administrativo ni DON/CUM desde la web.
- Suite backend sobre el código actual: 470 passed en 110,17 s con PostgreSQL. Ruff check/formato correctos (151 archivos); hexagonal-guard 0 violaciones/4 avisos conocidos. La UI no altera producción Python.

La guía web/README.md define contrato de sesión, montaje RES, proxy, aprovisionamiento y puntos para que Kelly/David conecten DON/CUM. No se publica en la nube ni se crean cuentas demo privilegiadas automáticamente. Dataset IAM, V1, edge-case-tests y concurrencia siguen como actividades independientes, no como avances completados por tener la SPA.
