# Bitácora de Prompt Engineering de RES

### PL-RES-01 — Inspección del repositorio

- **Fecha / autor / herramienta y modelo:** 29 de noviembre de 2026 COT / José / Codex GPT-6.
- **Objetivo:** comprobar el acceso al repositorio y localizar los documentos de E1.
- **Técnica aplicada y por qué:** contexto del repositorio mediante URL, para anclar la respuesta en archivos del equipo.
- **Prompt inicial:** «procedamos».
- **Respuesta obtenida:** se confirmó el acceso a GitHub, se identificó el alcance de RES en main y se creó la carpeta de contexto.
- **Qué quedó ambiguo:** la respuesta terminó con la revisión de la rama y la escritura de la especificación pendientes.
- **Prompt refinado:** «pudiste entrar al repositorio entonces? debemos desarrollar nuestra parte».
- **Resultado y verificación:** se listaron las ramas y se contrastó la propuesta con el enunciado transcrito, el plan y el README de RES. La rama prevista de RES no apareció y se prepararon los artefactos de la primera entrega.
- **Artefactos afectados:** domain.md, requirements.md, scenarios.feature, diagramas y traceability.csv.

### PL-RES-02 — Validación de RN-01

- **Fecha / autor / herramienta y modelo:** 29 de noviembre de 2026 COT / José / Codex GPT-6.
- **Objetivo y técnica:** validación basada en un caso de regresión controlado para comprobar que la cobertura negativa de RN-01 sobrevive al cambio de la regla.
- **Entrada inicial:** «Valida la cobertura de RN-01 en RF-RES-01 con la versión de prueba que conserva el caso de reserva aceptada y elimina el caso de receptora sin verificación».
- **Resultado esperado:** detectar la pérdida de cobertura negativa aunque sobreviva la etiqueta de RN-01 en el caso positivo.
- **Entrada refinada:** «Exige un caso donde IAM indique verificación no vigente y se compruebe que la reserva se rechaza sin cambiar las 40 unidades disponibles».
- **Artefactos afectados:** RF-RES-01, scenarios.feature y evidencia de bdd-validator.

- **Respuesta observada y ambigüedad:** la variante conservó la etiqueta RN-01 y dejó de comprobar el rechazo. El control encontró además el criterio que apuntaba a un escenario ausente.
- **Resultado válido:** al restituir el escenario, la revisión estática registró 16 escenarios y cero hallazgos. Véase la evidencia de la Skill.

### PL-RES-03 — Recogida parcial declarada por el donante

- **Fecha / autor / herramienta y modelo:** 29 de noviembre de 2026 COT / José / Codex GPT-6.
- **Técnica y objetivo:** revisión del borrador con un ejemplo concreto aportado por José para comprobar si la recogida podía ser parcial.
- **Propuesta inicial:** la cantidad recogida coincidía con la asignada. La recepción podía registrar diferencias.
- **Hallazgo de José:** «Si resulta que el comercio tiene 10 panes en lugar de 30, pues sería un faltante parcial».
- **Refinamiento conversado:** José confirmó que el donante es quien conoce cuánto entrega y puede declararlo al usar el código. La fundación conserva su confirmación posterior.
- **Resultado:** se incorporó el escenario de 30 panes reservados y 10 entregados en RF-RES-04. El ajuste de inventario queda pendiente de acuerdo con su módulo.
- **Artefactos:** domain.md, requirements.md, scenarios.feature y traceability.csv.

### PL-RES-04 — Alineación con la auditoría de trazabilidad

- **Fecha / autor / herramienta y modelo:** 29 de noviembre de 2026 COT / José / Codex GPT-6.
- **Técnica y objetivo:** revisión con restricciones del equipo y comprobación mediante el auditor de la matriz de trazabilidad.
- **Entrada inicial:** José compartió la revisión de David, que pedía IDs estables, comprobar la matriz y enviar costo de transporte y aceptación del aviso en RecepcionConfirmada.
- **Hallazgo:** los escenarios se referenciaban por título. El aviso se mostraba, pero la aceptación y el costo no estaban definidos como datos de la confirmación.
- **Refinamiento autorizado:** «vale avancemos», después de revisar con José los cambios pendientes.
- **Resultado:** 7 requisitos, 18 escenarios y 7 filas del módulo, con 0 errores en rtm-auditor. Los 13 avisos corresponden a otros contextos sin especificación en esta rama, reglas globales y la matriz consolidada.

