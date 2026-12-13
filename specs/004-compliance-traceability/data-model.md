# Data Model — CUM, Entrega 2

Fuente del dominio: `docs/specs/compliance-traceability/domain.md` §3. Aquí solo se indica cómo se materializa en E2. Las decisiones están en `research.md`.

## RegistroAuditoria (agregado, inmutable)

| Campo | Tipo | Regla |
|---|---|---|
| `secuencia` | entero creciente | Orden de la cadena global (R3) |
| `idEvento` | texto, único | I-AUD-2: como máximo un registro por evento (R4) |
| `tipo`, `contexto` | texto | Tipo del catálogo y contexto emisor (`IAM`, `DON`, `RES`, `CUM`) |
| `agregadoId` | texto | Entidad principal del evento |
| `actorId` | texto o nulo | Nulo = `sistema` |
| `ocurridoEn` | fecha-hora UTC | Del evento |
| `registradoEn` | fecha-hora UTC | Cuando CUM lo asentó |
| `datos` | objeto | Carga del evento, tal como llega (Decimal y fechas en texto) |
| `referencias` | lista de texto | Identificadores del evento (R5) |
| `participantes` | lista de texto | Organizaciones involucradas (R5) |
| `huellaAnterior`, `huella` | hex SHA-256 | I-AUD-3 |

**Contenido canónico:** JSON con claves ordenadas y sin espacios de `{idEvento, tipo, contexto, agregadoId, actorId, ocurridoEn, registradoEn, datos, referencias, participantes}`. `huella = sha256((huellaAnterior + canonico).encode()).hexdigest()`.

**Invariantes:** append-only (I-AUD-1). La aplicación no actualiza ni borra; la tabla no tiene rutas de modificación.

## Expediente (vista de lectura)

`{ identificador, registros: [RegistroAuditoria…], integridad: { integra: bool, primerRegistroRoto: secuencia | null, verificados: n } }`. Ordenado por `secuencia`. Lo arma el caso de uso a partir del repositorio, filtrando por rol (R5).

## Prevalidacion (agregado)

| Campo | Tipo | Regla |
|---|---|---|
| `id` | UUID | |
| `loteId` | texto o nulo | Borrador del donante; el lote aún no existe en DON |
| `solicitadaPor` | `{usuarioId, organizacionId}` | Donante |
| `loteDeclarado` | `LoteDeclarado` | Ver abajo |
| `modo` | `IA` · `Reglas` | |
| `estado` | `Completada` · `Degradada` | Nunca "aprobado" ni "rechazado" (I-PRE-1) |
| `motivoDegradacion` | `Timeout` · `ErrorProveedor` · `SalidaInvalida` · `IADeshabilitada` · nulo | Solo si `Degradada` (I-PRE-5) |
| `datosExtraidos` | `DatosExtraidos` o nulo | Solo en modo `IA`; `porConfirmar = true` (I-PRE-4) |
| `hallazgos` | lista de `Hallazgo` | Siempre incluye los de R-PRE-1..4 (I-PRE-2) |
| `traza` | `{modelo, versionPrompt, latenciaMs, descartados, versionCorpus}` | Sin la imagen. `descartados` y `versionCorpus` los llena el agente (E3) |
| `creadaEn` | fecha-hora UTC | |

**Transición única:** la prevalidación se crea ya terminada. El caso de uso decide el estado:

| Situación | modo | estado | motivo |
|---|---|---|---|
| Sin imagen | `Reglas` | `Completada` | — |
| Con imagen, la IA responde con datos válidos | `IA` | `Completada` | — |
| Con imagen, sin clave o IA deshabilitada | `Reglas` | `Degradada` | `IADeshabilitada` |
| Con imagen, más de 20 s o circuito abierto | `Reglas` | `Degradada` | `Timeout` |
| Con imagen, error del proveedor | `Reglas` | `Degradada` | `ErrorProveedor` |
| Con imagen, salida fuera de esquema | `Reglas` | `Degradada` | `SalidaInvalida` |

