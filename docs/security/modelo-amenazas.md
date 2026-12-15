# Modelo de amenazas consolidado — E3

Responsable de consolidación: Yeiner. Evidencia consolidada con los PR #39, #41,
#42 y #43 integrados; se verificó que ningún PR posterior, hasta el commit de
cierre de `develop`, modificó `docs/security/` ni `tests/security/`, así que
sigue vigente. No reemplaza los ensayos por contexto ni suma corridas distintas
como si fueran una sola medición.

## 1. Activos, actores y límites de confianza

Activos: credenciales y sesiones, datos de contacto y representación, evidencias
documentales, cantidades disponibles/comprometidas/entregadas, códigos de recogida,
eventos, expedientes, soportes y resultados consultivos de IA. El contexto de
protección de datos y donaciones se documenta en la
[investigación normativa](../research/normativa.md); este modelo no acredita por
sí solo cumplimiento legal ni certifica alimentos.

Actores de amenaza: usuario anónimo, cuenta autenticada que intenta acceder a
otra organización, representante con permisos desactualizados, entrada o imagen
maliciosa, modelo con salida no confiable y operador con escritura en BD.

Fronteras de confianza:

1. Navegador → API: ni rol ni organización declarados por el cliente otorgan
   permisos. IAM valida firma, sesión y representación actual.
2. Contextos → contratos compartidos: el contexto dueño decide titularidad y
   transición. No se consultan interiores ajenos para eludir autorizaciones.
3. Aplicación → PostgreSQL/outbox: estado, inventario y evento se conservan en
   las transacciones definidas. No se promete atomicidad global entre contextos.
4. Datos e imágenes → Gemini/RAG/agente: la salida es no confiable, validada y
   consultiva; indisponibilidad o formato inválido degrada a reglas.
5. Auditoría/MCP → consumidor: solo información autorizada y operaciones de lectura;
   la cadena no constituye un anclaje externo contra escritura completa en BD.

## 2. Cuatro vectores críticos

STRIDE: S suplantación, T manipulación, R repudio, I divulgación, D denegación de
servicio, E elevación. OWASP se usa como clasificación, no como certificación.

| Vector | Activo / amenaza | STRIDE y OWASP | Controles | Fuente y propietario |
|---|---|---|---|---|
| V1 IAM | JWT, sesiones y expedientes: cambio de identidad, administrador por autorregistro, acceso ajeno | S/E/I; control de acceso y autenticación | Firma, sesión persistida vigente, revocación, membresía activa y autorización por recurso | [V1](vector-iam.md), Yeiner |
| V2 DON | Lotes e inventario: leer otra organización, perfil indebido, filtros manipulados | I/T/E; autorización por objeto e inyección | Organización desde actor, consultas por donante, parámetros y validación del esquema | [V2](vector-don.md), Kelly |
| V3 RES | Reserva/recogida: código ajeno, duplicar efectos, sobreventa, autorización desactualizada | T/R/E; lógica de negocio y control por recurso | Titularidad, hash de código, idempotencia, transacciones y cierre definido de operaciones previas | [V3](vector-res.md), Jose |
| V4 CUM | Expediente/IA: instrucciones maliciosas, salida manipulada, texto inválido o modificación de cadena | T/I/D/R; LLM prompt injection, salida no confiable y acceso indebido | Participantes, huellas encadenadas, salida estructurada, reglas consultivas, límites de entrada y fallback | [V4](vector-cum.md), David |

## 3. Pruebas y hallazgos antes/después

Base de seguridad: `19d098d`. Los vectores identifican los commits posteriores
y condiciones exactas de su comparación. Las pruebas HTTP exigen API en ejecución
con IAM real y BD de ensayo; los fixtures no son credenciales de producción.

