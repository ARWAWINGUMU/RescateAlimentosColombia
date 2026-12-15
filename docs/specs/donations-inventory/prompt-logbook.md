# Bitácora de Prompt Engineering — Donaciones e inventario (`DON`)

Responsable: **Kelly** · Revisor: **Jose** · Estado: borrador para revisión (29-nov-2026)

Plantilla base: `../prompt-logbook.md`. Cada entrada corresponde a una tarea de `docs/plan/plan-entrega-1.md` (K-01 a K-06). El **objetivo**, la **técnica** y el **prompt inicial** quedan fijados de antemano; los campos **Respuesta obtenida**, **Qué falló o quedó ambiguo**, **Prompt refinado**, **Resultado válido y cómo se verificó** y **Artefactos afectados** se completan al ejecutar cada prompt, en el momento en que se trabaja (no reconstruidos después). Si una entrada necesita más de una vuelta de refinamiento, repite los últimos tres campos tantas veces como iteraciones reales haya.

## Pendientes con otros contextos

| ID | Para | Pendiente | Origen |
|---|---|---|---|
| P-DON-01 | **Yeiner (IAM)** | **Resuelto el 7-dic (Kelly, PL-DON-25):** el donante debe estar verificado para publicar; IAM lo aplica en `PUBLICAR` (PR #16). Texto original: `[PENDIENTE: IAM]` **RN-01 es inconsistente.** `propuesta.md` §7 dice «solo organizaciones verificadas pueden **publicar** o reservar», pero solo define criterios de verificación para receptoras (ESAL, Ley 1990 art. 8 num. 2). `normativa.md` §2 la precisa como «solo **reservan y reciben**». Falta decidir si el **donante** debe estar verificado para publicar y, en ese caso, con qué criterio. DON necesita la respuesta para RF-DON-01 (publicar un lote). | PL-DON-01 |
| P-DON-02 | Equipo | `[PENDIENTE: equipo]` Si un lote cuya fecha de **duración mínima** («consumir preferentemente antes de», Res. 5109/2005 art. 3) ya pasó puede publicarse (`Posterior`). En el MVP se bloquea igual que el vencimiento (RN-03). | PL-DON-01, `docs/research/fechas-consumo.md` §4 |
| P-DON-03 | **David (CUM)** | `normativa.md` marca el rotulado como `[POR VERIFICAR]`. DON verificó la **Res. 5109 de 2005** (rotulado, tipos de fecha y productos exentos) en `docs/research/fechas-consumo.md` §3. Sirve para actualizar `normativa.md` y el corpus RAG de la prevalidación, por ejemplo para comparar la leyenda del rótulo con el tipo de fecha declarado. | PL-DON-01 |
| P-DON-04 | **David (CUM)** | (1) DON emite eventos de inventario nuevos (`InventarioComprometido`, `InventarioLiberado`, `InventarioConsumido`, `LoteCerrado`, `PlazoExtendido`, `LoteVencido`, `AlertaVencimientoEmitida`) que CUM no lista en su §5.1. (2) `LoteDeclarado` y las reglas R-PRE-1/R-PRE-3 de CUM usan una sola «fecha de vencimiento»; DON usa `fechaLimite` con tipo `vencimiento`, `duracionMinima` o `estimada`. (3) DON ya incluye `pesoUnitarioKg` y la lista de categorías que CUM pedía. David lo pidió de nuevo el 30-nov y se le confirmó que ya estaba en el PR. (4) **Nuevo:** el lote separa `cantidadFaltante` (unidades que el donante no tenía) de `cantidadNoAprovechada` (alimento que existía y se perdió), e `InventarioConsumido` lleva las dos cantidades. Los indicadores no deben contar el faltante como desperdicio. | PL-DON-02, PL-DON-07, `domain.md` §4 y §7 |
| P-DON-05 | **Jose (RES)** | (1) ~~Qué pasa con la cantidad no entregada en una recogida parcial~~ → **resuelto el 30-nov (opción B):** la propuso Jose y la aceptó Kelly. Va a `cantidadFaltante` y no vuelve al catálogo (PL-DON-07). El faltante se registra en RES y en DON en la misma transacción; si uno de los dos registros falla, se revierte todo (confirmado por Jose el 30-nov, PL-DON-08). Registrar el motivo del faltante queda `Posterior`. (2) Confirmar I-LOT-4: el fin de la ventana de recogida no supera el plazo de aprovechamiento. (3) Revisar la firma de `GestionInventario` (`domain.md` §5). (4) Confirmar los casos borde 4 y 5 de §3.4. (5) ~~Retiro con reservas activas~~ → **resuelto el 30-nov:** DON rechaza el retiro mientras haya asignaciones `Comprometida` y lo permite cuando no queda ninguna (PL-DON-08). (6) **Extensión del plazo** (I-LOT-15): las reservas ya expiradas en RES no se reactivan, y RES debe aceptar el plazo nuevo como límite de `venceEn` para las reservas nuevas (eventos `LoteCerrado` y `PlazoExtendido`). (7) **Carga de los NFR:** RES fija 20 RPS para las reservas (NFR-RES-01), y DON la copió para el compromiso de inventario. → **Resuelto el 30-nov:** Jose propone mantener 20 RPS como meta de la prueba de carga, con el mismo valor en RES y DON porque los dos participan en la misma operación (PL-DON-08). | PL-DON-02, PL-DON-03, PL-DON-04 |

## PL-DON-01 — Reglas de donaciones (K-01)

- **Fecha / autor / herramienta y modelo:** 29-nov-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Objetivo:** identificar qué reglas de negocio (`RN-NN`) de `docs/plan/propuesta.md` §7 y `docs/research/normativa.md` aplican a la publicación, vencimiento y categorías de un lote en DON.
- **Técnica aplicada y por qué:** rol con restricciones + *Chain-of-Thought* corto, con fuentes cerradas. El riesgo principal es alucinar normativa colombiana; forzar "cita primero, razona después" sobre fuentes ya verificadas por el equipo permite auditar cada regla antes de aceptarla, en vez de confiar en el conocimiento general del modelo.
- **Prompt inicial:**
  > Actúas como analista de reglas de negocio del contexto DON (Donaciones e inventario) de RescateAlimentos Colombia. Usa únicamente estas fuentes: `docs/research/normativa.md` y `docs/plan/propuesta.md` §7. No uses otro conocimiento externo sobre normativa colombiana. Para cada regla que afecte la publicación, el vencimiento o las categorías admitidas de un lote: (1) cita la fuente exacta (norma, artículo o archivo); (2) razona en un paso qué obligación o restricción impone sobre DON; (3) si la regla ya existe (RN-01, RN-03, RN-10), no la reformules, indica solo cómo aplica a DON; (4) si no encuentras fuente para una regla que propones, márcala `[POR VERIFICAR]` en vez de inventarla.
- **Respuesta obtenida (extracto):**
  - *Reglas existentes que aplican a DON:*
    - RN-03: invariante duro al publicar (vencido o categoría no admitida → rechazo). Es decisión de producto, no prohibición legal.
    - RN-10: alerta preferente que no bloquea la publicación (Ley 1990 art. 8 num. 2).
    - RN-04: al expirar una reserva se vuelve a evaluar la elegibilidad del lote.
    - RN-05: los plazos y condiciones son datos del lote.
    - RN-12: las condiciones de conservación son declaradas por el donante, no certificadas.
    - RN-09: la publicación no depende de la prevalidación con IA.
    - RN-02, RN-07 y RN-08: aplican al inventario.
  - *Candidatas:*
    - RN-13: el donante declara que el alimento es apto para consumo humano (Ley 1990 art. 8 num. 2).
    - Datos de rotulado obligatorios: `[POR VERIFICAR]` (Res. 2674/2013).
    - Categorías aceptadas por cada receptora: `[POR VERIFICAR]` (Ley 2380 art. 5).
  - *Ambigüedades:* las cuatro de la lista siguiente.
- **Qué falló o quedó ambiguo:**
  1. **RN-01 es inconsistente entre fuentes.** Una fuente dice «publicar o reservar»; la otra, «reservar y recibir». No se sabe si el donante debe estar verificado para publicar. → *Decisión de Kelly:* se marca para Yeiner (IAM) como **P-DON-01** (ver «Pendientes con otros contextos»). DON no lo resuelve por su cuenta.
  2. **RN-10 admite dos lecturas.** La regla dice «al menos 5 días antes del vencimiento», pero el plan de ejecución inicial decía «menos de 5 días → prioritario», que es la lectura contraria. El plan interpretó mal la regla. Además, no estaba definido a quién se alerta. → *Decisión de Kelly:* la alerta va a los **administradores y a los donantes**.
  3. **«Vencimiento» y «plazo de aprovechamiento» no se distinguen** en el lenguaje ubicuo. → *Hipótesis de Kelly:* depende del tipo de producto y del destino. En alimentos para consumo humano el vencimiento es fijo; si el excedente sirve para compostaje o abono, el plazo es otro. Se pidió una consulta de 10 fuentes académicas con cita verificable → `docs/research/fechas-consumo.md`. Resultado: son datos distintos. Se modela una **fecha límite** con tipo `vencimiento` (inocuidad) o `consumoPreferente` (calidad), y aparte el **plazo de aprovechamiento** (ventana operativa, siempre ≤ fecha límite). El destino compostaje queda fuera del MVP (`Posterior`). Lo de publicar con consumo preferente vencido queda como **P-DON-02**.
  4. **La lista de categorías admitidas no estaba en las fuentes permitidas.** Solo aparece en `propuesta.md` §5, que el prompt excluía. → *Decisión de Kelly:* se agrega `propuesta.md` §5 a las fuentes. Ojo: §5 **no trae una lista**, solo dice «categorías previamente definidas» y excluye la cadena de frío. La lista concreta debe definirse en `domain.md` de DON.
- **Prompt refinado (segunda vuelta, mostrado a Kelly y ejecutado el 29-nov):**
  > Actúas como analista de reglas de negocio del contexto DON (Donaciones e inventario) de RescateAlimentos Colombia. Usa únicamente estas fuentes: `docs/research/normativa.md`, `docs/research/fechas-consumo.md`, `docs/plan/propuesta.md` §5 (alcance y categorías admitidas) y §7 (reglas de negocio). No uses otro conocimiento externo sobre normativa colombiana. Ten en cuenta estas decisiones ya tomadas y no las reabras: (a) la inconsistencia de RN-01 sobre quién publica la resuelve IAM (P-DON-01), así que no la uses para DON; (b) la alerta de RN-10 se dirige a administradores y donantes; (c) el lote tiene una fecha límite con tipo `vencimiento` o `consumoPreferente` y, aparte, un plazo de aprovechamiento menor o igual a esa fecha. Para cada regla que afecte la publicación, el vencimiento o las categorías admitidas de un lote: (1) cita la fuente exacta; (2) razona en un paso qué impone sobre DON; (3) si la regla ya existe, no la reformules, solo indica cómo aplica; (4) si no hay fuente, márcala `[POR VERIFICAR]`. Al final, propone una lista inicial de categorías admitidas para el piloto que respete la exclusión de cadena de frío de §5, y marca cada categoría como propuesta del equipo, no como norma.
- **Resultado válido y cómo se verificó:**
  - Primera vuelta: se comparó contra `normativa.md` §1–2 y `propuesta.md` §7. Las citas de ley coinciden con el texto de `normativa.md`.
  - Fuentes académicas: los metadatos de las 10 se verificaron en la API de Crossref, y el contenido se tomó del resumen o del texto (ver la columna «Verificado» de `fechas-consumo.md`).
  - Segunda vuelta: se verificó contra el texto oficial de la Res. 5109 de 2005 (ver la tercera iteración).
- **Respuesta obtenida (segunda vuelta, extracto):**
  - *Reglas confirmadas:* RN-03, RN-10, RN-04, RN-05, RN-12 y RN-09, con el mismo alcance que en la primera vuelta. Se agrega el invariante «plazo de aprovechamiento ≤ fecha límite» (decisión c).
  - *Candidatas:*
    - RN-13: el donante declara que el alimento es apto para consumo humano.
    - En el MVP el destino es solo el consumo humano (Ley 1990 art. 3).
    - Datos de rotulado: `[POR VERIFICAR]`.
    - Categorías aceptadas por cada receptora: `[POR VERIFICAR]`.
  - *Categorías propuestas:*
    - CAT-01 Panadería seca
    - CAT-02 Granos, cereales, harinas y pastas secas
    - CAT-03 Enlatados y conservas cerradas
    - CAT-04 Frutas y hortalizas frescas a temperatura ambiente
    - CAT-05 Snacks y confitería empacados
    - CAT-06 Bebidas y lácteos UHT cerrados
    - Excluidas: carnes, pescados, huevos, lácteos refrigerados, congelados, comidas preparadas y cualquier producto que exija refrigeración.
- **Qué falló o quedó ambiguo (segunda vuelta):**
  - **A. Las frutas y hortalizas frescas no tienen fecha rotulada**, así que no encajan en la decisión (c), que suponía una fecha límite en todo lote. → *Decisión de Kelly:* el donante declara una **fecha límite estimada**.
  - **B. RN-10 no decía cómo tratar la fecha de consumo preferente.** La ley habla solo de «fecha de vencimiento». → *Decisión de Kelly:* **el tipo de fecha sí importa**.
  - **C. Las categorías CAT-06 y los huevos dependen del rotulado colombiano**, que no estaba verificado. → *Decisión de Kelly:* seguir el rotulado de la ley colombiana y buscarlo en la web si no se conoce.
  - *Error del modelo:* en la primera versión de `fechas-consumo.md` escribió que RN-10 usaba el plazo de aprovechamiento. RN-10 se calcula sobre la fecha límite. Se corrigió en §4.2.
  - *Decisión de Kelly:* acepta la lista de categorías CAT-01 a CAT-06 y las exclusiones.
- **Tercera iteración (investigación, no es un prompt nuevo):** búsqueda web del rotulado oficial. Se encontró la **Res. 5109 de 2005** (MinProtección) en el normograma del INVIMA → `fechas-consumo.md` §3. Resultado:
  - Los nombres del lenguaje ubicuo se alinean con la norma: `consumoPreferente` pasa a llamarse **`duracionMinima`**. Se agrega el tipo **`estimada`** para los productos que el num. 5.6.3 g) exime de fecha (frutas y hortalizas sin pelar, panadería de 24 horas, panela, sal, azúcar, confitería de azúcares) y para los frescos a granel, que quedan fuera del art. 2.
  - RN-10 por tipo:
    - `vencimiento`: regla de 5 días, porque es el término de la ley.
    - `duracionMinima`: regla de 5 días por analogía.
    - `estimada`: no aplica.

    Las dos últimas fueron propuestas del modelo. *Kelly las confirmó el 29-nov.*
  - Esto confirma que CAT-01 (en parte), CAT-04 y CAT-05 (en parte) son de fecha `estimada`.
  - Verificación: la URL oficial se consultó el 2026-11-29. Los extractos se obtuvieron con una herramienta de lectura web y **deben cotejarse con el texto oficial antes del PR**.
- **Artefactos afectados:**
  - `docs/research/fechas-consumo.md` (nuevo; §3 rotulado, §4 conclusión).
  - Pendientes P-DON-01 (para IAM), P-DON-02 (equipo) y P-DON-03 (para CUM).
  - `domain.md`: invariantes, VO de fecha límite con tipo `vencimiento | duracionMinima | estimada`, plazo de aprovechamiento y categorías CAT-01 a CAT-06.
  - `requirements.md`: RF-DON-01 y RF-DON-04 (RN-10).
- **Estado:** cerrada el 29-nov. Quedan abiertos P-DON-01 a P-DON-03 y el cotejo de los extractos de la Res. 5109 con el texto oficial.

## PL-DON-02 — Modelo de dominio: alimentos, lotes e inventario (K-02)

- **Fecha / autor / herramienta y modelo:** 29-nov-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Objetivo:** modelar el agregado `Lote` (y entidades/VOs asociados) de DON siguiendo la misma forma de `domain.md` que ya usan CUM y RES.
- **Técnica aplicada y por qué:** *Few-Shot* con los `domain.md` reales de CUM (`feature/compliance-traceability`) y RES (`feature/reservations-logistics`) como ejemplo de formato, más rol con restricciones (DDD, arquitectura hexagonal). Ya existen dos ejemplos reales del mismo equipo con la estructura exacta esperada; usarlos como ejemplo evita que la IA invente una estructura distinta a la del resto del proyecto.
- **Prompt inicial:** el borrador preparado al inicio se ajustó **antes de ejecutarlo**, con las decisiones de PL-DON-01, para no reabrirlas. Kelly lo revisó y aprobó el 29-nov. Texto ejecutado:
  > Actúas como modelador DDD para el contexto DON (Donaciones e inventario) de RescateAlimentos Colombia, con arquitectura hexagonal. Como ejemplo de formato (no de contenido) usa el `domain.md` de CUM (rama `feature/compliance-traceability`) y el de RES (rama `feature/reservations-logistics`). Sigue su misma estructura de secciones: propósito y límites del contexto, lenguaje ubicuo adicional, agregados con invariantes, eventos de dominio y contratos con otros contextos. No agregues secciones nuevas. Fuentes de contenido: `AGENTS.md` §3 (lenguaje ubicuo base), `docs/plan/propuesta.md` §5 y §7, `docs/research/fechas-consumo.md` §3–4 y la entrada PL-DON-01 de `docs/specs/donations-inventory/prompt-logbook.md`. Respeta estas decisiones ya tomadas: (a) el agregado `Lote` tiene una fecha límite (VO) con tipo `vencimiento`, `duracionMinima` o `estimada`, y aparte un plazo de aprovechamiento menor o igual a esa fecha; (b) RN-10 alerta a administradores y donantes con la regla de 5 días para `vencimiento` y `duracionMinima`, y no aplica a `estimada`; (c) las categorías admitidas del piloto son CAT-01 a CAT-06, con las exclusiones registradas; (d) quién puede publicar (RN-01) está pendiente de IAM (P-DON-01): modélalo como un puerto hacia IAM, sin fijar el criterio. Modela `Cantidad` como VO (valor + unidad) y las condiciones de conservación como dato declarado por el donante (RN-12). Para el contrato con RES, parte de lo que RES ya propuso (reservar, liberar y consumir una asignación de forma atómica) y marca como `[PENDIENTE: acordar con Jose]` qué pasa con la cantidad no entregada en una recogida parcial; no lo decidas. Solo nombra los estados del lote; la máquina de estados completa es la tarea siguiente (PL-DON-03). Antes de proponer cualquier invariante, indica qué regla (`RN-NN`) o decisión lo respalda; si no hay ninguna, dilo en vez de inventarlo.
- **Respuesta obtenida (extracto):** borrador completo en `domain.md`.
  - Dos agregados: `Lote`, la raíz transaccional, con la entidad `Asignacion` dentro; y `Donacion`, que agrupa lotes y lleva el punto de recogida y el municipio.
  - Datos de referencia: `Categoria` (CAT-01 a CAT-06).
  - Value Objects: `Cantidad`, `FechaLimite` (con tipo), `VentanaRecogida`, `CondicionConservacion` y `DeclaracionDonante`.
  - 13 invariantes (I-LOT-1 a I-LOT-13), cada uno con su regla o decisión de respaldo; uno queda marcado como «sin regla, decisión de modelado».
  - 8 eventos emitidos y 6 puertos: `GestionInventario` para RES, `ConsultaCatalogo`, `CatalogoCategorias` para CUM, `HabilitacionDonante` hacia IAM, `Prevalidador` y `Notificador`.
  - La cantidad no entregada quedó como `[PENDIENTE: acordar con Jose]`, sin decidirla.
- **Qué falló o quedó ambiguo:**
  - **D. RN-10: el umbral se lee distinto en dos lugares.** CUM ya definió la regla R-PRE-3 como «menos de 5 días entre hoy y el vencimiento → Advertencia». En PL-DON-01, en cambio, se anotó como error que el plan dijera «menos de 5 días → prioritario». Esa anotación fue apresurada: «priorizar» y «alertar» pueden usar el umbral distinto. Por ejemplo:
    - se **alerta** cuando faltan menos de 5 días, porque el lote ya no cumple la preferencia legal y urge moverlo;
    - se **prioriza** en el catálogo por fecha límite más próxima.

    El modelo dejó I-LOT-10 alineado con CUM (alerta si faltan menos de 5 días) y lo marcó como pendiente. → `[PENDIENTE: decisión de Kelly]`
  - **E. Una dependencia de CUM sin atender.** El `domain.md` de CUM pedía a DON el peso por unidad en kg para calcular `kgRescatados` y la lista de categorías para R-PRE-2. El modelo agregó `pesoUnitarioKg` y la tabla CAT-01 a CAT-06. Este hallazgo salió de leer el ejemplo Few-Shot completo, no solo su formato.
  - **F. Supuestos que el modelo propuso sin una regla de negocio detrás:**
    - si el rótulo solo trae mes y año, se registra el último día del mes (se apoya en la Res. 5109 num. 5.6.3 b y e);
    - la fecha límite se compara al final del día en hora de Colombia;
    - la lista de unidades admitidas no tiene fuente.

    Los tres quedaron `[PENDIENTE]`.
  - **G. El contrato de eventos con CUM se queda corto.** CUM solo espera `LotePublicado`, `LoteModificado` y `LoteRetirado`, y su `LoteDeclarado` usa una sola «fecha de vencimiento». Se registró P-DON-04 para David.
  - **H. I-LOT-4 es una propuesta del modelo:** que la ventana de recogida no supere el plazo de aprovechamiento. Se derivó del contrato de RES y de RN-05. Debe confirmarse con Jose.
