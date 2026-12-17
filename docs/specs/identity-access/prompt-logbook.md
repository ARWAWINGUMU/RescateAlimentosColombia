# Bitácora de IAM — Yeiner

## PL-IAM-01 — Modelado inicial y habilitación por perfil

- **Fecha / autor / herramienta y modelo:** 2026-11-30 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Objetivo:** producir el primer modelo IAM respetando responsabilidades y contratos de DON, RES y CUM.
- **Técnica aplicada y por qué:** rol con restricciones y contexto del repositorio; separar reglas adoptadas de decisiones pendientes evita convertir supuestos en acuerdos.
- **Prompt inicial:** reformulación preparada por el asistente, conservada literalmente y aplicada en [prompts/PL-IAM-01.md](./prompts/PL-IAM-01.md). La autorización original del usuario también se conserva allí.
- **Respuesta obtenida:** [domain.md](./domain.md), salida completa. Extracto: «La autenticación identifica al usuario; la autorización combina usuario activo, membresía, rol, organización titular y verificación vigente».
- **Ambigüedades encontradas en las entradas:** RN-01 exige verificación al publicar, pero DON deja P-DON-01 abierto; los criterios de receptora no definen los del donante. RES exige estado vigente, pero no resuelve la carrera con una suspensión. CUM necesita datos históricos, no solo una consulta de datos actuales.
- **Tratamiento aplicado:** conservar la exigencia de RN-01 y marcar los criterios del donante como pendientes; separar perfiles; documentar concurrencia y foto histórica como contratos por acordar. No se modificaron specs ajenas.
- **Prompt refinado posterior:** no hubo segunda ejecución en esta entrada. No se simula una iteración ni un defecto de salida inexistente. La siguiente revisión, cuando ocurra, conservará su prompt y resultado real.
- **Resultado y verificación:** contraste documental con AGENTS.md, planes y contratos de las tres ramas remotas. El modelo no autoriza autorregistro administrativo, no convierte la IA en certificador y no aplica ESAL al donante. Revisión documental, sin pruebas de aplicación ni validación normativa externa.
- **Artefactos afectados:** domain.md y este registro; reglas RN-01/RN-08. RF/NFR/BDD/RTM todavía pendientes; no se atribuye cobertura inexistente.
- **Limitaciones:** requiere revisión de Kelly y acuerdos de integración. No satisface aún la meta de 2–3 iteraciones reales de la entrega.

## PL-IAM-02 — Requisitos, BDD y trazabilidad con revisión incremental

- **Fecha / autor / herramienta y modelo:** 2026-11-30 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Objetivo:** redactar conjuntamente RF/NFR, escenarios y RTM sin convertir propuestas en acuerdos ni metas en mediciones.
- **Técnica aplicada y motivo:** rol con restricciones, contexto versionado y ejemplo contrastado de etiquetas para distinguir RN-01 de políticas técnicas sin regla global.
- **Prompt inicial:** [texto literal refinado aplicado](./prompts/PL-IAM-02.md); incluye la solicitud original del usuario y su procedencia.
- **Respuesta obtenida:** primera salida con 5 RF, 2 NFR, 26 escenarios y 7 filas de RTM. Extracto: «Los ejemplos usan expedientes sintéticos con resultados documentales conocidos; no resuelven esas políticas».
- **Qué falló o quedó ambiguo:** RF-IAM-04 mencionaba rechazo/reenvío sin escenarios específicos; disponibilidad solo tenía ejemplo que cumple; “tardía” no tenía plazo; el dominio aún decía que RF/BDD/RTM no existían.
- **Prompt refinado:** [revisión literal aplicada](./prompts/PL-IAM-02-revision.md). Mantener IDs y agregar cobertura faltante; actualizar dominio y delimitar la validación.
- **Resultado corregido:** ESC-IAM-27 a 30 agregados, referencias actualizadas en requirements.md y traceability.csv, plazo de respuesta esperado de 2 s y dominio enlazado. Los primeros 26 IDs se conservaron. Las propuestas administrativas siguen sujetas a revisión de Kelly.
- **Validación real:** control estático en PowerShell: 7 requisitos, 30 escenarios, 7 filas RTM, 0 errores. Comprueba unicidad de ESC, requisitos existentes, pasos Dado/Cuando/Entonces, correspondencia bidireccional escenario/RTM, referencias de criterios, reglas de RTM frente a requisitos, reglas globales existentes, tipos/contexto, rutas y enlaces Markdown locales. El editor no informó problemas; git diff --check sin errores de espacios.
- **Limitación del control:** no es parser Gherkin completo, prueba BDD ejecutada ni auditoría semántica exhaustiva. No se ejecutaron cargas, recuperación ni mediciones de disponibilidad de la aplicación.
- **Intento del auditor del equipo:** se leyó y extrajo a archivo temporal el script de origin/feature/compliance-traceability, sin incorporarlo ni modificar archivos de David. El intérprete configurado Python 3.14.7 fue bloqueado por una directiva de Control de aplicaciones tanto en ejecución normal como elevada; por ello no hay resultado del auditor. Esta versión es del entorno de herramientas, no cambia Python 3.12 del stack del producto. Reejecutar el auditor en un entorno permitido antes del PR; no usar --write sobre la RTM consolidada, propiedad de Jose.
- **Artefactos afectados:** [requisitos](./requirements.md), [escenarios](./scenarios.feature), [RTM](./traceability.csv), [dominio](./domain.md) y prompts. IDs RF-IAM-01 a 05, NFR-IAM-01 a 02 y ESC-IAM-01 a 30; reglas RN-01/RN-08.
- **Pendientes:** política documental y verificación de donantes, membresías, carrera de suspensión y datos históricos para CUM; diagramas, investigación y Skill aún por completar. Esta entrada documenta una revisión real, no una iteración reconstruida.

## PL-IAM-03 — Diagramas y aplicación de domain-modeler

- **Fecha / autor / herramienta y modelo:** 2026-11-30 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Objetivo y técnica:** rol DDD con restricciones de propiedad y comparación sobre base versionada para analizar cambios incrementales.
- **Prompt aplicado:** [texto literal refinado](./prompts/PL-IAM-03.md), con procedencia de la solicitud del usuario.
- **Respuesta obtenida:** fuentes [domain.mmd](./domain.mmd), [process.mmd](./process.mmd) y [domain-modeler](../../../.opencode/skills/domain-modeler/SKILL.md).
- **Aplicaciones reales de la Skill:** [caso común](../../../.opencode/skills/domain-modeler/evidence/caso-1.md) y [entrada ambigua sintética](../../../.opencode/skills/domain-modeler/evidence/caso-2.md). Ambas realizadas por el mismo asistente, no por evaluador independiente. Sus entradas y salidas se conservan en esos archivos.
- **Defecto observado:** el dominio y RF-IAM-04 ya incorporaban los tres criterios de receptoras; faltaban negativos independientes para ausencia de ESAL y de objeto social. No se generó otro RF ni se alteró la regla.
- **Refinamiento aplicado:** conservar modelo e IDs, incorporar ESC-IAM-31/32 y referencias en RF-IAM-04/RTM. La entrada del caso común y la aplicación del delta están documentadas en caso-1. No hubo segunda versión corregida de la Skill; el hallazgo fue de cobertura de las specs.
- **Comprobación:** 7 requisitos, 32 escenarios y 7 filas RTM; 0 errores en control estático de unicidad y referencias escenario/requisito/RTM/criterio. Frontmatter y enlaces de la Skill comprobados. Editor sin errores; diff sin errores de espacios. Los dos nuevos escenarios mantienen RF-IAM-04 y RN-01.
- **Mermaid:** revisión de composición de Organización, referencia de Membresía a Usuario, estados y decisiones por perfil. Los puntos de integración abiertos se muestran como pendientes. No se detectaron node/npm/mmdc en PATH; no se ejecutó motor Mermaid ni revisión visual renderizada.
- **Límites:** quick_validate.py y auditor Python no ejecutados en este bloque por la restricción ya observada del intérprete. No se ejecutó la cadena completa de Skills ni pruebas de producto. La evidencia no equivale a métricas medidas o aprobación del equipo.
- **Artefactos afectados:** dominio, dos diagramas, RF-IAM-04, ESC-IAM-31/32, fila RF-IAM-04 de RTM, Skill/evidence y este registro. Contextos ajenos y archivos consolidados sin cambios.

## PL-IAM-04 — Problema colombiano y diferenciación contrastada

