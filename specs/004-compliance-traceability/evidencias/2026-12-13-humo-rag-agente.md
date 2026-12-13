# Prueba de humo con Gemini real: RAG y agente de prevalidación (2026-12-13)

Contexto CUM, E3. Se ejecutó contra un PostgreSQL 16 + pgvector exclusivo (`docker compose -p ragcum`, puerto local 55530) y contra la API de Gemini con la clave del equipo, que se cargó solo en el entorno del proceso. La clave no aparece en esta evidencia. Se limitaron las llamadas y no hubo bucles de reintento.

Entrada: `etiqueta-sintetica-pan-tajado.png`, una imagen generada para la prueba con «PAN TAJADO BLANCO» y «FECHA DE VENCIMIENTO: 16/12/2026». El lote se declaró como `Pan tajado blanco`, `CAT-01`, 20 `paquete`, con fecha límite `2026-12-18` de tipo `vencimiento`. Se esperaba un `IA-FECHA` (16 frente a 18) y algún hallazgo `IA-NORMA` con cita.

## 1. Modelos disponibles (verificados con `client.models.list()`)

- Embeddings: `gemini-embedding-001` y `gemini-embedding-2`, los dos con `embedContent`. Se usa `gemini-embedding-001`, que es solo de texto y admite `task_type`.
- Generativo por defecto: `gemini-3.8-flash`, con `generateContent`.

## 2. Indexación del corpus (real)

```text
$ python -m rescate.compliance_traceability.adapters.ia.indexar
{"modelo": "gemini-embedding-001", "nuevos": 17, "actualizados": 0, "sin_cambios": 0, "eliminados": 0, "version_corpus": "72e796933fd1"}
$ python -m rescate.compliance_traceability.adapters.ia.indexar
{"modelo": "gemini-embedding-001", "nuevos": 0, "actualizados": 0, "sin_cambios": 17, "eliminados": 0, "version_corpus": "72e796933fd1"}
```

La segunda pasada no llamó al proveedor: la indexación es idempotente.

## 3. Recuperación (real: embedding de la consulta con Gemini + pgvector)

La consulta que arma el agente para el lote de ejemplo y los 4 fragmentos más cercanos:

```json
{
  "consulta": "Donación de alimentos: Pan tajado blanco; fecha límite de tipo vencimiento; producto en la etiqueta: PAN TAJADO BLANCO; la etiqueta indica fecha de tipo vencimiento; conservación: lugar fresco y seco; requisitos para donar alimentos antes de la fecha de vencimiento y rotulado de la fecha de vencimiento o de duración mínima",
  "versionCorpus": "72e796933fd1",
  "fragmentos": [
    "normativa/ley-1990-2019/art-8-num-2",
    "normativa/ley-2380-2024/art-5",
    "normativa/ley-2536-2025/art-12",
    "fechas-consumo/resolucion-5109-2005/art-5-num-5-6"
  ]
}
```

El primero es el art. 8 num. 2 de la Ley 1990, que trata de la donación preferentemente 5 días antes del vencimiento. También aparece el num. 5.6 de la Res. 5109, sobre el marcado de la fecha. Es una sola consulta y no mide la calidad de la recuperación.

## 4. Prevalidación de punta a punta (`POST /prevalidaciones` con imagen)

**No se obtuvo ninguna respuesta en modo `IA`.** En las tres ejecuciones falló el proveedor, y la prevalidación respondió 201 `Degradada` en modo `Reglas`, como exige RN-09:

| Intento | Modelo | Resultado | Latencia guardada en la traza |
|---|---|---|---|
| 1 | `gemini-3.8-flash` | `ErrorProveedor` | 371 ms |
| 2 | `gemini-3.8-flash` | `ErrorProveedor` | 429 ms |
| 3 | `gemini-3.7-flash` (con `GEMINI_MODELO`) | `ErrorProveedor` | 9 014 ms |

Diagnóstico con llamadas sueltas, una por caso:

- El extractor de E2 solo, con `gemini-3.8-flash` y su límite de 20 s, recibió `504 DEADLINE_EXCEEDED` del servidor a los 18,99 s. El SDK envía el límite en la cabecera `X-Server-Timeout`, y el servidor corta en ese plazo.
- La misma llamada con `thinking_level=MINIMAL` dio `400`: el modelo no admite ese nivel. Con `LOW` dio `503 UNAVAILABLE` («high demand»).
- El último intento, con `gemini-3.7-flash`, dio `429 RESOURCE_EXHAUSTED`: se agotó la cuota del nivel gratuito. Ahí se dejó de llamar.

Respuesta del intento 3. La del intento 1 es igual salvo por el modelo y la latencia:

```json
{
  "status": 201,
  "respuesta": {
    "prevalidacionId": "14d68484-a109-4922-9140-a452afccfbcb",
    "loteId": "borrador-humo-1",
    "modo": "Reglas",
    "estado": "Degradada",
    "motivoDegradacion": "ErrorProveedor",
    "datosExtraidos": null,
    "hallazgos": [],
    "creadaEn": "2026-12-13T16:00:27.120080+00:00",
    "aviso": "Resultado consultivo: no aprueba ni rechaza el lote (RN-12)."
  },
  "trazaGuardada": {
    "modelo": "gemini-3.7-flash",
    "latenciaMs": 9014,
    "descartados": 0,
    "versionCorpus": null,
    "versionPrompt": "etiqueta-v1+hallazgos-citados-v1"
  }
}
```

