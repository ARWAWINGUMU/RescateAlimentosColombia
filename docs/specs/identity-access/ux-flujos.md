# Flujos UX y acciones funcionales de IAM

## Acuerdos preservados

Se conservan permisos y registro por UUID. La corrección de visibilidad administrativa añade una lectura autenticada del usuario actual en el backend, sin cambiar las reglas de registro, bootstrap, membresía o decisiones. La interfaz usa React 18 y los componentes reales; no incorpora el estado demo del ZIP de Figma. Una cuenta puede tener varias representaciones, pero cada operación se autoriza para la organización activa. Administrar una organización no equivale a convertirse en administrador global.

## Qué hace cada acción

| Acción visible | Resultado o contrato real | Control comprobado |
|---|---|---|
| Ingresar / Ingresar a revisión | `POST /iam/sesiones` y `GET /iam/sesiones/actual` | Permiso real consultado; las cuentas normales no ven entradas administrativas; sin permiso no se abre revisión |
| Crear cuenta | `POST /iam/usuarios` | Muestra UUID público; no crea membresía ni administración |
| Mis organizaciones / Elegir tarjeta | `GET /iam/organizaciones/propias` y `GET /iam/organizaciones/{id}` | Lista por membresía activa y rol compatible; revalidación antes de entrar |
| Registrar mi organización | `POST /iam/organizaciones` | Perfil organizacional explícito; NIT/CC/CE/Otro sin nuevos permisos |
| Mis solicitudes / Ver detalles | `GET /iam/solicitudes/propias` y `GET /iam/solicitudes/propias/{id}` | Solo el solicitante autenticado; estado y último motivo de decisión, sin otorgar representación |
| Copiar ID | Portapapeles con alternativa manual | Solo UUID público, sin transformación ni persistencia |
| Mi organización | Datos ya consultados e identificador secundario | No exige una segunda consulta para mostrar el contexto |
| Registrar validación externa | `POST /iam/organizaciones/{id}/evidencias` | Versión, criterio, revisión y vínculo al usuario; estado compatible |
| Asignar representante | `POST /iam/organizaciones/{id}/representantes` | UUID de usuario, dos evidencias y motivo; sin rol elegido por el navegador |
| Registrar decisión | `POST /iam/organizaciones/{id}/decisiones` | Selección explícita, motivo, evidencias y versión; rechazo envía `aprobar: false` |
| Cambiar organización | Desmonta el contexto y vuelve al selector de tarjetas | Limpia lote, expediente y paneles; no crea otra organización |
| Cerrar sesión | Limpieza inmediata y `DELETE /iam/sesiones/actual` | Sin token en almacenamiento del navegador; explica si no se confirmó la revocación |
| Inicio, menús y tarjetas | Abren la sección correspondiente | No son contadores ficticios ni enlaces a módulos inexistentes |
| Elegir lote / Ver expediente | Abren RES / CUM con el identificador seleccionado | Conservan las integraciones originales |

## Revisión administrativa

1. Iniciar sesión en el formulario único; el permiso administrativo confirmado abre revisión.
2. Buscar por nombre o filtrar por estado en la lista administrativa; ordenar por fecha y pulsar Revisar. El filtrado y la paginación de 50 se ejecutan en el servidor. La entrada por código queda como alternativa secundaria.
3. Registrar documentos y su resultado de revisión. Para un donante se revisan identidad y representación; para receptora, ESAL, objeto social y logística. La asignación de representante usa además identidad y representación aceptadas.
4. Asignar el usuario representante con dos evidencias adecuadas. No se autoasigna al solicitante ni al administrador.
5. Elegir expresamente aprobar o rechazar, seleccionar las evidencias y explicar el motivo. El servidor controla suficiencia, versión y conflicto de interés.

Las acciones incompatibles con el estado aparecen deshabilitadas junto a una explicación, no como operaciones que simulan éxito. Verificada no implica que todo usuario pueda representar la organización.

## Validación de este incremento

- Pruebas web: login común y administrativo, registro por tipos, conservación de borradores, errores 401/403, aprobación y rechazo explícitos, evidencia y representación por contrato, inventario actualizado, recepción con aviso v1 y expediente repetido.
- Resultado del incremento: 52 pruebas web aprobadas y compilación TypeScript/Vite correcta. Documentos, representante y decisión se presentan uno a la vez; navegar entre secciones enfoca y desplaza al contenido. La consulta del expediente conserva su foco específico.
- Pruebas existentes de backend ejecutadas: `test_actor_integrado.py` y `test_expedientes.py`, 18 aprobadas. Incluyen falta de membresía, perfil falso, sesión revocada, administrador no habilitado y reversión de decisión/outbox. Usan el entorno de pruebas; no se presentan como nueva medición de PostgreSQL.
- Consulta de solo lectura en PostgreSQL local: `admin@example.org` es administrador global activo; `donante@example.org` y `receptora@example.org` están activas y no son administradoras. No se cambian cuentas ni se leen credenciales.
- Las comprobaciones visuales con respuestas controladas se separan de la API real. No se aprueban solicitudes de usuarios como parte de la inspección visual.