- **Fecha / autor / herramienta y modelo:** 2026-11-30 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Objetivo / técnica:** investigación guiada por fuentes primarias, rol con restricciones y contraste de supuestos del documento inicial.
- **Prompt aplicado:** [literal refinado y procedencia](./prompts/PL-IAM-04.md).
- **Entrada revisada:** base de originalidad de David del 29-nov y responsabilidades Y-01/Y-02. Se releyó la guía de Skills; este bloque investiga, no ejecuta otra fase de la cadena.
- **Respuesta obtenida:** [problema colombiano](../../research/problema-colombia.md) y [comparación revisada](../../research/originalidad.md), con enlaces y consulta 2026-11-30.
- **Hallazgos reales:** EatCloud publica opción gratuita limitada y registro para pequeños actores; la descripción anterior de acceso exclusivamente pago y grandes empresas no se sostiene. DANE ofrece información PDA posterior a 2016, con alcance distinto. ABACO tiene canal de donación de productos; no se inspeccionaron sus sistemas internos.
- **Corrección aplicada:** retirar exclusividades no demostradas en la comparación, conservar datos DNP como históricos e incorporar FIES 2025 con unidad hogares. Olio se incluye como referente internacional sin confirmar operación local. La Ruta queda con estado operativo por verificar.
- **Refinamiento posterior:** no hubo otro prompt ni otra ejecución en esta entrada; la corrección provino del contraste de la base con las fuentes.
- **Verificación:** sitios oficiales DANE, copia institucional MinSalud del DNP, EatCloud, Cheaf, ABACO, Olio y texto oficial de Ley 2536 en MinTIC. Contraste de dato/año/unidad y evidencia por alternativa; sin probar portales autenticados.
- **Límites:** no prueba inexistencia de equivalentes, necesidad comercial ni resultados del piloto. No valida todas las normas ni criterios documentales IAM. Los planes generales conservan el diferencial anterior hasta revisión del equipo; se señala la inconsistencia sin reformular esos acuerdos unilateralmente.
- **Impacto:** RN-01, requisitos y escenarios IAM sin cambios. La originalidad y el argumento del informe requieren revisión del equipo a partir del hallazgo.

## PL-IAM-05 — Cierre ejecutado y revisión de integración

