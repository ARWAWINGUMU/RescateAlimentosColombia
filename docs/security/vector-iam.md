# V1 — Identidad, suplantación y control de acceso IAM

Responsable: Yeiner. E3. Base inicial de seguridad: `19d098d` (E2). Fuente funcional: [requisitos IAM](../specs/identity-access/requirements.md) y [ADR-006](../architecture/adr/ADR-006.md).

## Activos, fronteras y amenazas

Activos: credenciales y sesiones, identidad del usuario, rol administrativo, membresías y expediente documental. El navegador y sus cabeceras no son fuentes de permisos. La frontera de confianza es la API IAM: firma del token, sesión persistida, usuario activo y estado actual de la representación. Los expedientes contienen información de organizaciones y representantes; el rechazo no debe revelar sus evidencias a cuentas ajenas.

| Amenaza / categoría STRIDE | Impacto | Control aplicado | Evidencia negativa |
|---|---|---|---|
| Autoasignación de administrador / elevación | Verificar o suspender organizaciones sin autorización | DTO de registro estricto y rol global no autorregistrable; servicio exige administrador actual | SEG-IAM-01: campo extra 422, registro legítimo posterior 201 y suspensión 403 |
| Modificación de identidad, vigencia o perfil en JWT / suplantación | Operar con otro sujeto o extender sesión | HS256 fijo con claims obligatorios; contraste con sesión persistida | SEG-IAM-02: tres cargas alteradas con firma original reciben 401; token intacto conserva control positivo 201 |
| Cabeceras fake en operación real / suplantación | Declararse administrador desde el cliente | Endpoints IAM exigen Bearer; proveedor real ignora X-Actor-* | SEG-IAM-03: solicitud sin Bearer recibe 401 aun con cabeceras fake |
| Reutilización tras logout / suplantación | Continuar usando un token robado o cerrado | Sesión revocada comprobada en cada autenticación | SEG-IAM-04: solicitud previa 201, logout 204 y reutilización 401 |
| Lectura de expediente ajeno / divulgación | Exponer documentos y datos del representante | Consulta verifica membresía activa o administrador; oculta existencia con 404 | SEG-IAM-05: cuenta ajena recibe 404, sin evidencias ni nombre del expediente |
| Receptora aún no verificada / elevación | Reservar alimentos sin habilitación vigente | Autorizar RESERVAR consulta estado actual además de membresía | SEG-IAM-06: membresía sintética activa en organización Pendiente recibe 403; ninguna reserva persistida |
| Sesión vencida con firma válida / suplantación | Superar expiración absoluta | Fechas JWT contrastadas con sesión y reloj de aplicación | SEG-IAM-07: sesión y JWT coherentes pero vencidos reciben 401 |

Ubicaciones revisadas: `identity_access/adapters/api.py` (registro y sesión), `adapters/security/credenciales.py` (firma), `application/identidad.py` (vigencia/revocación), `application/actor.py` y `application/autorizacion.py` (representación), `application/organizaciones.py` (visibilidad y acciones administrativas). No se cambió código productivo en este incremento.

## Comparación antes/después reproducida

Se ejecuta el mismo [archivo de ataques HTTP](../../tests/security/test_iam_http.py) sobre dos APIs con `AUTENTICACION=iam`, JWT y PostgreSQL reales. No se utiliza TestClient ni un mock de autorización.

| Casos | API E2 `19d098d` | API posterior `7e05888` | Interpretación |
|---|---|---|---|
| SEG-IAM-01 | Pasa | Pasa | Elevación por registro ya bloqueada en E2 |
| SEG-IAM-02 (sub/exp/perfil) | 3 pasan | 3 pasan | Integridad del token ya protegida |
| SEG-IAM-03 | Pasa | Pasa | Cabeceras fake no autentican IAM |
| SEG-IAM-04 | Pasa | Pasa | Revocación inmediata ya implementada |
| SEG-IAM-05 | Pasa | Pasa | Aislamiento documental ya implementado |
| SEG-IAM-06 | Pasa | Pasa | Estado Pendiente bloquea incluso con membresía |
| SEG-IAM-07 | Pasa | Pasa | Sesión vencida con firma válida rechazada |
| **Total** | **9 pasan** | **9 pasan** | E3 incorpora regresión HTTP y evidencia; no simula una fase roja que no ocurrió |

Salidas: [antes](../../evals/reports/seguridad-iam/antes-http-19d098d.txt) y [después](../../evals/reports/seguridad-iam/despues-http-7e05888.txt). La API posterior es la que se levantó para el humo web sobre `7e05888`; IAM y shared no tienen diferencias de fuente entre ese commit y `471f3e2` (base de esta rama). La nueva integración completa de CUM, pgvector y sus dependencias no se atribuye a esta ejecución local; el job de seguridad de CI ejecuta la rama completa con su imagen y migraciones.

La API E2 usa una extracción binaria de `19d098d`, PYTHONPATH explícito y BD temporal separada. Se contrasta el hash del servicio de identidad extraído con el blob Git antes de correr. El primer intento de extracción por tubería PowerShell dañó el tar y produjo errores de preparación; se corrigió usando `git archive --output` y extracción desde archivo. Eso no se cuenta como vulnerabilidad ni como ejecución funcional de E2.

## Preparación de datos y alcance

- Cada prueba registra cuentas y organizaciones sintéticas por HTTP. Se usan UUID para evitar dependencia del orden y datos de otras corridas. Los JWT no aparecen en repr de las fixtures ni se guardan en reportes.
- SEG-IAM-06 inserta únicamente una membresía IAM como fixture para aislar el rechazo por estado de organización del rechazo por falta de membresía. Comprueba por SQL la ausencia de reserva; no reemplaza la autorización HTTP.
- SEG-IAM-07 verifica primero la firma del token emitido con la clave sintética de la API. Prepara fechas coherentes en la sesión de prueba y vuelve a firmar el token vencido. Exige que se actualice exactamente esa sesión: una BD distinta debe fallar la preparación. Así el 401 no se explica por firma inválida o fechas discordantes.
- Se requieren RESCATE_API_URL y DATABASE_URL de la **misma API de pruebas**; IAM_SECURITY_JWT_KEY solo se suministra en el entorno de ensayo, nunca una clave de producción. El workflow usa la misma clave sintética de su API efímera y falla ante omisiones.
- Son siete escenarios de amenaza y nueve ejecuciones parametrizadas; no nueve vulnerabilidades encontradas. No se declaran mediciones NFR, resistencia a fuerza bruta ni serialización con recogida concurrente. Esa última decisión sigue coordinándose con RES.

## Siguientes acciones de seguridad

Integrar la regresión con revisión cruzada, recoger el resultado de CI de la rama completa y consolidar V1 con V2/V3/V4 en la sección 4 del informe. El hallazgo de textos con byte nulo y excesivos ya fue corregido por #32; su evidencia se cita como corrección transversal, no como defecto IAM todavía abierto.