### PL-RES-05 - Documentación posterior a la implementación de RES

- **Fecha / herramienta y modelo:** 7 de diciembre de 2026 COT / ChatGPT Work, Codex GPT-6.
- **Solicitud:** «Realicemos la parte pendiente que mencionas», referida al modelo físico y la especificación E2 de RES.
- **Hallazgo y corrección:** el modelo previo describía recogida y confirmación como tablas separadas. La migración crea solo `res.reserva` y `res.reintento`. Se ajustaron el modelo y el diagrama y se enlazaron los requisitos y escenarios de E1 con la evidencia existente.
- **Verificación:** 17 pruebas de RES aprobadas y una omitida por falta de PostgreSQL en la copia de trabajo basada en `28d96be`. Pendientes de integración y medición en [tareas E2](../../../specs/003-reservations-logistics/tasks.md).

### PL-RES-06 - Autorización de recogida con el contrato IAM–RES

- **Fecha / herramienta:** 8 de diciembre de 2026 COT / ChatGPT Work, Codex.
- **Solicitud:** integrar en Reservas el contrato del PR #20 y verificar la suspensión de la receptora antes y después de la recogida.
- **Cambio:** RES obtiene la receptora de la reserva persistida y envía su identificador a IAM. La lectura se cierra antes de llamar a IAM, que abre su propia unidad de trabajo. Las escrituras de la recogida siguen en una sola transacción.
- **Hallazgo y corrección:** la prueba inicial de suspensión usó una ruta sin el prefijo de IAM y recibió 404. Se corrigió la ruta usando el contrato HTTP vigente.
- **Verificación:** 406 pruebas aprobadas y 41 omitidas por falta de PostgreSQL. Las dos variantes de suspensión pasan con IAM y DON reales y persistencia en memoria. Ruff y formato aprobados. El verificador hexagonal reportó cero violaciones y cuatro avisos preexistentes.
- **Segunda corrida:** 447 pruebas aprobadas, sin omisiones, con PostgreSQL 16.16 y `--strict-markers`. Se creó una base temporal aislada en el contenedor de pruebas existente y se eliminó al terminar. Los dos escenarios HTTP de suspensión usan persistencia en memoria, incluso al correr la suite con PostgreSQL.
- **Alcance:** las pruebas no acreditan suspensión concurrente con la recogida ni mediciones de NFR.

- **Recorrido J2-04 con persistencia real:** sobre el código de `a855011`, se ejecutó una prueba puntual con PostgreSQL 16.16 y `AUTENTICACION=iam`. Con organizaciones verificadas de prueba, se publicó un lote de diez unidades y se crearon dos reservas de dos. Se recogió la primera y se suspendió la receptora. La segunda recogida devolvió 403 sin consumir lo comprometido. La recepción de la primera cerró la reserva con 200 y el expediente del lote devolvió ocho registros, incluidos los de recogida y recepción. Se eliminó la base temporal al terminar. Gemini quedó fuera de esta prueba.

### 2026-12-12 · E3 · Integración y concurrencia
- Solicitud a Codex: probar PostgreSQL, solapar suspensión y recogida y medir escenarios por contexto sin tocar otros proyectos.
- Docker requirió aprobación y 5432 estaba ocupado. Se aisló db en 55432. Pasaron 42 pruebas. Se adaptó el recorrido de IAM en RES con una barrera posterior a la autorización. Pasó una prueba adicional. La suspensión no revoca una autorización ya concedida en el orden ensayado.
- La primera instrumentación de eventos llegó después de la suscripción al bus. Se instaló antes de construir la app y se contaron solo registros asentados. Evidencia y límites en docs/plan/e3-seccion-3-borrador.md. Pendientes carga formal y revisión con Yeiner.

### E3 · Contratos y calibración
- Solicitud a Codex: adelantar trabajo independiente de carga. Se usó security-auditor para contrastar evidencia PostgreSQL y HTTP con el vector RES.
- Antes, la prueba de concordancia fallaba en POST /reservas por cuatro códigos omitidos y el comparador señalaba 19 avisos RES. Se declararon las respuestas en el router. Después, cero avisos RES y 12 restantes de otros contextos. No cambia la lógica del producto.
- Se agregó la evaluación de acuerdo y kappa sobre pares del mismo parche y CI de integración. Dos pruebas de calibración aprobadas. Quedan las notas humanas, Gemini y la validación remota del workflow.