- **Fecha / autor / herramienta y modelo:** 2026-11-30 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Objetivo / técnica:** rol de responsable IAM con contraste de ramas, ejecución de validadores y revisión por casos reproducibles.
- **Prompt aplicado:** [texto refinado literal](./prompts/PL-IAM-05.md).
- **Resultado:** [validación ejecutada](./validacion-e1.md) y [hallazgos de integración/CUM](https://github.com/kellysolanomt/RescateAlimentosColombia/pull/1#pullrequestreview-6122187731). main no cambió; PRs de los otros contextos abiertos. Copia temporal examinada sin fusionarlos.
- **Fallo y corrección reales:** Python 3.14 bloqueado no era el único intérprete; Python 3.12.10 instalado sí funcionó. La creación del venv necesitó ejecución elevada. La instalación de paquetes por herramienta falló y se completó con pip en el venv temporal. quick_validate.py inicialmente falló por cp1252; pasó con -X utf8. No se cambió código de validadores.
- **Mermaid:** se corrigió el procedimiento de carga del editor, no las fuentes: evitar concatenar diagramas y enviar la configuración serializada. Los dos diagramas generaron SVG y sus etiquetas se comprobaron; revisión de legibilidad para el PDF todavía pendiente.
- **Comprobaciones:** auditor en IAM 0 errores/20 avisos; copia de cuatro contextos 0 errores/35 avisos, todos por RTM global vacía. Parser aceptó los cuatro archivos; IAM tiene 32 escenarios declarados. Skill válida. Detalles y hashes en validacion-e1.md.
- **Defecto propio corregido:** ESC-IAM-24 podía interpretarse como registrar hashes de credenciales. Se aclara algoritmo y parámetros sin hashes ni secretos; ID y requisito se conservan.
- **Revisión CUM:** contrato de fechas desalineado con DON, conteo de soportes confundido con lotes únicos y ambigüedad de publicación exactamente una vez. Se documentan ejemplos y propuestas sin alterar specs de David ni publicar una aprobación.
- **Límites:** cero errores estructurales no cierra políticas documentales, membresías, suspensión concurrente, snapshots ni decisiones de originalidad. No se midió rendimiento de producto. PR preparado como borrador para revisión, sin merge ni tag.

## PL-IAM-06 — Respuesta a Kelly y David

- **Fecha / autor / herramienta y modelo:** 2026-11-30 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Prompt y técnica:** [solicitud original y reformulación aplicada](./prompts/PL-IAM-06.md); rol con restricciones, revisión por evidencia y propagación incremental conservando IDs.
- **Entradas:** comentario de Kelly y revisión de David en PR #4; respuesta y commit f34b619 de CUM. La aprobación formal de Kelly no se presume a partir de un comentario.
- **Defectos y ambigüedades observados:** faltaba positivo de aprobación del donante; rechazo auditable sin evento con nombre; riesgo de fuerza bruta no registrado; informe de revisión ajena dentro de specs; argumento de originalidad sin comparación normativa detallada.
- **Resultado aplicado:** mínimo de identidad + representación revisadas por administrador en RF-IAM-04/I-IAM-11 y ESC-IAM-33/34/35; OrganizacionRechazada en contrato y ESC-IAM-27; RF-IAM-06 Posterior y ESC-IAM-36/37 para intentos fallidos. Se aclara sesión absoluta sin renovación, se normalizan espacios y se usa Especificado como estado documental local, sin equivaler a aprobado.
- **Investigación:** se recupera matriz de comportamiento normativo, reservas y soporte de Ley 2380. La fuente pública de EatCloud también exige ESAL/documentos, por lo que esa condición no puede presentarse como exclusiva. No se elimina la limitación de equivalencia no comprobada.
- **Foto histórica:** respuesta propuesta incluye versionOrganizacion e instante de consulta. Se mantiene pendiente si se necesita la foto en recepción: consultar datos actuales al emitir, aunque tengan versión, no reconstruye el pasado. Documentos/autoridad de receptoras se marcan POR VERIFICAR.
- **Revisión de CUM:** se comprobó corrección de fechas tipadas, conteo de loteId distintos y evento lógico/outbox con reentrega; nuevos ESC-CUM-30/31. El informe local se retira de la especificación; la [revisión publicada](https://github.com/kellysolanomt/RescateAlimentosColombia/pull/1#pullrequestreview-6122187731) conserva la discusión y [respuesta de David](https://github.com/kellysolanomt/RescateAlimentosColombia/pull/1#issuecomment-7294955118).
- **Validación ejecutada:** 8 requisitos / 37 escenarios / 8 filas IAM; auditor de copia con cuatro contextos: 0 errores y 36 avisos exclusivamente de RTM consolidada pendiente. Parser acepta CUM 31, DON 43, IAM 37 y RES 18 escenarios. Se conserva el conjunto de 32 IDs IAM anteriores y se agregan 5. Skill válida.
- **Cadena de Skills:** instrucciones leídas/aplicadas para revalidar el mismo cambio histórico de RN-01, 41aa593 → 0773b6a; evidencia en [cadena-rn01.md](../../../.opencode/skills/domain-modeler/evidence/cadena-rn01.md). No se presenta como nueva generación ni evaluación independiente.
- **Límites:** no hay pruebas de producto ni métricas medidas. Pendientes compartidos no se convierten en acuerdos; cambios quedan sujetos a nueva revisión del PR.

## PL-IAM-07 — Especificación previa a IAM E2

- **Fecha / autor / herramienta y modelo:** 2026-12-06 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Prompt:** [literal y reformulación aplicada](./prompts/PL-IAM-07.md). Técnica: rol con restricciones y contraste con contratos reales.
- **Entrada:** develop ba424fc, requisitos/dominio E1, constitución y puerto de autorización.
- **Ambigüedades:** alta administrativa pendiente; autorización de recogida/recepción bajo suspensión no definida; versión de evaluación no garantiza serialización.
- **Resultado:** spec/checklist y aclaraciones en specs/001-identity-access. No se cerraron pendientes ni se generó producto.
- **Validación:** script resolve-template ejecutado; extensiones ausentes, sin hooks; diff revisado. Sin pruebas de aplicación ni métricas medidas. El primer intento del resolvedor falló por permisos de Git Bash; se ejecutó con autorización del entorno.

## PL-IAM-08 — Diseño preliminar IAM E2

- **Fecha / autor / herramienta y modelo:** 2026-12-06 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Prompt y técnica:** [literal y reformulación](./prompts/PL-IAM-08.md); rol con restricciones y comparación con contratos reales.
- **Hallazgo:** JWT sin estado no cumple revocación inmediata; se propone sesión persistida. No se resuelven por analogía membresías ni continuidad bajo suspensión.
- **Artefactos:** plan/research/data-model/contracts/quickstart/secuencia de specs/001-identity-access y ADR-006 propuesta.
- **Verificación:** setup-plan.sh ejecutado con el resolvedor del proyecto; rama Git real comprobada (feature/identity-access-e2, aunque el script informa el nombre de carpeta 001-identity-access). Revisión documental y git diff --check. No se ejecutaron pruebas de aplicación ni render del diagrama.
- **Límites:** aclaraciones, investigación externa de bibliotecas, OpenAPI completo y tasks/analyze pendientes; sin implementación y sin afirmar métricas o revisión humana independientes.

## PL-IAM-09 — Contratos y tareas dependientes

- **Fecha / autor / herramienta y modelo:** 2026-12-06 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Prompt:** [literal, reformulación y resultados](./prompts/PL-IAM-09.md).
- **Técnica:** contraste código/spec y descomposición por dependencias.
- **Hallazgo:** fake bloquea operaciones existentes con organización no verificada; RES delega, pero esto no prueba una política acordada. Mantener aclaración.
- **Artefactos:** OpenAPI inicial de cuenta/sesiones y tasks.md con 20 tareas; ninguna implementación completada.
- **Verificación:** setup-tasks y check-prerequisites ejecutados; auditor E1 0 errores/0 avisos; diff sin errores. OpenAPI requiere validador especializado, aún no ejecutado.
- **Límites:** investigación criptográfica y aclaraciones pendientes; no completar ficticiamente fases Spec Kit ni declarar producto probado.

## PL-IAM-10 — Primer incremento ejecutable de cuenta y sesiones

- **Fecha / autor / herramienta y modelo:** 2026-12-06 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Prompt y refinamiento:** [solicitud literal, reformulación y ajuste de entorno](./prompts/PL-IAM-10.md).
- **Técnica:** fuentes primarias, pruebas de efectos previas al módulo y validación con persistencia real.
- **Entradas:** RF-IAM-01/02, contrato OpenAPI inicial, tareas T001/T004 a T010, puertos/UoW reales del repositorio.
- **Resultado:** registro, inicio/cierre, hash Argon2, JWT con sesión persistida revocable, duplicado concurrente y límite exacto; composición conserva fail-closed para autorización organizacional pendiente.
- **Verificación:** suite completa en Linux con PostgreSQL 16: 81 passed sin skips; Ruff/formato correctos; guard 0 violaciones/2 avisos conocidos; RTM 0 errores/0 avisos; OpenAPI válido. Evidencia y límites en validacion-e2.md.
- **Fallos de entorno:** Control de aplicaciones bloquea extensiones Windows; se usó Docker y TLS con raíces públicas, sin desactivar seguridad. No se atribuyen estos fallos a revisión humana de código.
- **Límites:** registro de organizaciones, autorización real, Skill/pytest-bdd y NFR siguen pendientes. No hay aprobación de PR ni revisión humana independiente de este incremento.

## PL-IAM-11 — Revisión cruzada y núcleo administrativo

- **Fecha / autor / herramienta y modelo:** 2026-12-06 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Prompt y técnica:** [solicitud y evidencia](./prompts/PL-IAM-11.md); revisión por HEAD, prueba aislada y reglas de dominio antes de adaptadores.
- **Revisiones:** #12 aprobado; #13 requiere corregir la afirmación de NFR cumplido por construcción. Validación conjunta aislada: 128 pruebas con PostgreSQL, sin editar ramas ajenas ni hacer merge remoto.
- **Implementación:** reglas puras de verificación/rechazo/reenvío/suspensión, criterios por perfil y control de versión; sin endpoints ni persistencia nueva de expedientes.
- **Pruebas:** fallo previo por importación ausente; después 15 nuevos casos, suite IAM y base 96 passed con PostgreSQL. Ruff/formato correctos, guard 0 violaciones/2 avisos de base; editor sin errores.
- **Límites:** alta de representantes y continuidad bajo suspensión siguen abiertas. La decisión devuelta aún no se persiste/publica; no declarar atomicidad de expediente implementada ni revisión humana ficticia.

## PL-IAM-12 — Expedientes, atomicidad y HTTP

- **Fecha / autor / herramienta y modelo:** 2026-12-06 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Prompt y refinamientos:** [solicitud y resultados](./prompts/PL-IAM-12.md); pruebas previas, invariantes y SQL real.
- **Defecto:** aceptación de evidencia propia por administrador miembro; prueba falló y se corrigió el servicio. RH-IAM-01 queda como detección automática pendiente de revisión humana.
- **Resultado:** solicitudes sin membresía, consulta aislada, evidencias, corrección/reenvío, decisiones/suspensión e historial/outbox atómicos; contrato previo y OpenAPI exportado.
- **Verificación:** 110 pruebas con PostgreSQL, sin skips; Ruff/formato correctos, tres OpenAPI válidos, guard 0 violaciones/2 avisos, RTM 0 errores/0 avisos, editor sin errores.
- **Límites:** altas, autorización intercontextos, Skill/pytest-bdd y NFR pendientes; fixtures no se presentan como procedimiento administrativo aprobado.

## PL-IAM-14 — Inicialización administrativa local

- **Fecha / autor / herramienta y modelo:** 2026-12-07 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Solicitud, refinamiento y fallo:** [PL-IAM-14](./prompts/PL-IAM-14.md).
- **Resultado:** comando local para promover una sola cuenta Activa existente, marcador durable y serialización de candidatos; sin promoción por HTTP.
- **Validación:** 140 pruebas con PostgreSQL sin omisiones; Ruff y guard correctos. Fixtures corregidas al estado real Deshabilitado; no alterar la migración 001.
- **Límites:** propuesta pendiente de revisión de Kelly, no ejecutada sobre cuentas reales; representantes y suspensión con RES aún pendientes.

## PL-IAM-13 — Autorización vigente y comprobación remota

- **Fecha / autor / herramienta y modelo:** 2026-12-07 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Solicitud y refinamiento:** [registro literal y evidencia](./prompts/PL-IAM-13.md); pruebas previas y contraste memoria/SQL.
- **Remoto:** develop ya contenido en IAM; no hay nuevos comentarios que pidan cambios a IAM. #13 sigue pendiente del ajuste documental del autor.
- **Resultado:** PUBLICAR/RESERVAR/ADMINISTRAR como servicio; permisos vigentes y administrador global, sin conexión HTTP todavía.
- **Defecto:** comparación de rol no compatible con SQL, detectada por prueba real y corregida; RH-IAM-02 pendiente de validación humana.
- **Validación:** 130 pruebas con PostgreSQL sin omisiones, Ruff/formato correctos, guard 0 violaciones/2 avisos conocidos. Sin NFR medidos ni integración intercontextos acreditada.

## PL-IAM-16 — Skill y BDD ejecutable

- **Fecha / autor / herramienta y modelo:** 2026-12-07 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Entrada y resultados:** [PL-IAM-16](./prompts/PL-IAM-16.md); [evidencia de la Skill](../../../skills/spec-to-tests/evidence/iam.md).
- **Resultado:** pytest-bdd, tags RF/RN/ESC preservados y normalizados como marcas, cinco escenarios originales ejecutados con servicios reales. El control de sensibilidad temporal detecta AssertionError en copia aislada.
- **Validación:** 156 pruebas con PostgreSQL sin omisiones; Ruff/formato, guard y validador de Skill correctos. Cinco BDD de 41 declarados, uno por RF MVP; no cobertura completa ni mediciones NFR.
- **Límites:** generación y comprobación por el mismo asistente; revisión humana de Kelly pendiente. La copia con defecto deliberado no se registra como error real de IA.

## PL-IAM-15 — Alta controlada de representantes

- **Fecha / autor / herramienta y modelo:** 2026-12-07 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Solicitud, contrato y pruebas:** [PL-IAM-15](./prompts/PL-IAM-15.md).
- **Resultado:** administrador ajeno asigna membresía derivada del perfil, con identidad/representación aceptadas, motivo, referencias y versión; auditoría local atómica. No verifica la organización ni concede rol global.
- **Validación:** 151 pruebas con PostgreSQL; Ruff/formato y dos OpenAPI correctos, guard 0 violaciones/2 avisos conocidos.
- **Límites:** propuesta para revisión de Kelly; suspensión e integración intercontextos, Skill/BDD y NFR pendientes. Consolidada debe actualizarla su responsable.

## PL-IAM-18 — Actor real e integración parcial RES/CUM

- **Fecha / autor / herramienta y modelo:** 2026-12-07 / Yeiner / Codex / GPT-6 (variante no expuesta).
- **Entrada y refinamientos:** [PL-IAM-18](./prompts/PL-IAM-18.md); contrato previo, casos rojos, implementación y regresión.
- **Resultado:** proveedor Actor valida sesión y representación vigentes, ignora cabeceras fake, conecta autorización en modo IAM y rechaza fake en producción.
- **Errores reales de pruebas:** firma donante inventada y expectativa de auditar prevalidación fuera del catálogo; corregidas las pruebas tras contrastar fuentes, sin cambiar shared/CUM.
- **Validación:** 223 pruebas con PostgreSQL, Ruff/formato correctos, guard 0 violaciones/4 avisos revisados. RES usa inventario fake; CUM usa reglas sin Gemini real.
- **Pendientes:** DON real, suspensión recogida/recepción, NFR y revisión de Kelly; no afirmar integración completa.

## PL-IAM-19 — Revisión del equipo tras el merge de IAM

- **Fecha / autor / herramienta:** 2026-12-08 / Yeiner / Codex-GPT-6 (variante no expuesta).
- **Entrada y secuencia:** [PL-IAM-19](./prompts/PL-IAM-19.md), conversación compartida por el usuario y [comentario de David](https://github.com/kellysolanomt/RescateAlimentosColombia/pull/16#issuecomment-7498272821).
- **Corrección:** perfil antes de UUID SQL; solicitante persistido también tiene conflicto aunque no sea miembro. Límite de entrada y diagnósticos sin secretos.
- **Validación:** 229 pruebas con PostgreSQL; Ruff/formato, guard 0 violaciones/4 avisos. RTM 0 errores/6 avisos de consolidada pendiente.
- **Revisión cruzada:** #18 aprobado tras siembra reproducida; #15 conserva bloqueos de Kelly y #13 ya fusionado. Propuesta a RES requiere receptora_id para recogida, sin tocar shared/RES aquí.

## PL-IAM-20 — Pruebas IAM sobre DON real

- **Fecha / autor / herramienta:** 2026-12-08 / Yeiner / Codex-GPT-6 (variante no expuesta).
- **Evidencia:** [PL-IAM-20](./prompts/PL-IAM-20.md); rama de Kelly 823c351 más arreglo IAM 8aec9f7 en copia aislada.
- **Resultado:** 101 pruebas IAM pasan con PostgreSQL, incluidas preparación/saldo por API pública de DON y cabeceras Bearer. Se acepta técnicamente la adaptación que Kelly ya incluyó; no duplicarla ni modificar su rama.
- **Límites:** no es la suite completa ni el flujo de recogida/recepción; no sumar con las 229 pruebas de la base develop anterior.

## PL-IAM-21 — Contrato IAM–RES para Jose

- **Fecha / autor / herramienta:** 2026-12-08 / Yeiner / Codex-GPT-6 (variante no expuesta).
- **Entrada y refinamiento:** [PL-IAM-21](./prompts/PL-IAM-21.md), incluida la preferencia explícita por revisores distintos.
- **Resultado candidato:** keyword receptora_id en puerto/fake/IAM, control de recogida por estado de receptora y excepción de recepción para representante activo Suspendida; sin editar RES.
- **Validación:** 242 pruebas con PostgreSQL; Ruff/formato y guard correctos, 0 errores RTM/8 avisos de consolidada. Prueba SQL de recepción y membresía; pendiente llamada RES y revisión de Jose, sin afirmar flujo completo.

## PL-IAM-22 — Revisiones y estado de evidencia exportada

- **Fecha / autor / herramienta:** 2026-12-08 / Yeiner / Codex-GPT-6 (variante no expuesta).
- **Entrada y verificaciones:** [PL-IAM-22](./prompts/PL-IAM-22.md); sincronización con develop 5cb249c.
- **Revisiones:** #21 aprobado tras reproducir robustez y siembra; #15 aprobado adicionalmente tras 226 pruebas PostgreSQL. No sustituir aprobación pendiente de Kelly ni hacer merge remoto.
- **Evidencia IAM:** [índice](../../ai-sessions/iam/README.md) enlaza registros ya versionados y mantiene pendiente la decisión del equipo sobre exportaciones originales. No presentar un resumen como transcript completo.

## PL-IAM-23 — DON integrado y base develop

- **Fecha / autor / herramienta:** 2026-12-08 / Yeiner / Codex-GPT-6 (variante no expuesta).
- **Entrada y estado:** [PL-IAM-23](./prompts/PL-IAM-23.md); develop 6c2202f con #19/#15/#22 fusionados. #20 cambia su base a develop.
- **Validación:** 445 pruebas con PostgreSQL sin omisiones; Ruff/formato correctos. No acredita recorrido completo de recogida con IAM mientras RES no pase receptora_id.
- **Pendientes:** revisión/adaptación Jose, ADR-006, clave en Compose, NFR y cierre de evidencias/documentación.
## PL-IAM-24 — ADR y configuración de clave IAM

- **Fecha / autor / herramienta:** 2026-12-08 / Yeiner / Codex-GPT-6 (variante no expuesta).
- **Entrada y alcance:** [PL-IAM-24](./prompts/PL-IAM-24.md).
- **Resultado:** ADR-006 refleja la implementación, alternativas, coste transaccional y límites de gestión de claves; Compose propaga IAM_JWT_KEY sin valor real versionado.
- **Límites:** ADR aún Propuesto; sin cambios en RES, sin rotación gradual ni mediciones NFR. Validación de configuración no equivale a despliegue.

## PL-IAM-25 — Comentario de Kelly en PR #23

- **Fecha / autor / herramienta:** 2026-12-08 / Yeiner / Codex-GPT-6 (variante no expuesta).
- **Entrada y contraste:** [PL-IAM-25](./prompts/PL-IAM-25.md).
- **Resultado:** contrato de frontera documenta Actor administrador global sin organización, guard de perfil, membresía al seleccionar organización y 422 sin selección para no administradores.
- **Alcance:** solo documentación; sin cambios de comportamiento ni nueva ejecución de la suite funcional. Kelly debe actualizar su revisión formal CHANGES_REQUESTED.

## PL-IAM-26 — Integración de cierre y limitaciones de IA

- **Autor / herramienta:** Yeiner / Codex-GPT-6 (variante no expuesta).
- **Solicitud, secuencia y evidencia:** [PL-IAM-26](./prompts/PL-IAM-26.md).
- **Resultado:** suite integrada 447 aprobadas con PostgreSQL; nueva regresión aislada 1 aprobada, con saldo y auditoría íntegra. Se revisan #26/#27; el equipo los fusionó durante el trabajo.
- **Aporte al informe:** [limitaciones de IA](./limitaciones-ia-e2.md), con ejemplos RH-IAM y límites funcionales/NFR/exportaciones.
- **Pendientes honestos:** NFR, carrera concurrente, consolidación RTM y exportación nativa de sesión; no se cierran por urgencia.

## PL-IAM-27 — Arranque E3 y secuencia de commits

- **Fecha / autor / herramienta:** 2026-12-13 / Yeiner / Codex (modelo específico no verificado).
- **Solicitud y contraste:** [PL-IAM-27](./prompts/PL-IAM-27.md).
- **Resultado:** develop actualizado a 7e05888 sin conflictos; E2 ya tiene rama y tag. Nueva rama feature/iam-e3 y [plan de actividades](./plan-e3.md).
- **Validación:** planificación contrastada con plan E3 fusionado, avances RES y PR #33. Sin pruebas de producto en esta iteración documental.

## PL-IAM-28 — SPA compartida por incrementos

- **Fecha / autor / herramienta:** 2026-12-13 / Yeiner / Codex (modelo específico no verificado).
- **Entrada y ejecución:** [PL-IAM-28](./prompts/PL-IAM-28.md).
- **Incremento inicial:** base React/Vite/TypeScript y dependencias bloqueadas; build correcto, instalación npm sin vulnerabilidades reportadas. Acceso IAM, conexión RES y Docker se separan en commits posteriores.
- **Entorno:** Node LTS portable verificado por SHA-256 y certificados del sistema para npm; sin instalación global ni TLS desactivado.
- **Cierre del incremento web:** cinco commits funcionales separados; 13 pruebas frontend y build correctos; 470 pruebas backend con PostgreSQL. Humo real por nginx de registro/login/solicitud/logout y revocación comprobada. Docker build completo bloqueado por DNS al descargar Node; configuración y proxy sí comprobados. Guía de integración en web/README.md; evidencias detalladas en PL-IAM-28.

## PL-IAM-31 — Skill y continuidad IAM–RES

- Fecha / autor / herramienta: 2026-12-14 / Yeiner / Codex (modelo específico no verificado).
- Entrada y resultados: [PL-IAM-31](./prompts/PL-IAM-31.md).
- Skill edge-case-tests: tres mutaciones detectadas con controles restaurados correctos.
- Acuerdo de continuidad: [IAM–RES](./acuerdo-suspension-res-e3.md).
## PL-IAM-30 — Dataset y referencias IAM

- **Fecha / autor / herramienta:** 2026-12-14 COT / Yeiner / Codex (modelo específico no verificado).
- **Solicitud y proceso:** [PL-IAM-30](./prompts/PL-IAM-30.md).
- **Dataset:** cinco tareas con archivos permitidos y nodos pytest nuevos; validador estático 0 errores/0 avisos. Base 77f8b16: 0 errores/5 avisos de nodo ausente.
- **Referencias:** cinco soluciones generadas en esta sesión, en copias aisladas. Aceptación verde → mutante/restauración de src rojo → referencia restaurada verde. No se aplican las propuestas al producto.
- **Evaluación:** mantener separados los resultados deterministas, una reproducción de parches, una generación independiente, las notas Gemini y la calificación humana.

## PL-IAM-32 — Juez Gemini de IAM

- Fecha / autor / herramienta: 2026-12-14 / Yeiner / Codex (modelo específico no verificado).
- Ejecución: [PL-IAM-32](./prompts/PL-IAM-32.md).
- Resultado: cinco referencias aprobadas por Gemini y doble grader; calificación humana pendiente. Clave local ignorada por Git.
## PL-IAM-29 — Seguridad V1 por HTTP

- **Fecha / autor / herramienta:** 2026-12-13 COT / Yeiner / Codex (modelo específico no verificado).
- **Solicitud y secuencia:** [PL-IAM-29](./prompts/PL-IAM-29.md).
- **Resultado:** siete escenarios, nueve casos de seguridad ejecutados contra API real con JWT y PostgreSQL; antes 19d098d y después 7e05888 pasan. IAM/shared son idénticos entre 7e05888 y la base 471f3e2; no se atribuye el nuevo CUM a esa imagen local.
- **Artefactos:** tests/security/test_iam_http.py, docs/security/vector-iam.md y reportes UTF-8 de ambas corridas. CI recibe la clave sintética de su propia API para probar expiración correctamente.
- **Límite:** sin nuevo hallazgo productivo, NFR ni carrera concurrente. Firma/fechas y membresía de casos específicos se preparan como fixtures en la BD de prueba; no se simula la autorización HTTP.

## PL-IAM-33 — Cierre documental

- Fecha / autor / herramienta: 2026-12-14 / Yeiner / Codex (modelo específico no verificado).
- Detalle: [PL-IAM-33](./prompts/PL-IAM-33.md).
- PR #35, #37 y #38 fusionados. Guía humana preparada; informe fuera del repo. Notas humanas pendientes del evaluador.

## PL-IAM-34 — Calificación humana y discrepancias

- Fecha / autor / herramienta: 2026-12-14 / Yeiner / Codex (modelo específico no verificado).
- Detalle: [PL-IAM-34](./prompts/PL-IAM-34.md).
- Notas recibidas: 5/5/5, 5/5/5, 5/5/5, 4/5/3, 5/4/3. Calibración ejecutada, promedio 4,6/5 y aprobación humana 3/5.
- Corrección: ImportError en 04/05 no demuestra sensibilidad semántica; RH-IAM-07.

## PL-IAM-35 — Sensibilidad semántica adicional

- Fecha / autor / herramienta: 2026-12-14 / Yeiner / Codex (modelo específico no verificado).
- Detalle: [PL-IAM-35](./prompts/PL-IAM-35.md).
- Cuatro mutantes detectados por aserción; controles restaurados 0. Suites IAM 94 aprobadas por referencia. Notas humanas y Gemini preservadas.

## PL-IAM-36 — Procedencia, acuerdo y amenazas

- Fecha / autor / herramienta: 2026-12-14 / Yeiner / Codex (modelo específico no verificado).
- Detalle: [PL-IAM-36](./prompts/PL-IAM-36.md).
- PR #43 revisado y fusionado. Metadatos y escape NFC verificados; aceptación RES enlazada a fuente escrita y ensayo. Modelo de amenazas consolidado.
- Nueve pruebas de calibración pasan; dataset 0 errores/0 avisos; notas humanas intactas.

## PL-IAM-37 — Revisiones y balance final

- Fecha / autor / herramienta: 2026-12-15 / Yeiner / Codex (modelo específico no verificado).
- Detalle: [PL-IAM-37](./prompts/PL-IAM-37.md).
- Revisiones de cierre #45/#46/#49/#51/#52; balance IAM aportado. No se inventan ejecuciones, notas ni métricas globales pendientes.

## PL-IAM-38 — Adaptación visual incremental desde Figma

- Fecha / autor / herramienta: 2026-12-16 / Yeiner / Codex (modelo específico no verificado).
- Instrucción del usuario: «dale, empieza, pero al menos ya tienes una idea de cómo queremos que se vea».
- Contexto: exportación local `code.zip`, prototipo React 19/Tailwind con datos y autorización simulados. Se adapta presentación a React 18 existente, sin importar su configuración, dependencias, categorías, códigos de recogida ni almacén de demostración.
- Primera iteración: tokens visuales, superficies y espaciado en una hoja separada; se mantienen DM Sans/Fraunces, fotografías y logo del equipo.
- Refinamiento: UUID público del registro separado del aviso transitorio y botón de copia, con alternativa manual al denegar el portapapeles; UUID de la organización activa también copiable. Sin almacenamiento local, tokens expuestos ni nuevo endpoint de perfil.
- Navegación: enlaces a secciones reales por perfil, sin ocultar/desmontar formularios ni sustituir permisos del servidor. No se modifican carpetas de DON, RES o CUM.
- Validación intermedia: 39 pruebas aprobadas antes de navegación. El primer intento de Vitest no pudo crear procesos por EPERM; repetición fuera del aislamiento. Al agregar navegación, una prueba consultaba «Mis reservas» por texto y encontró enlace y título: se corrigió la consulta por rol y se comprueba también el destino del enlace, sin retirar la verificación del 403.
- Observación del navegador: el patrón anterior `[0-9a-fA-F-]{36}` no compila con la bandera HTML `v`. Se sustituye en los formularios IAM por la estructura UUID 8-4-4-4-12, manteniendo la validación del servidor y los mismos endpoints.
- Pendiente de etapas posteriores: distribución detallada de cada contexto y UUID de usuario en perfil autenticado; el contrato de sesión actual no devuelve ese identificador y no se modifica el backend para inventarlo.
- Cierre de esta iteración: 40 pruebas web aprobadas en 11 archivos y `npm run build` correcto (TypeScript + Vite). La vista previa local se recompiló. La apertura de una pestaña adicional falló en la herramienta de navegador: no se declara una revisión visual completada ni una prueba de punta a punta nueva.

### Seguimiento — La primera adaptación no cambiaba suficientemente el acceso

- Retroalimentación literal: «no veo los cambios, todo está visualmente igual».
- Corrección: se reemplaza la composición fotográfica del acceso por un panel verde, recorrido de tres pasos y formulario lateral; ilustración SVG `HarvestArt` del ZIP adaptada como `Cosecha`, sin Tailwind ni dependencias nuevas. En móvil el panel se compacta y el formulario queda debajo. Fuentes locales y logo del equipo conservados.
- La primera iteración era una base visual, no una réplica terminada; el fallo fue presentar un avance demasiado sutil para la pantalla que el usuario estaba observando.
- Validación posterior: 40 pruebas aprobadas y compilación correcta; navegador recargado y contenido nuevo confirmado en la vista de acceso. HTTP 200 en web y salud de API a través del proxy. Servidores iniciados en segundo plano, sin borrar PostgreSQL ni exponer configuración privada.

### Seguimiento — Trasladar el espacio de trabajo, no solo el acceso

- Retroalimentación: el usuario comparó el panel de donante de Figma con la selección de organización existente y señaló que no se había revisado correctamente la referencia. El cambio anterior se concentró equivocadamente en el acceso, no en esa estructura.
- Revisión de la exportación: `App` del ZIP usa barra lateral de 248 px, cabecera con organización, vista Inicio, destacado con ilustración y navegación por perfil. Sus métricas, perfiles intercambiables y recogidas son demostrativos y no se importan.
- Adaptación: `EspacioTrabajo` y `InicioTrabajo` en IAM; navegación real entre Inicio, DON, RES, organización, CUM y ayuda. Nombre, perfil y estado provienen del contexto autorizado por IAM. Antes de elegir organización se conserva el flujo UUID, ahora dentro de la misma estructura visual.
- Integración: los módulos siguen montados al navegar para conservar formularios y códigos en memoria. Seleccionar lote abre RES y consultar expediente abre CUM; cambiar organización o cerrar sesión sigue desmontando y limpiando el contexto. Ningún archivo interno de DON, RES o CUM fue modificado.
- Las tarjetas de Inicio son accesos a funciones reales, no conteos de demostración. No se añaden endpoints ni se derivan autorizaciones del menú.
- Pruebas: se conserva la validación de catálogo actualizado, 401/403, prevalidación sin publicación, recepción con aviso v1, consulta repetida de expediente y limpieza de contexto. El ensayo de publicación verifica además conservar «Arroz» al pasar por Inicio y volver a DON.
- Corrección de generación: `exact: true` no existe en `ByRoleOptions`; Vitest ejecutaba las pruebas, pero TypeScript lo rechazó. Se retira esa opción (las cadenas de `name` ya son exactas) y se vuelve a compilar.
- Revisión del navegador: panel del donante capturado en una pestaña de prueba con respuestas HTTP controladas y token ficticio; se revisa composición visual, no se atribuye ese ensayo a una integración real con PostgreSQL ni a una organización autenticada de producción.
- Cierre: 40 pruebas en 11 archivos aprobadas, TypeScript y compilación Vite correctos. A 390 px el contenido no excede el ancho del navegador y la navegación pasa a disposición móvil. La prueba visual se mantiene separada de la pestaña del usuario y sus rutas controladas se retiran al terminar.

## PL-IAM-39 — Registro y acceso a organizaciones comprensibles

- Fecha / autor / herramienta: 2026-12-16 / Yeiner / Codex (modelo específico no verificado).
- Instrucción del usuario: «Me gustaría que en ese formulario el tipo de identificación sea una lista a escoger»; señaló además que la selección por UUID y la mezcla de consulta y registro no resultaban intuitivas.
- Cambio: tres recorridos excluyentes (entrar, registrar y consultar) con tarjetas descriptivas, sin mostrar todos los formularios al tiempo. El acceso administrativo se separa en un desplegable. Se mantiene el mismo UUID de organización y su comprobación en IAM, explicado como código, distinto del NIT y del UUID del usuario.
- Registro: grupos de datos y contacto, desplegable de tipo NIT/CC/CE/Otro; Otro permite conservar tipos no listados sin restringir el contrato abierto existente. Estas opciones son ayudas de captura, no nuevos requisitos legales ni aprobación automática de ESAL o donantes.
- Persistencia y límites: los borradores permanecen en memoria al cambiar de recorrido; no se guarda token ni formulario en almacenamiento del navegador. Sin listado inventado de organizaciones ni modificación del backend.
- Validación: 45 pruebas web aprobadas en 12 archivos y compilación TypeScript/Vite correcta. Cuatro casos verifican el cuerpo HTTP de NIT, CC, CE y Otro; una prueba verifica la separación de recorridos, conservación de borrador y ausencia de peticiones al navegar.
- Navegador: inspección de la pantalla de registro y selección de NIT en una pestaña con sesión de prueba controlada; sin enviar una solicitud real. Se conserva la validación administrativa 403/conflicto de versión de las pruebas existentes.

## PL-IAM-40 — Acceso administrativo y acciones sin resultados simulados

- Fecha / autor / herramienta: 2026-12-16 / Yeiner / Codex (modelo específico no verificado).
- Instrucción del usuario: mejorar mucho la UX, que todo botón visible funcione, distinguir el acceso administrativo y aclarar si una sesión puede representar varias organizaciones, sin contrariar los acuerdos del grupo.
- Inspección: respuesta de sesión sin rol global; consulta de organización solo para administración o membresía activa; autorización por operación exige membresía, rol y estado. Se conserva el modelo multiorganización y no se inventa un listado.
- Error corregido: el texto de PL-IAM-39 prometía seguimiento de solicitud al solicitante; `_visible` no concede acceso solo por solicitar. Se explica que el código debe entregarse a la revisión y que el acceso posterior requiere representación o administración. No se modifica esa regla para hacer pasar la interfaz.
- Implementación: entrada administrativa explícita desde acceso/cabecera, guía por etapas, documentos y representación visibles, decisión obligatoria sin valor de aprobación preseleccionado, estados incompatibles explicados y deshabilitados, errores por códigos conocidos y datos de la organización ya consultada prellenados. Abrir una vista no acredita el rol.
- Acciones existentes DON/RES/CUM: instrucciones sobre qué hace publicar, prevalidar, elegir lote, reservar, guardar código, confirmar recepción y abrir expediente. Se mantienen las integraciones sin modificar archivos internos de otros contextos.
- Pruebas: 52 web aprobadas y compilación correcta; 18 de `test_actor_integrado.py`/`test_expedientes.py` aprobadas. Se verifica el cuerpo HTTP de evidencia, representante, aprobación/rechazo y que un 403 no se convierta en éxito.
- Verificación PostgreSQL de solo lectura: admin demo activo con administración global; donante y receptora demo activos sin ese atributo. La primera consulta usó erróneamente `correo`; al revisar la migración se corrigió a `correo_normalizado`. Sin lectura de hashes ni credenciales, sin cambios en cuentas.
- Revisión visual: sesión y organización controladas en pestaña aparte para inspeccionar la guía administrativa; no se crea un administrador, ni se aprueba una organización real como parte de esa captura. Matriz de acciones y límites en `ux-flujos.md`.
- Refinamiento tras inspeccionar la captura: se evita una página con los tres formularios administrativos completos; pasos Documentos/Representante/Decisión conservan sus datos y solo muestran uno. La guía se contrae al abrir el expediente. El foco y el desplazamiento acompañan la navegación; Ver expediente mantiene su foco específico.
- El Inicio de una organización no verificada conduce a revisar su estado, no invita a una publicación o reserva nueva. No se bloquea globalmente el cierre de entregas tras suspensión: esa decisión sigue en el servidor.

## PL-IAM-41 — No mostrar administración por una elección de vista

- Fecha / autor / herramienta: 2026-12-16 (sesión de trabajo; ejecución UTC del día siguiente) / Yeiner / Codex (modelo específico no verificado).
- Reporte del usuario: «desde una cuenta normal puedo dar al Acceso para administradores de la plataforma».
- Diagnóstico: las operaciones ya requerían autorización, pero la UI ofrecía abrir la vista sin conocer el permiso global. El contrato de inicio solo devolvía el token y su expiración. No era suficiente esconder una opción según el correo o un estado inventado en el navegador.
- Especificación incremental: RF-IAM-02/03, ESC-IAM-48/49 y RTM propia actualizados. Nueva lectura autenticada `GET /iam/sesiones/actual`, sin escrituras ni cambios de reglas, que obtiene usuario actual y permiso de `ServicioIdentidad.autenticar`. OpenAPI y tipos IAM regenerados para el incremento, conservando los demás contratos.
- Prueba previa: GET devolvía 405 (método aún no implementado); la prueba exigía 401 sin sesión y lectura autorizada con sesión. Tras implementar, verifica también cambio vigente de permiso, cabecera de perfil falsa, correo «admin» sin rol y sesión revocada.
- UI: consulta el permiso antes de aceptar el ingreso, no muestra las entradas de cabecera/formulario a una cuenta normal y rechaza el acceso administrativo previo al login si el servidor no lo confirma. Ante lectura inválida o permiso denegado se revoca la sesión recién creada; no se abre el panel. La autorización de cada operación sigue en el servidor.
- Validación: 56 pruebas web, 94 IAM aprobadas (21 de integración deseleccionadas), compilación, Ruff y guard hexagonal sin violaciones. Auditor RTM: 0 errores, 23 avisos de consolidación; no se edita la matriz consolidada ajena.
- HTTP real: con las cuentas demo existentes, la consulta informa donante=false y admin=true; ambas sesiones de prueba se cerraron. No se mostraron credenciales ni tokens. API local reiniciada conservando BD y claves; desplegar API y SPA juntas.

## PL-IAM-42 — Nombre de la persona autenticada en la cabecera

- Fecha / autor / herramienta: 2026-12-17 / Yeiner / Codex (modelo específico no verificado).
- Petición: mostrar el nombre de quien se registra y no únicamente «Tu cuenta».
- Cambio: la cabecera recibe `identidad.nombre` de la lectura autenticada de sesión; el avatar usa las iniciales de esa persona. Al seleccionar organización, su nombre y el perfil aparecen debajo sin sustituir el nombre personal. Se conserva «Tu cuenta» solo como alternativa si no se dispone de un nombre.
- Alcance: presentación, sin nueva petición ni cambio de contratos, permisos o persistencia. No se deduce el nombre del correo ni se guarda en almacenamiento local.

## PL-IAM-43 — Mis organizaciones, sin copiar UUID

- Fecha / autor / herramienta: 2026-12-17 / Yeiner / Codex (modelo específico no verificado).
- Petición: «Ingresar → ver Mis organizaciones → elegir una → trabajar»; tarjetas con nombre, participación y estado, entrada automática con una y registro si no hay ninguna.
- Diseño: proyección mínima en dominio, puerto de lectura propio IAM y adaptadores memoria/SQL. GET `/iam/organizaciones/propias` usa el actor autenticado, membresía activa y rol compatible; sin datos de terceros, sin privilegio global para ampliar el listado, sin escrituras ni migración.
- UI: tarjetas y estados, caso vacío, reintento de carga, reconsulta de detalle al elegir, automático solo en la primera selección de sesión. Cambiar organización permite quedarse en el selector. El código sigue como opción secundaria; no se simulan membresías ni aprobaciones.
- Revisión preventiva: cambiar a Registrar durante una consulta pendiente no debe disparar una entrada automática tardía. Referencias de visibilidad y cancelación mantienen esa intención y evitan recargas al alternar los formularios.
- Validación: 62 pruebas web, 96 IAM aprobadas y 22 de integración deseleccionadas; una prueba PostgreSQL de filtrado real aprobada en base temporal creada y eliminada para el ensayo. Compilación y Ruff correctos. RTM 0 errores/23 avisos consolidados; guard hexagonal 0 violaciones/4 avisos existentes.
- HTTP real: donante=1, receptora=1, administrador sin membresía=0 organizaciones propias. Sesiones de prueba revocadas, sin credenciales expuestas. API local reiniciada con los datos y claves existentes.
- Visual: captura separada con dos organizaciones controladas y prueba móvil a 390 px sin desbordamiento. Se retiran las respuestas simuladas al terminar. El listado no es una nueva bandeja administrativa ni resuelve el seguimiento de solicitudes sin membresía.

## PL-IAM-44 — Seguimiento propio sin introducir códigos

- Fecha: 2026-12-17. Herramienta: Codex; modelo de esta sesión no expuesto por la herramienta, no se atribuye una versión concreta.
- Solicitud del usuario: «solo quiero que aparezca una tarjeta mostrando el estado de la solicitud y ya. Quizas dando clic en la solicitud ahí si mirar los detalles de todo. No quiero que me sigan pidiendo el codigo de la solicitud».
- Aplicación: separar seguimiento propio y autorización operativa. Especificar primero dos lecturas por solicitante autenticado; implementar puertos, persistencia en memoria/PostgreSQL, API sin caché, tipos y tarjetas. No conceder membresía ni leer evidencias internas. Actualizar ESC-IAM-52/53 y RTM del contexto.
- Iteración: la prueba de navegación encontró que el nombre accesible del botón incluía su descripción; se añadió una etiqueta explícita. Vitest requirió ejecución con permiso para crear procesos y dos trabajadores. La comprobación HTTP se corrigió para usar accessToken, el campo del contrato, en lugar de token; no se modificó autenticación para acomodar el script.
- Resultado: 66 pruebas web y build correctos; 98 pruebas IAM sin integración, 23 deseleccionadas; una prueba SQL adicional pasa en base temporal eliminada al terminar; Ruff sin errores. Las pruebas verifican aislamiento entre cuentas, rechazo a solicitudes ajenas incluso con administración, revocación y ausencia de permisos operativos nuevos.
- HTTP local real: admin sin autoría lista cero; donante y receptora listan una solicitud cada uno y consultan su detalle. Sesiones de comprobación cerradas. API reiniciada y SPA compilada en el despliegue local.
- Auditorías: RTM 0 errores/23 avisos de consolidación; hexagonal 0 violaciones/4 avisos existentes. No se edita la RTM consolidada ni se presenta esto como revisión cruzada o merge.
## PL-IAM-45 — Bandeja de revisión y entrada administrativa por identidad

- Fecha: 2026-12-17. Herramienta: Codex. Técnica: diagnóstico por código y pruebas de autorización antes de comprobar el navegador.
- Solicitud literal: «Pero se supone que el administrador es el que tiene accesoa ver las solicitudes y demás no? y no aparece, aparece como si fuera cualquier otro tipo de usuario».
- Hallazgo: el permiso administrativo ya existía, pero App requería además escoger el modo administrativo antes de ingresar; la revisión ofrecía consulta individual por UUID, no una bandeja. Se corrige la navegación a partir de administradorGlobal confirmado por el servidor.
- Implementación: GET /iam/revision/solicitudes exclusivo de administración global activa, resúmenes paginados de 50, sin caché. Tarjetas abren el expediente existente con documentos, representante y decisión; sin aprobar automáticamente, sin ampliar las listas propias ni cambiar conflicto de interés. La alternativa por código queda plegada.
- Iteración de pruebas: el nuevo GET consumía respuestas secuenciales de las pruebas unitarias antiguas de formularios. Se aísla la bandeja en esas pruebas y se prueba su integración real de componentes en App, además de pruebas propias. Se abren explícitamente las opciones por código en los casos antiguos. Un fallo de arranque de trabajadores motivó repetir Vitest secuencialmente, sin subir timeouts.
- Validación: 69 pruebas web y build aprobados; 99 IAM sin integración; prueba SQL de bandeja y denegación aprobada en base temporal eliminada al finalizar. Ruff sin errores. RTM 0 errores y 23 avisos de consolidación; hexagonal 0 violaciones y 4 avisos existentes.
- HTTP local real: admin lee 5 resúmenes; donante y receptora reciben 403. Sesiones de comprobación HTTP cerradas. En navegador, el ingreso común de admin abre la bandeja y una tarjeta pendiente abre documentos, representante y decisión. No se registran evidencias ni se decide sobre datos del usuario durante esta comprobación; se cierra la sesión al terminar.
## PL-IAM-46 — Lista administrativa, búsqueda y perfil desplegable

- Fecha: 2026-12-17. Herramienta: Codex. Técnica: incremento por contrato y verificación de casos de escala, sin atribuir una prueba funcional a una medición de rendimiento.
- Solicitud del usuario: «más una lista, incluso un buscador ... solicitudes organizadas por fechas ... botones que me filtren entre peticiones pendientes, las ya aprobadas»; «quitar laparte de Acceso para revisión administrativa»; «Cerrar sesión y cambiar organización ... un menú desplegable ... nombre del perfil o ... bolita».
- Implementación: búsqueda literal por nombre, filtro de estado y orden por fecha aplicados en memoria y SQL antes de paginar; respuesta con total y fechaSolicitud. Se reutiliza el movimiento SolicitudCreada existente, sin migrar ni inventar fechas. Lista semántica tabular con filtros, búsqueda explícita, páginas y recorrido de expedientes. Default Pendientes; Aprobadas mapea Verificada.
- Acceso único: se elimina la selección administrativa y su parámetro en Acceso, no la comprobación de identidad. Perfil con nombre/avatar abre acciones; Escape restaura foco, clic fuera o una acción cierran el menú. Sesión y permisos siguen en IAM.
- Validación: 70 pruebas web aprobadas y compilación TypeScript/Vite correcta; 100 pruebas IAM sin integración, 24 deseleccionadas. Prueba con 1001 registros en memoria comprueba orden, página sin duplicados, filtros previos y búsqueda literal. Una prueba PostgreSQL aislada comprueba consulta filtrada, fecha registrada y entradas especiales; base temporal eliminada. No se presenta como carga de mil usuarios ni certificación de rendimiento.
- Correcciones durante validación: se retiró exact de dos consultas getByRole porque no pertenece a ByRoleOptions. Inspección visual detectó estilos globales que oscurecían el disparador del perfil: se ajustó especificidad y contraste. La guía administrativa queda plegada para priorizar los resultados.
- Navegador real: admin ve tres solicitudes pendientes y dos aprobadas al cambiar de filtro, fechas del servidor y menú funcional. Ancho móvil 390 px sin desbordamiento horizontal global. Sin decisiones ni cambios sobre las organizaciones del usuario.
- Auditorías: RTM 0 errores/23 avisos de consolidación; hexagonal 0 violaciones/4 avisos existentes. Los avisos no se presentan como errores corregidos.
## PL-IAM-47 — Rediseño de producto por rol, estado y divulgación progresiva

- Fecha: 2026-12-17. Herramienta: Codex; identificador exacto del modelo no expuesto. Técnica: rol Senior Product Designer/Frontend Engineer, invariantes explícitas y refactor incremental con contratos y pruebas.
- Solicitud literal (extractos): «Cada usuario debe ver ÚNICAMENTE lo que necesita según su rol, su organización activa y sus permisos»; «NO rompas ni elimines la lógica de negocio, validaciones del servidor ni permisos existentes»; «En el flujo del solicitante: NO pidas adjuntar archivos/documentos».
- Plan comunicado antes de cambios masivos: header/navegación por rol, solicitudes para cuentas sin organización y verificación administrativa; después presentación operativa y comprobación de escritorio/móvil. Se aclaró que una nota no sustituye los respaldos exigidos por el backend.
- Cambio de lectura mínimo: GET administrativo de expediente proyecta datos existentes y conflicto desde el dominio; no se cambia dominio, persistencia, permisos, eventos ni contratos de escritura. El solicitante no sube archivos. Datos enviados y validaciones externas aparecen separados; formularios avanzados solo bajo demanda, aprobación bloqueada por faltantes/conflicto y justificación obligatoria.
- Producto: header con máximo cuatro destinos por rol, cero/una/varias organizaciones, estado semántico con texto/color, menú de cuenta con cambio solo si hay varias. Publicación bajo demanda conserva borrador; categorías usan nombres del piloto y códigos originales. Catálogo en tarjetas, código de recogida destacado junto a la reserva, datos técnicos secundarios y trazabilidad accesible desde lotes/reservas. Sin operaciones nuevas en Pendiente/Rechazada; cierres conservados en Suspendida.
- Error real corregido: al resolverse un listado vacío podía sustituirse el botón de registro durante una interacción. Se usó selección manual estable y claves de botones; la prueba de registro sin membresías vuelve a pasar. La revisión anterior parecía esperar adjuntos nunca pedidos; queda registrada la observación humana como RH-IAM-12. Las pruebas administrativas se trasladaron al nuevo expediente, conservando 403/409, rechazo false, evidencia, representación, suspensión y ausencia de POST duplicado tras refresco fallido.
- Validación final: 77 pruebas web en 18 archivos; TypeScript/Vite correctos. 100 pruebas IAM sin integración, 24 deseleccionadas. Prueba PostgreSQL aislada de bandeja/proyección, autoría y permiso aprobada; base temporal eliminada. Ruff sin errores; RTM 0 errores y 23 avisos de consolidación; hexagonal 0 violaciones y 4 avisos existentes.
- Inspección local real: admin abre solicitud pendiente en dos columnas con cero inputs file y solo dos destinos; no se decide ni se registra evidencia sobre datos reales. Donante entra automáticamente, ve cuatro destinos, lotes y resúmenes reales de página, sin confirmación de recepción. Receptora entra al catálogo con tres destinos. Menú no ofrece cambio cuando solo tiene una organización. Móvil a 390 px sin desbordamiento horizontal global en la vista comprobada. Sesiones de comprobación cerradas.
- Límites preservados: código de recogida solo en creación; no se fabrican códigos antiguos ni métricas globales a partir de una página. La integración requiere API y SPA juntas y revisión cruzada; no se modifican tags publicados ni informes/evals de entregas anteriores. Diseño documentado en ux-producto.md.
## PL-IAM-48 — Explicar bloqueo y sugerir la validación que falta

- Fecha: 2026-12-17. Herramienta: Codex. Solicitud literal: «No me deja Guardar representante ni aprobar».
- Diagnóstico de lectura, sin modificar solicitudes: había registros de Identidad aceptada, pero ninguno de Representación. El selector regresaba a Identidad, facilitando repetir el mismo criterio. Los requisitos de representación y aprobación del servidor seguían siendo los existentes.
- Corrección UX: el selector sugiere el siguiente criterio faltante (Identidad, Representación y luego los del perfil). No registra nada automáticamente ni inventa respaldos. El panel explica que dos identidades no sustituyen representación y muestra por qué Aprobar permanece bloqueado.
- Validación: 10 pruebas enfocadas de verificación aprobadas y build TypeScript/Vite correcto. La prueba nueva confirma que se sugiere Representación tras aceptar Identidad y que no se envía ningún POST al sugerirla. Se conservan conflicto de interés, justificación y requisitos de evidencia.
## PL-IAM-49 — Retomar el estilo lateral de la referencia

- Fecha: 2026-12-17. Herramienta: Codex. Solicitud literal: «creo que me gustaba un poquito más esta interfaz», acompañada de la captura del prototipo.
- Ajuste: vuelve el menú lateral contextual, la ruta en cabecera, el fondo cálido y el hero verde oscuro con ilustración y CTA claro. Se conservan los permisos, filtros, solicitudes y verificación simplificada. No se copian contadores, reservas ni modo demo ficticios.
- Móvil: menú desplegable con foco inicial, cierre con Escape y al elegir una vista. La captura de revisión detectó una regla responsive heredada que reordenaba los menús; se fijó el orden principal/recursos/piloto y la alineación del perfil.
- Validación: 13 pruebas enfocadas de menú, navegación y roles aprobadas; TypeScript/Vite correcto. Comprobación de la vista donante real con lateral visible y banner rgb(21,63,46), sin publicar ni alterar alimentos. No cambia backend ni contratos.
## PL-IAM-50 — Tabla de donaciones recientes en Inicio

- Fecha: 2026-12-17. Herramienta: Codex. Solicitud literal: «En el inicio, quiero que se vea esto», con la tabla de la referencia visual.
- Implementación: tabla bajo el banner para el donante habilitado, alimentada por GET /lotes/propios (primera página de cinco, orden existente de creación). Alimento/categoría con icono, disponible/unidad, plazoAprovechamiento real y estado visual. Ver todos abre Mis lotes; la flecha de cada fila abre la trazabilidad del lote real.
- Precisión: no se usa fechaLimite como si fuera plazoAprovechamiento. Cero disponible con compromiso muestra Reservada; cero sin compromiso muestra Agotada, no una reserva inexistente. Borrador y vencimiento no se presentan como disponibles. No se copian cantidades o unidades ficticias de Figma.
- Validación: 10 pruebas enfocadas aprobadas y compilación TypeScript/Vite correcta. Las pruebas comprueban cabeceras de usuario/organización, plazo real, estados, navegación, error no confundido con vacío y reintento. No cambia backend, contratos ni reglas.
## PL-IAM-51 — Integrar correcciones OpenAPI de develop

- Fecha: 2026-12-17. Herramienta: Codex. Solicitud literal: «dale, integra».
- Integración: origin/develop f459a2f (PR #61), tres commits de documentación de respuestas de error DON/RES, mediante merge normal 5841a5e en feature/iam-ux-figma. Sin conflictos; se preserva el archivo local no versionado del usuario y no se actualizan ramas de entrega ni tags.
- Validación: Ruff global correcto, 187 archivos con formato correcto; 209 pruebas DON/RES sin integración aprobadas y 17 deseleccionadas. Web: 81 pruebas en 19 archivos aprobadas y build TypeScript/Vite correcto.
- Ejecución local: API reiniciada con la misma base y configuración; salud 200. OpenAPI real verifica DON 422 con ErrorDonacion, POST RES 409 con ErrorReserva y GET RES sin 409 heredado. El puerto web 8080 y su preparación para túneles permanecen activos. No se regeneran contratos de otros contextos ni se cambian reglas de negocio.
## PL-IAM-52 — Mostrar el bloqueo junto a la decision administrativa

- Fecha: 2026-12-17. Herramienta: Codex. El usuario aporta captura con Guardar validacion aceptada activo y Aprobar deshabilitado pese a una nota escrita.
- Ajuste de experiencia: se enumeran los criterios faltantes junto a Aprobar y se ofrece abrir el paso correspondiente. Los errores de campos HTML y las respuestas de guardado desplazan la vista al aviso para que no queden fuera de pantalla.
- Validacion: 11 pruebas del componente aprobadas y compilacion TypeScript/Vite correcta. No se cambia la autorizacion ni se aprueban solicitudes reales. La captura no permite identificar un eventual rechazo del servidor al guardar: queda pendiente observar esa respuesta si el problema persiste.
