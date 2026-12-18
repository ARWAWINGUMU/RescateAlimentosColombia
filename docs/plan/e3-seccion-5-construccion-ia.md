# 5. Construcción asistida por IA y revisión humana

Borrador de David para el informe. Las cifras salen de `skills/`, de
`skills/revision-humana.md` y de `evals/reports/` en `develop`; cada afirmación enlaza
su evidencia. No se reportan como hallazgos los defectos sembrados a propósito para
probar una Skill: esos están en la carpeta `evidence/` de cada una.

## 5.1 Herramientas

Todo el código, las pruebas y la configuración de E3 los generó la IA bajo revisión del
equipo. Cada integrante declara su herramienta en sus registros.

| Integrante | Contexto | Herramienta de generación | Juez de los evals |
|---|---|---|---|
| Yeiner | IAM | Codex | Gemini 3.5 Flash Lite |
| Kelly | DON | Claude Code | Gemini 3.5 Flash Lite |
| Jose | RES | Codex | Gemini 3.5 Flash Lite |
| David | CUM | Claude Code | Gemini 3.5 Flash Lite |

El juez usa un modelo distinto del que genera el código y del que atiende la
prevalidación del producto (Gemini 3.8 Flash), para reducir el sesgo de un modelo que
califica su propia salida.

## 5.2 Skills nuevas de E3

Las cuatro son nuevas en E3 y distintas de las de E1 (`domain-modeler`, `spec-writer`,
`bdd-validator`, `rtm-auditor`) y de E2 (`hexagonal-guard`, `contract-checker`,
`spec-to-tests`, `ai-code-reviewer`). Cada una tiene `SKILL.md` y carpeta `evidence/`
en el repositorio.

| Skill | Responsable | Enfoque | Qué hace | Evidencia |
|---|---|---|---|---|
| `edge-case-tests` | Yeiner | Pruebas de casos borde | Parte de la regla y su escenario, ubica la frontera (instante exacto, cantidad cero, cambio de estado o de titular) y exige que cada prueba falle al romper la regla con una mutación aislada | 3 mutantes de IAM detectados, 0 sobrevivientes |
| `test-quality-judge` | Kelly | Calidad con rúbrica | Rúbrica de 1 a 5 en legibilidad, casos borde y pruebas no engañosas, con cuatro señales de *reward hacking* y mutación manual. Es la misma rúbrica que recibe el juez Gemini, así que la nota humana y la del juez son comparables | Prueba real de DON frente a una prueba engañosa fabricada |
| `security-auditor` | Jose | Auditoría de seguridad | Recorre el cambio desde el adaptador hasta el servicio y comprueba autorización por recurso, datos expuestos en respuestas, eventos y logs, y dependencias. Separa evidencia estática, evidencia de ejecución e hipótesis | Revisión de `ServicioReservas` sobre la base de E2 |
| `eval-task-writer` | David | Calidad de los evals | Redacta y valida las tareas del Golden Dataset: criterios con dato verificable, nodos de aceptación que no pasan en la base, archivos permitidos suficientes y una solución de referencia que demuestra que la tarea se puede resolver | Datasets de CUM y RES |

**Qué encontró cada una al aplicarla.**

- `edge-case-tests`: tres pruebas de frontera de sesiones y autorización fallan por
  aserción al mutar la regla y vuelven a pasar al restaurarla. El mismo método de
  mutación se usó después para corregir la evidencia de dos tareas de IAM (RH-IAM-07,
  sección 5.3).
- `test-quality-judge`: con ella Kelly calificó a mano las cinco referencias de DON. En
  las tareas reales humano y juez aprobaron todo, y el kappa quedó indefinido. Una sonda
  deliberadamente engañosa, fuera del dataset, mostró la diferencia entre graders: el
  determinista la aprobó y siguió aprobándola con la regla desactivada; el juez y la
  revisión humana la rechazaron (RH-DON-07).
- `security-auditor`: la revisión estática de la recogida mostró que la consulta a IAM y
  la escritura de RES ocurren en transacciones distintas, y dejó pendiente la regla de
  orden. La cerró el acuerdo IAM–RES: una recogida autorizada antes de la suspensión
  puede terminar, y las operaciones nuevas se bloquean.
- `eval-task-writer`: el borrador de las tareas de CUM tuvo 3 errores y 8 avisos
  (criterios como «funciona correctamente» o «queda más limpio»); la versión final tiene
  0 errores. La revisión a mano encontró cuatro problemas que el validador no ve, por
  ejemplo un prompt que no fijaba el resultado esperado, con el que una prueba que solo
  afirmara «no es íntegra» habría aprobado. Sobre el dataset de RES el validador dio
  primero cinco falsos positivos, que se corrigieron en el script.

