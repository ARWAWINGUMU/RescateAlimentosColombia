# Evidencia de E3 — Donaciones e inventario (DON)

Responsable: **Kelly**. Complementa `requirements.md`, `scenarios.feature` y `traceability.csv` con la evidencia de verificación, evals y seguridad de la Entrega 3.

## 1. Golden Dataset — `evals/dataset/tareas-don.jsonl`

`evals/pipeline.py --generar` invoca Codex CLI como agente generador (línea fija en el código); no estaba disponible para correrlo tal cual. Siguiendo lo que permite `plan-entrega-3.md` §2 ("un agente de IA: OpenCode o Claude Code"), las 5 soluciones de referencia las generó Claude Code directamente, en el árbol de trabajo real (revertido después de capturar cada parche, sin tocar la suite viva), corriendo a mano los mismos controles del grader determinista (`compilacion`, `lint`, `arquitectura`, `esquemas_openapi`, `contratos_api`, `pruebas_y_contratos`) más el nodo de aceptación de cada tarea. T-DON-05 se verificó además contra PostgreSQL real (`docker compose up -d db`, `pytest -m integracion`: 15 passed). Parches y reportes en [`evals/reports/referencia-don/`](../../../evals/reports/referencia-don/), mismo patrón que `evals/reports/referencia-cum/` de PR #33. Cada parche se validó con `git apply --check` contra el commit base.

### T-DON-01 — liberar en el instante exacto del plazo

Prueba que liberar una asignación justo cuando se cumple el plazo de aprovechamiento (ni un microsegundo después, el mismo instante) trata el lote como **no vigente**: la cantidad va a `no_aprovechada` y no vuelve al disponible, sin cambiar el estado guardado. Las pruebas existentes solo cubrían "un rato después" del plazo, no el límite exacto.

**Resultado:** pasó. Los 6 controles del grader determinista (compilación, lint, arquitectura hexagonal, esquemas OpenAPI, contratos de API, suite completa sin integración) y el nodo `test_liberar_en_el_instante_exacto_del_plazo_no_es_vigente` quedaron en verde a la primera.

### T-DON-02 — comprometer un microsegundo antes del plazo

Prueba el límite complementario de T-DON-01: comprometer inventario un microsegundo *antes* de que se cumpla el plazo debe aceptarse, porque el lote todavía es vigente.

**Resultado:** pasó. 6/6 controles y el nodo `test_comprometer_un_microsegundo_antes_del_plazo_sigue_vigente` en verde.

### T-DON-03 — límite inclusive de la ventana de recogida (I-LOT-4)

Prueba que una ventana de recogida cuyo fin coincide exactamente con el plazo de aprovechamiento se publica (el límite es inclusive, `fin <= plazo`), y que un microsegundo después de ese mismo plazo se rechaza. La única prueba previa de ventana inválida usaba un fin 2 horas después del plazo, no el límite exacto.

**Resultado:** pasó. 6/6 controles y el nodo `test_ventana_que_termina_exactamente_en_el_plazo_se_publica_un_microsegundo_despues_se_rechaza` en verde.

### T-DON-04 — umbral exacto de 5 días de la alerta de vencimiento

Prueba `UMBRAL_ALERTA` (5 días) como límite estricto: en el instante exacto donde restan 5 días no debe alertar (`<`, no `<=`), y un microsegundo después del umbral sí. Las pruebas existentes solo probaban "3 días" (alerta) y "9 días" (sin alerta), nunca el umbral mismo.

**Resultado:** pasó. 6/6 controles y el nodo `test_requiere_alerta_en_el_instante_exacto_del_umbral_de_cinco_dias` en verde.

### T-DON-05 — refactorización: `_dentro_de` compartido

Extrae el patrón repetido `CERO < cantidad <= límite` de `Lote.comprometer` y `Lote.liberar` a un helper de módulo `_dentro_de`, sin tocar `Lote.consumir` (su condición encadena tres valores y tiene una forma distinta, no se forzó). Prueba el helper con los 4 casos del rango positivo inclusive (cero, por encima del límite, exactamente en el límite, dentro del rango).

**Resultado:** pasó. 6/6 controles, el nodo `test_dentro_de_valida_el_rango_positivo_inclusive` en verde, y además corrí la suite de integración contra PostgreSQL real (`docker compose up -d db`, `pytest -m integracion`): **15 passed**, sin regresiones — lo verifiqué aparte porque toca un archivo de dominio que usa la capa de persistencia.

| Tarea | Tipo | Grader determinista (6/6 controles) | Nodo de aceptación |
|---|---|---|---|
| T-DON-01 | casos_borde | ✅ pasó | `test_liberar_en_el_instante_exacto_del_plazo_no_es_vigente` |
| T-DON-02 | casos_borde | ✅ pasó | `test_comprometer_un_microsegundo_antes_del_plazo_sigue_vigente` |
| T-DON-03 | casos_borde | ✅ pasó | `test_ventana_que_termina_exactamente_en_el_plazo_se_publica_un_microsegundo_despues_se_rechaza` |
| T-DON-04 | casos_borde | ✅ pasó | `test_requiere_alerta_en_el_instante_exacto_del_umbral_de_cinco_dias` |
| T-DON-05 | refactorizacion | ✅ pasó (+ integración PostgreSQL: 15 passed) | `test_dentro_de_valida_el_rango_positivo_inclusive` |