- **Refinamiento** (directo sobre el resultado, sin volver a ejecutar el prompt, porque no cambiaron las fuentes ni las restricciones; regla acordada el 29-nov):
  - *D resuelto (decisión de Kelly):* RN-10 se separa en **alertar** (faltan menos de 5 días; administradores y donante) y **priorizar** (el catálogo ordena por fecha límite más próxima). Se corrigió I-LOT-10. También queda corregida la anotación del punto 2 de PL-DON-01: el plan no estaba simplemente equivocado; mezclaba los dos efectos.
  - *Nueva solicitud de Kelly:* definir cómo y con qué frecuencia se envían las alertas. El modelo propuso la §5.1 de `domain.md`:
    - canales del MVP: notificación en la plataforma y correo;
    - canales `Posterior`: *push* del navegador, SMS y WhatsApp;
    - revisión de lotes cada hora y una sola alerta por lote;
    - resumen diario a los administradores a las 07:00 COT;
    - recordatorio final 24 horas antes de la fecha límite, como opción;
    - reintento del correo hasta 3 veces, sin bloquear el flujo.

    → *Kelly la confirmó el 29-nov, con el recordatorio final incluido.* Ojo: los canales y la frecuencia **no salen de ninguna fuente**; son una propuesta de producto acotada por el alcance del MVP de `propuesta.md` §5. Al aplicar el cambio, el modelo agregó el campo `recordado` al lote para no repetir el recordatorio, y limitó el recordatorio a los tipos `vencimiento` y `duracionMinima`, igual que la alerta.
- **Resultado válido y cómo se verificó:**
  - Se comparó la estructura contra el `domain.md` de CUM (secciones 1, 2, 3, 5, 6, 7 y 8) y el de RES.
  - Cada invariante cita su RN o decisión.
  - Los contratos coinciden con lo que RES propone en su §«Contratos propuestos» y con los puertos que CUM espera.
  - _(falta la revisión de Kelly y la de Jose en el PR)_
- **Artefactos afectados:** `docs/specs/donations-inventory/domain.md` (nuevo; I-LOT-10 y §5.1); pendientes P-DON-04 (para CUM) y P-DON-05 (para RES).
- **Estado:** cerrada por Kelly el 29-nov. Siguen abiertos P-DON-04, P-DON-05 y los supuestos de F (unidades, hora de corte y fechas con solo mes y año). Falta la revisión de Jose en el PR.

## PL-DON-03 — Estados y transiciones del lote (K-03)

- **Fecha / autor / herramienta y modelo:** 29-nov-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Objetivo:** definir la máquina de estados del agregado `Lote` y de su entidad `Asignacion`, incluidos los casos borde de concurrencia y el contrato pendiente con RES sobre unidades no entregadas.
- **Técnica aplicada y por qué:** *Extended Thinking* / *Chain-of-Thought* profundo en casos borde, con fuentes cerradas. El enunciado oficial sugiere explícitamente este modo para «casos borde complejos». Aquí los bordes son la concurrencia sobre el mismo lote, las carreras con RES y la decisión todavía abierta sobre la cantidad no entregada.
- **Prompt inicial:** el borrador preparado al inicio se ajustó **antes de ejecutarlo** con lo aprendido en PL-DON-01 y PL-DON-02. Se agregó la entidad `Asignacion`, la lista de casos borde pasó de 3 a 7 (derivados de los invariantes I-LOT) y para el pendiente con Jose se piden las dos opciones en vez de una decisión. Kelly lo revisó y aprobó el 29-nov. Texto ejecutado:
  > Piensa paso a paso y de forma extendida sobre la máquina de estados del agregado `Lote` y de su entidad `Asignacion` en DON. Usa únicamente como fuentes `docs/specs/donations-inventory/domain.md` (estados `Borrador`, `Publicado`, `Agotado`, `Vencido`, `Retirado`; invariantes I-LOT-1 a I-LOT-13; política de alertas §5.1) y el `domain.md` y `requirements.md` de RES en la rama `feature/reservations-logistics`. No cambies los nombres de los estados; si crees que falta uno, propónlo indicando qué invariante lo exige. Antes de dar la tabla de transiciones, enumera explícitamente los casos borde: (1) dos reservas concurrentes que piden más de lo disponible en el mismo lote; (2) un lote `Agotado` cuya asignación se libera por cancelación o expiración de la reserva; (3) el plazo de aprovechamiento vence antes que la fecha límite; (4) el lote vence mientras tiene asignaciones `Comprometida`; (5) una recogida que llega justo en el límite del plazo de aprovechamiento; (6) el donante intenta retirar un lote con asignaciones comprometidas; (7) una liberación o un consumo repetidos con la misma clave. Para cada caso, da estado antes → evento → estado después → invariante que lo protege. El caso de la cantidad no entregada en una recogida parcial está pendiente con Jose (P-DON-05): no lo decidas, muestra cómo quedaría la máquina de estados con cada una de las dos opciones (vuelve al disponible si el lote sigue elegible / sale del catálogo). Señala cualquier otro caso que dependa de una decisión del equipo todavía no tomada.
- **Respuesta obtenida (extracto):** `domain.md` §3.4.
  - Del lote: 8 transiciones (T1 a T8) y los estados finales.
  - De la asignación: 5 transiciones (`Comprometida` → `Liberada` o `Consumida`, con idempotencia y conflicto).
  - Los 7 casos borde, cada uno con el invariante que lo protege.
  - Para P-DON-05, una tabla con las opciones A y B, su riesgo y una mitigación posible: registrar el **motivo** del faltante.
  - Una regla nueva: la elegibilidad se calcula con la hora del momento dentro de la transacción, sin confiar en el estado guardado, igual que en RES.
- **Qué falló o quedó ambiguo:**
  - **I. I-LOT-5 estaba incompleto.** PL-DON-02 escribió `disponible = total − comprometidas − consumidas`, pero I-LOT-8 hace que una cantidad liberada de un lote inelegible «salga del catálogo», y esa cantidad no tenía dónde ir. El razonamiento por casos borde lo detectó en los casos 2 y 4: es una **regresión del modelo anterior**. → Propuesta: `cantidadNoAprovechada`. `[PENDIENTE: Kelly]`
  - **J. El nombre `Vencido` es ambiguo.** Un lote deja de ser aprovechable al cumplirse el plazo, aunque el alimento no haya vencido (caso 3). → Alternativa: `Cerrado`. `[PENDIENTE: Kelly]`
  - **K. Retiro con asignaciones comprometidas (caso 6).** Hay dos opciones; la propuesta del modelo es rechazar el retiro mientras haya asignaciones comprometidas. → `[PENDIENTE: Kelly]`
  - **L. El modelo se salió de las fuentes permitidas.** En la primera redacción de la tabla de P-DON-05 citó la bitácora de RES (PL-RES-03, «tiene 10 panes en lugar de 30»), que no estaba entre las fuentes autorizadas. Se detectó al revisar el resultado y se reemplazó por RF-RES-04 («recogida parcial declarada por el donante»), que sí lo está. La conclusión no cambió.
  - **M. Con un faltante, las dos opciones son malas en algún caso.** Por eso P-DON-05 no se resuelve escogiendo A o B sin más: depende del motivo del faltante, un dato que hoy RES no captura. Hay que llevarlo a Jose.
- **Refinamiento** (directo sobre el resultado, sin volver a ejecutar el prompt):
  - *I resuelto (Kelly):* se agregó `cantidadNoAprovechada` al lote, y se corrigieron I-LOT-5 e I-LOT-8.
  - *K (Kelly):* considera que el retiro con reservas activas sí debe contemplarse, pero no se cambia en DON porque afecta a RES. Queda como aviso para Jose en P-DON-05 (5), y T7 se mantiene mientras tanto.
  - *J:* Kelly pidió un ejemplo antes de decidir. El modelo le mostró el caso de unas galletas con «consumir preferentemente antes de 10-dic» y un plazo que vence el 7-dic. Su decisión:
    - `Vencido` queda solo para cuando pasa la **fecha límite**.
    - Se agrega `Cerrado` para cuando se cumple el **plazo de aprovechamiento**.
    - Kelly agregó un caso que el modelo no había considerado: **el donante puede aceptar recogidas después del plazo**. Se modeló como extensión del plazo (I-LOT-15; transiciones T9 y T10) sin superar la fecha límite.
  - *Efectos que el modelo derivó de la decisión J:*
    - I-LOT-8 cambia: en un lote `Cerrado`, lo liberado vuelve al disponible sin ofrecerse, para no perderlo si se extiende el plazo.
    - Nuevo I-LOT-14: al pasar a `Vencido` o `Retirado`, lo disponible pasa a no aprovechada.
    - Transiciones T8 a T12 y eventos nuevos `LoteCerrado` y `PlazoExtendido`.
    - Un **aviso de cierre** al donante. Era una propuesta del modelo; *Kelly la confirmó el 29-nov.*
  - *Prioridad de la extensión del plazo (Kelly):* **`Posterior`**. Esto generó un ajuste de coherencia que hizo el modelo: en el MVP un lote `Cerrado` solo pasa a `Vencido`, T9 y T10 quedan marcadas `Posterior`, y el aviso de cierre del MVP informa la cantidad pendiente sin ofrecer la extensión.
- **Estado:** cerrada el 29-nov. Siguen abiertos P-DON-05 (con Jose: cantidad no entregada, retiro con reservas, extensión del plazo y casos 4 y 5) y la confirmación de Jose en el PR.
- **Resultado válido y cómo se verificó:**
  - Cada transición cita sus invariantes.
  - Los casos 4 y 5 se compararon con las reglas de RES: `venceEn` ≤ plazo de aprovechamiento, fin de la ventana excluido, «una sola transición efectiva» y «las operaciones verifican la vigencia aunque el proceso de expiración aún no haya corrido».
  - _(falta que Jose confirme los casos 4 y 5 y P-DON-05)_
- **Artefactos afectados:** `domain.md` §3.4 (nuevo); propuesta de corrección de I-LOT-5; P-DON-05 (para RES)

## PL-DON-04 — Requisitos SDD y escenarios BDD (K-04)

- **Fecha / autor / herramienta y modelo:** 29-nov-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Objetivo:** redactar RF-DON/NFR-DON y sus escenarios Gherkin con el mismo formato que RES y CUM.
- **Técnica aplicada y por qué:** *Few-Shot* con `requirements.md` y `scenarios.feature` de RES y CUM, más rol con restricciones que exige NFR cuantitativos y una sola fuente de contenido. El formato RF/NFR y el estilo de Gherkin en español con etiquetas `@RF-/@RN-` ya está fijado por el equipo; copiar el patrón evita reinventar el formato y perder tiempo en iteraciones de forma en vez de contenido.
- **Prompt inicial:** el borrador preparado al inicio se ajustó **antes de ejecutarlo**:
  - `domain.md` pasa a ser la única fuente de contenido;
  - se listan los comportamientos que deben quedar cubiertos, que ya no son solo los 4 o 5 RF del plan;
  - se exigen escenarios para los 7 casos borde;
  - se prohíben escenarios para lo que sigue pendiente.

  Kelly lo revisó y aprobó el 29-nov. Texto ejecutado:
  > Actúas como especificador SDD/BDD del contexto DON (Donaciones e inventario) de RescateAlimentos Colombia. Como ejemplo de formato (no de contenido) usa el `requirements.md` y el `scenarios.feature` de CUM (rama `feature/compliance-traceability`) y de RES (rama `feature/reservations-logistics`). Fuente de contenido única: `docs/specs/donations-inventory/domain.md`. Todo requisito debe salir de sus invariantes (I-LOT, I-DON), transiciones (T1–T12), casos borde (§3.4) y política de alertas (§5.1); no agregues comportamiento que no esté ahí. **requirements.md:** tabla resumen (ID, requisito, prioridad, reglas, escenarios) y una sección por requisito con enunciado, justificación, reglas `RN-NN`, prioridad (`MVP` o `Posterior`) y criterios de aceptación con IDs de escenario. Cubre como mínimo: publicar un lote (T1), comprometer, liberar y consumir inventario para RES (`GestionInventario`), catálogo con filtros por municipio, categoría y disponibilidad ordenado por fecha límite más próxima, alertas y avisos de §5.1, cierre y vencimiento del lote (T5, T11), retiro del lote (T7) y extensión del plazo (I-LOT-15, `Posterior`). Agrega dos NFR: desempeño del catálogo y del compromiso de inventario, y disponibilidad y tolerancia a fallos del inventario y las notificaciones. Cada NFR lleva latencia P95 y P99 en ms, throughput en RPS, disponibilidad en % y tolerancia a fallos (qué falla, qué se degrada y en cuánto se recupera), con entorno, carga y método de medición como en `NFR-RES-01` y `NFR-RES-02`. Son **objetivos propuestos**, nunca mediciones. **scenarios.feature:** Gherkin en español (`# language: es`), con antecedentes y datos concretos (fechas, cantidades, municipios del piloto). Cada escenario lleva la etiqueta de su requisito, de sus reglas y un ID estable `@ESC-DON-NN`. Incluye al menos un escenario por requisito y los negativos y de borde de los casos 1 a 7 de §3.4. Un comportamiento por escenario. No escribas escenarios para lo que sigue sin decidir (P-DON-01, P-DON-05 y los `[PENDIENTE]` de `domain.md`). Lístalos al final como «Escenarios pendientes de decisión». Si un requisito necesita algo que el `domain.md` no define, dilo en vez de inventarlo.
- **Respuesta obtenida (extracto):**
  - `requirements.md`: 9 RF (8 MVP y RF-DON-09 `Posterior`) y 2 NFR.
  - `scenarios.feature`: 40 escenarios, ESC-DON-01 a ESC-DON-40, que incluyen los casos borde 1, 2, 3, 4, 5 y 7. El caso 6 quedó entre los pendientes.
  - Una tabla de 5 «Escenarios pendientes de decisión».
  - Los NFR usan el entorno de NFR-RES-01, porque el compromiso de inventario corre dentro de la transacción de la reserva. El objetivo del compromiso (P95 ≤ 100 ms, P99 ≤ 250 ms) se fijó para que quepa dentro del de la reserva completa (P95 ≤ 300 ms, P99 ≤ 600 ms).
- **Qué falló o quedó ambiguo:**
  - **N. El modelo etiquetó una regla que ningún escenario ejercita.** En la primera redacción, RF-DON-04 llevaba RN-06 («no se confirma recepción sin recolección previa»). Al revisar la cobertura etiqueta por etiqueta, ningún escenario de DON ejercitaba RN-06: esa regla la cumple RES. Se quitó la regla de RF-DON-04. Habría salido como aviso `REGLA_SIN_ESCENARIO` en `rtm-auditor`.
  - **O. RN-13 no se puede etiquetar.** La declaración de aptitud (RN-13 candidata, PL-DON-01) no está en `propuesta.md` §7, así que `rtm-auditor` la marcaría como regla inexistente. Se dejó en el texto de RF-DON-01 sin etiqueta. → `[PENDIENTE: equipo]` agregar RN-13 a `propuesta.md` §7.
  - **P. Los NFR de RES y CUM usan entornos distintos.** RES usa 2 vCPU con 2 GiB por servicio y 10 min de prueba; CUM usa una máquina de 4 vCPU con 8 GB y 15 min. DON siguió a RES. → `[PENDIENTE: equipo]` acordar un entorno común.
  - **Q. Cifras de los NFR propuestas por el modelo:** 2 000 lotes, 50 RPS en el catálogo, P95/P99 de 300/800 ms, contención del 20 % sobre 10 lotes, reintentos del correo a los 1, 5 y 15 min, y alertas con máximo 2 h de retraso. Salen del alcance del piloto y de los NFR de RES, no de una medición. → `[PENDIENTE: Kelly revisa]`.
  - **R. La prioridad MVP de RF-DON-08 (retiro de un lote) es propuesta del modelo.** El plan inicial lo marcaba como `Posterior` opcional. → `[PENDIENTE: Kelly]`.
  - **S. El prompt tenía una contradicción.** Exigía escenarios para los 7 casos borde y a la vez prohibía escenarios de lo pendiente, pero el caso 6 (retiro con reservas activas) es parte de P-DON-05. Se resolvió dándole prioridad a la prohibición: el caso 6 quedó en la tabla de pendientes.
- **Refinamiento** (directo sobre el resultado, sin volver a ejecutar el prompt):
  - *Q (Kelly):* «siento que los SLOs que estás planteando están muy altos, ¿por qué poner P99? ¿cómo validamos que eso sí se cumpla?». Respuesta del modelo:
    - el P99 lo exige el enunciado;
    - lo que más se pasaba era la **carga**. Con 60 receptoras consultando a la vez cada 5 s salen unas 12 RPS, y se habían puesto 50 (cuatro veces más);
    - en E1 los NFR son objetivos. Se validan en E2 y E3 con Locust, cronometrando el tramo del compromiso y simulando caídas de contenedores. La disponibilidad mensual no podrá medirse completa antes del 19-dic.
  - *Decisión de Kelly:* aprueba la propuesta. El catálogo queda en **15 RPS, P95 ≤ 500 ms y P99 ≤ 1 000 ms**. El compromiso conserva P95 ≤ 100 ms y P99 ≤ 250 ms, y su carga de 20 RPS queda por acordar con Jose (P-DON-05, punto 7), porque bajarla solo en DON rompería la coherencia con NFR-RES-01.
  - *Lección:* el modelo había fijado la carga copiando un NFR de otro contexto en vez de estimarla desde el tamaño del piloto.
  - *R (Kelly):* el retiro de un lote (RF-DON-08, T7) queda **`Posterior`**. Se ajustaron `requirements.md` y la transición T7 de `domain.md`.
  - *Método de validación de los NFR (Kelly):* el modelo ofreció agregarlo al NFR (Locust, cronometraje del compromiso, caídas simuladas y la limitación de la disponibilidad mensual). Kelly decidió **no agregarlo por ahora y analizarlo después**. `[PENDIENTE: Kelly, para E2]`
- **Estado:** cerrada el 29-nov. Siguen abiertos O (RN-13 en `propuesta.md`), P (entorno común de los NFR), P-DON-05 punto 7 (carga con Jose) y el método de validación de los NFR.
- **Resultado válido y cómo se verificó:**
  - Una comprobación automática con un script de Python de un solo uso dio:
    - 40 escenarios, sin IDs duplicados ni huecos;
    - los 11 requisitos tienen al menos un escenario;
    - ningún escenario apunta a un requisito inexistente;
    - las reglas `@RN-` de cada requisito coinciden con su tabla resumen.
  - Cada criterio de aceptación apunta a escenarios que existen (ESC-DON-01 a 40, sin huecos ni repetidos).
  - Las fechas de los escenarios de alertas se comprobaron a mano contra el umbral de 5 días y el de 24 horas.
  - _(falta la auditoría con `rtm-auditor` cuando exista `traceability.csv`, en PL-DON-05)_
- **Artefactos afectados:** `docs/specs/donations-inventory/requirements.md` (nuevo) y `scenarios.feature` (nuevo)

## PL-DON-05 — Diagramas Mermaid y RTM del módulo (K-05)

- **Fecha / autor / herramienta y modelo:** 30-nov-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Objetivo:** generar los diagramas de DON y `traceability.csv` sin desviarse del `domain.md` ni del `requirements.md` ya validados, y verificar el resultado con `rtm-auditor`.
- **Técnica aplicada y por qué:** rol con restricciones, pidiendo los diagramas como *transformación* de los archivos ya acordados, no como generación libre, para no contradecir el modelo inventando entidades o relaciones. El resultado se verifica con una herramienta determinista, el script de la Skill `rtm-auditor` de David, en vez de confiar en la revisión del propio modelo.
- **Prompt inicial:** el borrador preparado al inicio se ajustó **antes de ejecutarlo**:
  - se agregó un tercer diagrama, el de estados del lote, porque con 12 transiciones la máquina de estados se entiende mejor dibujada;
  - se fijaron los nombres de los archivos siguiendo la convención de CUM;
  - se pidió ejecutar `rtm-auditor` y reportar su salida **sin corregir**, para dejar la evidencia «esperado vs. observado».

  Kelly lo revisó y aprobó el 30-nov. Texto ejecutado:
  > A partir únicamente de `docs/specs/donations-inventory/domain.md` y `requirements.md`, genera en esa misma carpeta: (1) `domain-model.mmd`: diagrama de clases Mermaid (`classDiagram`) con los agregados `Lote` y `Donacion`, la entidad `Asignacion`, los Value Objects y los datos de referencia `Categoria`, con sus relaciones y cardinalidades; (2) `lote-estados.mmd`: diagrama de estados Mermaid (`stateDiagram-v2`) del lote con las transiciones T1 a T12 de §3.4, marcando las que son `Posterior`; (3) `process-inventario.mmd`: diagrama de secuencia Mermaid (`sequenceDiagram`) del flujo publicar → comprometer → consumir o liberar, con los participantes Donante, DON, IAM, CUM (prevalidación consultiva y auditoría) y RES, y el `Notificador` para las alertas. Usa los nombres del lenguaje ubicuo tal cual. No agregues entidades, atributos, estados, transiciones ni mensajes que no estén en esas dos fuentes; si crees que falta algo, dilo en vez de inventarlo. (4) `traceability.csv` con las mismas columnas de `docs/specs/rtm.csv` (`id,tipo,descripcion,bounded_context,reglas_negocio,escenarios_bdd,archivo_feature,responsable,estado`). Una fila por cada RF y NFR de `requirements.md`, con reglas y escenarios separados por `;`, responsable Kelly y estado `borrador`; a los `Posterior` agrégales «(Posterior)» en la descripción, como en la matriz de CUM. Al terminar, ejecuta el script de la Skill `rtm-auditor` (`.opencode/skills/rtm-auditor/scripts/audit_rtm.py`, rama `feature/compliance-traceability`) sobre el contexto DON y reporta sus errores y avisos tal como salen, **sin corregirlos todavía**.