### E3 · Comparación V3 y cierre parcial de evals
- José solicitó adelantar seguridad y consolidación durante la carga. Codex comparó siete pruebas en memoria sobre 19d098d y la copia actual. Pasaron en ambas. Se agregó evidencia de no duplicación de entrega y eventos sin afirmar una falla previa.
- El consolidado separa procedencias y no calcula acuerdo sobre filas vacías. Se corrigió la posibilidad de clasificar una revisión etiquetada Codex como juez. Cuatro pruebas de calibración y consolidación aprobadas. Faltan revisiones humanas y resultados Gemini.

### E3 · RF-RES-06
- Solicitud de José a Codex: implementar Mis reservas y vistas mientras corre k6. Se amplió el contrato con GET paginado por organización, sin código ni huella. Se reutilizó RESERVAR para la consulta, pendiente acordar con IAM el alcance para suspendidas.
- Se probó la separación entre organizaciones en memoria y el módulo React con HTTP simulado. La integración PostgreSQL se difirió al final de la carga. El módulo no sustituye el esqueleto compartido.

### E3 · Orquestación y demo
- Se reprodujeron los cinco parches con base 43899c6 en dos lotes (1 y 4). El proceso de Git requirió permiso de Windows para clonar. No se generaron nuevas notas Gemini ni se repitió la comparación de cobertura.
- La demo usa datos sintéticos y el componente React. En jsdom se verificó reserva de 2 kg, recogida y recepción hasta cerrada. El proxy real sigue pendiente.
- Durante la serie de reservas hubo trabajo local adicional de pytest y compilación y se ejecutó un contenedor temporal de Node limitado a media CPU. Considerar esta serie con interferencia y repetir en aislamiento para certificar el NFR.

### E3 · Cierre de evidencia independiente
- José solicitó cerrar los pendientes independientes. Codex vinculó 19 escenarios con sus pruebas o límites y añadió verificación automática de la matriz.
- Se corrigió la lectura de dropped_iterations de k6 y se marca para repetir una serie cuyo intervalo entre respuestas difiere más de cinco segundos de 600 s. Es una comprobación diagnóstica, no un criterio del enunciado.
- Se añadió el dataset de corrida unificado, duración y desglose por tipo. La revisión humana permanece abierta.

### E3 - 13 de diciembre, cierre RES
- Jose solicito terminar los pendientes independientes. Codex agrego pruebas HTTP de IAM y expiracion, audito dos series k6 y midio dos cortes de la BD sintetica. Se conserva la desviacion del 503 y se separa el calculo mensual de las observaciones reales.

### E3 · Revisión del PR #32

José pidió contrastar los comentarios de David. Codex añadió una tarea de refactorización aislada, comparó cuatro controles HTTP con IAM en E2 y E3, probó el contrato del juez sin proveedor y separó la síntesis de la sección 3 de su anexo. La comparación de cobertura requirió la versión 7.8.2 de CI.

### E3 - Corrección de ESC-RES-16
José solicitó solucionar la demora observada por David. Codex acotó la apertura de conexiones en el motor compartido y verificó el cierre de conexiones tardías, la recuperación del cupo, el corte local y las 43 pruebas de integración.

### E3 · Verificación posterior al cambio de conexión
José pidió avanzar con las tareas independientes de Kelly. Codex preparó la sonda local, el control HTTP con PostgreSQL, la auditoría de siete series y el adaptador opcional del juez. El cliente de prueba no genera dictámenes reales.

### E3 · Hallazgo de texto inválido del PR #32
José pidió revisar y resolver el comentario de David. Se reprodujeron tres respuestas 500 en PostgreSQL temporal sobre ca5a5f4, se corrigieron los modelos y contratos de IAM, DON y RES y se acotó el manejo común de errores. Pasaron 424 pruebas sin integración y 44 con PostgreSQL.

### E3 · Segunda revisión de validaciones
José pidió revisar a fondo la observación sobre campos no cubiertos. Se reprodujo el 500 en seis entradas adicionales, se unificaron las restricciones de texto de IAM, DON y RES y se ajustó la recolección de pytest. Ambas formas de ejecutar la suite sin integración aprobaron las mismas 426 pruebas. Las 44 de PostgreSQL se ejecutaron por separado.

### E3 · Integración con el PR 34 y corte de referencias