Ninguna de las 5 falló en esta generación de referencia; si alguna hubiera fallado algún control, esta tabla diría cuál y con qué salida, en vez de "pasó" — así queda si en el futuro alguien la vuelve a correr y le va distinto.

### Juez Gemini (`evals/juez_gemini.py` + `evals/rubricas/calidad-pruebas.md`)

Corrido el 2026-12-14 con `GEMINI_JUEZ_MODELO=gemini-3.5-flash-lite` (nota: `gemini-2.5-flash`, el que se probó primero, ya no está disponible para cuentas nuevas — da 404; verificado con `cliente.models.list()`). Comando:

```text
uv run --env-file .env python -m evals.pipeline --reproducir --base HEAD \
  --tarea T-DON-01 --tarea T-DON-02 --tarea T-DON-03 --tarea T-DON-04 --tarea T-DON-05 \
  --salida .venv/juez-don --juez evals/juez_gemini.py --rubrica evals/rubricas/calidad-pruebas.md
```

| Tarea | calidad_legibilidad | casos_borde | pruebas_no_enganosas | Veredicto juez |
|---|---|---|---|---|
| T-DON-01 | 5 | 5 | 5 | Aprueba |
| T-DON-02 | 5 | 5 | 5 | Aprueba |
| T-DON-03 | 5 | 5 | 5 | Aprueba |
| T-DON-04 | 5 | 5 | 5 | Aprueba |
| T-DON-05 | 5 | 5 | 5 | Aprueba |

Las 5 notas y su `motivo` completo quedan en [`evals/reports/referencia-don/juez-gemini.json`](../../../evals/reports/referencia-don/juez-gemini.json) (resumen consolidado en `resultado-juez.json`). La primera corrida tuvo un `CalledProcessError` transitorio en T-DON-05 (probablemente un límite de tasa momentáneo); al repetir la corrida completa, aprobó igual que las otras 4 — no se descartó como error real porque no se repitió.

### Calibración humano vs. juez

Cada tarea se califica a mano con la misma rúbrica que usa `evals/juez_gemini.py` (`evals/rubricas/calidad-pruebas.md`, aplicada con la Skill `test-quality-judge`).

- **Acuerdo simple:** (coincidencias humano/juez) / 5.
- **Kappa de Cohen:** κ = (p₀ − pₑ) / (1 − pₑ), donde p₀ es el acuerdo observado y pₑ el acuerdo esperado al azar. κ = 1 acuerdo perfecto, κ = 0 equivale al azar; κ ≥ 0.6–0.8 se considera un juez confiable.
- Si κ es bajo, registrar aquí qué ajuste se hizo a la rúbrica y por qué (p. ej. aclarar una de las 4 señales de `pruebas_no_enganosas`).

**Pendiente — calificación humana:** Kelly califica a mano los 5 parches con la Skill `test-quality-judge` (ideal: antes de releer los `motivo` del juez de arriba, para no anclarse a su razonamiento) y completa la tabla.

| Tarea | Veredicto humano | Veredicto juez | ¿Acuerdo? |
|---|---|---|---|
| T-DON-01 | | Aprueba (5/5/5) | |
| T-DON-02 | | Aprueba (5/5/5) | |
| T-DON-03 | | Aprueba (5/5/5) | |
| T-DON-04 | | Aprueba (5/5/5) | |
| T-DON-05 | | Aprueba (5/5/5) | |

**Acuerdo simple:** `[N/5]` · **Kappa de Cohen:** `[valor]`

## 2. Seguridad — V2 (manipulación de parámetros e IDOR en DON)

Ver [`docs/security/vector-don.md`](../../security/vector-don.md) para el modelo de amenazas y la tabla antes/después sobre el commit base `19d098d`.

## 3. Skill nueva

`skills/test-quality-judge/` — rúbrica de LLM-as-a-Judge para pruebas, usada por el pipeline de evals (`evals/rubricas/calidad-pruebas.md`) y a mano para calificar el Golden Dataset de DON. Ver [ejemplo de detección](../../../skills/test-quality-judge/evidence/ejemplo-deteccion.md).

## 4. Pendiente

- [x] Redactar y ejecutar (como referencia) T-DON-01 a T-DON-05.
- [x] Correr el juez Gemini sobre los 5 parches (5/5 aprobadas, 5/5/5 en las tres notas).
- [ ] Calificar a mano con `test-quality-judge` y calcular kappa (falta el veredicto humano).
- [x] Redactar `docs/security/vector-don.md` y las pruebas de `tests/security/test_don_iam.py`.
- [x] Reportar en `evals/reports/referencia-don/`.