- **Respuesta obtenida (extracto):**
  - `domain-model.mmd`: 2 agregados, 1 entidad, 6 Value Objects, `Categoria` y 3 enumeraciones, con una nota de I-LOT-3 e I-LOT-5.
  - `lote-estados.mmd`: T1 a T12, con T7, T9 y T10 marcadas `Posterior`.
  - `process-inventario.mmd`: publicación (con la prevalidación consultiva en un bloque `opt`), compromiso dentro de la misma transacción, y consumo o liberación, con una nota de P-DON-05.
  - `traceability.csv`: 11 filas.
  - **Salida de `rtm-auditor`** (script tomado de `origin/feature/compliance-traceability` y ejecutado desde la raíz del repo, código de salida 1). **1 error y 17 avisos:**
    - `ERROR RTM_REGLAS_DIFIEREN`: RF-DON-01: RTM ['RN-03', 'RN-05', 'RN-09', 'RN-12'] vs requirements.md ['RN-03', 'RN-05', 'RN-09', 'RN-12', 'RN-13'].
    - 3 × `AVISO CONTEXTO_SIN_SPECS`: CUM, IAM y RES no tienen specs en `main`.
    - 3 × `AVISO REGLA_NO_CUBIERTA`: RN-01, RN-06 y RN-11.
    - 11 × `AVISO CONSOLIDADA_DESACTUALIZADA`: las filas de DON no están en `docs/specs/rtm.csv`.
- **Qué falló o quedó ambiguo:**
  - **T. El auditor encontró un error que la revisión del modelo no vio.** En PL-DON-04 el modelo decidió no etiquetar RN-13 (hallazgo O), pero la mencionó dentro de la línea `**Reglas:**` de RF-DON-01. El script lee como reglas todos los `RN-NN` de esa línea, así que concluyó que el requisito declara RN-13 y que la matriz la omite. La comprobación automática de PL-DON-04 no lo detectó porque comparaba contra la tabla resumen y no contra esa línea. → Corrección propuesta: sacar la mención de RN-13 de la línea `**Reglas:**` y llevarla a la justificación. `[PENDIENTE: autorización de Kelly para corregir]`
  - **U. Los 17 avisos son esperados y no requieren cambios en DON:**
    - `CONTEXTO_SIN_SPECS`: el trabajo de Jose y David está en sus ramas, sin merge a `main`.
    - `REGLA_NO_CUBIERTA`: RN-01, RN-06 y RN-11 las cubren IAM, RES y CUM.
    - `CONSOLIDADA_DESACTUALIZADA`: la matriz consolidada la regenera Jose con `--write` en la ventana de integración (`plan-entrega-1.md`).
  - **V. Los diagramas no se renderizaron.** Su sintaxis Mermaid no se validó con una herramienta. → Revisarlos en el editor de Mermaid o en la vista previa de GitHub antes del PR.
  - **W. Kelly encontró un error de sintaxis que el modelo no vio** (30-nov, al revisar los diagramas). En `process-inventario.mmd`, una nota (`Note over RES,DON`) usaba `;` dentro del texto. En los diagramas de secuencia de Mermaid el `;` separa instrucciones, así que la nota se partía en tres y las dos últimas partes no eran válidas.
    - *Corrección:* se cambiaron los `;` por una frase con comas, también en el comentario de la primera línea.
    - *Revisión preventiva del resto:* en `domain-model.mmd`, los estereotipos con espacios o tildes (`<<Agregado raíz>>`, `<<Value Object>>`, `<<Dato de referencia>>`) quedaron en una sola palabra: `<<AgregadoRaiz>>`, `<<ValueObject>>` y `<<DatoDeReferencia>>`.
    - *Lección:* el modelo generó Mermaid sin validarlo y no conocía esa regla del `;`. Validar con una herramienta antes de dar el diagrama por bueno.
    - *Validación:* el modelo intentó renderizar los tres diagramas con `@mermaid-js/mermaid-cli`, pero la política de permisos del entorno bloqueó la descarga y ejecución del paquete. *Kelly confirmó el 30-nov que los tres diagramas se renderizan correctamente* después de la corrección.
- **Refinamiento** (directo, autorizado por Kelly el 30-nov): en RF-DON-01 la mención de RN-13 pasó de la línea `**Reglas:**` a la justificación. No se tocó ningún ID.
- **Resultado válido y cómo se verificó:** `rtm-auditor` pasó de **1 error y 17 avisos** a **0 errores y 17 avisos** (código de salida 0). Los 17 avisos son los esperados del punto U.
- **Estado:** cerrada el 30-nov. Los diagramas se renderizan (hallazgos V y W resueltos).
- **Artefactos afectados:** `domain-model.mmd`, `lote-estados.mmd`, `process-inventario.mmd` y `traceability.csv` (nuevos); `requirements.md` (RF-DON-01)

## PL-DON-06 — Skill `spec-writer` y evidencia (K-06)

- **Fecha / autor / herramienta y modelo:** 30-nov-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Objetivo:** definir la Skill `spec-writer` y validarla con un cambio real: la cantidad no entregada en una recogida parcial (opción A de P-DON-05).
- **Técnica aplicada y por qué:** rol con restricciones estricto, porque es una Skill operativa y no prosa libre, más *Chain-of-Thought* para que explique cada decisión. La salida esperada se escribe **antes** de ejecutar, para que la comparación «esperado vs. observado» sea honesta. El resultado se verifica con una herramienta determinista (`audit_rtm.py`).
- **Prompt inicial:** el borrador preparado al inicio se ajustó **antes de ejecutarlo**:
  - el caso se aplica **sobre copias** en `evidence/`, porque P-DON-05 sigue pendiente con Jose y aplicarlo a la especificación real habría sido decidir sin él;
  - las restricciones de la Skill salen de los errores reales de PL-DON-01 a 05;
  - se exige escribir la salida esperada antes y terminar con `audit_rtm.py`.

  Kelly lo revisó y aprobó el 30-nov. Texto ejecutado:
  > Actúas como diseñador de Skills de este repositorio. **(1) Define la Skill.** Escribe `.opencode/skills/spec-writer/SKILL.md` con la misma forma que `rtm-auditor/SKILL.md` (rama `feature/compliance-traceability`) y `bdd-validator/SKILL.md` (rama `feature/reservations-logistics`): frontmatter con `name` y `description`, entradas, procedimiento numerado, formato del reporte, restricciones y validación. Su contrato, según `.opencode/skills/README.md`, es: recibe la descripción del cambio o el informe de impacto de `domain-modeler`, más el `requirements.md` y el `.feature` afectados; devuelve los RF/NFR y escenarios actualizados conservando los IDs existentes; lo nuevo recibe el siguiente número libre y una prioridad; lo que no cambia no se toca; entrega el resultado a `bdd-validator` y `rtm-auditor`. Incluye como restricciones lo aprendido en PL-DON-01 a 05: nunca renumerar ni reutilizar un ID; no etiquetar reglas que no estén en `propuesta.md` §7, ni mencionar un `RN-NN` en la línea `**Reglas:**` si no aplica (hallazgo T); no escribir escenarios para comportamiento pendiente de decisión; no editar carpetas de otros contextos, sino proponer el cambio a su dueño; terminar ejecutando `audit_rtm.py` y no dar nada por resuelto sin esa ejecución. **(2) Aplícala a un caso real.** El caso es la opción A de P-DON-05: «en una recogida parcial, la cantidad no entregada vuelve al disponible si el lote sigue elegible; si está `Cerrado`, vuelve sin ofrecerse; si está `Vencido` o `Retirado`, pasa a no aprovechada». Como la decisión sigue pendiente con Jose, aplícala como propuesta sobre copias en `evidence/`, sin modificar el `requirements.md` ni el `scenarios.feature` reales. Antes de ejecutarla, escribe la salida que esperas. Luego explica paso a paso qué cambia, qué no cambia y por qué, y señala qué parte del cambio toca a RES. **(3) Deja la evidencia.** En `evidence/caso-1.md`: el cambio de entrada, la salida esperada frente a la observada y el resultado de `audit_rtm.py` sobre la copia. En `evidence/correcciones.md`: las alucinaciones, regresiones o ambigüedades detectadas y cómo se corrigió la Skill.
- **Respuesta obtenida (extracto):**
  - `SKILL.md` v1: 6 pasos y 7 restricciones.
  - `evidence/caso-1.md`: la salida esperada, escrita antes de ejecutar, y el razonamiento en 6 pasos.
  - Copia candidata en `evidence/caso-1/`: RF-DON-04 modificado y los escenarios nuevos ESC-DON-41 a 43.
  - `audit_rtm.py` sobre la copia: **0 errores**. La base sigue intacta y con 0 errores.
- **Qué falló o quedó ambiguo:**
  - **X. La Skill escribió escenarios imposibles y el auditor no lo detectó.** ESC-DON-42 (consumir en un lote `Cerrado`) y ESC-DON-43 (en un lote `Vencido`) no pueden ocurrir: RES solo registra la recogida con la reserva vigente (RF-RES-04), y `venceEn` ≤ plazo ≤ fecha límite. Así que al consumir, el lote siempre está elegible.
    - *Causa:* el cambio de entrada (escrito por el modelo al preparar el prompt) copiaba las ramas de RF-DON-03 (liberar), que sí son alcanzables, y la Skill v1 lo aplicó literalmente.
    - *Cómo se detectó:* `audit_rtm.py` dio 0 errores porque valida IDs y etiquetas, no si el comportamiento puede ocurrir. El error salió al releer los escenarios contra la máquina de estados de `domain.md` y el contrato de RES.
  - **Y. RN-05 se agregó sin que estuviera en la salida esperada**, porque los escenarios nuevos dependen del plazo. RN-04 se consideró por analogía y se descartó.
  - **Z. Un hallazgo en `domain.md` que estaba fuera del alcance de la Skill.** La fórmula de I-LOT-5 ya devuelve al disponible la cantidad no entregada, así que la opción A es lo que la fórmula hace por defecto, y la opción B exigiría una regla explícita. Además, la tabla de P-DON-05 en §3.4 de `domain.md` tiene las mismas ramas inalcanzables que X. → Se reportó a la dueña del dominio, Kelly, que autorizó la corrección el 30-nov. En `domain.md`:
    - se quitaron las ramas `Cerrado` y `Vencido` de la opción A en la tabla de P-DON-05;
    - se agregó la fila «Efecto en I-LOT-5» y la explicación de por qué al consumir el lote siempre está elegible;
    - se precisó I-LOT-9.

    La decisión entre la opción A y la B sigue pendiente con Jose.
  - **AA. La entrada no traía la mitigación de `domain.md` §3.4** (registrar el motivo del faltante). La Skill no la inventó: la dejó como riesgo conocido `[PENDIENTE: Jose]`.
- **Refinamiento** (la Skill se corrigió y se volvió a aplicar; la ejecución del caso se repitió porque cambiaron las restricciones de la Skill):
  - *Skill v2:* `domain.md` como entrada de solo lectura; nuevo paso 4 de **alcanzabilidad** con reporte de «casos inalcanzables»; el paso 6 exige releer los escenarios después del script; prohibido agregar reglas por analogía; se aclara qué es el «siguiente número libre». Detalle en `evidence/correcciones.md` (C-1 a C-5).
  - *Copia v2:* RF-DON-04 con una sola regla (vuelve al disponible) y la explicación de por qué las otras ramas no ocurren. Solo queda **ESC-DON-41**; 42 y 43 se descartaron antes de publicarse.
- **Resultado válido y cómo se verificó:**
  - `audit_rtm.py` sobre la copia v2: **0 errores**, 3 avisos esperados y 41 escenarios.
  - Una comparación con `diff` confirma que solo cambiaron RF-DON-04, su fila de la RTM, la tabla de pendientes y un escenario nuevo.
  - `git status`: los archivos reales no cambiaron, y `audit_rtm.py` sobre el repositorio real sigue en 0 errores.
  - *Pendiente:* que Jose decida P-DON-05 y pase la copia por `bdd-validator`. Si aprueba la opción A, la copia v2 se lleva a `docs/specs/donations-inventory/`.
- **Artefactos afectados:** `.opencode/skills/spec-writer/SKILL.md` (nuevo, v2), `evidence/caso-1.md`, `evidence/correcciones.md` y `evidence/caso-1/` (copia candidata). La especificación real no cambió.

## PL-DON-07 — Faltante en una recogida parcial (Skill `spec-writer`, caso 2)

- **Fecha / autor / herramienta y modelo:** 30-nov-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Objetivo:** aplicar a la especificación real la decisión de Jose y Kelly sobre P-DON-05, punto 1, y validar la Skill `spec-writer` v2 con un segundo caso real, esta vez ya decidido.
- **Origen del cambio:** respuestas del equipo al mensaje de cierre de Kelly.
  - *Jose:* «si se reservaron 30 panes y solo había 10 al recogerlos, propongo cerrar el compromiso de inventario por los 30 y registrar 10 entregados y 20 faltantes, para que esos 20 no vuelvan a aparecer como disponibles en el catálogo». Es la opción B.
  - *David:* pidió el peso por unidad en kg y la lista de categorías. Ya estaban en el PR, así que no hubo cambios.
- **Decisiones de Kelly:**
  - acepta la opción B;
  - acepta la recomendación del modelo de registrar el faltante en un campo **aparte**, `cantidadFaltante`, y no en `cantidadNoAprovechada`, para que los indicadores de CUM no cuenten como desperdicio unidades que nunca existieron.
- **Técnica aplicada y por qué:** rol con restricciones (el procedimiento lo define la Skill), en dos pasos que siguen la cadena de cambio: dominio → requisitos. Se verificó con `audit_rtm.py`.
- **Prompt (mostrado a Kelly y aprobado antes de ejecutar):**
  > Aplica el cambio ya decidido entre Kelly y Jose el 30-nov (P-DON-05, punto 1): «En una recogida parcial, la asignación se cierra por la cantidad comprometida completa. Se registran la cantidad entregada y la diferencia como **faltante**, en un campo nuevo del lote, `cantidadFaltante`, separado de `cantidadNoAprovechada`. Las unidades faltantes no vuelven al disponible del catálogo». Hazlo en dos pasos, siguiendo la cadena de cambio: **Paso 1 (dominio, con autorización de Kelly como dueña).** Actualiza `docs/specs/donations-inventory/domain.md`: el atributo nuevo `cantidadFaltante`, el término en el lenguaje ubicuo, la fórmula de I-LOT-5, I-LOT-9, la carga del evento `InventarioConsumido`, y la tabla de P-DON-05 de §3.4 y la sección de pendientes, marcando el punto 1 como resuelto. No hay `domain-modeler`; este paso cumple su papel. **Paso 2 (Skill `spec-writer`).** Aplica `.opencode/skills/spec-writer/SKILL.md` (v2) a los archivos **reales** `requirements.md`, `scenarios.feature` y `traceability.csv`. Sigue su procedimiento: escribe la salida esperada en `evidence/caso-2.md` antes de editar, comprueba la alcanzabilidad contra el `domain.md` actualizado, edita lo mínimo conservando los IDs, ejecuta `audit_rtm.py` y deja el reporte en `caso-2.md`. Lo que toque a RES o CUM se reporta a Jose y a David sin editar sus carpetas.
- **Respuesta obtenida (extracto):**
  - **Paso 1 (`domain.md`):**
    - el término «Cantidad faltante» y el atributo `cantidadFaltante`;
    - I-LOT-5 con `− faltante`;
    - I-LOT-9 con el destino de la diferencia;
    - `InventarioConsumido` con las cantidades entregada y faltante;
    - P-DON-05, punto 1, marcado como resuelto, conservando la comparación de las opciones A y B y el riesgo aceptado.
  - **Paso 2 (Skill):**
    - la salida esperada se escribió en `caso-2.md` antes de editar;
    - RF-DON-04 actualizado;
    - escenario nuevo **ESC-DON-41**;
    - se quitó la fila de pendientes de la recogida parcial;
    - la fila de RF-DON-04 en `traceability.csv` quedó actualizada.
- **Qué falló o quedó ambiguo:**
  - **AB. Sin diferencias entre lo esperado y lo observado en la edición.** Con las correcciones C-1 a C-5 de la Skill v2, no se repitieron los defectos del caso 1: no hubo escenarios inalcanzables ni reglas agregadas por analogía, y el ID del escenario se reutilizó de forma correcta. Es evidencia de que las correcciones funcionaron.
  - **AC. Hallazgo nuevo, fuera de alcance:** el faltante queda registrado dos veces, en RES (frente a la reserva) y en DON (en el lote). → Se reporta a Jose: debe ser el mismo valor, en la misma transacción.
- **Refinamiento:** no fue necesario.
- **Resultado válido y cómo se verificó:**
  - `audit_rtm.py` sobre el repositorio: **0 errores**, 17 avisos esperados, 41 escenarios.
  - `git diff --stat`: solo los cambios previstos.
  - Relectura de ESC-DON-41 contra la alcanzabilidad (paso 4 de la Skill).
- **Artefactos afectados:**
  - `domain.md`;
  - `requirements.md` (RF-DON-04);
  - `scenarios.feature` (ESC-DON-41);
  - `traceability.csv`;
  - `.opencode/skills/spec-writer/evidence/caso-2.md` (nuevo).

  El caso 1 (`evidence/caso-1/`) se conserva como evidencia de una alternativa descartada.

## PL-DON-08 — Lote elegible y lote vigente, más las respuestas de Jose (Skill `spec-writer`, caso 3)

- **Fecha / autor / herramienta y modelo:** 30-nov-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Objetivo:** incorporar las respuestas de Jose a P-DON-05 y corregir un defecto de lenguaje ubicuo que él detectó al revisar el PR.
- **Origen (respuestas de Jose):**
  - *Faltante:* «sí, en la misma transacción [...] si falla uno de los registros, se revierte la operación completa».
  - *Retiro:* «propongo mantener lo que ya planteaste [...] DON rechaza el retiro voluntario si hay reservas activas y lo permite cuando ya no quede ninguna».
  - *Rendimiento:* mantener 20 RPS como meta de la prueba de carga, con el mismo valor en RES y DON.
  - *Pregunta:* «¿podemos aclarar que el estado Publicado se exige para crear reservas nuevas? Si una reserva toma todo el saldo, el lote pasa a Agotado (T2), pero esa reserva debería poder recogerse mientras siga vigente y esté dentro de su ventana de recogida».
- **Qué falló o quedó ambiguo:**
  - **AD. El modelo usó «elegible» para un lote `Agotado`.** En PL-DON-06 escribió «al consumir, el lote siempre está elegible» (I-LOT-9, nota de P-DON-05, T4, caso borde 2, ESC-DON-14), pero por definición «elegible» exige `Publicado`. Ni la Skill ni `audit_rtm.py` lo detectaron; lo detectó Jose en la revisión cruzada.
  - **AE. Malentendido sobre la carga:** Jose leyó las «12» como usuarios, pero eran solicitudes por segundo estimadas (60 receptoras haciendo una consulta cada 5 s). No cambia la decisión: 20 RPS como meta de prueba.
- **Decisiones de Kelly:** aceptar las tres respuestas de Jose y separar «lote elegible» (para comprometer) de «lote vigente» (`Publicado` o `Agotado`; para consumir y para que una liberación devuelva unidades).
- **Técnica aplicada y por qué:** rol con restricciones (procedimiento de la Skill) en dos pasos, dominio → requisitos, verificado con `audit_rtm.py`. Es un cambio de **término**, no de comportamiento, así que prueba que la Skill no cambia más de lo que el término exige.
- **Prompt (mostrado a Kelly y aprobado antes de ejecutar):**
  > Aplica estos cambios, ya decididos con Jose el 30-nov, siguiendo la cadena de cambio: **Paso 1 (dominio, con autorización de Kelly).** En `domain.md`: (a) separa «lote elegible» (`Publicado` con plazo y fecha vigentes; se exige para comprometer) de «lote vigente» (`Publicado` o `Agotado` con plazo y fecha vigentes; se exige para consumir y para que una liberación devuelva unidades). Corrige I-LOT-6, I-LOT-8, I-LOT-9, T4, el caso borde 2 y la nota de P-DON-05 donde «elegible» se usó para un lote `Agotado`. (b) P-DON-05, punto 1: la recogida en RES y el cierre de la asignación en DON van en la misma transacción; si uno falla, se revierte todo. (c) Punto 5: DON rechaza el retiro voluntario si hay asignaciones `Comprometida` y lo permite cuando no queda ninguna (T7, caso 6 resuelto). (d) Punto 7: se mantienen 20 RPS como meta de la prueba de carga del compromiso, el mismo valor que en RES. **Paso 2 (Skill `spec-writer` v2) sobre los archivos reales.** Escribe primero la salida esperada en `evidence/caso-3.md`. Actualiza RF-DON-02, 03 y 04 y ESC-DON-14 al término correcto, conservando los IDs. Agrega a RF-DON-04 la atomicidad con RES y el escenario de reversión si falla un registro. Agrega a RF-DON-08 el escenario del retiro rechazado con reservas activas, y quítalo de la tabla de pendientes. En NFR-DON-01, quita el `[PENDIENTE]` de la carga. Comprueba la alcanzabilidad, ejecuta `audit_rtm.py` y deja el reporte.
- **Respuesta obtenida (extracto):**
  - `domain.md`: término nuevo «Lote vigente»; I-LOT-9 (vigente y atomicidad); definición de vigencia y elegibilidad en §3.4; T4, el caso borde 2 y la nota de P-DON-05 corregidos; caso 6 y contrato `GestionInventario` actualizados.
  - `requirements.md`: RF-DON-03, RF-DON-04, RF-DON-08 y NFR-DON-01.
  - `scenarios.feature`: ESC-DON-14 corregido; **ESC-DON-42** (reversión) y **ESC-DON-43** (retiro rechazado) nuevos.
  - `traceability.csv`: filas de RF-DON-04 y RF-DON-08.
  - El prompt mencionaba I-LOT-6 e I-LOT-8 como afectados, pero no usaban mal el término y no se tocaron. RF-DON-02 tampoco cambió: al comprobarlo, ya usaba «elegible» correctamente.
