# Contrato HTTP — CUM, Entrega 2

Prefijos `/auditoria` y `/prevalidaciones`. El actor llega por el proveedor de la Fase 0 (`deps.obtener_actor`; en modo *fake*, cabeceras `X-Actor-*`). Los errores usan el cuerpo común de `shared/api.py`, con `codigo`, `mensaje` y `requestId`. El OpenAPI definitivo se exporta de la app a `docs/architecture/openapi/compliance-traceability.json`.

## GET `/auditoria/expedientes/{identificador}` — `consultarExpediente` (RF-CUM-02)

- **Quién:** administrador, que ve todo, o una organización participante, que ve solo sus registros (research R5).
- **200:**
  ```json
  {
    "identificador": "lote-demo-1",
    "integridad": {"integra": true, "primerRegistroRoto": null, "verificados": 12},
    "registros": [
      {"secuencia": 3, "idEvento": "…", "tipo": "ReservaCreada", "contexto": "RES",
       "agregadoId": "…", "actorId": "u-1", "ocurridoEn": "2026-12-06T21:00:00+00:00",
       "registradoEn": "…", "datos": {"…": "…"}, "huella": "…", "huellaAnterior": "…"}
    ]
  }
  ```
- **403 `no_participante`:** el actor no es administrador ni participa en el expediente; el intento queda auditado (ESC-CUM-03).
- **404 `expediente_no_encontrado`:** no hay registros con ese identificador (solo se informa al administrador; a los demás se responde 403, para no revelar existencia).
- **422 `datos_invalidos`:** el identificador tiene más de 128 caracteres o caracteres fuera de `[A-Za-z0-9._:-]`; no se consulta ni se asienta (E3, ESC-CUM-32).

## POST `/prevalidaciones` — `prevalidarLote` (RF-CUM-04, RF-CUM-05)

- **Quién:** perfil `DONANTE` con `autorizar(actor, PUBLICAR)` permitido.
- **Cuerpo:**
  ```json
  {
    "loteId": "borrador-17",
    "categoria": "CAT-01",
    "descripcion": "Pan tajado",
    "cantidad": "20",
    "unidad": "paquete",
    "fechaLimite": "2026-12-09",
    "tipoFecha": "duracionMinima",
    "conservacion": "lugar fresco y seco",
    "imagen": {"mime": "image/jpeg", "base64": "…"}
  }
  ```
  `loteId`, `conservacion` e `imagen` son opcionales. La imagen pesa como máximo 5 MB, en `image/jpeg`, `image/png` o `image/webp`. `cantidad` es Decimal en texto.
- **201:**
  ```json
  {
    "prevalidacionId": "…", "loteId": "borrador-17",
    "modo": "IA", "estado": "Completada", "motivoDegradacion": null,
    "datosExtraidos": {"producto": "Pan tajado", "fechaLimite": "2026-12-08",
                       "tipoFecha": "duracionMinima", "porConfirmar": true},
    "hallazgos": [
      {"codigo": "IA-FECHA", "origen": "IA", "severidad": "Advertencia",
       "mensaje": "La etiqueta dice 2026-12-08 y se declaró 2026-12-09", "regla": "RN-03",
       "citas": []},
      {"codigo": "R-PRE-3", "origen": "Regla", "severidad": "Advertencia",
       "mensaje": "Faltan menos de 5 días para la fecha límite", "regla": "RN-10",
       "citas": [{"fragmentoId": "normativa/ley-1990-2019/art-8-num-2",
                  "norma": "Ley 1990 de 2019", "seccion": "Art. 8, num. 2",
                  "url": "https://normograma.invima.gov.co/compilacion/docs/ley_1990_2019.htm"}]}
    ],
    "aviso": "Resultado consultivo: no aprueba ni rechaza el lote (RN-12)."
  }
  ```
  `citas` (E3) lista los fragmentos del corpus normativo que sustentan el hallazgo; los hallazgos `IA-NORMA` del agente siempre traen al menos una (I-PRE-3). No hay ningún campo de aprobación o rechazo (I-PRE-1). Una prevalidación `Degradada` también responde **201**, con `modo: "Reglas"`: nunca bloquea (RN-09).
- **422:** el cuerpo no cumple el esquema (campos faltantes, imagen demasiado grande o de tipo no admitido, textos con caracteres de control o por encima del tope: categoría y unidad 20, descripción 500, conservación 200; `loteId` hasta 128 con el formato del identificador; E3, ESC-CUM-33).
- **403:** el actor no es donante habilitado.

## GET `/prevalidaciones/{id}` — `consultarPrevalidacion`

- **Quién:** la organización que la pidió o un administrador. **200** con el mismo cuerpo del 201; **404** si no existe o es de otra organización; **422** si el id no tiene el formato del identificador.
