# 6. Balance final — aportes por integrante

Cada integrante agrega su parte en su propia sección; Kelly consolida al final en el
documento de 3 páginas. No editar la sección de otro sin que lo pida.

## Aporte de Kelly (DON)

**Limitaciones:**
- El kappa de Cohen quedó indefinido en la calibración oficial de las 5 tareas de DON
  (6/6 y 5/6 de acuerdo según el criterio, sin variación de categoría suficiente para la
  fórmula). Se resolvió agregando una sonda de calibración deliberadamente engañosa
  (`SONDA-DON-01`, fuera del dataset oficial) para generar un caso de rechazo real y poder
  calcular kappa=1,0 sobre 6 puntos — ver `docs/specs/donations-inventory/evidencia-e3.md`.
- El pipeline de generación (`evals/pipeline.py --generar`) depende de Codex CLI, no
  disponible en este entorno; Kelly generó las 5 soluciones de referencia actuando ella
  misma como agente generador, con verificación manual replicando los controles oficiales
  del grader determinista.
- 9 falsos positivos de Ruff S608 en `sql.py` (SQL armado por concatenación de constantes,
  con parámetros ligados correctamente) se refactorizaron a literales estáticos; sin
  cambio de comportamiento, verificado contra PostgreSQL real.

**Lecciones:**
- La rúbrica original del juez LLM tenía un sesgo de indulgencia hacia la legibilidad de
  pruebas superficialmente bien escritas mnemónicamente, pero que no verificaban el caso
  borde real (ver propuesta de mejora a la rúbrica en `evidencia-e3.md`); un juez LLM solo
  detecta "reward hacking" obvio si la rúbrica lo pide explícitamente con ejemplos.
- La regla de conflicto de interés de IAM (quien aprueba una organización no puede ser
  quien la solicitó ni tener membresía en ella, y el bootstrap de "primer administrador"
  solo puede ejecutarse una vez por base de datos) obligó a usar cuentas de prueba
  separadas para administrar vs. representar una organización al probar la UI de DON de
  punta a punta — una restricción de separación de funciones correcta, pero no documentada
  de forma visible para quien prueba un contexto distinto al propio; vale la pena
  mencionarla en el README de integración web para los próximos que prueben IAM desde otro
  contexto.

## Aporte de Yeiner (IAM)

**Balance.** En IAM pasamos de definir usuarios, organizaciones y permisos en E1
a tener autenticación, representación y verificaciones implementadas en E2, y
pruebas de seguridad, interfaz y evaluación de calidad en E3. El aporte no fue
solo generar código: también revisar que una sesión o un identificador no
concedieran permisos que el usuario no tiene. La integración con RES obligó a
precisar que una recogida ya autorizada puede terminar después de una suspensión,
mientras las operaciones nuevas se bloquean.

**Limitaciones.** Las cinco referencias IAM pasan el grader y Gemini, pero mi
evaluación humana aprueba tres: en las tareas 04 y 05 la evidencia inicial fallaba
por una importación ausente, no por detectar una regla incorrecta. Las notas
quedaron 5/5/5, 5/5/5, 5/5/5, 4/5/3 y 5/4/3 (promedio 4,6/5). Después se añadieron
cuatro mutantes semánticos y todos fueron detectados, conservando la evaluación
original para mostrar el proceso. La muestra es pequeña y los resultados de
referencias no equivalen a una tasa de generación autónoma del agente. La UI
también conserva pasos con identificadores manuales: que funcione no significa
que el recorrido ya sea fácil para alguien que no conoce el sistema.

**Lecciones.** Aprendí a revisar por qué pasa o falla una prueba y no quedarme
solo con el resultado verde. También a comprobar contratos y fuentes: un enlace
a un PR que todavía dice «pendiente» no respalda por sí solo un acuerdo, y una
huella debe poder reproducirse con el mismo algoritmo del equipo. Trabajar en
commits pequeños y revisión cruzada permitió corregir estos puntos sin borrar
los resultados anteriores ni presentar como nuevos controles que ya existían.

Evidencia: [calificación y calibración IAM](../../evals/reports/validacion-iam.md),
[sensibilidad adicional](../../evals/reports/sensibilidad-semantica-iam/README.md),
[modelo de amenazas](../security/modelo-amenazas.md) y
[acuerdo IAM–RES](../specs/identity-access/acuerdo-suspension-res-e3.md).

## Aporte de Jose (RES)