- **Refinamiento:** se agregó a `SKILL.md` la comprobación de coherencia de términos con el lenguaje ubicuo (`evidence/correcciones.md`, **C-6**).
- **Resultado válido y cómo se verificó:** `audit_rtm.py` con **0 errores**, 17 avisos esperados y 43 escenarios; `git diff --stat` solo con los cambios previstos; relectura de ESC-DON-42 y 43 contra la alcanzabilidad.
- **Artefactos afectados:** `domain.md`, `requirements.md`, `scenarios.feature`, `traceability.csv`, `.opencode/skills/spec-writer/SKILL.md`, `evidence/caso-3.md` (nuevo) y `evidence/correcciones.md`.

## PL-DON-09 — Alinear la liberación y la repetición con el contrato `GestionInventario` (Entrega 2, Fase 0)

- **Fecha / autor / herramienta y modelo:** 5-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Objetivo:** resolver dos diferencias entre `domain.md` y el contrato de frontera `GestionInventario` (`src/rescate/shared/contratos/inventario.py`, rama `feature/fase-0-base`), detectadas al revisar la PR de la Fase 0 de E2.
- **Origen:** revisión de la PR de la Fase 0 (Kelly, con apoyo de la IA): (1) el contrato devuelve `volvio_al_disponible = false` al liberar en un lote `Cerrado`, pero T8 decía que la cantidad volvía al disponible sin ofrecerse; (2) el contrato rechaza con 409 (`asignacion_no_comprometida`) la repetición de `liberar` o `consumir`, pero la spec decía que se devolvía el resultado ya registrado.
- **Decisiones de Kelly:** ajustar la spec, no el contrato, en los dos casos. (A) En el MVP un lote `Cerrado` solo pasa a `Vencido` (la extensión del plazo es `Posterior`), así que lo liberado de un `Cerrado` pasa a `cantidadNoAprovechada`. (B) La repetición de `liberar` o `consumir` se rechaza como conflicto; la idempotencia de esos reintentos la garantiza RES con su propia clave (`reservations-logistics/requirements.md`, regla de idempotencia por operación).
- **Técnica aplicada y por qué:** rol con restricciones (procedimiento de la Skill `spec-writer`) con línea base escrita antes de editar, comprobación de I-LOT-5 y búsqueda de referencias residuales en todo el repositorio. Es un cambio de comportamiento pequeño y decidido, así que se edita lo mínimo sin crear IDs.
- **Prompt (mostrado a Kelly y aprobado antes de ejecutar):**
  > Rol: asistente de especificación de DON; sigue `AGENTS.md` y `spec-writer`. Decisión A (T8): al liberar una asignación de un lote `Cerrado`, la cantidad no vuelve al disponible, pasa a `cantidadNoAprovechada` como en T12 y `volvioAlDisponible = false`; se revisa al implementar la extensión. Decisión B: repetir `liberar` o `consumir` sobre una asignación ya `Liberada` o `Consumida` se rechaza como conflicto (`asignacion_no_comprometida`, 409); `comprometer` conserva su idempotencia por clave. Aplica las decisiones en `domain.md` (I-LOT-7, I-LOT-8, `cantidadNoAprovechada`, T8, tabla de Asignación, casos 2, 4 y 7), `requirements.md` (RF-DON-03) y `scenarios.feature` (ESC-DON-15 y ESC-DON-17, sin cambiar etiquetas); comprueba I-LOT-5; lista las referencias no cambiadas; no toques otros contextos; marca `[PENDIENTE]` lo no resuelto.
- **Respuesta obtenida (extracto):**
  - Línea base: se modifican I-LOT-7, I-LOT-8, `cantidadNoAprovechada`, T8, tabla de Asignación, casos 2, 4 y 7, RF-DON-03, ESC-DON-15 y ESC-DON-17; ningún ID nuevo; `traceability.csv` y `rtm.csv` intactos.
  - I-LOT-5 sigue cuadrando: al liberar en `Cerrado`, `Σ comprometidas` baja y `no aprovechada` sube en la misma cantidad, así que el disponible no cambia; en T11 lo que quede disponible también pasa a no aprovechada (I-LOT-14).
  - ESC-DON-15 ahora fija datos concretos (5 disponibles, 10 liberadas → 5 disponibles y 10 no aprovechadas) y el evento con `volvioAlDisponible` falso. ESC-DON-17 verifica el rechazo y que no se emite un segundo `InventarioLiberado`.
  - Se dejó `[PENDIENTE]` en I-LOT-8 para decidir, cuando exista la extensión del plazo, si lo liberado de un `Cerrado` vuelve al disponible.
- **Qué falló o quedó incompleto:**
  - **AF. El prompt no incluía `lote-estados.mmd`.** El diagrama de estados seguía diciendo «T8 liberar (vuelve al disponible sin ofrecerse)». Lo detectó la búsqueda de referencias residuales (paso 5 del prompt), no `audit_rtm.py`, que no lee diagramas. Se corrigió en el mismo cambio.
- **Resultado válido y cómo se verificó:** `audit_rtm.py` con **0 errores y 0 avisos** (43 escenarios de DON); `git grep` sin referencias a la regla anterior fuera de esta bitácora; el docstring del contrato (`falso si el lote ya no está vigente (T8, T12)`) ya coincide con la spec.
- **Artefactos afectados:** `domain.md`, `requirements.md`, `scenarios.feature`, `lote-estados.mmd` y esta bitácora.

## PL-DON-10 — ADR-001: monolito modular hexagonal (Entrega 2, K2-04)

- **Fecha / autor / herramienta y modelo:** 6-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-06-skill-hexagonal-guard-y-revision-pr-14.md](../../ai-sessions/don/2026-12-06-skill-hexagonal-guard-y-revision-pr-14.md) (índice en `docs/ai-sessions/don/README.md`)
- **Objetivo:** redactar ADR-001 en el formato MADR de la práctica guiada de la semana 2 (acordado por el equipo para las 7 ADR), con reglas de dependencia que luego verifique la Skill `hexagonal-guard`.
- **Técnica aplicada y por qué:** rol con restricciones y plantilla estricta, ejecutado en **modo Plan** (lectura de fuentes y propuesta sin escribir archivos), como en la práctica: Kelly revisó el borrador antes de guardarlo. Se pidieron tres opciones reales para evitar opciones de relleno y una salida aparte (NFR citados, choques de imports, pendientes) para poder verificar el resultado.
- **Prompt (mostrado a Kelly y aprobado antes de ejecutar):**
  > Rol: arquitecto de software del proyecto; sigue `AGENTS.md`; no escribas código en `src/`. Lee `propuesta.md` §8, `ajustes-2026-11-29.md`, la fila ADR-001 de `plan-entrega-2.md`, NFR-RES-01, NFR-DON-01 y los NFR que dependan de no tener saltos de red, `contratos-frontera.md`, `c4-contenedores.mmd`, `main.py`, `shared/` y §5 de cada `domain.md`. Redacta `docs/architecture/adr/ADR-001.md` con una sola decisión (monolito modular hexagonal, un paquete por contexto, fronteras por `shared/contratos/` y eventos) usando la plantilla MADR (Estado, Fecha, Autores, Reemplaza a; 1. Contexto y Problema; 2. Opciones Consideradas con ventajas y desventajas; 3. Decisión; 4. Consecuencias y Trade-offs). Evalúa A) monolito modular hexagonal, B) microservicios, C) monolito en capas sin fronteras. Restricciones: cada argumento con el ID del NFR y su valor, sin inventar mediciones; no decidir lo de ADR-002/003/005; incluir reglas de dependencia verificables tras revisar los imports reales de `shared/`; español conciso, sin marcas de autoría de IA; `[PENDIENTE]` lo no sustentado. Al final: NFR citados, choques de imports y pendientes.
- **Respuesta obtenida (extracto):** ADR con la opción A elegida y siete reglas de dependencia. NFR citados: NFR-RES-01, NFR-IAM-01, NFR-DON-01, NFR-RES-02, NFR-DON-02, NFR-IAM-02 y NFR-CUM-01. Choque encontrado: `shared/contratos/inventario.py` → `shared/uow.py` → SQLAlchemy, así que la capa de aplicación arrastra el framework al usar el puerto; queda como `[PENDIENTE]` (regla 7) y como propuesta de PR a `shared/`.
- **Qué falló o quedó incompleto:**
  - **AG. Verificación de imports con un filtro defectuoso.** Al revisar los imports de `shared/`, el comando de la IA excluía la biblioteca estándar con un patrón que también coincidía con `rescate` (`from re…`), así que ocultó todas las dependencias internas y `contratos/inventario.py` parecía no importar nada. La IA lo detectó porque ese resultado contradecía lo leído antes en el archivo, y repitió la búsqueda solo para `from rescate`. Sin esa segunda búsqueda, el choque de la regla 7 no habría aparecido.
- **Revisión de Kelly:** aprobó guardarlo sin cambios. Quedan anotados para el equipo: el borrador es algo largo (la práctica advierte sobre la verbosidad), la regla 1 permite `shared.eventos` en el dominio y por eso `hexagonal-guard` debe revisar imports transitivos, y el argumento de atomicidad depende de ADR-003 (Jose), que sigue en estado propuesto.
- **Resultado válido y cómo se verificó:** los valores de los NFR se contrastaron uno por uno contra los `requirements.md` de IAM, DON, RES y CUM; los imports, contra el código fusionado en `develop` (PR #9); el formato, contra la plantilla MADR de la práctica guiada. La coherencia con RES se revisó en la rama de Jose: esquema `res` propio y capas de aplicación y dominio sin frameworks.
- **Artefactos afectados:** `docs/architecture/adr/ADR-001.md` (nuevo) y esta bitácora.

## PL-DON-11 — ADR-002: una instancia PostgreSQL con un esquema por contexto (Entrega 2, K2-04)

- **Fecha / autor / herramienta y modelo:** 6-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Objetivo:** justificar en formato MADR la decisión de persistencia que el código de la Fase 0 ya aplica (`shared/migraciones.py`, `contratos-frontera.md`) y contrastarla con lo que el código hace de verdad.
- **Técnica aplicada y por qué:** rol con restricciones y plantilla estricta en **modo Plan**, con ADR-001 como ejemplo de formato (*one-shot*). Se pidió explicar el efecto de cada opción sobre la transacción compartida y el *outbox*, y listar las diferencias entre el código y la ADR, para que la ADR no prometa algo que no existe.
- **Prompt (mostrado a Kelly y aprobado antes de ejecutar):**
  > Rol: arquitecto de software del proyecto; sigue `AGENTS.md`; no escribas código en `src/`. Lee ADR-001, `propuesta.md` §8, `ajustes-2026-11-29.md`, la fila ADR-002 de `plan-entrega-2.md`, NFR-DON-02, NFR-RES-02, NFR-IAM-02, NFR-CUM-02 y NFR-RES-01, y lo que el código ya aplica (`shared/migraciones.py`, `migraciones_sql/`, `uow.py`, `bd.py`, `docker-compose.yml`, `contratos-frontera.md`). Redacta `docs/architecture/adr/ADR-002.md` con una sola decisión (una instancia PostgreSQL, un esquema por contexto más `shared`, sin FK, joins ni lecturas entre esquemas) con la plantilla MADR de ADR-001. Evalúa A) un esquema por contexto, B) una base por contexto, C) un esquema compartido con FK cruzadas. Restricciones: NFR con su valor y sin mediciones inventadas; efecto de cada opción sobre la transacción RES–DON y el *outbox*; no decidir lo de ADR-003/004/005; reglas verificables contrastadas con `migraciones.py`; `[PENDIENTE]` lo no sustentado. Al final: NFR citados, diferencias entre código y ADR, pendientes.
- **Respuesta obtenida (extracto):** opción A elegida, con cinco reglas. Diferencias encontradas entre código y ADR: (1) un solo usuario de base de datos, sin permisos por esquema, así que la base no impone el aislamiento (queda como `[PENDIENTE]`, regla 5); (2) nada verifica que una migración solo toque su esquema; (3) `shared` crea todos los esquemas; (4) RES guarda la referencia al lote en `datos jsonb`, sin FK, lo que cumple la regla 2.
- **Qué falló o quedó incompleto:**
  - **AH. Omisión sobre NFR-CUM-02.** El borrador reconocía el punto único de falla, pero no decía que NFR-CUM-02 supone que la base de auditoría puede caer mientras el emisor sigue operando, algo que con esta opción no ocurre. Lo señaló la IA en su propia revisión y Kelly pidió agregarlo: se añadió a las consecuencias negativas que lo garantizado es RPO = 0, no la operación independiente de CUM.
- **Revisión de Kelly:** aprobó con esa línea agregada. Hallazgo útil para la Skill `hexagonal-guard`: debe revisar también los `.sql` de cada carpeta de migraciones (que solo usen su esquema), no solo los imports de Python.
- **Resultado válido y cómo se verificó:** los valores de los NFR se contrastaron con los `requirements.md`; las reglas 1 a 4, con `shared/migraciones.py`, `migraciones_sql/001_outbox.sql` y la migración `001_reservas.sql` de RES; los 2 vCPU y 2 GiB, con `docker-compose.yml` y el entorno de NFR-RES-01 y NFR-IAM-01.
- **Artefactos afectados:** `docs/architecture/adr/ADR-002.md` (nuevo) y esta bitácora.

## PL-DON-12 — Skill E2 `hexagonal-guard` (Entrega 2, K2-04)

- **Fecha / autor / herramienta y modelo:** 6-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-06-skill-hexagonal-guard-y-revision-pr-14.md](../../ai-sessions/don/2026-12-06-skill-hexagonal-guard-y-revision-pr-14.md) (índice en `docs/ai-sessions/don/README.md`)
- **Objetivo:** construir la Skill que verifica las reglas de dependencia de ADR-001 y las de esquemas de ADR-002, con un script determinista y evidencia de violaciones reales y de defectos sembrados, distinta de la Skill `hexagonal-architecture` de la práctica guiada (Ruff TID251 por capas).
- **Técnica aplicada y por qué:** **modo Plan** con diseño aprobado antes de escribir archivos, como en PL-DON-10 y PL-DON-11. La IA leyó `plan-entrega-2.md`, ADR-001, ADR-002, `contract-checker` (rama de Jose), `rtm-auditor`, `revision-humana.md`, la práctica guiada y el código de `develop` y de RES, y propuso la estructura, las reglas, los códigos de hallazgo y la evaluación de Ruff frente a un script propio. Kelly aprobó el diseño y el prompt. Se pidió un control con defectos sembrados para no confiar en que el script "parece correcto".
- **Prompt (mostrado a Kelly y aprobado antes de ejecutar):**
  > Rol: ingeniero de herramientas del proyecto; sigue `AGENTS.md`; no edites `src/` ni carpetas de otros contextos. Crea la Skill E2 `skills/hexagonal-guard/` (K2-04) con `SKILL.md`, `scripts/hexagonal_guard.py` y `evidence/`, siguiendo el formato de `skills/contract-checker/` (rama de Jose) y `.opencode/skills/rtm-auditor/`. El script es determinista, solo usa la biblioteca estándar y verifica las reglas 1 a 7 de ADR-001 §4 (incluidos los imports transitivos, con la cadena completa) y las reglas 1 a 3 de ADR-002 §4 sobre los `.sql` de cada carpeta de migraciones y sobre el SQL dentro de los `.py` de cada contexto, con los códigos y la salida 0/1/2 del diseño aprobado. `SKILL.md` explica cuándo usarla, el procedimiento, la revisión semántica que el script no cubre, el formato del reporte y su relación con Ruff TID251 (fragmento propuesto, sin aplicarlo). Evidencia: (a) ejecútalo sobre copias extraídas con `git archive` de develop y de cada rama de contexto, sin modificarlas, y guarda el commit, el comando y la salida literal; (b) siembra en una copia aparte de develop los defectos y controles del diseño, con `defectos-sembrados.patch`, y registra lo esperado frente a lo observado. No inventes resultados: si un caso falla, repórtalo y corrige el script. Al final: hallazgos reales por rama, casos sembrados no detectados o falsos positivos, y pendientes.
- **Respuesta obtenida (extracto):** script con 11 códigos de violación y 2 de aviso. Encuentra en `develop`, RES y DON la misma violación real: `shared/contratos/inventario.py -> shared/uow.py -> sqlalchemy` (ADR-001 regla 7), que Ruff TID251 no detecta (comprobado con Ruff 0.17.6). RES no tiene violaciones propias. IAM y CUM aún no tienen rama E2. De los 14 defectos sembrados se detectan todos, y ninguno de los 5 controles de falso positivo se marca.
- **Qué falló o quedó incompleto:**
  - **AI. Rutas de migración armadas al revés: falso positivo que escondía un falso negativo.** La primera ejecución sobre RES dio cinco `SQL-PY-AJENO` por SQL de RES sobre su propio esquema `res`. Al depurar, se vio que el script leía `ESQUEMAS` de `shared/migraciones.py` con `ast.walk`, que recorre en anchura, y armaba `migraciones/persistence/adapters/<ctx>`. Así, ningún `.sql` de contexto se revisaba: el script habría dado "sin violaciones de SQL" en cualquier rama. El falso positivo lo hizo visible. Se corrigió ordenando las constantes por posición.
  - **AJ. Exclusión demasiado amplia en `SQL-SIN-ESQUEMA`.** Con los defectos sembrados, S12 (`CREATE TABLE lote_sin_esquema (…)`) no se detectó. El script saltaba un nombre seguido de `(` (pensado para funciones después de `FROM`), y eso también descartaba `CREATE TABLE t (`, `INSERT INTO t (` y `REFERENCES t (`. Se quitó la exclusión y se repitieron todos los casos y controles.
  - **Ajustes al diseño durante la ejecución:** `SQL-SIN-ESQUEMA` ya no revisa `FROM` ni `JOIN` (CTE, `EXTRACT(… FROM …)` e `IS DISTINCT FROM` daban falsos positivos); una lectura de otro esquema se sigue detectando por el nombre calificado. `R7-TRANSITIVO` solo sigue las cadenas que empiezan en un import permitido, porque un import prohibido ya se reporta como R1 o R2 y no se cuenta dos veces.
- **Revisión de Kelly:** aprobó el commit de la Skill tal como está. Envió la propuesta RH-SHA-02 a David, quien la corrige por PR a `develop` (protocolo `UnidadDeTrabajo` en un módulo sin frameworks, `Connection` bajo `TYPE_CHECKING` y reexportado desde `shared/uow.py`). Cuando ese PR se fusione, se ajustan las reglas 2 y 7 de ADR-001 y el script (`shared.uow` deja de ser puerto permitido), y se vuelve a ejecutar la Skill.
- **Resultado válido y cómo se verificó:** salida 1 en el repositorio con solo la `R7-TRANSITIVO` conocida; salida idéntica sobre las copias de `develop` (`e86dd90`), RES (`28d96be`) y DON (`a45215b`); copia sembrada con 16 violaciones y 2 avisos, reproducida al aplicar el parche sobre una extracción nueva (`diff` vacío); salida 2 con un archivo de sintaxis inválida y con una ruta inexistente; `uv run ruff check` y `ruff format --check` sobre el script sin errores. El comportamiento de TID251 con submódulos y con el import transitivo se comprobó ejecutando Ruff sobre un archivo de prueba en el scratchpad.
- **Artefactos afectados:** `skills/hexagonal-guard/` (`SKILL.md`, `scripts/hexagonal_guard.py`, `evidence/violaciones-reales.md`, `evidence/defectos-sembrados.md`, `evidence/defectos-sembrados.patch`) y esta bitácora. Para David (dueño de `shared/`): propuesta RH-SHA-02 sobre la regla 7.

## PL-DON-13 — Ajuste de `hexagonal-guard` y ADR-001 tras RH-SHA-02 (Entrega 2, K2-04)

- **Fecha / autor / herramienta y modelo:** 6-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-06-skill-hexagonal-guard-y-revision-pr-14.md](../../ai-sessions/don/2026-12-06-skill-hexagonal-guard-y-revision-pr-14.md) (índice en `docs/ai-sessions/don/README.md`)
- **Objetivo:** revisar el PR #11 de David (protocolo `UnidadDeTrabajo` sin frameworks) y, una vez fusionado, alinear la Skill y ADR-001 con el código nuevo, guardando el antes y el después como evidencia.
- **Técnica aplicada y por qué:** primero la revisión del PR con verificación real y después el cambio, en ese orden, porque cambiar la ADR o el script antes de la fusión los habría hecho describir un módulo que no existía en `develop`. Se usó un control de regresión: el script ajustado se ejecutó también sobre el `develop` anterior, para comprobar que sigue detectando el problema si vuelve a aparecer.
- **Prompts (de Kelly):**
  > Ya David subió un PR, revísalo para aprobarlo. — Ya activé Docker para que mires lo de la BD. — Ya se fusionó el PR, haz el ajuste de hexagonal-guard.