13 de diciembre de 2026. José solicitó avanzar con la integración tras los cambios de Yeiner. Codex conectó RES al evento de sesión vencida, probó App con el panel real y HTTP simulado, agregó verificación del contrato y comprobó el listado con dos receptoras en Compose. El entorno anterior carecía de langgraph y mcp. Se sincronizó el entorno aislado con uv.lock. Pasaron 16 pruebas web, 574 de Python sin integración ni seguridad HTTP y 48 de integración.

En la API directa pasaron 27 verificaciones HTTP con un xfail conocido de CUM. Por nginx pasaron 26, con el mismo xfail y una discrepancia en SEG-CUM-06 (byte nulo, 400 frente a 403 o 422 esperados). Pendiente de acordar con CUM e IAM. Se preservó la aserción original. Se separaron referencias y corridas en el consolidador tras comprobar que combinar sus carpetas inflaría las métricas del agente. No se ejecutó Gemini ni se asignaron calificaciones humanas.

### E3 · Integración temporal DON y calibración reanudable

13 de diciembre de 2026. José pidió continuar el trabajo independiente.
Codex probó App y Donaciones de 2bed06e en una copia temporal. Falló la
selección genérica del aviso 403. Tras separar las respuestas de catálogo y
RES y buscar el mensaje específico pasaron las 16 pruebas con HTTP simulado.
Pasaron dos pruebas RES por nginx y 12 de evals. Se unificó el dictamen
determinista y se completó el campo de rol de la plantilla sin asignar notas.
El ensayo con la rúbrica DON identificó seis tareas pendientes. La reanudación
se probó con un doble local, sin enviar datos a Gemini.

### E3 · Calibración y cruce de ramas, 14 de diciembre

José solicitó contrastar seis parches con la rúbrica de Kelly, ejecutar Gemini y consolidar IAM. Codex explicó los escenarios y ensayó mutaciones. José emitió las notas antes de ver los resultados del juez, con exposición previa a una propuesta auxiliar. Se documentó la limitación. La primera clasificación por carpeta confundía las referencias interactivas de IAM con corridas. Se corrigió leyendo el manifiesto de Yeiner y se verificó el cruce temporal de 21 tareas. Se conservan las referencias y la sonda fuera de la métrica de corridas.

### E3 · Verificación de SONDA-RES-01

14 de diciembre de 2026. José autorizó evaluar la sonda con Gemini y la rúbrica de Kelly. Codex verificó las huellas y el rechazo del juez frente al veredicto humano de aprobación. Se conservó la discrepancia fuera de la calibración de las seis tareas.

### E3 · Cierre de pruebas de recepción y consolidación

14 de diciembre. José solicitó cerrar las tareas independientes. Codex añadió cuatro pruebas React con aviso sintético y una prueba HTTP de reintentos, saldo y expediente. Se midió cobertura sobre una integración temporal. El primer resumen de consola falló por codificación después de generar el JSON. La repetición confirmó 96,04 %. Las dos pruebas IAM omitidas por falta de configuración HTTP se ejecutaron en un Compose aislado. La sección 3 distingue resultados del agente, referencias, cobertura temporal y la medición de exactitud publicada por CUM.

### E3 · Preparación para la sustentación

14 de diciembre. José pidió comprobar los pendientes antes de informar al equipo. Codex corrigió la guía de integración, agregó la entrada HTML de la demo y comprobó reserva, recogida y recepción en jsdom. Pasaron las 21 pruebas web. El navegador integrado bloqueó la apertura del archivo local, por lo que no se atribuye una validación visual a esta prueba. Se registró RH-RES-02 con el hallazgo de compatibilidad histórica.

### E3 · Revisión de procedencia de la rúbrica

14 de diciembre. Tras la revisión de David en #36, José pidió corregir las observaciones. Codex sustituyó la tubería de texto por lectura y escritura binaria y añadió una comprobación de SHA-256 previa al juez. La prueba simula una decodificación OEM y verifica que no se invoca al proveedor. Se mantienen las seis notas originales.

### E3 · Acuerdo IAM/RES y seguimiento de calibración

14 de diciembre de 2026. José compartió la confirmación de Yeiner sobre la recogida previamente autorizada. Codex actualizó el vector y la sección 3 sin modificar el comportamiento. Se reprodujo el consolidado de referencias IAM en una copia temporal de 71e6dba y se verificó el acuerdo de 3/5 con kappa 0. Se mantiene separado del corte anterior.