### LoteDeclarado (VO)

| Campo | Validación |
|---|---|
| `categoria` | Texto; R-PRE-2 la compara con CAT-01..06 |
| `descripcion` | Texto no vacío |
| `cantidad` | Decimal; R-PRE-4 si ≤ 0 |
| `unidad` | Texto; R-PRE-4 si no está en la lista provisional (R8) |
| `fechaLimite` | Fecha |
| `tipoFecha` | `vencimiento` · `duracionMinima` · `estimada` |
| `conservacion` | Texto opcional |

### Hallazgo (VO)

`{ codigo, origen: Regla | IA, severidad: IncumpleRegla | Advertencia | Informativo, mensaje, regla: RN-xx | null, citas: [CitaNormativa] }`, con `CitaNormativa = { fragmentoId, norma, seccion, url }` (E3; las prevalidaciones guardadas en E2 se leen con `citas` vacía).

| Código | Origen | Severidad | Regla |
|---|---|---|---|
| `R-PRE-1` fecha límite vencida | Regla | IncumpleRegla | RN-03 |
| `R-PRE-2` categoría no admitida | Regla | IncumpleRegla | RN-03 |
| `R-PRE-3` menos de 5 días (no aplica a `estimada`); cita `normativa/ley-1990-2019/art-8-num-2` | Regla | Advertencia | RN-10 |
| `R-PRE-4` cantidad ≤ 0 o unidad no reconocida | Regla | IncumpleRegla | — |
| `IA-FECHA` la fecha extraída difiere de la declarada | IA | Advertencia | RN-03 |
| `IA-TIPO-FECHA` el tipo de fecha extraído difiere | IA | Informativo | — |
| `IA-SIN-FECHA` no se encontró fecha en la etiqueta | IA | Informativo | — |
| `IA-NORMA` hallazgo normativo redactado por el agente (E3) | IA | Advertencia · Informativo | — (lleva `citas`) |

En E2 ningún hallazgo de IA citaba normas (R6). Desde E3, los `IA-FECHA`, `IA-TIPO-FECHA` e `IA-SIN-FECHA` siguen siendo comparaciones deterministas, no afirmaciones normativas; los `IA-NORMA` los redacta el agente y `validar_citas` (dominio) descarta los que no citan, citan un fragmento no recuperado o usan `IncumpleRegla`, y los cuenta en `traza.descartados` (FR-010, I-PRE-3).

## Tablas (esquema `cum`, migraciones `001_cum.sql` y `002_corpus_normativo.sql`)

| Tabla | Columnas clave | Índices y restricciones |
|---|---|---|
| `cum.registro_auditoria` | `secuencia bigserial PK`, `id_evento text UNIQUE`, `referencias text[]`, `participantes text[]`, `contenido jsonb` (todo lo que entra en la huella), `huella_anterior text`, `huella text` | GIN en `referencias` |
| `cum.prevalidacion` | `id text PK`, `lote_id text`, `organizacion_id text`, `creada_en timestamptz`, `datos jsonb` | Índice en `organizacion_id` |
| `cum.fragmento_normativo` (migración `002_corpus_normativo.sql`, E3) | `id text PK` (id de cita), `documento`, `norma`, `seccion`, `texto`, `url`, `huella` (SHA-256 de lo que se embebe y se cita), `modelo_embedding`, `embedding vector(768)`, `indexado_en` | Sin índice vectorial: 17 fragmentos se recorren completos; búsqueda por `<=>` (coseno) filtrando por `modelo_embedding` |

El registro se reconstruye desde `contenido`, la fuente de la huella; `referencias` y `participantes` se repiten como columnas solo para buscar. Sin FK a otros esquemas (ADR-002). En memoria, los repositorios equivalentes usan `al_revertir` de la unidad de trabajo.