- **Respuesta obtenida (extracto):**
  - **Revisión del PR #11:** sin conflictos con `develop`; `ruff` sin errores; 50 de 50 pruebas con PostgreSQL (pgvector pg16, en un contenedor desechable en el puerto 55432, para no tocar el volumen de Kelly); la prueba nueva `test_contratos_sin_frameworks.py` falla al restaurar el import anterior. Aprobado, con dos precisiones no bloqueantes sobre RH-SHA-02.
  - **Script:** `shared.uow` deja de ser un puerto permitido para `application/` (ahora es `R2-APLICACION` e indica dónde está el puerto); un `TYPE_CHECKING` de terceros en un puerto se muestra como `AVISO-TYPE-CHECKING`, para que la excepción aceptada quede visible; se quitó la nota "conocida". Resultado: `develop` `0e5050e` (con #11 y RES) da 0 violaciones, 2 avisos y salida 0; el control sobre `e86dd90` sigue dando `R7-TRANSITIVO`; los defectos sembrados dan 14 violaciones y 3 avisos, todos esperados, y S09 pasa de `R7` a `R2`.
  - **ADR-001:** la regla 2 nombra el módulo del puerto y excluye `shared.uow`; la regla 7 deja de ser `[PENDIENTE]` y registra la excepción aceptada (`Connection` bajo `TYPE_CHECKING`, RH-SHA-02, PR #11).
- **Qué falló o quedó incompleto:**
  - **AK. Pruebas del PR que fallaron por el entorno, no por el código.** En el worktree temporal, `pytest` no pudo importar una DLL compilada de SQLAlchemy porque la ruta del scratchpad superaba el límite de Windows. No se reportó como falla del PR: se repitieron las pruebas con el entorno virtual del repositorio y `PYTHONPATH` apuntando al código del PR. Lección: ante un error de importación, descartar el entorno antes de culpar al cambio que se revisa.
  - **Precisiones de RH-SHA-02 sin incorporar.** La versión fusionada todavía dice "Cómo se detectó: revisión humana de Kelly", y la secuencia real fue otra: la IA lo encontró en PL-DON-10, quedó como `[PENDIENTE]` en la regla 7 y `hexagonal-guard` lo confirmó. También dice que hace falta cargar el módulo y no solo leer los imports, pero el análisis transitivo estático sí lo detectó. Es la sección de David: se le pide el ajuste, no se edita.
- **Revisión de Kelly:** aprobó el commit del ajuste. Quedan para después: actualizar la rama DON desde `develop` y pedirle a David las dos precisiones de RH-SHA-02.
- **Resultado válido y cómo se verificó:** las salidas literales de `develop` `0e5050e`, del control `e86dd90` y de la copia sembrada están en `evidence/`; `ruff check` y `ruff format --check` del script sin errores.
- **Artefactos afectados:** `skills/hexagonal-guard/scripts/hexagonal_guard.py`, `SKILL.md`, `evidence/violaciones-reales.md`, `evidence/defectos-sembrados.md`, `docs/architecture/adr/ADR-001.md` y esta bitácora.

## PL-DON-14 — Constitución del proyecto con `/speckit-constitution` (Entrega 2, K2-06)

- **Fecha / autor / herramienta y modelo:** 6-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5 (comando `/speckit-constitution` de Spec Kit, instalado en la PR #10)
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-06-constitucion.md](../../ai-sessions/don/2026-12-06-constitucion.md) (índice en `docs/ai-sessions/don/README.md`)
- **Objetivo:** reemplazar la plantilla vacía de `.specify/memory/constitution.md` por la constitución del proyecto, basada en ADR-001 y ADR-002 y alineada con `AGENTS.md` y `contratos-frontera.md` (tarea asignada por David en la PR #10). Va antes de que cada contexto ejecute `/speckit-specify`, porque `plan` y `analyze` la verifican.
- **Técnica aplicada y por qué:** el prompt se redactó en una sesión y se ejecutó con el comando oficial de Spec Kit en otra, para que la evidencia muestre el flujo de la práctica guiada. Se dieron siete principios ya decididos, cada uno con su fuente, y la instrucción de enlazar las ADR en vez de copiarlas (advertencia de verbosidad de la práctica) y de mostrar el borrador antes de escribir.
- **Prompt (mostrado a Kelly y aprobado antes de ejecutar; extracto):**
  > `/speckit-constitution` Constitución de RescateAlimentos Colombia, en español. Antes de escribir el archivo, muéstrame el borrador completo y espera mi aprobación. Fuentes obligatorias: `AGENTS.md`, ADR-001, 002, 003 y 005, `contratos-frontera.md`, `plan-entrega-2.md` ("Flujo SDD con Spec Kit") y `propuesta.md` §7 y §8; no inventes reglas nuevas ni repitas el detalle de las ADR, enlázalas. Principios: I. Especificación primero y trazable; II. Monolito modular hexagonal (ADR-001), verificado por `hexagonal-guard`; III. Datos por contexto (ADR-002); IV. Contratos de frontera estables (ADR-003); V. IA complementaria (RN-09); VI. Calidad y operación verificables (ADR-005; los NFR son objetivos); VII. Código 100 % generado con IA bajo revisión humana. Secciones: restricciones técnicas, flujo de trabajo y gobernanza. Versión 1.0.0, ratificada el 2026-12-06. Conciso; lo no sustentado, `TODO` con la razón.
- **Respuesta obtenida (extracto):** constitución 1.0.0 con los siete principios, cada uno con su fuente, más restricciones técnicas, flujo de trabajo y gobernanza. Cuatro `TODO` honestos: pytest-bdd aún no está en `pyproject.toml`, ADR-004 y ADR-007 no existen todavía, y las ADR siguen en estado Propuesto.
- **Revisión (Kelly, con apoyo de la IA en la sesión del prompt):** se verificó cada afirmación contra el repositorio (`AGENTS.md` §8, `pyproject.toml`, `propuesta.md` §7, `contratos-frontera.md`, las ADR) y se ejecutó `hexagonal-guard` sobre la rama: 0 violaciones y 2 avisos esperados, así que el principio II se cumple hoy.
- **Qué falló o quedó incompleto:**
  - **AI. Una regla sin fuente.** El principio II exigía que `hexagonal-guard` pase antes de cada PR, pero `AGENTS.md` §8 ("Antes de un PR") solo pedía Ruff y pytest: la IA agregó una obligación que el equipo no había acordado. Kelly decidió mantenerla y llevarla a `AGENTS.md` §8, con el comando y el criterio (0 violaciones; avisos revisados a mano), para que el manual operativo y la constitución coincidan. Se avisa al equipo en la PR.
  - Los encabezados "Core Principles" y "Governance" quedaron en inglés, heredados de la plantilla. Se dejaron así: ningún script de Spec Kit depende de ellos.
- **Artefactos afectados:** `.specify/memory/constitution.md`, `AGENTS.md` (§8) y esta bitácora.

## PL-DON-15 — Atender la revisión de la PR #14: constitución, `AGENTS.md` y límites de `hexagonal-guard` (Entrega 2, K2-04 y K2-06)

- **Fecha / autor / herramienta y modelo:** 6-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-06-specify-y-clarify-don.md](../../ai-sessions/don/2026-12-06-specify-y-clarify-don.md) (índice en `docs/ai-sessions/don/README.md`)
- **Objetivo:** atender los comentarios de la revisión de la PR #14: (1) el principio I de la constitución y la línea 33 de `AGENTS.md` fijaban nombres de carpeta (`specs/004-cum`) cuando lo fijo es el número (`specs/004-compliance-traceability`), algo que `/speckit-analyze` trataría como conflicto crítico; (2) `hexagonal-guard` no detectaba `schema=` en llamadas ni avisaba el SQL con f-string; (3) la observación de Jose: ADR-001 enlaza `c4-componentes.mmd`, que aún no existe.
- **Técnica aplicada y por qué:** cambios de redacción aplicados directamente (refinamiento menor); para el script, prompt con criterios de salida por caso (violación si el esquema es un literal ajeno, aviso si es calculado), defectos sembrados con controles negativos y una prueba de regresión contra la ronda anterior, para demostrar que el cambio no altera lo que ya detectaba. El trabajo se hizo en un worktree aparte porque la carpeta principal la usaba otra sesión en la rama apilada.
- **Prompt (mostrado a Kelly y aprobado antes de ejecutar; extracto):**
  > Mantenedor de `skills/hexagonal-guard`. 1) En los módulos de un contexto, detecta `schema=` en llamadas: literal de un esquema ajeno → `SQL-PY-AJENO`; valor no literal → `AVISO-SQL-DINAMICO`. 2) Un f-string con palabra SQL e interpolación → `AVISO-SQL-DINAMICO`; las partes literales con esquema ajeno siguen dando `SQL-PY-AJENO`. Solo biblioteca estándar; los avisos no cambian la salida; actualiza `SKILL.md` y agrega una ronda de defectos sembrados (`schema="res"`, `schema=variable`, `text(f"SELECT * FROM {e}.lote")`) en una copia temporal; el script debe seguir en 0 violaciones sobre la rama.
- **Respuesta obtenida (extracto):** función nueva `revisar_sql_dinamico` y código `AVISO-SQL-DINAMICO`. Ronda 2: S15–S18 detectados y C06–C08 sin marcar (`2 · 5`). Ronda 1: salida idéntica con el script anterior y el nuevo (`14 · 3`, `diff` vacío). Sobre la rama: `0 · 2`. Sobre `develop`: `0 · 2`. Sobre la rama de CUM: dos `AVISO-SQL-DINAMICO` reales en `auditoria.py:67` y `:76` (interpolan `{_COLUMNAS}` con el esquema `cum` literal), revisados a mano y correctos.
- **Qué falló o quedó incompleto:**
  - **AJ. Punto ciego de la Skill (RH-DON-02).** La primera versión, generada por IA, reportaba "0 violaciones" sin haber revisado `schema=` y sin avisar los f-strings. Lo encontró la revisión humana de la PR, no las pruebas de la Skill: los defectos sembrados de la ronda 1 solo cubrían lo que el diseño ya contemplaba.
  - La concatenación con `+` y `.format()` sigue sin aviso; queda en los límites conocidos.
- **Decisiones de Kelly:** atender los dos primeros comentarios en esta PR; el diagrama C4 nivel 3 va en una PR aparte, y ADR-001 lo marca como `[PENDIENTE]`. La constitución se mantiene en 1.0.0 porque aún no se ha fusionado; la 1.0.1 queda para cuando se enlacen ADR-004 y ADR-007 (PR #13).
- **Resultado válido y cómo se verificó:** `ruff check` y `ruff format --check` sobre la Skill sin errores; las salidas de las dos rondas y del código real quedan en `evidence/defectos-sembrados.md`.
- **Artefactos afectados:** `.specify/memory/constitution.md`, `AGENTS.md`, `docs/architecture/adr/ADR-001.md`, `skills/hexagonal-guard/` (script, `SKILL.md`, evidencia y parche de la ronda 2), `skills/revision-humana.md` (RH-DON-02) y esta bitácora.

## PL-DON-16 — Spec de DON para la Entrega 2 con `/speckit-specify` (Entrega 2, K2-03)

- **Fecha / autor / herramienta y modelo:** 6-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5 (comando `/speckit-specify` de Spec Kit)
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-06-specify-y-clarify-don.md](../../ai-sessions/don/2026-12-06-specify-y-clarify-don.md) (índice en `docs/ai-sessions/don/README.md`)
- **Objetivo:** crear `specs/002-donations-inventory/spec.md`, primer paso del flujo SDD de E2 (principio I de la constitución), con el alcance de DON de `plan-entrega-2.md` y referenciando los IDs de E1 en lugar de copiarlos.
- **Técnica aplicada y por qué:** comando oficial de Spec Kit en **modo Plan**: la IA leyó las fuentes y escribió el borrador completo en el plan antes de crear archivos, y Kelly lo aprobó. Se dio como ejemplo de formato la spec de CUM (`origin/feature/compliance-traceability-e2`, *one-shot*), se fijaron de antemano los hechos ya decididos (DON no llama a CUM al publicar, `CatalogoCategorias`, PL-DON-09) y se prohibió que la IA decidiera el alcance de RF-DON-06 a 09: tenía que plantearlos como preguntas de aclaración.
- **Prompt (de Kelly; extracto):**
  > `/speckit-specify` `SPECIFY_FEATURE_DIRECTORY=specs/002-donations-inventory`. Donaciones e inventario (DON) para la Entrega 2, en español. Sigue la constitución y usa como modelo de formato `specs/004-compliance-traceability/spec.md`. Fuente de verdad del dominio: `docs/specs/donations-inventory/`. Referencia por ID (RF-DON-NN, NFR-DON-NN, RN-NN, ESC-DON-NN, I-LOT-NN, T1–T12) en vez de copiar; si algo contradice esos archivos, mandan ellos. Alcance E2: publicar una donación con lotes (RF-DON-01); catálogo con filtros y prioridad por fecha límite (RF-DON-05); el adaptador real de `GestionInventario` (RF-DON-02, 03 y 04) con bloqueo de fila, idempotencia de comprometer por clave y los eventos del catálogo en la misma transacción. […] No decidas el alcance de RF-DON-06, 07, 08 ni 09: plantéalos como preguntas de aclaración. No incluyas detalles de implementación.
- **Respuesta obtenida (extracto):**
  - Spec con cuatro historias (inventario para RES, publicación, catálogo y categorías para CUM), FR-001 a FR-013, SC-001 a SC-008 y tres marcadores de aclaración (RF-DON-06, RF-DON-07 y RF-DON-08/09). Se verificó que todos los IDs citados existen en `docs/specs/donations-inventory/`.
  - **Hallazgo:** `InventarioFake.comprometer` (`shared/fakes.py`) devuelve la asignación original si coinciden la clave y la reserva, sin comparar la cantidad, y con la misma clave y otra reserva crea una asignación nueva. E1 (I-LOT-7, ESC-DON-13) exige rechazarlo como conflicto. La spec sigue a E1 y deja como dependencia un código de error nuevo en el contrato, por PR a `shared/` revisado por Jose. Lo mismo para el puerto `CatalogoCategorias`, que aún no existe.
- **Qué falló o quedó incompleto:**
  - **AL. La spec y las respuestas salieron con partes en inglés.** El prompt pedía «en español», pero la IA conservó los encabezados de la plantilla de Spec Kit («User Scenarios & Testing», «Given/When/Then», «NEEDS CLARIFICATION») y respondió en inglés en la conversación. Kelly tuvo que pedir «debe quedar en español». Se tradujeron los encabezados, las palabras clave de los escenarios (Dado/Cuando/Entonces), los marcadores y la lista de verificación, y se corrigió la concordancia de tres frases («Dado que CUM no responde», «Dadas las categorías»). Es el mismo problema que PL-DON-14 dejó sin corregir en la constitución.
  - **AM. La IA cerró una decisión que no le correspondía.** El plan de E2 pide publicar una donación con varios lotes, y E1 (T1) solo describe la publicación de un lote. La IA rellenó ese vacío con un supuesto propio, «publicación atómica por donación», contra `AGENTS.md` §5, regla 3. Lo avisó en el resumen y Kelly pidió la explicación. Con las tres opciones a la vista (todo o nada; publicar los válidos y dejar los inválidos en `Borrador`; publicar los válidos sin guardar los inválidos), Kelly eligió la segunda, que es la más fiel a T1. Consecuencia anotada en Supuestos: como editar un `Borrador` es `Posterior`, en E2 esos lotes quedan guardados sin uso.
- **Aclaraciones (decisiones de Kelly):**
  - RF-DON-06: entran la alerta al publicar, la bandeja de avisos, la revisión cada hora y el recordatorio de 24 horas. El correo queda pendiente y se hace solo si alcanza el tiempo, porque no hay servidor de correo en el entorno y agregarlo toca archivos compartidos. La IA había recomendado solo la alerta al publicar; Kelly amplió el alcance después de pedir el esfuerzo de cada pieza.
  - RF-DON-07 (cierre y vencimiento), RF-DON-08 (retiro) y RF-DON-09 (extensión del plazo): fuera de E2, documentados como futuro en Supuestos, con lo que se pierde y lo que sigue protegido (la elegibilidad se calcula con la hora).
  - Las cuatro respuestas quedaron en la sección «Aclaraciones» de la spec.
- **Revisión de Kelly:** los 32 `ESC-DON-NN` que la spec cita de forma explícita, más los que cita en rangos, coinciden con `scenarios.feature`. Antes del commit se trajo `develop` (PR #14, *fast-forward* a `ba424fc`), con el principio I de la constitución ya corregido (carpeta con número fijo); por eso esta entrada es la 16, porque la PR #14 agregó su propia PL-DON-15. Unas instrucciones preparadas antes de esta sesión pedían volver a dejar como `[NECESITA ACLARACIÓN]` la publicación por donación, RF-DON-07 y RF-DON-08/09; Kelly decidió conservar las respuestas ya registradas en «Aclaraciones».
- **Resultado válido y cómo se verificó:** `resolve-template.sh` sin error y la plantilla resuelta igual a la base; 0 marcadores `[NECESITA ACLARACIÓN]`; `grep` de cada `ESC-DON-NN` y `RF-DON-NN` citado contra `docs/specs/donations-inventory/`, sin faltantes; lista de verificación completa en `checklists/requirements.md`. El esfuerzo de las alertas se estimó revisando el código real: RES ya tiene una tarea periódica en su `composicion.py` que sirve de patrón, y no hay SMTP en `docker-compose.yml` ni en `.env.example`.
- **Artefactos afectados:** `specs/002-donations-inventory/spec.md`, `specs/002-donations-inventory/checklists/requirements.md` (nuevos) y esta bitácora; `.specify/feature.json` también se creó, pero es estado local de Spec Kit y no se versiona. Para Jose y David (dueños de `shared/`): el código de error por reutilizar una clave y el puerto `CatalogoCategorias`.

## PL-DON-17 — Clarificación de la spec de DON con `/speckit-clarify` y ajuste de la spec de E1 (Entrega 2, K2-03)

- **Fecha / autor / herramienta y modelo:** 6-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5 (comando `/speckit-clarify` de Spec Kit)
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-06-specify-y-clarify-don.md](../../ai-sessions/don/2026-12-06-specify-y-clarify-don.md) (índice en `docs/ai-sessions/don/README.md`)
- **Objetivo:** reducir las ambigüedades que quedaban en `specs/002-donations-inventory/spec.md` antes de `/speckit-plan` y llevar a la spec de E1 las decisiones que cambian o completan sus reglas (constitución, principio I).
- **Técnica aplicada y por qué:** el comando de Spec Kit, que revisa la spec con una taxonomía fija (alcance, roles, datos, flujos, NFR, integraciones, casos borde, terminología) y hace como máximo 5 preguntas, una a la vez, cada una con una recomendación justificada. Antes de preguntar, la IA contrastó cada duda con el código de `develop`: por ejemplo, que RES ya limita la reserva al menor entre el fin de la ventana y el plazo de aprovechamiento.
- **Prompt (de Kelly):**
  > `/speckit-clarify` (sin argumentos). Después: «Si actualiza y haz commit, entrégame un resumen de lo decidido».
- **Respuesta obtenida (extracto):** cinco preguntas; Kelly aceptó la recomendación en todas.
  1. Ventana de recogida que termina después del plazo de aprovechamiento: se rechaza, sin recortarla (I-LOT-4). Cierra para DON el punto 2 de P-DON-05.
  2. El catálogo lo consulta cualquier usuario autenticado (receptora, donante o administrador); reservar sigue exigiendo la autorización `RESERVAR` de IAM.
  3. El filtro «por disponibilidad» es una cantidad mínima de unidades disponibles.
  4. Unidades admitidas: lista cerrada de `unidad`, `kg`, `litro` y `paquete`. Cierra el `[PENDIENTE]` de `domain.md` §3.1.
  5. El donante consulta sus lotes (solo lectura, solo su organización), con cantidades y el motivo de los `Borrador`: requisito nuevo RF-DON-10, `MVP`.
- **Qué falló o quedó incompleto:**
  - **AN. Contradicción introducida por la propia IA en `/speckit-specify`.** FR-004 copiaba «receptoras y administradores» de RF-DON-05, pero SC-006, redactado por la IA en la misma spec, decía que el donante «ve su lote en el catálogo». Ninguna validación del comando de especificación lo detectó; lo encontró la revisión por taxonomía de `/speckit-clarify` (roles y autorización) y se resolvió con la pregunta 2.
  - Las decisiones 1 y 2 tocan acuerdos con otros contextos. La de la ventana no cambia RES, pero hay que informarla a Jose (queda anotada en `domain.md` §7). La consolidada `docs/specs/rtm.csv` la regenera Jose con `audit_rtm.py --write`.
- **Cambios en la spec de E1:** `domain.md` (unidades en §3.1, I-LOT-4, puertos `ConsultaCatalogo` y `ConsultaLotesDonante` en §5, pendientes en §7); `requirements.md` (RF-DON-01, RF-DON-05, RF-DON-10 nuevo, tabla resumen y escenarios pendientes); `scenarios.feature` (ESC-DON-44 a 47); `traceability.csv` (RF-DON-01, RF-DON-05 y RF-DON-10).
- **Resultado válido y cómo se verificó:** `audit_rtm.py` con 0 errores y 5 avisos `CONSOLIDADA_*`, esperados porque `rtm.csv` es de Jose; 12 requisitos y 47 escenarios en DON. Todos los `RF-DON` y `ESC-DON` que cita la spec de E2 existen en `docs/specs/donations-inventory/`. La lista de verificación de la spec sigue en 16 de 16.
- **Artefactos afectados:** `specs/002-donations-inventory/spec.md`, los cuatro archivos de E1 nombrados arriba y esta bitácora.

## PL-DON-18 — Escenarios de E1 para las decisiones del clarify de E2 con `spec-writer` (Entrega 2, K2-03)