### E3 · Balance y estilos compartidos

14 de diciembre. José pidió cerrar los aportes propios antes de informar al grupo. Codex contrastó el balance con la sección 3 y comprobó que encaja en el espacio de José del borrador de Kelly en f7293a4. Se entrega por separado para que Kelly lo consolide. Se conservaron la paleta y la tipografía de la base web y se añadió una prueba del estado textual de la tarjeta de reserva. La compilación y las 21 pruebas web pasaron tanto con la base de develop 21f031f como con el código web del PR #39 en una copia temporal, aplicando los ajustes en ambos casos. Se usaron imágenes locales de pruebas y jsdom. Estas verificaciones no evalúan el aspecto en dispositivos reales ni incluyen el parche experimental de actualización del catálogo.

### Sustentación · Acceso al expediente y paneles compartidos

15 de diciembre. José pidió preparar las tareas de RES para la sustentación en una rama aparte de la entrega. Codex conectó las tarjetas con el expediente de CUM por el identificador de reserva. App conserva la selección solo durante el contexto activo. Se reutilizaron las fuentes del PR #51 y se alinearon los paneles en estilos.css. Se requiere coordinar el cambio de App.tsx con IAM antes de integrar.

Con Node 22 se completaron el build y las 35 pruebas web. La prueba de App.reservas verifica selección, nueva consulta, cabeceras de organización y limpieza al cambiar de contexto. En Chromium con HTTP simulado para una receptora, el contexto y los paneles DON, RES y CUM midieron 292, 362, 720, 1152 y 1152 px en ventanas de 320, 390, 768, 1440 y 1600 px, respectivamente, sin desbordamiento horizontal. El foco llegó a cum-expediente. La primera ejecución carecía de libnss3 y se repitió con las bibliotecas del paquete de Chromium. Falta validar contra la API real.

### Sustentación · Aviso de responsabilidad de la receptora

15 de diciembre de 2026. José pidió definir el contenido y dejar operativa la confirmación. Codex incorporó la primera redacción del aviso v1 del prototipo según RN-12 y el artículo 18 de la [Ley 1990 de 2019](https://apps.procuraduria.gov.co/Normograma/compilacion/docs/ley_1990_2019.htm), consultado el 15 de diciembre de 2026. La versión coincide con la política de RES. El texto se conserva en web/src/reservas/aviso.ts. Las aceptaciones de prueba anteriores a esta redacción no acreditan que se mostrara este texto.

Pasaron el build y 36 pruebas web. En Chromium con HTTP simulado, la confirmación de dos unidades sin aceptar quedó bloqueada. Al aceptar se envió una sola solicitud con costo cero y versión v1, la reserva quedó cerrada y se abrió el expediente. Sin desbordamiento en 320, 390, 768, 1440 y 1600 px. Por separado pasaron las 25 pruebas RES con PostgreSQL temporal y pgvector/pgvector:pg16. La imagen inicial postgres:16-alpine carecía de la extensión vector y fallaba al migrar.

### Sustentación · Revisión de David en el PR #55

15 de diciembre. Tras la revisión, Codex redujo la propuesta v1 previa a la integración al alcance de RN-12, retiró del cambio las dos ediciones de docs/plan y documentó el límite del registro por versión. El acceso al expediente desde RES solo se entrega al perfil de receptora para preservar el formulario de prevalidación de la donante. Se mantuvo la gestión actual del foco en App hasta coordinar con CUM. El build y las 37 pruebas de la web, incluida la demo, pasaron.

### Sustentación · Semilla local

15 de diciembre de 2026. José solicitó preparar la semilla de datos para la demostración. Codex usó el bootstrap oficial y peticiones a la API real a través de nginx, con un proyecto Compose separado por escenario. La consulta de organizaciones pendientes como solicitante devolvió 404 y se corrigió usando la sesión administradora. La lectura inmediata de un expediente devolvió 403 antes del procesamiento del outbox. Se añadió una espera acotada. Se probó el arranque desde cero y la repetición sobre una base ya poblada. Se verificaron dos organizaciones, tres lotes con saldos 20, 13 y 10, dos reservas y dos expedientes íntegros con dos y tres registros. Los escenarios de prueba adicionales se detuvieron sin borrar volúmenes. El comando de scripts/SEMILLA.md dejó la web respondiendo 200.