**Balance.** Entre E1 y E3 pasamos de definir las reglas de Reservas a comprobarlas con pruebas de integración y de carga. Con IAM acordamos que una recogida autorizada antes de la suspensión puede finalizar. La distinción clave fue precisar en qué momento se verifica la autorización.

**Limitaciones.**
- José y Gemini aprobaron las seis tareas RES y coincidieron en 16 de 18 notas. Al faltar rechazos, el kappa del veredicto quedó indefinido. En una sonda aparte, José aprobó y Gemini rechazó una prueba que aceptaba tanto 34 como 40 unidades cuando correspondían 40. Al omitir la devolución, la prueba siguió pasando.
- Las 12.000 solicitudes de carga de RES permiten evaluar latencia en el entorno ensayado. El piloto de disponibilidad registró 69 éxitos y un fallo. Falta observar un mes calendario para evaluar la meta mensual.

**Lecciones.**
- Las pruebas detectaron 13 de 14 cambios deliberados. En T-RES-06, dos cantidades equivalentes seguían generando la misma huella, aunque esta había cambiado frente a la versión anterior. Para comprobar compatibilidad conviene conservar una solicitud histórica y su huella esperada.
- Para verificar la devolución de inventario hay que comprobar el saldo exacto tras cancelar y repetir la operación para descartar una segunda devolución.

[Evidencia y condiciones de las pruebas](e3-seccion-3-borrador.md)

## Aporte de David (CUM)

**Balance.** En CUM pasamos de especificar el expediente de auditoría y la prevalidación
consultiva en E1, a implementarlos con una cadena de huellas y respaldo a reglas en E2, y
a medirlos y atacarlos en E3: módulo de IA con RAG, agente y servidor MCP de solo
lectura, vector V4, cinco tareas del Golden Dataset y las vistas web. La IA dio más
velocidad donde había un contrato escrito contra el cual generar: especificaciones con
identificadores, OpenAPI, tipos generados para la web y pruebas a partir de escenarios.
Fue más lenta de lo que parecía donde el contrato era de otro: cada cruce con DON, RES o
IAM necesitó una revisión humana para quedar bien.

**Limitaciones.**
- La exactitud de NFR-CUM-03 (33 de 34 fechas, 97,06 %, y las seis discrepancias
  sembradas) se midió sobre etiquetas sintéticas. No permite afirmar nada sobre
  fotografías reales, y una etiqueta quedó sin procesar por cuota del proveedor.
- Los defectos que más costaron pasaban todas las pruebas: un plazo que Gemini rechaza,
  oculto por un doble del SDK y por el propio respaldo a reglas; entradas sin tope que
  hacían fallar 10 de 35 casos negativos con una cobertura del 96 %; y una lista de
  unidades «provisional» que contradecía a DON.
- Gemini aprobó las cinco referencias de CUM con casi todas las notas en 5. Mi revisión
  con mutaciones encontró que las pruebas detectan 39 de 42 cambios y bajó dos notas.
  Como ambos aprobamos todo, el kappa del veredicto queda indefinido: la muestra no
  permite decir que el juez distingue una prueba buena de una mala.
- Queda deuda declarada: el corpus del RAG mezcla citas literales con resúmenes, y la
  cadena de auditoría no resiste que quien controle la base la reescriba completa.

**Lecciones.**
- Ejecutar cada adaptador contra el servicio real al menos una vez. Los dobles que
  genera la IA heredan sus mismos supuestos.
- La IA no recuerda lo que el equipo ya decidió. Tres veces repitió un hallazgo
  registrado o informó el estado desde un reporte viejo. Antes de corregir o informar:
  buscar en el Golden Dataset y en el registro de revisión humana, y ejecutar el
  generador del reporte en lugar de leer su última salida.
- Un respaldo que oculta la causa del fallo impide operar el sistema. El diagnóstico se
  diseña junto con el respaldo.
- Atacar el sistema levantado encontró lo que la cobertura no mostraba, y la revisión
  cruzada encontró lo que mi propia sesión con la IA no veía.

Evidencia: [medición de NFR-CUM-03](../../evals/reports/nfr-cum-03/),
[vector V4](../security/vector-cum.md),
[revisión humana de las referencias](../../evals/reports/referencia-cum/juez-humano.json),
[registro de revisión humana](../../skills/revision-humana.md) (RH-CUM-07 a RH-CUM-23) y
[sección 5](e3-seccion-5-construccion-ia.md).