- **Fecha / autor / herramienta y modelo:** 6-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5 (Skill `spec-writer`, cadena de cambio)
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-06-spec-writer-escenarios-del-clarify.md](../../ai-sessions/don/2026-12-06-spec-writer-escenarios-del-clarify.md) (índice en `docs/ai-sessions/don/README.md`)
- **Objetivo:** que todo escenario de aceptación de `specs/002-donations-inventory/spec.md` remita a un `ESC-DON` de `scenarios.feature`. Cinco escenarios de la spec de E2, todos de decisiones ya tomadas en PL-DON-17, no tenían ID.
- **Técnica aplicada y por qué:** la Skill `spec-writer` con una descripción del cambio (no hubo informe de `domain-modeler`, porque `domain.md` no cambia): edición mínima, IDs conservados, siguiente número libre, comprobación de alcanzabilidad contra `domain.md` y `audit_rtm.py` al final.
- **Prompt (de Kelly, resumido):**
  > Usa la Skill `spec-writer` (cadena de cambio; edita lo mínimo y conserva los IDs). Agrega a `scenarios.feature`, desde ESC-DON-48: (a) publicación lote por lote con tres lotes y solo el segundo con la fecha límite pasada (RF-DON-01); (b) IAM niega la publicación sin crear la donación ni los lotes (RF-DON-01); (c) lote `Publicado` con el plazo cumplido y estado guardado sin cambiar que no aparece en el catálogo (RF-DON-05); (d) donante autenticado que ve en el catálogo el lote que acaba de publicar (RF-DON-05); (e) CUM consulta las categorías admitidas. Etiqueta una `@RN` solo si su texto cubre el comportamiento. Crea RF-DON-11 «Exponer las categorías admitidas a CUM» (MVP, puerto `CatalogoCategorias`, solo lectura). Actualiza RF-DON-01 y RF-DON-05 en `requirements.md` y `traceability.csv`. En la spec de E2, pon el ESC nuevo en cada escenario, cambia la referencia de la historia 4 a RF-DON-11 y agrega a «Supuestos» que un lote en `Borrador` no se edita ni se vuelve a publicar. Comprueba la alcanzabilidad, ejecuta `audit_rtm.py`, registra PL-DON-18 y haz commit sin push.
- **Respuesta obtenida (reporte de `spec-writer`):**

  ```markdown
  ## spec-writer — 2026-12-06 — escenarios para las decisiones del clarify de E2
  - Entrada: descripción del cambio (sin informe de domain-modeler; domain.md no cambia)
  - Esperado: nuevos ESC-DON-48 a 52 y RF-DON-11; modificados RF-DON-01 y RF-DON-05 (criterios, tabla resumen, traceability.csv); intactos los demás RF/NFR y ESC-DON-01 a 47
  - Observado: nuevos ESC-DON-48 (RF-DON-01, @RN-03), ESC-DON-49 (RF-DON-01, sin RN), ESC-DON-50 (RF-DON-05, @RN-05), ESC-DON-51 (RF-DON-05, sin RN), ESC-DON-52 (RF-DON-11, sin RN) y RF-DON-11; modificados RF-DON-01, RF-DON-05 y la fila P-DON-01 de «Escenarios pendientes de decisión»; intacto lo demás
  - Diferencias esperado vs. observado: se reescribió la fila de P-DON-01 en «Escenarios pendientes» porque, con ESC-DON-49, la negativa de IAM ya tiene escenario; lo pendiente es solo el criterio de habilitación
  - Casos inalcanzables (sin escenario): ninguno
  - Fuera de alcance (para otro contexto o Skill): Jose: regenerar docs/specs/rtm.csv con audit_rtm.py --write
  - audit_rtm.py: 0 errores, 6 avisos (CONSOLIDADA_*, esperados)
  ```

  Alcanzabilidad contra `domain.md`:
  - ESC-DON-48: T1 se aplica a cada lote; I-LOT-1 rechaza el de la fecha límite pasada y un `Borrador` no es elegible, así que no sale en el catálogo (§3.4).
  - ESC-DON-49: I-DON-2 y el puerto `HabilitacionDonante` (§5); lo que queda pendiente en P-DON-01 es el criterio de IAM, no la negativa.
  - ESC-DON-50: §3.4, la elegibilidad se calcula con la hora y no con el estado guardado, que el proceso horario actualiza después (el mismo caso que ESC-DON-11 para comprometer).
  - ESC-DON-51: un lote recién publicado con fecha límite y plazo futuros es elegible; `ConsultaCatalogo` (§5) admite a cualquier usuario autenticado.
  - ESC-DON-52: nombres de §3.3 y «ninguna requiere cadena de frío» de §2; `CatalogoCategorias` es de solo lectura (§5).

  Etiquetas de reglas: RN-03 en ESC-DON-48 (no se publican alimentos vencidos) y RN-05 en ESC-DON-50 (respetar los plazos, como ESC-DON-11 y 22). Sin RN en ESC-DON-49 (RN-01 habla de organizaciones verificadas, y ese criterio es justo lo pendiente en P-DON-01), en ESC-DON-51 (ninguna regla trata quién consulta el catálogo) ni en ESC-DON-52 (RN-03 se aplica al publicar, no a la consulta de categorías).
- **Qué falló o quedó incompleto:**
  - El supuesto pedido para la spec de E2 («un lote en `Borrador` no se edita ni se vuelve a publicar; el donante publica una donación nueva») ya estaba en «Supuestos», en el punto de la publicación lote por lote, con la referencia a `domain.md` §3.1 y §3.4. No se duplicó.
  - El escenario 4 de la historia 3 también dice que «una petición sin autenticar se rechaza». ESC-DON-51 cubre solo la parte del donante autenticado, porque el prompt pidió un comportamiento por escenario; el rechazo sin autenticación sigue sin `ESC-DON` y queda para decidir si lleva uno propio.
- **Cambios adicionales:** FR-013 de la spec de E2 cita también RF-DON-11.
- **Resultado válido y cómo se verificó:** `audit_rtm.py` con 0 errores y 6 avisos `CONSOLIDADA_*` (RF-DON-01, 05, 10 y 11), esperados porque `rtm.csv` lo regenera Jose; 13 requisitos y 52 escenarios en DON.
- **Artefactos afectados:** `docs/specs/donations-inventory/scenarios.feature`, `requirements.md`, `traceability.csv`, `specs/002-donations-inventory/spec.md` y esta bitácora.

## PL-DON-19 — Plan técnico de DON con `/speckit-plan` y artefactos de arquitectura (Entrega 2, K2-01, K2-02 y K2-03)

- **Fecha / autor / herramienta y modelo:** 6-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5 (comando `/speckit-plan` de Spec Kit)
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-06-plan-don.md](../../ai-sessions/don/2026-12-06-plan-don.md) (índice en `docs/ai-sessions/don/README.md`)
- **Objetivo:** plan técnico de DON sobre `specs/002-donations-inventory/spec.md`, con el formato de `specs/004-compliance-traceability/` (rama de CUM), más el OpenAPI y el modelo de datos del informe, sin escribir código en `src/`.
- **Técnica aplicada y por qué:** el comando de Spec Kit con un prompt de contexto cerrado. El prompt pedía:
  - leer y reutilizar lo existente (`AGENTS.md` §8, contratos-frontera, ADR-001/002/003/005, `shared/`, RES y la rama de CUM);
  - justificar siete decisiones nombradas;
  - ordenar el plan por prioridad (P1 → P2 → P3).

  Además, un punto de control humano: la IA debía mostrar las decisiones de `research.md` y esperar la aprobación antes de escribir los archivos, para que ninguna decisión de arquitectura quedara cerrada solo por la IA (`AGENTS.md` §5, regla 3).
- **Prompt (de Kelly, resumido):**
  > `/speckit-plan` Plan técnico de DON para la Entrega 2, en español, sobre `specs/002-donations-inventory/`. Sigue la constitución y usa como modelo de formato `specs/004-compliance-traceability/` de la rama de CUM. Antes de escribir los archivos, muéstrame las decisiones técnicas de `research.md` y espera mi aprobación. Lee y reutiliza lo que ya existe […]. Decisiones que el plan debe tomar y justificar: (1) estructura hexagonal y `proveer(deps)`; (2) esquema `don`, bloqueo, clave de idempotencia y cálculo del disponible; (3) endpoints y puerto `CatalogoCategorias`; (4) vigencia con `deps.reloj` y la hora de Colombia; (5) revisión horaria sin editar `main.py` ni `shared/`; (6) pruebas sin pytest-bdd; (7) dependencias con `shared/` por PR. Genera también `docs/architecture/openapi/donations-inventory.json` (que pase `contract-checker` si aplica) y `modelo-datos-don.md` y `.mmd`. Ordena el plan por P1, P2 y P3; las P3 deben poder quedar fuera. No escribas código en `src/` todavía. Registra PL-DON-19 y haz commit; no hagas push.
- **Respuesta obtenida (extracto):** nueve decisiones (R1–R9). Kelly aprobó todas, junto con las tres preguntas abiertas: «Apruebo las sugerencias».
  - **I-LOT-5 en la base:** `disponible` es una columna generada a partir de los contadores, con `CHECK (disponible >= 0)`.
  - **Orden de `comprometer`:** candado consultivo por clave, luego `FOR UPDATE` del lote, con el mismo orden de validación del *fake*.
  - **Hora de Colombia:** desfase fijo UTC−5, porque `zoneinfo` necesitaría `tzdata` en Windows.
  - **Revisión horaria:** en el *lifespan* del router, el patrón que RES ya usa en `develop`, con actualización condicional y `SKIP LOCKED`.
  - **Trazabilidad de pruebas sin pytest-bdd:** nombres `test_esc_don_NN`, docstring con las etiquetas y una prueba que lee `scenarios.feature`.
  - **Dos PR a `shared/`:** el código `clave_idempotencia_reutilizada` y el puerto `CatalogoCategorias`, cada uno con un sustituto local mientras tanto.
  - **Preguntas abiertas resueltas por Kelly:**
    1. `POST /donaciones` exige `Idempotency-Key`.
    2. Un plazo de aprovechamiento ya cumplido se rechaza al publicar (motivo `plazo_vencido`).
    3. `tipoAlerta` toma los valores `alertaVencimiento` y `recordatorioFinal`.
- **Qué falló o quedó incompleto:**
  - **AO. Contrato de idempotencia entre RES y DON.** Al revisar el código de RES, la IA vio que `ServicioReservas.crear` pasa a `comprometer` la `Idempotency-Key` del cliente tal cual (`reservations_logistics/application/service.py:142`). Con la clave única global de I-LOT-7, dos receptoras con la misma clave chocarían en DON. No es un error de esta sesión: queda como hallazgo para Jose en research R2, con la propuesta de acotar la clave por organización.
  - **AP. Diferencia entre el *fake* y la regla.** `InventarioFake` devuelve la asignación original aunque cambie la cantidad, y la regla (FR-007) dice que se rechace. Si no se corrige en el *fake* (PR-1), las pruebas de RES contra el *fake* y contra el adaptador real darían resultados distintos (SC-005).
  - El primer intento de generar el OpenAPI con un *heredoc* de Bash falló por las comillas. Se generó con un script de Python en el directorio temporal.
  - `contract-checker` compara el contrato con el OpenAPI que exporta la app. Como aún no hay código, solo se comprobó que el script procesa el contrato (0 diferencias contra sí mismo en `/donaciones`, `/lotes` y `/avisos`) y que es OpenAPI 3.0.3 válido (`openapi-spec-validator`). La comparación real queda para la implementación.
  - El diagrama `.mmd` no se renderizó en esta sesión.
- **Cambios en la spec de E1 (decisión 2, principio I de la constitución):**
  - `domain.md`: I-LOT-3 y la condición de T1;
  - `requirements.md`: RF-DON-01 y la tabla resumen;
  - `scenarios.feature`: ESC-DON-53, nuevo, con `@RF-DON-01 @RN-05`;
  - `traceability.csv`: RF-DON-01.

  En la spec de E2 cambiaron FR-001, el escenario 12 de la historia 2 y el supuesto de `Idempotency-Key`.
- **Resultado válido y cómo se verificó:** `audit_rtm.py` da 0 errores y 6 avisos `CONSOLIDADA_*`, esperados porque `rtm.csv` lo regenera Jose; DON queda con 13 requisitos y 53 escenarios. Todas las referencias `$ref` del OpenAPI resuelven. El Constitution Check del plan no tiene violaciones. No se escribió código en `src/`.
- **Artefactos afectados:**
  - `specs/002-donations-inventory/`: `plan.md`, `research.md`, `data-model.md`, `quickstart.md`, `contracts/api.md`, `contracts/eventos.md`, `contracts/puertos.md` y `spec.md`;
  - `docs/architecture/`: `openapi/donations-inventory.json`, `modelo-datos-don.md` y `modelo-datos-don.mmd`;
  - los cuatro archivos de E1 nombrados arriba y esta bitácora.

## PL-DON-20 — Idempotencia de `comprometer` acotada por reserva, con `spec-writer` (Entrega 2, K2-02 y K2-03)

- **Fecha / autor / herramienta y modelo:** 6-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5 (Skill `spec-writer` para la parte de E1)
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-06-plan-don.md](../../ai-sessions/don/2026-12-06-plan-don.md) (índice en `docs/ai-sessions/don/README.md`)
- **Objetivo:** corregir, antes de `/speckit-tasks`, la restricción de idempotencia de `don.asignacion` que eligió la IA en PL-DON-19 y llevar el ajuste a la spec de E1.
- **Técnica aplicada y por qué:** revisión humana del plan contra el código y el contrato vigentes. La corrección se hizo como cadena de cambio:
  - `spec-writer` editó lo mínimo, conservó los IDs y escribió la salida esperada antes de editar;
  - el texto de I-LOT-7 lo editó Kelly como dueña del dominio, porque `spec-writer` solo lee `domain.md`;
  - al final se ejecutó `audit_rtm.py`.
- **Prompt (de Kelly, resumido):**
  > Ajuste de idempotencia de `comprometer`, antes de `/speckit-tasks` (usa `spec-writer` para la parte de E1): (1) en `data-model.md`, `research.md` (R2) y `modelo-datos-don.md`/`.mmd`, cambia `clave_idempotencia UNIQUE` por `UNIQUE (reserva_id, clave_idempotencia)`: misma reserva y misma clave con el mismo lote y la misma cantidad devuelve la original; con otro lote u otra cantidad, `clave_idempotencia_reutilizada`; otra reserva es una asignación distinta. Justificación: contratos-frontera §2 y el `InventarioFake` ya comparan (clave, reserva); RES genera un `reserva_id` nuevo por reserva y pasa la clave del cliente sin acotar (`service.py:142`). (2) Acota I-LOT-7 y el caso borde 7 a la misma reserva; revisa que ESC-DON-12 y 13 sigan siendo ciertos. (3) Quita de `plan.md` el punto de hablar con Jose sobre la clave; deja solo el PR a `shared/`. (4) `audit_rtm.py` con 0 errores, PL-DON-20 y commit sin push.
- **Respuesta obtenida (reporte de `spec-writer`):**

  ```markdown
  ## spec-writer — 2026-12-06 — idempotencia de comprometer acotada por reserva
  - Entrada: descripción del cambio (sin informe de domain-modeler; I-LOT-7 lo ajusta la dueña del dominio)
  - Esperado: modificado RF-DON-02 (enunciado, tabla resumen, criterios y traceability.csv); intactos ESC-DON-12 y 13; posible escenario nuevo para «misma clave, otra reserva»
  - Observado: modificado RF-DON-02; nuevo ESC-DON-54 (RF-DON-02, sin RN); intactos ESC-DON-12, ESC-DON-13 y los demás
  - Diferencias esperado vs. observado: ninguna
  - Casos inalcanzables (sin escenario): ninguno
  - Fuera de alcance (para otro contexto o Skill): Jose: regenerar docs/specs/rtm.csv con audit_rtm.py --write; revisar el PR-1 a shared/ (rechazo por otro lote u otra cantidad en InventarioFake)
  - audit_rtm.py: 0 errores, 8 avisos (CONSOLIDADA_*, esperados)
  ```

  - **ESC-DON-12 y ESC-DON-13 siguen siendo ciertos sin cambios.** Los dos usan la misma reserva "R-01": el reintento igual devuelve la misma asignación y el cambio de cantidad se rechaza.
  - **Comportamiento nuevo:** «misma clave con otra reserva» no tenía escenario, así que se agregó ESC-DON-54. Es alcanzable: el lote tiene 40 unidades, R-01 compromete 30 y R-02 compromete 5 con la misma clave; el lote sigue elegible y queda con 5. Va sin `@RN`: RN-07 trata de no duplicar confirmaciones repetidas y este caso no es una repetición.
- **Qué falló o quedó incompleto:**
  - **AQ. Restricción más estricta que el contrato vigente (error de la IA en PL-DON-19).** La IA puso UNIQUE global de la clave porque I-LOT-7 decía «con otro contenido se rechaza». Pero `contratos-frontera.md` §2 dice «misma clave y misma reserva», el *fake* compara `(clave, reserva)` y RES pasa la clave del cliente sin acotar (`service.py:142`). En vez de señalar el conflicto entre la invariante y el contrato, la IA propuso cambiar RES. Lo detectó Kelly al contrastar el plan con `service.py` y contratos-frontera. Registrado como RH-DON-03 en `skills/revision-humana.md`.
  - El prompt nombraba cuatro archivos de E2, pero la regla también estaba en `spec.md` (FR-007, escenario 5 de la historia 1 y casos borde), `contracts/puertos.md` y RF-DON-02 de `requirements.md`. Se actualizaron todos para que no quedara la versión anterior.
- **Cambios:**
  - **E1:**
    - `domain.md`: I-LOT-7, el campo `claveIdempotencia` y el caso borde 7;
    - `requirements.md`: RF-DON-02 y la tabla resumen;
    - `scenarios.feature`: ESC-DON-54;
    - `traceability.csv`: RF-DON-02.
  - **E2:**
    - `spec.md`;
    - `research.md`: R2, la alternativa descartada, R6 (alcance) y R7 (PR-1);
    - `data-model.md` y `contracts/puertos.md`;
    - `plan.md`: queda solo el PR-1 como dependencia con Jose.
  - **Arquitectura:** `modelo-datos-don.md` y `.mmd`. El OpenAPI no cambia, porque `comprometer` no es una ruta HTTP.
- **Resultado válido y cómo se verificó:** `audit_rtm.py` da 0 errores y 8 avisos `CONSOLIDADA_*`, esperados porque `rtm.csv` lo regenera Jose; DON queda con 13 requisitos y 54 escenarios. Una búsqueda de «UNIQUE global» y «clave acotada» en los artefactos de E2 solo encuentra la alternativa descartada de research R2.
- **Artefactos afectados:** los nombrados en «Cambios», `skills/revision-humana.md` (RH-DON-03) y esta bitácora.

## PL-DON-21 — Tareas de DON con `/speckit-tasks` (Entrega 2, K2-03)

- **Fecha / autor / herramienta y modelo:** 6-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5 (Skill `speckit-tasks`)
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-06-al-07-tareas-analisis-e-implementacion.txt](../../ai-sessions/don/2026-12-06-al-07-tareas-analisis-e-implementacion.txt) (una sola sesión de Claude Code, de PL-DON-21 a PL-DON-24; exportada con /export el 7-dic-2026)
- **Objetivo:** generar `specs/002-donations-inventory/tasks.md` a partir de `plan.md`, `research.md`, `data-model.md` y `contracts/`, ya con la idempotencia por `(reserva_id, clave_idempotencia)` de PL-DON-20, sin escribir código.
- **Técnica aplicada y por qué:** `/speckit-tasks` con un prompt que fija el orden y los puntos de parada del plan, exige pruebas primero y separa las tareas de código de las de coordinación con otros dueños. Antes de escribir, la IA leyó el código de RES (`composicion.py`, `tests/reservations_logistics/`) y `shared/dependencias.py` para comprobar cómo se iba a cumplir SC-005.
- **Prompt (de Kelly, resumido):**
  > Tareas de DON para la E2 en español. Pruebas sí: primero las pruebas, con ESC-DON y @RF-DON en el nombre o el docstring (research R6); unitarias sin base y PostgreSQL con `@pytest.mark.integracion`; en US1, concurrencia de `comprometer` contra PostgreSQL (SC-001) y una prueba que corra RES con el adaptador real (SC-005). Orden: base (migración 001, dominio, repositorios); US1 y US2 → punto de parada 1, «MVP mínimo para la integración (Fase 2 del plan del equipo)»; US3 y US5 → punto de parada 2; US4 y US6 omitibles. En cada parada, los comandos de AGENTS.md §8. Rutas exactas; nada de `main.py`, `shared/` ni otros contextos: lo que dependa de un PR a `shared/` va como coordinación con el sustituto local. [P] solo si es paralelizable de verdad. Al final, RH-DON-NN y exportar la sesión de implementación. Bitácora después de PL-DON-20 y commit sin push.
- **Respuesta obtenida:** `tasks.md` con 72 tareas en 9 fases:
  - preparación (2) y base (13);
  - US1 (10), US2 (8) y el punto de parada 1 (3);
  - US3 (8), US5 (9) y el punto de parada 2 (2);
  - US4 (4) y US6 (9), omitibles;
  - cierre y evidencia (4).

  Hay 31 tareas marcadas [P]. Tres son de coordinación, sin código en la rama: T023 (PR-1 con Jose, con el sustituto local `domain/errores.py`), T024 (siembra de las pruebas de RES) y T058 (PR-2 con David, con el sustituto `deps.extras`). La prueba de trazabilidad (T002) tiene un conjunto `HISTORIAS_IMPLEMENTADAS` que se amplía al cerrar cada historia, para que pase en cada punto de parada sin exigir pruebas de las historias que no se han hecho.
- **Qué falló o quedó incompleto:**
  - **AR. SC-005 no se cumple tal como lo dejó el plan (error de la IA en PL-DON-19, detectado por la IA en esta sesión).** research R6 decía que las pruebas de RES «se ejecutan también» con el adaptador real «sin cambiar el código de RES». Pero `tests/reservations_logistics/test_composicion.py` siembra el lote con la API propia del *fake* (`deps.inventario.agregar_lote(...)` antes de `create_app` y `deps.inventario.lotes[...]` después). En cuanto exista `proveer` de DON, `create_app` reemplaza el *fake* y esas pruebas no encuentran el lote. El código de producción de RES no cambia, pero sus pruebas sí tienen que cambiar la siembra. No se cerró la decisión: queda como T024 `[PENDIENTE: Kelly y Jose]`, que bloquea solo la fusión a `develop`. La prueba propia de DON (T019) recorre los mismos flujos de RES con el adaptador real sin tocar la carpeta de RES. Queda a decisión de Kelly registrarlo como RH-DON-04.
  - Las pruebas de RES en `test_service.py` usan su propio `InventarioDePrueba` y no dependen de `deps.inventario`, así que no se ven afectadas.
  - ESC-DON-15 y 16 hablan de lotes `Cerrado` y `Vencido`, que E2 no tiene; las tareas los prueban con el lote no vigente por la hora, como dicen la spec (Supuestos) y data-model.md.