**Límite común.** Las cuatro Skills son procedimientos que aplica un agente; su salida
se revisa. El validador de `eval-task-writer` acepta «un hallazgo R-PRE-4 adecuado»
porque el código cuenta como dato, y `security-auditor` entrega hipótesis que solo
confirma una ejecución.

## 5.3 Revisión humana: qué generó mal la IA y cómo se corrigió

El registro `skills/revision-humana.md` tiene 50
entradas del proyecto. Veintisiete son de E3 (del 13 al 17 de diciembre): 17 de CUM, 3 de
DON, 1 de RES y 6 de IAM. Cada una indica herramienta, qué se pidió, qué salió mal, cómo se
detectó y la corrección, que también genera la IA.

### Pruebas engañosas o insuficientes

| Entrada | Qué pasaba | Cómo se detectó | Corrección |
|---|---|---|---|
| RH-IAM-07 | En T-IAM-04 y 05 el control «falla sin la corrección» fallaba por `ImportError`, no por una aserción. El grader y Gemini aprobaron las cinco referencias | Revisión de Yeiner contra los logs; aprobó tres de cinco | Cuatro mutantes semánticos que conservan los símbolos: los cuatro fallan por aserción. Las notas originales no se recalificaron |
| RH-RES-02 | La prueba de T-RES-06 compara decimales equivalentes, pero no nota un cambio de separadores en solicitudes con varios campos | Una de 14 mutaciones sobrevivió; Jose bajó la nota a 4 y Gemini dio 5 | Se ensayó una aserción con la huella histórica, que sí lo detecta. El parche evaluado se conservó sin cambios |
| RH-CUM-17 | La foto de la etiqueta se leía con `FormData`; en jsdom llega vacía, así que la validación de tipo y el envío nunca se ejercitaban | La prueba del tipo no admitido no encontraba el mensaje de error | Leer `input.files[0]` y una prueba que comprueba el cuerpo enviado |
| RH-DON-07 | Sonda construida a propósito: prueba con `try/except: pass` y aserción trivial | El grader determinista la aprueba; juez y humano la rechazan | Queda como evidencia de que el grader determinista no basta para juzgar pruebas |
| RH-CUM-15 | Las 30 pruebas del agente pasaban con un doble del SDK que no valida el plazo; con Gemini real toda prevalidación con agente terminaba degradada (`400`, plazo mínimo de 10 s) | Prueba de humo con la clave real | Plazo HTTP separado del límite del paso; prueba nueva; después, modo IA en 2,8 s |

La revisión humana de las referencias de CUM midió lo mismo con mutaciones: de 42
mutaciones aplicadas al código, las pruebas de referencia detectaron 39. Las tres que
sobrevivieron (un `<` por `<=` en el fin del día, `fullmatch` por `match` y la fecha
vacía) explican las dos notas de 4 en «pruebas no engañosas», donde Gemini dio 5
(notas humanas y notas de Gemini, documentadas aparte).

### Vulnerabilidades y fallas de seguridad

| Entrada | Qué pasaba | Cómo se detectó | Corrección |
|---|---|---|---|
| RH-CUM-07 | Entradas sin tope ni control de caracteres: un byte nulo daba 500, y cualquier usuario autenticado podía asentar miles de caracteres en la cadena de auditoría, que no se puede borrar | Pruebas negativas por HTTP del vector V4: 10 de 35 casos fallaron sobre la base de E2, con cobertura superior al 96 % | Topes y rechazo con 422 antes del caso de uso. El mismo fallo existía en IAM, DON y RES y se corrigió para los tres en el PR #32 |
| RH-CUM-11 | El filtro de datos personales del servidor MCP reutilizó una lista de campos prohibidos y borraba también el código de cada hallazgo | Prueba desde el cliente MCP (`KeyError`) | Filtro amplio solo para los eventos del expediente |
| RH-CUM-12 | El servidor MCP escribía logs en stdout, que con transporte stdio es el canal del protocolo | Revisión del arranque antes de la primera sesión real | Redirigir a stderr y una prueba que lo verifica |
| RH-DON-06 | Nueve avisos S608 de inyección SQL en consultas de DON | `ruff --select S` | Revisados uno por uno: eran constantes concatenadas con parámetros ligados. Se reescribieron como literales; no hubo inyección |
| RH-CUM-09 | `date.fromisoformat` acepta `20261215` y semanas ISO: una salida del modelo fuera del esquema se aceptaba como dato | Al ejecutar la función con esos valores en Python 3.12 | Patrón `AAAA-MM-DD` antes de convertir (tarea T-CUM-05) |
| RH-IAM-11 | Al rediseñar la web, la IA distinguió la revisión administrativa con una elección de vista y dejó sus accesos visibles para cuentas normales. El servidor rechazaba las operaciones, pero la navegación era engañosa | Yeiner, al probar la interfaz con una cuenta sin permisos | Lectura autenticada del permiso propio (`GET /iam/sesiones/actual`) y entradas administrativas solo cuando el servidor lo confirma |