## Lo que requiere otro alcance

Las lecturas propias y la identificación del permiso administrativo se incorporan de forma aditiva para revisión conjunta de API y SPA. La bandeja administrativa usa un contrato separado, exclusivo de administración global activa. Mis organizaciones exige membresía; Mis solicitudes usa la autoría del registro, aunque no exista membresía. Ninguna lista propia se amplía por tener administración global. Se conservan sesiones, revisión y autorización por operación.

## Mis organizaciones

Con cero membresías se muestra Registrar mi organización; con una se revalida y entra al iniciar sesión; con varias se presentan tarjetas con nombre, participación y estado. Cambiar organización desactiva la selección automática para no atrapar al usuario en la misma organización. La entrada por código queda dentro de Otras opciones. Un fallo de red no se presenta como lista vacía, y una revocación entre listado y selección impide abrir el contexto.

Validación de este incremento: 62 pruebas web, 96 IAM sin integración y una prueba SQL en una base PostgreSQL temporal que se elimina al terminar. Consulta HTTP real con cuentas demo: donante y receptora ven una organización propia cada uno; admin sin membresía ve cero. Las sesiones HTTP de prueba se cierran. La inspección visual con dos tarjetas usa una pestaña con respuestas controladas, separada de los datos reales.

## Mis solicitudes sin códigos

Tras registrar una organización se abre Mis solicitudes. Cada tarjeta muestra nombre, participación y estado; Ver detalles consulta los datos presentados y el último motivo de decisión. Actualizar solicitudes vuelve a consultar el servidor. Sin solicitudes aparece Registrar mi organización; un error no se presenta como lista vacía. El UUID solo queda como opción para compartir con revisión, nunca como entrada obligatoria para consultar lo propio.

La autoría no concede membresía: este seguimiento es de solo lectura. Las evidencias y acciones administrativas mantienen sus permisos anteriores. Validación: 66 pruebas web, 98 de IAM sin integración y una prueba PostgreSQL aislada aprobadas; compilación correcta. Por HTTP real, las cuentas demo donante y receptora consultan una solicitud propia cada una y su detalle; administración sin autoría consulta cero. Se cierran las sesiones de comprobación. RTM: 0 errores, 23 avisos de consolidación; arquitectura: 0 violaciones, 4 avisos existentes.

## Bandeja administrativa

El administrador global confirmado por el servidor entra directamente a revisión, incluso con el botón común Ingresar. La bandeja muestra una lista de organizaciones para revisar y consultar decisiones previas, con búsqueda literal por nombre, filtros y orden por fecha. Revisar abre el expediente autorizado y enfoca su encabezado; las acciones de documentos, representación y decisión siguen siendo las existentes. Actualizar bandeja renueva los estados. No hay aprobaciones automáticas ni permisos nuevos para cuentas comunes. Las solicitudes propias siguen siendo una lista privada distinta.

Comprobación real local: admin ve cinco organizaciones; las cuentas donante y receptora reciben 403 al intentar leer la bandeja. Navegador: ingreso común administrativo y apertura de una solicitud pendiente correctos, sin modificarla.
## Lista extensa y menú de cuenta

La bandeja inicia en Pendientes; Aprobadas corresponde al estado Verificada del dominio. Ofrece también Rechazadas, Suspendidas y Todas. Buscar se envía al servidor junto al estado y orden, reiniciando la página. El total determina las páginas; no se descarga la colección completa para filtrar en el navegador. La fecha procede de SolicitudCreada; los registros sin fecha se muestran como tales y al final. Solicitud anterior/siguiente permite recorrer los resultados de la página.

El ingreso es único. Nombre y avatar abren las acciones de sesión y contexto, ocultas hasta desplegar el perfil. Se cierra con Escape, clic fuera o al elegir una acción. No se guardan tokens en almacenamiento del navegador. En móvil, solo la tabla tiene desplazamiento horizontal, no la página completa.
## Rediseño de producto por rol

La composición actual y la separación entre solicitud sin adjuntos y verificación administrativa están descritas en [ux-producto.md](./ux-producto.md). Este incremento sustituye el menú lateral y los formularios administrativos anteriores por header contextual y expediente dividido. Las validaciones históricas de este documento se conservan como tales; no equivalen a nuevas mediciones del rediseño.

La proyección administrativa de lectura resuelve el conflicto de interés con la regla del dominio. VerificacionSolicitud mantiene las escrituras existentes y bloquea nuevas acciones si se guardó un cambio pero falló su actualización. Una nota no desbloquea una aprobación sin respaldos. El registro no solicita archivos y no se presenta una bandeja vacía de adjuntos.