- **Resultado válido y cómo se verificó:** las 72 líneas cumplen el formato `- [ ] T### [P?] [US?] descripción con ruta`; las tareas de historia llevan su etiqueta y las de preparación, base, paradas y cierre no. Cada campo con regla de `data-model.md` se cita como `Entidad.campo` en al menos una tarea. Ninguna tarea de código cae fuera de `src/rescate/donations_inventory/` o `tests/donations_inventory/`. No hay `.specify/extensions.yml`, así que no hubo *hooks*. No se escribió código.
- **Artefactos afectados:** `specs/002-donations-inventory/tasks.md` y esta bitácora.

## PL-DON-22 — Análisis de consistencia con `/speckit-analyze` y correcciones (Entrega 2, K2-03)

- **Fecha / autor / herramienta y modelo:** 6-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5 (Skill `speckit-analyze`)
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-06-al-07-tareas-analisis-e-implementacion.txt](../../ai-sessions/don/2026-12-06-al-07-tareas-analisis-e-implementacion.txt) (una sola sesión de Claude Code, de PL-DON-21 a PL-DON-24; exportada con /export el 7-dic-2026)
- **Objetivo:** revisar la consistencia de `spec.md`, `plan.md`, `tasks.md` y `data-model.md` contra la constitución antes de `/speckit-implement`, y corregir lo que Kelly aprobó.
- **Técnica aplicada y por qué:** `/speckit-analyze` es de solo lectura: produjo el informe y propuso ediciones concretas, y Kelly decidió cuáles aplicar. Así las decisiones de alcance las toma la dueña del contexto y no la IA (AGENTS.md §5.3).
- **Prompt (de Kelly, resumido):**
  > `/speckit-analyze`. Luego: «sí» a las ediciones propuestas; «K1 la A, F1 lo consulto mañana con Jose».
- **Respuesta obtenida:** 13 hallazgos.
  - **CRITICAL (2), principio I de la constitución, «cada RF `MVP` tiene al menos una prueba»:**
    - K1: RF-DON-07 es `MVP` en E1 y queda fuera de E2 sin prueba;
    - K2: la única prueba de RF-DON-11 estaba en una historia omitible.
  - **HIGH (3):**
    - F1: SC-005 no se puede cumplir tal como está escrito (el hallazgo de PL-DON-21);
    - C1 y C2: campos con regla de `data-model.md` sin cita explícita en las tareas.
  - **MEDIUM (5):** C3 (reintento después de una reversión, ESC-DON-38), C4 (lotes distintos no se bloquean), C5 (NFR sin tarea de medición, opcional), I1 (`Cerrado`/`Vencido` en la historia 1) y U1 (tarea horaria en pruebas).
  - **LOW (3).**
  - Cobertura: 28 de 29 FR/SC con al menos una tarea; solo falta SC-007, que es opcional.
- **Decisiones de Kelly y cambios aplicados:**
  - **K1, opción A:** en `plan.md`, fila I del Constitution Check, la regla se acota al alcance del prototipo (RF-DON-01 a 06, 10 y 11). RF-DON-07 queda pendiente y documentado, sin cambiar su prioridad en E1.
  - **K2:** US4 deja de ser omitible y pasa antes del punto de parada 2, en `tasks.md` (las tareas se renumeran: las de US4 pasan a T054–T057 y la parada 2 a T058–T059) y en `plan.md` (resumen y «Orden de construcción»). Solo US6 sigue siendo omitible.
  - **C1 y C2:** citas explícitas en T010, T021 y T029.
  - **C3 y C4:** se amplía T018.
  - **I1:** historia 1, escenario 6 de `spec.md`.
  - **U1:** T067. La tarea horaria no arranca con `entorno="pruebas"`. Es una decisión propia de DON, porque RES sí arranca la suya en pruebas.
  - **F1, pendiente:** Kelly lo consulta con Jose el 7-dic junto con T024. Hasta entonces no cambian SC-005 de la spec, el plan ni research R6.
- **Qué falló o quedó incompleto:**
  - **AS. Renumeración que dañó el texto (error de la IA, detectado por la IA).** Para renumerar las tareas, el script usó `§` como marcador temporal y después lo reemplazó por `T` en todo el archivo. Así convirtió también las referencias legítimas (`AGENTS.md §8`, `domain.md §3.3`) en `T8` y `T3.3`. La IA lo vio al revisar la salida, restauró `tasks.md` desde el commit y repitió las ediciones con una renumeración que solo toca los identificadores `T` de tres dígitos. Comprobó que el archivo conserva los 13 `§` originales más el nuevo. El error no llegó a ningún commit.
  - Al aplicar K2 apareció una inconsistencia que el informe no traía: el plan decía «las P3 son opcionales». Se corrigió en el mismo cambio.
  - C5 (medición de NFR) y los hallazgos LOW no se aplicaron: son opcionales o de estilo.
- **Resultado válido y cómo se verificó:**
  - El diff de `spec.md` y `plan.md` contiene solo las líneas previstas.
  - `tasks.md` sigue con 72 tareas con el formato correcto, y las referencias cruzadas renumeradas (por ejemplo, «Hace pasar T054» y «T056 (PR-2)») son coherentes.
  - No se escribió código.
- **Artefactos afectados:** `specs/002-donations-inventory/spec.md`, `plan.md`, `tasks.md` y esta bitácora.

## PL-DON-23 — Implementación de DON hasta el punto de parada 1 con `/speckit-implement` (Entrega 2, K2-04)

- **Fecha / autor / herramienta y modelo:** 6-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5 (Skill `speckit-implement`)
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-06-al-07-tareas-analisis-e-implementacion.txt](../../ai-sessions/don/2026-12-06-al-07-tareas-analisis-e-implementacion.txt) (una sola sesión de Claude Code, de PL-DON-21 a PL-DON-24; exportada con /export el 7-dic-2026)
- **Objetivo:** implementar las fases 1 a 4 de `tasks.md` (base, US1 y US2) hasta el punto de parada 1, «MVP mínimo para la integración (Fase 2 del plan del equipo)», con las pruebas primero.
- **Técnica aplicada y por qué:**
  - TDD por tarea: primero la prueba, que debe fallar, y después el código.
  - Pruebas en cuatro niveles: dominio, aplicación en memoria, HTTP y PostgreSQL real (Docker Compose, servicio `db`).
  - Después de cada fase: Ruff, pytest y `hexagonal-guard`, y un commit por fase.
  - Antes de escribir se leyeron el código compartido (`uow.py`, `contratos/`, `fakes.py`, `api.py`), RES y las reglas de `hexagonal-guard`. Así se supo, por ejemplo, que `domain/` no puede importar `shared.contratos` y que la aplicación debe lanzar los errores del contrato.
- **Prompt (de Kelly):**
  > `/speckit-implement` (sin argumentos), tras acordar parar en el punto de parada 1.
- **Respuesta obtenida:** 5 commits: dominio, puertos, repositorios y migración 001; la prueba de trazabilidad; `GestionInventario` real y `proveer`; publicación y «mis lotes»; las correcciones de la verificación.
  - **Pruebas de DON:** 148 en total, de las cuales 13 son de integración; todas pasan contra PostgreSQL 16.
  - **`test_trazabilidad.py`:** confirma los 29 escenarios de US1 y US2 con sus etiquetas.
- **Verificación del punto de parada 1 (T034):**
  - Ruff y el formato pasan; `hexagonal-guard` da 0 violaciones (los 2 avisos son de `main.py` y `shared/`, anteriores a DON).
  - `uv run pytest`: 197 pasan y 2 fallan.
  - `-m integracion`: 16 pasan y 1 falla.
  - Las 3 fallas son de `tests/reservations_logistics/test_composicion.py` y son las previstas en T024.
  - Se confirmó la causa: en un *worktree* del commit anterior a `composicion.py`, RES pasa 17 de 17.
- **Quickstart §2, pasos 1 a 5 (T035), con uvicorn en memoria:**
  - publicar da 201 (2 `Publicado` y 1 `Borrador`); el reintento, 200 con la misma donación; otro cuerpo con la misma clave, 409 `clave_idempotencia_reutilizada`;
  - «mis lotes» muestra 3 lotes; otra organización ve 0;
  - una reserva de RES sobre un lote de DON da 201 y deja disponible 10 y comprometido 30; pedir 11 da 409 `inventario_insuficiente`;
  - `lote-demo-1` se puede reservar;
  - el paso 4 (catálogo) es de US3 y no entra en la parada 1.
- **Qué falló o quedó incompleto (errores de la IA en esta sesión):**
  - **AT. `__init__.py` en las pruebas.** T001 decía «sin `__init__.py`», pero `test_composicion.py` y `test_integracion_postgres.py` ya existen en otras carpetas de `tests/`, y pytest no importa dos módulos con el mismo nombre. Se creó `tests/donations_inventory/__init__.py` y se corrigió T001.
  - **AU. Tarea marcada sin hacer.** La IA marcó T002 como hecha sin haber escrito `test_trazabilidad.py`. Se dio cuenta al repasar las tareas y la escribió.
  - **AV. Commit con un error de sintaxis.** El docstring de `test_trazabilidad.py` tenía comillas triples dentro de otro docstring. La cadena `pytest … | tail && git commit` siguió porque `tail` devolvió 0. Se corrigió y se rehizo el commit, que era local.
  - **AW. Evento no serializable (error de código).** `LotePublicado` llevaba `fechaLimite` como `date`. El *outbox* SQL serializa con `json.dumps`, que no admite `date`; las pruebas en memoria no serializan, así que no lo veían. Lo detectó una prueba de integración nueva (publicación contra PostgreSQL). Se envía en texto ISO.
  - **AX. Pruebas mal escritas, detectadas al correrlas.**
    - Un `pytest.raises(match=…)` comparaba con el mensaje y no con el `codigo`.
    - Cuatro pruebas esperaban un único motivo, pero un lote con la fecha límite pasada también tiene el plazo posterior a ella, y el dominio informa todos los motivos (research R3).
    - Una prueba de integración buscaba su lote entre los primeros 50 de un donante compartido con corridas anteriores.
  - **AY. Fecha mal calculada en el script del quickstart.** El script calculó «ayer» en UTC (cerca de la medianoche de Colombia). Por eso el lote no recibió `fecha_limite_vencida`: era la fecha de hoy en Colombia y vale hasta el final del día (FR-005). Con una fecha realmente pasada sí aparece el motivo.
- **Decisiones de implementación que cambian `data-model.md` (actualizado en el mismo cambio):**
  - `don.donacion.lotes text[]`, para devolver los lotes en el orden enviado.
  - El `CHECK` de I-LOT-5 no se exige a los `Borrador`, porque un borrador guarda una cantidad inválida con su motivo; a cambio, un `Borrador` no puede tener movimientos. Hay otros `CHECK` de consistencia para los lotes publicados.
- **Hallazgos para Kelly:**
  - ESC-DON-42 en `scenarios.feature` termina con «el lote sigue en estado "Cerrado"», pero el escenario parte de un lote `Agotado`. La prueba verifica `Agotado`.
  - `proveer` guarda los repositorios en `deps.extras["donations_inventory.repositorios"]` para pasárselos a `registrar` y a las pruebas. No es un puerto entre contextos.
- **Pendiente:**
  - T023: PR-1 con Jose.
  - T024: siembra de las pruebas de RES, para decidir con Jose junto con F1.
  - T036: PR a `develop`; lo bloquea T024.
  - US3 a US6 y el cierre, desde T037.
  - Decidir si AT–AW van a `skills/revision-humana.md` como RH-DON-NN.
- **Resultado válido y cómo se verificó:** los comandos de AGENTS.md §8, la integración con PostgreSQL y el recorrido manual del quickstart, todo descrito arriba.
- **Artefactos afectados:**
  - `src/rescate/donations_inventory/` (dominio, aplicación, adaptadores, migración 001 y `composicion.py`);
  - `tests/donations_inventory/` (10 módulos y `conftest.py`);
  - `specs/002-donations-inventory/tasks.md` y `data-model.md`;
  - esta bitácora.

## PL-DON-24 — Revisión de los PR del equipo e implementación hasta el punto de parada 2 (Entrega 2, K2-04)

- **Fecha / autor / herramienta y modelo:** 7-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5 (continuación de `speckit-implement`)
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-06-al-07-tareas-analisis-e-implementacion.txt](../../ai-sessions/don/2026-12-06-al-07-tareas-analisis-e-implementacion.txt) (una sola sesión de Claude Code, de PL-DON-21 a PL-DON-24; exportada con /export el 7-dic-2026)
- **Objetivo:** revisar lo que el equipo fusionó en `develop` desde el punto de parada 1, ver si afecta a DON y seguir con las tareas pendientes: US3, US5 y US4 hasta el punto de parada 2.
- **Prompt inicial:** «Volví, mis compañeros estuvieron subiendo PRs, revisa los cambios y si me influyen. Debemos proseguir con mis tareas pendientes.»
- **Revisión de `develop` (fusionado en la rama, sin push):**
  - PR #12 (CUM completo) y PR #17 (documentación de RES). En `shared/` solo cambia el modelo de Gemini por defecto (`config.py`).
  - **Afecta a DON:** `tests/compliance_traceability/test_api.py` (2 pruebas) y `test_integracion_postgres.py` (1) siembran con `deps.inventario.agregar_lote`, como las de RES. Con `proveer` de DON fallan igual que las 3 de RES: es el mismo problema de T024, que se amplía a David. La rama sin fusionar `feature/identity-access-e2` repite el patrón (`tests/identity_access/bdd/test_iam_bdd.py`).
  - **Favorable:** CUM toma `donanteId` como participante de cualquier evento. DON ya lo incluye en los eventos de inventario, así que la «nota de acceso» de CUM queda atendida para el donante. CUM además espera el catálogo de categorías de DON (su README, R8), que llega con US4.
  - Ramas sin fusionar que conviene seguir: `feature/cum-e2-cierre` (constitución 1.0.1: «cada RF MVP incluido en la entrega», coherente con K1) y `docs/adr-004-007` (`contratos-frontera.md` §6: `[PENDIENTE]` del puerto de prevalidación DON → CUM, para Kelly y David).
- **Respuesta obtenida:**
  - **US3 (T037–T044):** `GET /lotes` con filtros por municipio, categoría y disponible mínimo, orden por `limite_utc` y lote, y elegibilidad por la hora. Hay repositorio en memoria y en SQL (`JOIN` con la donación para la dirección), con prueba contra PostgreSQL dentro de una transacción revertida para no depender de los datos de otras pruebas.
  - **US5 (T045–T053):** al publicar a menos de 5 días se guardan el aviso y `AlertaVencimientoEmitida` en la misma transacción, como máximo uno por lote y tipo (`ON CONFLICT DO NOTHING`), y se expone `GET /avisos` para el donante y el administrador con `ADMINISTRAR`.
  - **US4 (T054, T055, T057):** `deps.extras["catalogo_categorias"].listar()`, que devuelve una copia de CAT-01..06.
- **Verificación del punto de parada 2 (T058):**
  - `ruff check` y `ruff format --check` pasan; `hexagonal-guard` da 0 violaciones. Hay 4 avisos: 2 nuevos de CUM (SQL con f-string en `auditoria.py`, para David) y los 2 anteriores de `main.py` y `shared/`.
  - DON tiene 190 pruebas y todas pasan con PostgreSQL.
  - `uv run pytest`: 292 pasan y 4 fallan; `-m integracion`: 19 pasan y 2 fallan. Las 6 fallas son de RES (3) y CUM (3), todas por `lote_no_encontrado` o `agregar_lote` (T024).
- **Quickstart §2, pasos 4 y 6 (T059), con uvicorn en memoria y la hora real:**
  - publicar 4 lotes da 201 (3 `Publicado` y 1 `Borrador` con `categoria_no_admitida`);
  - `GET /lotes?municipio=Funza&disponibleMinimo=10` como receptora devuelve 3 lotes ordenados por fecha límite (incluido `lote-demo-1`), con la dirección;
  - como donante ve también el de 8 unidades (ESC-DON-51); sin actor da 401 y con un municipio fuera del piloto, 422;
  - un lote `CAT-06` de tipo `vencimiento` a 3 días da `alertaVencimiento: true` y uno `estimada`, `false`;
  - `GET /avisos` muestra 1 aviso al donante y al administrador; la receptora recibe 403.
- **Qué falló o quedó incompleto:**
  - **AZ. Archivos con BOM.** La IA editó dos pruebas con `Set-Content -Encoding utf8` de PowerShell 5.1, que antepone un BOM. Lo vio en el diff y lo quitó.
  - **BA. Edición que no se aplicó.** El entorno bloqueó un comando de PowerShell con un *here-string*, y la IA no lo notó hasta revisar el `git diff`. Se repitió con el editor.
  - **BB. Prueba con una aserción enredada.** La primera versión de ESC-DON-22 comprobaba los estados con un conjunto por comprensión difícil de leer y quería distinguir «fecha límite cumplida» de «plazo cumplido». Eso no se puede, porque el plazo nunca pasa de la fecha límite. Se simplificó y se dejó el motivo en el docstring.
- **Pendiente:**
  - T023 (PR-1 con Jose) y T056 (PR-2 con David): coordinación sin código.
  - **T024, ampliado:** decidir con Jose, David y Yeiner cómo siembran sus pruebas con el inventario real. Bloquea T036 (PR a `develop`).
  - US6 (opcional) y el cierre (T070–T072).
- **Artefactos afectados:**
  - `src/rescate/donations_inventory/`: `domain/aviso.py` (nuevo), `categorias.py`, `application/puertos.py`, `consultas.py`, `publicacion.py`, los dos repositorios, `adapters/api.py` y `composicion.py`;
  - `tests/donations_inventory/`: `test_catalogo.py`, `test_avisos.py` y `test_categorias.py` (nuevos), `test_api.py`, `test_integracion_postgres.py` y `test_trazabilidad.py`;
  - `specs/002-donations-inventory/tasks.md`;
  - esta bitácora.
- **Continuación (mismo día) — cierre parcial, T070 y T071:**
  - **T070:** se exportó el OpenAPI de la app y se comparó con `docs/architecture/openapi/donations-inventory.json`. `skills/contract-checker` da 0 diferencias en `/donaciones`, `/lotes` y `/avisos`. Un script aparte comparó los parámetros y los campos de las respuestas 2xx: coinciden. El archivo documenta además 401, 403, 409 y 503, que FastAPI no declara. No hubo que cambiarlo. Se completó «Resultado de la validación» en `quickstart.md`.
  - **T071:** Kelly eligió registrar AW como RH-DON-04 (`integracion`) y AX como RH-DON-05 (`regla-rota`) en `skills/revision-humana.md`. Los demás errores (AT–AV, AY–BB) son de proceso y quedan solo en esta bitácora.
  - **BC. Hallazgo falso de la IA.** En PL-DON-23 la IA informó que ESC-DON-42 terminaba en «Cerrado» aunque partía de un lote `Agotado`. Al ir a corregirlo se comprobó que ESC-DON-42 dice «Agotado» y que la frase «sigue en estado "Cerrado"» es de ESC-DON-15, que sí parte de un lote `Cerrado`. No se cambió `scenarios.feature`. Ese hallazgo de PL-DON-23 queda anulado.

## PL-DON-25 — Fixtures comunes para preparar lotes con el inventario real (T024, Entrega 2, K2-04)

- **Fecha / autor / herramienta y modelo:** 7-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-07-al-08-integracion-arquitectura-y-revisiones.md](../../ai-sessions/don/2026-12-07-al-08-integracion-arquitectura-y-revisiones.md) (índice en `docs/ai-sessions/don/README.md`)
- **Objetivo:** aplicar la opción 1 de T024 que eligieron Jose (RES) y David (CUM): las pruebas preparan lotes por el contrato público de DON y no por la API propia del *fake*.
- **Prompt inicial:** respuestas de Jose («Si puedes preparar el helper común `publicar_lote(...)` en `tests/conftest.py`, yo me encargo de adaptar las tres pruebas de RES») y de David («que devuelva el loteId y, si es fácil, también el donacionId […] incluyas el ajuste de las pruebas de CUM en tu mismo PR […] ajusta la lista esperada; no la quites»).
- **Respuesta obtenida:**
  - En `tests/conftest.py` hay dos *fixtures* y no funciones sueltas, porque `tests/` no es un paquete y `conftest.py` no se importa de forma fiable:
    - `publicar_lote(cliente, cantidad, *, donante, ahora, **campos) -> LoteDePrueba(lote_id, donacion_id)` publica por `POST /donaciones`, con la ventana de recogida ya abierta (RES valida `inicio <= ahora < fin` al recoger) y la fecha límite a 10 días, sin alerta.
    - `lote_del_donante(cliente, lote_id, *, donante) -> dict` lee el lote en `GET /lotes/propios`.
  - Las pruebas propias están en `tests/donations_inventory/test_apoyo_compartido.py`: reserva y recogida enseguida, otro donante, hora fija de la app y un error claro si el lote queda en `Borrador`.
  - En CUM, a pedido de David:
    - `test_api.py` usa una *fixture* nueva, `lote_id`, y consulta el expediente por ese id. La lista esperada pasa a `["LotePublicado", "InventarioComprometido", "ReservaCreada"]`, con 3 registros verificados.
    - `test_integracion_postgres.py` publica por la API y agrega `LotePublicado` al conjunto esperado.