| Conjunto | Antes | Después | Qué demuestra |
|---|---|---|---|
| IAM SEG-IAM-01 a 07, nueve casos parametrizados | 9 pasan | 9 pasan | Rechazo por privilegios, JWT, revocación, expediente, estado y expiración. Controles presentes en E2; regresión HTTP nueva. |
| DON, cuatro pruebas con IAM | Controles existentes en E2 según V2 | 4 pasan reportadas por Kelly | Aislamiento entre donantes, perfiles y validación de filtros. No atribuir una fase roja no observada. |
| RES, siete nodos seleccionados | 7 pasan | 7 pasan | Titularidad, código, límite temporal, reversión y reintento. Comparación en memoria; HTTP/PostgreSQL complementario, no equivalente. |
| CUM, 35 casos parametrizados | 24 pasan, 10 fallan, 1 xfail | 34 pasan, 1 xfail | Diez fallos de entradas corregidos; el xfail conserva reescritura completa de cadena como riesgo. |
| Texto común IAM/DON/RES | Algunos U+0000 producen 500; límites incompletos | 422 por validación común | Corrección #32: 14 modelos de entrada, casos HTTP de campo y requestId. Detalle en V3. |

Las tablas de los cuatro vectores enlazados identifican más de 15 pruebas
negativas. No se suman IDs, nodos y parámetros como si fueran la misma unidad,
ni se confunden con vulnerabilidades. Para el inventario completo y la cifra
de ejecución integrada se usa la salida concreta de pytest, no esta selección.

Evidencias: [IAM antes](../../evals/reports/seguridad-iam/antes-http-19d098d.txt),
[IAM después](../../evals/reports/seguridad-iam/despues-http-7e05888.txt),
[CUM antes](../../evals/reports/seguridad-cum/antes.txt),
[CUM después](../../evals/reports/seguridad-cum/despues.txt),
[RES HTTP/PostgreSQL](../../evals/reports/seguridad-res/http-postgres-e1df55b.json).
Reproducción integrada: [guía de seguridad](../../tests/security/README.md) y
[workflow HTTP](../../.github/workflows/seguridad-http.yml).

La validación desde cero de #43 reporta 60 aprobadas por HTTP y 1 xfail, sin
omisiones. Es evidencia del autor y CI de ese PR, no una nueva corrida local de
Yeiner. Los reportes históricos anteriores conservan sus entornos y fechas.

## 4. Remediaciones y riesgo residual

- **Datos inválidos:** límites y rechazo de controles antes de persistir; errores
  422 con campo/requestId en vez de errores 500 o texto arbitrario en la cadena.
- **SQL DON:** nueve alertas S608 se revisaron como falsos positivos de composición
  de columnas estáticas. Se simplificaron las consultas manteniendo parámetros;
  no se declara una explotación de inyección SQL que no ocurrió.
- **Continuidad de recogida:** autorización previa a suspender permite finalizar
  esa operación. Nuevas autorizaciones se bloquean; recepción ya recogida puede
  cerrarse por representante activo titular. [Acuerdo y evidencia](../specs/identity-access/acuerdo-suspension-res-e3.md).
  No garantiza todos los órdenes concurrentes ni serialización intercontexto.
- **Cadena de auditoría:** detecta modificación parcial, no la reescritura de toda
  la cadena por quien controla la BD. Mantener SEG-CUM-08 como xfail; un anclaje
  externo es trabajo posterior.
- **Disponibilidad:** límites de texto y timeout no prueban resistencia a fuerza
  bruta, saturación sostenida ni disponibilidad mensual. Esas métricas se tratan
  por separado de seguridad.
- **IA:** pruebas con dobles y contratos de salida no prueban resistencia universal
  del proveedor a prompt injection. RAG/citas, agente y MCP amplían la superficie
  y deben seguir limitados por autorización, lectura y degradación a reglas.
- **Secretos:** claves solo en entorno local/servidor ignorado por Git; nada en
  variables VITE, parches, respuestas o reportes públicos.

## 5. Aprendizaje de la revisión humana

El grader y Gemini aprobaron las cinco referencias IAM, pero Yeiner aprobó tres:
dos controles rojos iniciales eran ImportError, no aserciones semánticas. La
revisión humana lo detectó y se añadieron cuatro mutantes que conservan símbolos
importables: los cuatro fallan por aserción y pasan al restaurar. Las notas y la
calibración originales permanecen, con evidencia adicional separada. Este caso
ilustra por qué un check verde o el juicio del modelo no reemplazan la revisión
de qué está demostrando realmente una prueba.