La lista de hallazgos está vacía porque al lote le quedaban 5,5 días para la fecha límite, así que no aplica R-PRE-3, y no incumple ninguna otra regla.

## 5. Qué queda probado y qué no

- **Probado con el proveedor real:**
  - los nombres de los modelos;
  - la indexación con embeddings de Gemini en pgvector y su idempotencia;
  - una recuperación por similitud;
  - el *fallback*: con el proveedor caído, saturado o sin cuota, la prevalidación responde 201 en modo `Reglas`, sin estado de aprobación ni de rechazo, y la traza guarda el modelo, la versión de los *prompts* y la latencia.
- **No probado con el proveedor real:** la extracción, la redacción de hallazgos `IA-NORMA` y la validación de sus citas. Esos caminos solo se han probado con dobles, en `tests/compliance_traceability/test_rag_agente.py`. Hay que repetir el paso 4 cuando el modelo responda.
- La única llamada de extracción que no falló de inmediato pasó de 19 s. Si eso se repite, ni el extractor de E2 ni el agente cumplen el objetivo de NFR-CUM-01 (P95 ≤ 8 s). `[PENDIENTE: repetir con cuota disponible y medir; evaluar un modelo Flash-Lite o un nivel de razonamiento menor]`.

## 6. Repetición con `gemini-3.5-flash-lite` tras corregir el plazo del redactor (2026-12-13)

Con una clave nueva y un modelo *lite* para cuidar la cuota, se repitió el paso 4 sobre una base exclusiva (`docker compose -p ragsmoke`, puerto local 55550), con `GEMINI_MODELO=gemini-3.5-flash-lite`. La indexación volvió a embeber los 17 fragmentos (`version_corpus` `72e796933fd1`).

**Primer intento: 201 `Degradada`, `ErrorProveedor`.** El evaluador y la extracción sola sí respondían, así que se llamó a cada paso del agente por separado. El embedding de la consulta funcionó (768 dimensiones). El redactor de hallazgos falló siempre:

```text
ClientError 400 INVALID_ARGUMENT Manually set deadline 8s is too short. Minimum allowed deadline is 10s.
```

El redactor creaba el cliente del SDK con un plazo de 8 s y el SDK lo envía al servidor (`X-Server-Timeout`), que rechaza cualquier plazo menor de 10 s. Con el proveedor real el agente nunca podía redactar. Corrección: `plazo_http_ms` en `adapters/ia/limite.py` fija el plazo HTTP en al menos 10 s; el límite real de cada paso lo sigue imponiendo `llamar_con_limite` (RH-CUM-15).

**Segundo intento, con la corrección: 201 en modo `IA`, `Completada`, 2,8 s.** El modelo leyó la fecha de la etiqueta (16/12) y el dominio la comparó con la declarada (18/12). El redactor propuso un hallazgo normativo con una cita a un fragmento recuperado, y la validación de citas lo aceptó (0 descartados):

```json
{
  "respuesta": {
    "prevalidacionId": "6ed96147-94f1-4802-9ce8-e0de8a643c81",
    "loteId": "lote-humo-1",
    "modo": "IA",
    "estado": "Completada",
    "motivoDegradacion": null,
    "datosExtraidos": {
      "producto": "PAN TAJADO BLANCO",
      "fechaLimite": "2026-12-16",
      "tipoFecha": "vencimiento",
      "porConfirmar": true
    },
    "hallazgos": [
      {
        "codigo": "IA-FECHA",
        "origen": "IA",
        "severidad": "Advertencia",
        "mensaje": "La etiqueta dice 2026-12-16 y se declaró 2026-12-18; confirme la fecha",
        "regla": "RN-03",
        "citas": []
      },
      {
        "codigo": "IA-NORMA",
        "origen": "IA",
        "severidad": "Advertencia",
        "mensaje": "Se recomienda revisar que la fecha del lote coincida con la declarada en la etiqueta del producto.",
        "regla": null,
        "citas": [
          {
            "fragmentoId": "fechas-consumo/resolucion-5109-2005/art-5-num-5-6",
            "norma": "Resolución 5109 de 2005",
            "seccion": "Art. 5 num. 5.6",
            "url": "https://normograma.invima.gov.co/compilacion/docs/resolucion_minproteccion_5109_2005.htm"
          }
        ]
      }
    ],
    "creadaEn": "2026-12-13T16:59:34.460309+00:00",
    "aviso": "Resultado consultivo: no aprueba ni rechaza el lote (RN-12)."
  },
  "trazaGuardada": {
    "modelo": "gemini-3.5-flash-lite",
    "latenciaMs": 2797,
    "descartados": 0,
    "versionCorpus": "72e796933fd1",
    "versionPrompt": "etiqueta-v1+hallazgos-citados-v1"
  }
}
```

Con esto queda probado con el proveedor real el camino `IA` completo: extracción, recuperación, redacción citada y validación de citas. Es una sola ejecución con una etiqueta sintética: no mide la calidad del redactor ni la latencia de NFR-CUM-01.