- **Qué falló o quedó incompleto:**
  - **BD. Fixture compartida rota.** La IA cambió `app_cum` para que devolviera tres valores, sin ver que otras cuatro pruebas de CUM la desempaquetan en dos. Fallaron 6 pruebas de prevalidación que no tenían que ver con el lote. Se dejó `app_cum` como estaba y el lote pasó a una *fixture* aparte, con lo que el cambio en el archivo de David es mínimo.
- **Resultado válido y cómo se verificó:** con `DATABASE_URL`, `uv run pytest` da 318 pasan y 3 fallan; sin base, 298 pasan, 2 fallan y 21 se omiten. Las fallas son solo las de RES en `test_composicion.py`, que adapta Jose. CUM y DON pasan completos.
- **Pendiente:** que Jose adapte las 3 pruebas de RES sobre esta rama; la respuesta de Yeiner para `tests/identity_access/bdd/test_iam_bdd.py`; y después el PR a `develop` (T036).
- **Artefactos afectados:** `tests/conftest.py`, `tests/donations_inventory/test_apoyo_compartido.py`, `tests/compliance_traceability/test_api.py` y `test_integracion_postgres.py`, `specs/002-donations-inventory/tasks.md` y esta bitácora.
- **Continuación (mismo día) — IAM:**
  - Tras fusionar la PR #16 (IAM) en `develop`, se trajo `develop` a la rama. Hubo un conflicto en `skills/revision-humana.md`, porque las dos ramas agregaban entradas al final; se resolvió conservando ambas.
  - Las *fixtures* `publicar_lote` y `lote_del_donante` aceptan ahora `cabeceras` para el modo `iam` (token Bearer y `X-Organizacion-Id`).
  - Yeiner aceptó que las 7 pruebas de IAM se adaptaran en esta rama:
    - `test_actor_integrado.py` publica el lote con el donante verificado y compara lo comprometido en «mis lotes» en lugar de contar asignaciones del *fake*;
    - `bdd/test_iam_bdd.py` (ESC-IAM-11) compara el lote leído antes y después de autorizar;
    - ESC-IAM-17 sigue comprobando que IAM no emite eventos, pero filtra el *outbox* por contexto, porque el lote de DON deja su `LotePublicado`.
  - **BE. Atajo poco claro en una prueba ajena.** La primera versión pasaba el id del lote a `reservar` guardándolo en `deps.extras` y leyéndolo de `app.state`. Se cambió a un parámetro explícito.
  - **Resultado:** con PostgreSQL, 416 pasan y 3 fallan; sin base, 380 pasan, 2 fallan y 37 se omiten. Las fallas son solo las de RES que adapta Jose.
  - **Pendiente:** P-DON-01. Yeiner respondió «Sí, pienso que en DON está bien», y no queda claro si eso confirma también que el donante debe estar `Verificada` para publicar. Kelly lo confirma con él antes de registrarlo.
- **P-DON-01 resuelto (decisión de Kelly, 7-dic):** «yo creo que sigamos con el verificada, para agilizar». Para publicar, el donante debe estar en una organización `Verificada` con membresía activa de perfil Donante, que es lo que IAM ya aplica en `PUBLICAR` (PR #16). Se actualizaron `domain.md` (puerto `HabilitacionDonante` y lista de pendientes), `process-inventario.mmd`, la tabla de casos pendientes de `requirements.md` y la fila P-DON-01 de esta bitácora. No hacen falta escenarios nuevos de DON: la negativa ya la cubre ESC-DON-49, y el criterio, ESC-IAM-11 y 29. No se editaron `docs/plan/propuesta.md` (RN-01 es global) ni `docs/research/normativa.md`, que todavía dice «solo reservan y reciben»: hay que avisar al equipo para alinearlos.

## PL-DON-26 — Diagrama C4 de componentes y modelo de datos consolidado (Entrega 2, K2-02 y K2-04)

- **Fecha / autor / herramienta y modelo:** 7-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-07-al-08-integracion-arquitectura-y-revisiones.md](../../ai-sessions/don/2026-12-07-al-08-integracion-arquitectura-y-revisiones.md) (índice en `docs/ai-sessions/don/README.md`)
- **Objetivo:** cerrar dos entregables de arquitectura que faltaban: el diagrama C4 nivel 3 (K2-04, marcado `[PENDIENTE]` en ADR-001) y el modelo de datos consolidado de los cuatro esquemas (K2-02).
- **Prompt inicial:** «ya les mande el mensaje a yeiner y jose, en que puedo ir avanzando?», después de revisar las asignaciones K2-01 a K2-06 contra `docs/plan/plan-entrega-2.md`.
- **Técnica:** generar los diagramas desde el código y no desde el plan. Los componentes salen de cada `composicion.py` y sus servicios; las tablas, de las migraciones SQL de los cuatro contextos y de `shared.outbox`.
- **Respuesta obtenida:**
  - `docs/architecture/c4-componentes.mmd`: los cuatro contextos con sus rutas, servicios y puertos (`obtener_actor`, `PuertoAutorizacion`, `GestionInventario`, `CatalogoCategorias`), el núcleo compartido (unidad de trabajo, *outbox* y bus), PostgreSQL y Gemini. El puerto `PrevalidadorDonaciones` queda sin flecha porque sigue pendiente (contratos-frontera §6). ADR-001 ya no lo marca como pendiente.
  - `docs/architecture/modelo-datos.mmd`: las 18 tablas de `iam`, `don`, `res`, `cum` y `shared`, con FK reales dentro de cada esquema y referencias lógicas punteadas entre esquemas (ADR-002).
  - `modelo-datos-don.mmd` y `.md` se alinearon con `001_don.sql`: identificadores en `text`, columna `lotes` y el `CHECK` de `disponible`, que no se exige a los `Borrador`. Era deuda de la implementación (PL-DON-23).
- **Qué falló o quedó incompleto:**
  - **BF. Reemplazo que borró un espacio.** Al cambiar `uuid` por `string` en el diagrama de DON, el editor quitó el espacio final y dejó líneas como `stringid PK`, que Mermaid no habría leído. Se detectó al revisar el resultado y se corrigió.
  - **BG. Descripción inexacta de RES.** La primera versión decía que `res.reserva` guarda el «código cifrado». Al revisar el adaptador se vio que guarda el *hash* del código. Se corrigió.
  - **Sin validación automática de Mermaid:** el entorno no permitió descargar `@mermaid-js/mermaid-cli`. Kelly debe abrir los dos diagramas en un visor (VS Code o mermaid.live) antes del PR.
- **Artefactos afectados:** `docs/architecture/c4-componentes.mmd` (nuevo), `docs/architecture/modelo-datos.mmd` (nuevo), `docs/architecture/modelo-datos-don.mmd` y `.md`, `docs/architecture/adr/ADR-001.md` y esta bitácora.
- **Continuación (mismo día) — revisión de ADR-006 de IAM:** la ADR entró en `develop` con la PR #16 y pedía «revisión de Kelly/equipo». Kelly la revisó contra el código fusionado y dejó los comentarios en la PR #16, porque Yeiner es quien la edita:
  - la sección del primer incremento quedó desactualizada frente a T003;
  - falta justificar la opción 3 frente al token opaco;
  - la política de clave no está en las consecuencias;
  - hay 3 transacciones por petición protegida;
  - el administrador global llega con `organizacion_id` vacío;
  - faltan el 422 `organizacion_requerida` y los enlaces a ADR-001 y ADR-007.

  **Decisión de Kelly sobre la carrera entre suspensión y operación, en la parte de DON:** se acepta que una publicación autorizada justo antes de una suspensión se complete, porque publicar no compromete inventario. Quedó en `domain.md`, en la fila del puerto `HabilitacionDonante`. La parte de RES sigue en T003.

## PL-DON-27 — Escenarios BDD ejecutables con pytest-bdd, fase 10 (Entrega 2, K2-03)

- **Fecha / autor / herramienta y modelo:** 7-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-07-bdd-pytest-bdd-fase-10.md](../../ai-sessions/don/2026-12-07-bdd-pytest-bdd-fase-10.md) (índice en `docs/ai-sessions/don/README.md`)
- **Objetivo:** cumplir lo que pide K2-03 («pruebas BDD de los escenarios MVP») ejecutando con pytest-bdd un subconjunto representativo de `scenarios.feature`: ESC-DON-01 y 48 (RF-DON-01), ESC-DON-08 y 13 (RF-DON-02), ESC-DON-14 (RF-DON-03) y ESC-DON-18 (RF-DON-04). Es la opción B que eligió Kelly: las pruebas con docstring y `test_trazabilidad.py` se quedan.
- **Prompt inicial:** `/speckit-implement Implementa solo la Fase 10 de specs/002-donations-inventory/tasks.md (T073 a T077)…`, con reglas explícitas: solo `tests/donations_inventory/bdd/`, `specs/002-donations-inventory/` y la documentación de DON; aplicación de DON en memoria con la hora de los «Antecedentes»; no cambiar el texto del `.feature`; T075 obligatoria; sin commit del código roto.
- **Técnica:** el mismo patrón de `tests/identity_access/bdd/` (PR #16). Los pasos llaman a `ServicioPublicacion` (con `AutorizacionFake` sembrado con el donante y la receptora de los «Antecedentes») y a `ServicioInventario` sobre los repositorios en memoria de `tests/donations_inventory/conftest.py`. `parsers.parse` para los pasos con datos; varios textos del `.feature` comparten función («queda en estado…»/«vuelve a estado…», «para la reserva "R-01"…»/«para "R-01"…»). En ESC-DON-48 los IDs `L-30` a `L-32` salen de la tabla y se inyectan con `generar_id`, sin tocar el servicio.
- **Respuesta obtenida:**
  - `tests/donations_inventory/bdd/__init__.py`, `conftest.py` (etiquetas como marcas y `pytest_bdd_apply_tag`) y `test_don_bdd.py` con 6 `@scenario`. Las 6 pasan. Las marcas sirven para filtrar: `-m "RF_DON_02 and RN_07"` elige solo ESC-DON-13.
  - **T075, cada prueba detecta su regla rota** (cambio a mano en `src/`, prueba en rojo, `git checkout` del archivo; nada se hizo commit):

    | Escenario | Regla rota | Resultado |
    |---|---|---|
    | ESC-DON-01 | `_crear` no registra `LotePublicado` | rojo: no hay evento |
    | ESC-DON-48 | I-LOT-1 no agrega `fecha_limite_vencida` | rojo: L-31 solo trae `plazo_posterior_a_fecha_limite` |
    | ESC-DON-08 | `comprometer` pasa a Agotado con `disponible <= 10` | rojo: queda Agotado con 10 |
    | ESC-DON-13 | la clave solo compara el lote, no la cantidad (I-LOT-7) | rojo: no hay conflicto |
    | ESC-DON-14 | `liberar` conserva el estado Agotado | rojo: no vuelve a Publicado |
    | ESC-DON-18 | `Asignacion.consumir` deja el estado Comprometida | rojo: no queda Consumida |

  - Research R6, la convención al inicio de `tasks.md`, el árbol de `plan.md` y el quickstart describen ahora las dos formas: BDD para estos seis y docstrings para todo el alcance.
- **Qué falló o quedó incompleto:**
  - **BH. Script de T075 sin manejo de codificación.** La primera corrida del script que aplicaba las mutaciones se cayó al leer la salida de pytest, que en Windows venía en cp1252. El `finally` revirtió `src/` con `git checkout`, así que no quedó código roto. Se corrigió con `errors="replace"` y `PYTHONIOENCODING=utf-8`, y se repitieron las seis mutaciones.
  - **BI. Paso que se verificaba a sí mismo.** En ESC-DON-48, el paso «los tres lotes tienen los demás datos válidos y la declaración de aptitud aceptada» comprobaba primero que la declaración estuviera aceptada (lo estaba por el valor por defecto de `datos_lote`) y después la aceptaba. La comprobación no probaba nada y se quitó; el paso solo prepara los datos.
  - **BJ. Formato.** Dos líneas pasaban de 100 caracteres; se corrigieron con `ruff format`.
  - **Interpretaciones (no cambian el `.feature`):** «las condiciones de conservación se muestran como declaradas por el donante, no como certificadas» se verifica en la aplicación: el texto es el del donante, la declaración la aceptó su usuario y ni el lote ni la respuesta tienen campos de certificación. «Referencia estable» se verifica buscando la asignación por reserva y clave. La receptora de los «Antecedentes» se registra en el fake de IAM aunque ningún paso de DON la usa, porque quien reserva es RES.
  - `test_trazabilidad.py` no revisa la carpeta `bdd/` (usa `glob("test_*.py")` sin recursión), así que los dos mecanismos no se cruzan.
- **Verificación (`AGENTS.md` §8):** `ruff check` y `ruff format --check` limpios. `hexagonal_guard.py`: 0 violaciones y 4 avisos ajenos a DON. `uv run pytest`: 386 pasan, 37 se omiten y fallan 2. Con `DATABASE_URL`: 422 pasan y fallan 3. Las fallas son las de `tests/reservations_logistics/test_composicion.py` (T024, pendientes de Jose).
- **Artefactos afectados:** `tests/donations_inventory/bdd/` (nuevo), `specs/002-donations-inventory/tasks.md` (T073 a T077 y convención), `research.md` (R6), `plan.md`, `quickstart.md` y esta bitácora.

## PL-DON-28 — Prueba manual de caída de PostgreSQL, ESC-DON-38 (Entrega 2, K2-03)

- **Fecha / autor / herramienta y modelo:** 7-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-07-al-08-integracion-arquitectura-y-revisiones.md](../../ai-sessions/don/2026-12-07-al-08-integracion-arquitectura-y-revisiones.md) (índice en `docs/ai-sessions/don/README.md`)
- **Objetivo:** cerrar el paso del quickstart que quedó «no se probó a mano»: ESC-DON-38 (NFR-DON-02).
- **Prompt inicial:** «vamos con el 3», sobre la propuesta de cerrar ESC-DON-38 del quickstart.
- **Técnica:** la app con uvicorn en el host, `DATABASE_URL` a PostgreSQL de `docker compose` y autenticación fake. Un script publica un lote y hace una reserva de 30 de 40, cuya respuesta se da por perdida. Luego detiene `db` 30 s, reintenta la misma reserva con la misma `Idempotency-Key` durante la caída, arranca `db`, reintenta hasta tener respuesta y cuenta las asignaciones en `don.asignacion`.
- **Respuesta obtenida:**

  | Corrida | 503 durante la caída | Tras la vuelta | Asignaciones |
  |---|---|---|---|
  | `localhost` | 2,03 s, 4,03 s, 4,05 s | 200, misma reserva, 1,1 s | 1 (30), disponible 10 |
  | `127.0.0.1` | 2,02 s, 2,05 s, 2,05 s | 200, misma reserva, 0,1 s | 1 (30), disponible 10 |

- **Lectura:**
  - La recuperación se cumple: la asignación original vuelve sin duplicarse, muy por debajo de los 60 s.
  - El 503 en ≤ 2 s no se cumple en este entorno. `shared/bd.py` usa `connect_timeout = max(2, …)` (el mínimo de libpq). Docker Desktop en Windows sigue aceptando conexiones en el puerto con el contenedor detenido, así que cada intento espera el límite completo y la respuesta llega a 2,0x s. Con `localhost` se espera dos veces, una por `::1` y otra por `127.0.0.1`.
  - Dentro de `docker compose`, con la API contra el servicio `db`, el fallo debería ser inmediato, pero no se midió.
  - Es una observación de laboratorio, no una medición del NFR.
- **Pendientes para el equipo** (fuera de DON, en `shared/` y la documentación común):
  - Con libpq el límite no baja de 2 s, así que, para respetar el NFR, el 503 tendría que cortarse antes por otro camino (p. ej. un límite propio alrededor de la conexión, como la sonda de RH-SHA-01).
  - Conviene usar `127.0.0.1` en lugar de `localhost` en `.env.example` y en el README para el desarrollo en el host.
  - Repetir la medición dentro de `docker compose`.
- **Artefactos afectados:** `specs/002-donations-inventory/quickstart.md` («Resultado de la validación») y esta bitácora. No se cambió código.

## PL-DON-29 — Revisión de las PR #15 y #19 y cierre de T024 con las pruebas de RES (Entrega 2, K2-03 y K2-05)

- **Fecha / autor / herramienta y modelo:** 8-dic-2026 COT / Kelly / Claude Code, Claude Opus 5.5
- **Sesión exportada:** [docs/ai-sessions/don/2026-12-07-al-08-integracion-arquitectura-y-revisiones.md](../../ai-sessions/don/2026-12-07-al-08-integracion-arquitectura-y-revisiones.md) (índice en `docs/ai-sessions/don/README.md`)
- **Objetivo:** revisar lo que el equipo pidió antes del corte de las 6 p. m. (PR #15 de David y PR #19 de Yeiner), comprobar que la PR #20 (contrato IAM–RES) no afecte a DON y cerrar T024, la única condición que faltaba para el PR de DON.
- **Prompts:** «revisa los cambios que han habido en develop y esto que me han compartido mis compañeros…» y «Adapta las pruebas, Jose no puede continuar».
- **Revisiones:**
  - **PR #15 (CUM):** David atendió los cuatro comentarios: el diagrama ya muestra que DON guarda el lote en `Borrador` con sus motivos, están las RH-CUM-03 y 04, la constitución quedó en 1.1.0 y el NFR usa 10 min. Con PostgreSQL pasan 226 pruebas. Se recomendó aprobar, con una nota: `TODO(PYTEST_BDD)` sigue diciendo que pytest-bdd no está en `pyproject.toml`.
  - **PR #19 (IAM):** IAM rechaza antes de ir a la base al actor sin organización o con un perfil que no corresponde, el solicitante queda en conflicto de interés (migración 005), la contraseña tiene un máximo de 1024 caracteres y se registra en el log cuando la clave es efímera. Con PostgreSQL pasan 229 pruebas. Se recomendó aprobar.
  - **PR #20 (IAM–RES):** agrega `receptora_id`, un parámetro opcional, a `PuertoAutorizacion` y al fake. Fusionada sobre esta rama, DON y CUM pasan; solo fallaban las pruebas de RES de T024. DON no necesita cambios.
- **T024 cerrada:** `tests/reservations_logistics/test_composicion.py` publica el lote con `publicar_lote` y lee el saldo con `lote_del_donante`. Las tres pruebas mantienen lo que verificaban: el flujo completo, la idempotencia y la reversión de la reserva y del inventario cuando falla el registro de la recogida. En esta última se agrega `LotePublicado` al conjunto de eventos esperado, por la preparación del lote.
- **Qué falló o quedó incompleto:**
  - **BK. Pruebas colgadas.** Docker Desktop se apagó a mitad de la corrida de la PR #15 y pytest quedó esperando la base más de 10 minutos. Se detuvo, se esperó a que Kelly abriera Docker y se repitió.
  - **BL. Fusión simulada vacía.** La primera fusión de la PR #20 con esta rama se hizo con `HEAD`, en una copia sin la rama, y pytest no ejecutó nada («no tests ran»). Se repitió con el nombre de la rama.
- **Verificación final (`AGENTS.md` §8), con `develop` 5cb249c fusionado:** `ruff check` y `ruff format --check` limpios. `uv run pytest`: sin base, 388 pasan y 37 se omiten; con PostgreSQL, 425 pasan y 0 fallan. `hexagonal_guard.py`: 0 violaciones. DON: 201 pruebas.
- **Pendiente:** abrir el PR de DON a `develop` (T036), con Jose como revisor.
- **Artefactos afectados:** `tests/reservations_logistics/test_composicion.py`, `specs/002-donations-inventory/tasks.md` y esta bitácora.

## PL-DON-30 — Prevalidar un lote contra CUM desde "Publicar donación" (Entrega 3)

- **Fecha / autor / herramienta y modelo:** 14-dic-2026 COT / Kelly / Claude Code, Sonnet 5
- **Objetivo:** cerrar el ítem de interfaz pendiente de `plan-entrega-3.md` §6 (vista de resultado de prevalidación), enlazando el formulario de "Publicar donación" (RF-DON-01) con el servicio de prevalidación de CUM, sin que condicione ni bloquee la publicación (RN-09).
- **Prompt inicial:** «arma la propuesta corta» sobre cómo reusar la prevalidación de CUM desde el formulario de publicar, antes de escribir código.
- **Revisión cruzada antes de implementar:** David (dueño de CUM) aprobó el alcance pero corrigió el diseño propuesto: no incrustar `<Prevalidacion lote={...} alPrevalidar={...}/>` directamente, porque ese componente renderiza su propio `<form>` y quedaría anidado dentro del `<form>` de "Publicar donación" (HTML inválido, con riesgo de que el submit interno disparara la publicación). Indicó usar en su lugar `prevalidar(sesion, solicitud)` de `cumplimiento/api` y reutilizar solo `<ResultadoPrevalidacion resultado={...}/>` (presentación, sin `<form>` propio). Ver detalle en `RH-DON-08`.
- **Qué se construyó:** botón "Prevalidar este lote" (`type="button"`) por cada `<fieldset>` de lote en `Donaciones.tsx`; lee los campos del lote con `FormData`, llama a `prevalidar()` con la sesión (token, organización, perfil) y pinta `<ResultadoPrevalidacion/>` debajo, en el mismo `<fieldset>`. No se guarda ni enlaza `prevalidacionId` al lote (sigue `[PENDIENTE: Kelly y David]` en `contratos-frontera.md` §4); la prevalidación es solo consultiva.
- **Verificación:** `web/src/App.don-prevalidar.test.tsx` (nueva) simula el formulario completo y confirma que `POST /api/prevalidaciones` recibe el cuerpo esperado y que `/api/donaciones` nunca se llama en esa interacción. `npm test` y `npm run build` en verde.
- **Artefactos afectados:** `web/src/donaciones/Donaciones.tsx`, `web/src/App.don-prevalidar.test.tsx` (nuevo), esta bitácora. PR #48.