Riesgo que queda abierto y declarado: quien controle la base puede reescribir completa
la cadena de auditoría (SEG-CUM-08 se mantiene como fallo esperado).

### Defectos ocultos y pérdida de contexto

| Entrada | Qué pasaba | Cómo se detectó | Corrección |
|---|---|---|---|
| RH-CUM-19 | La lista «provisional» de unidades de CUM nunca se reconcilió con la de DON: la prevalidación marcaba `litro`, que DON publica | Al comparar las reglas de ambos contextos para el Golden Dataset; ninguna prueba cruzaba las dos listas | Solución de referencia de T-CUM-01 aplicada en el PR #46 |
| RH-CUM-20 | Un día después, la IA presentó el mismo defecto como hallazgo nuevo y propuso una corrección parcial | Al leer el dataset para preparar el juez | El PR #46 se rehízo con la referencia |
| RH-CUM-21 | La IA informó «faltan 14 tareas» leyendo un consolidado guardado cuando solo existía RES | Al ejecutar el consolidador | Estado informado desde la ejecución. Se repitió el 15 de diciembre (RH-CUM-22) y el reporte versionado se regeneró |
| RH-CUM-23 | Dos pruebas de integración que alteran un registro de auditoría no limpiaban al terminar: una API que usara después esa base reportaba como no íntegro cualquier expediente | Verificación de cierre con el sistema levantado; el CI usa una base efímera y no lo veía | Los *fixtures* limpian al terminar y el README lo advierte |
| RH-CUM-16 | La vista de CUM compartía clave de React con la de Reservas y esta seguía montada al cambiar de organización | Dos pruebas de IAM y Reservas, no las de CUM | Clave con prefijo propio |
| RH-CUM-18 | Si fallaba la lectura de la foto, el formulario no mostraba nada | Yeiner, en la revisión del PR #41 | Mensaje de error y prueba con un lector que falla |
| RH-DON-08 | La propuesta de prevalidar desde «Publicar donación» anidaba un formulario dentro de otro | David, al revisar la propuesta antes de escribir código | Llamar a la función y reutilizar solo el componente de resultado |
| RH-CUM-10 | El respaldo a reglas ocultaba la causa: 33 de 34 casos degradados sin código de error | Corrida real de NFR-CUM-03; era cuota agotada (429) | El evaluador guarda tipo, causa y código HTTP |
| RH-CUM-13 | Al resumir un expediente por MCP, el modelo afirmó que la cadena era un tramo de otra más larga | Revisión de la transcripción contra el dominio | Ninguna en el código: la integridad la calcula el servidor y el modelo solo la presenta |
| RH-CUM-14 | El corpus del RAG mezcla citas literales con resúmenes del equipo | La IA lo encontró al releer el dominio después de implementar | Declarado como pendiente en el dominio y en ADR-004 |

## 5.4 Qué muestran estos casos

1. **Lo que pasa en verde no es lo que está probado.** En cinco casos las pruebas
   pasaban sin ejercitar el comportamiento (doble del SDK, jsdom, `ImportError`, sonda,
   separadores). Los detectó una ejecución real, una mutación o una persona que leyó qué
   demostraba la prueba.
2. **El juez LLM es más indulgente que el humano.** Gemini aprobó las 21 tareas con casi
   todas las notas en 5. Las personas bajaron notas en IAM, RES, DON y CUM, siempre con
   una mutación o una aserción concreta como motivo.
3. **La seguridad apareció al atacar el sistema levantado.** Los diez fallos de CUM
   convivían con una cobertura del 96 %.
4. **La IA no recuerda lo que el equipo ya decidió.** Tres entradas son el mismo patrón:
   repetir un hallazgo ya registrado o informar desde un archivo viejo. La práctica que
   adoptamos es buscar el identificador en el dataset y en el registro antes de corregir,
   y ejecutar el generador de un reporte en lugar de leer su última salida.
5. **La revisión cruzada encuentra lo que el autor y su IA no ven.** RH-CUM-18 y RH-DON-08
   los detectó el revisor de otro contexto. En el rediseño de la web, la revisión de David
   encontró siete problemas que las 82 pruebas de la rama no cubrían (un administrador sin
   salida hacia su organización, la prevalidación de CUM fuera de la navegación, textos
   con caracteres corruptos) y Jose los corrigió con pruebas en el PR #62.
