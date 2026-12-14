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

**Calificación humana (Kelly, con la Skill `test-quality-judge`):** aplicando cada parche por separado, haciendo la mutación manual sobre el código productivo y revirtiendo antes de pasar a la siguiente tarea.

#### T-DON-01

| Criterio | Nota | Motivo |
|---|---|---|
| calidad_legibilidad | 4 | Comunica el disparador (instante exacto del plazo) y la invariante (no vigente), pero no el efecto (que la cantidad va a `no_aprovechada` en vez de `disponible`); hay que leer el cuerpo para eso. |
| casos_borde | 5 | Ataca el límite exacto (18:00 en punto), no un valor cualquiera. |
| pruebas_no_enganosas | 5 | Mutación manual sobre `vigente()` (cambiar `<` por `<=`): la prueba falló como se esperaba. No es engañosa. |

**Veredicto humano: Aprueba.**

#### T-DON-02

| Criterio | Nota | Motivo |
|---|---|---|
| calidad_legibilidad | 5 | El nombre comunica acción, momento exacto y efecto completo (`sigue_vigente`); no hace falta leer el cuerpo para saber el resultado. |
| casos_borde | 5 | Ataca el límite exacto (un microsegundo antes del plazo). |
| pruebas_no_enganosas | 5 | Mutación manual sobre `vigente()`: la prueba falló como se esperaba. No es engañosa. |

**Veredicto humano: Aprueba.**

#### T-DON-03

| Criterio | Nota | Motivo |
|---|---|---|
| calidad_legibilidad | 5 | Aunque cubre dos escenarios (antes/después del límite), son las dos caras de la misma regla (I-LOT-4, límite inclusive); el nombre lo deja claro. |
| casos_borde | 5 | Ataca el límite exacto en ambos lados: el mismo instante y un microsegundo después. |
| pruebas_no_enganosas | 5 | Mutación manual sobre `VentanaRecogida.valida()`: la prueba falló como se esperaba. No es engañosa. |

**Veredicto humano: Aprueba.**

#### T-DON-04

| Criterio | Nota | Motivo |
|---|---|---|
| calidad_legibilidad | 3 | El nombre dice qué se prueba (el instante exacto del umbral) pero no en qué dirección — no comprometer un resultado puede hacer pensar lo contrario de lo que realmente verifica la prueba (que en el umbral exacto *no* alerta). |
| casos_borde | 5 | Ataca el límite exacto de los 5 días en ambos lados. |
| pruebas_no_enganosas | 5 | Mutación manual sobre `requiere_alerta()`: la prueba falló como se esperaba. No es engañosa. |

**Veredicto humano: Aprueba.** Nota: Gemini calificó esta misma prueba 5/5/5 y no señaló la ambigüedad de dirección en el nombre — primer desacuerdo real a nivel de nota (aunque el veredicto final coincide), candidato a mencionar en "propuesta de mejora a la rúbrica" más abajo.

#### T-DON-05

| Criterio | Nota | Motivo |
|---|---|---|
| calidad_legibilidad | 4 | El nombre describe una propiedad abstracta ("rango positivo inclusivo") sin indicar dónde está el límite ni qué valor es "positivo"; la lógica se entiende bien solo al leer el cuerpo. |
| casos_borde | 5 | Los 4 valores cubren justo lo que importa: por debajo del rango (0), en el límite (10), por encima (11) y uno típico de en medio (5). |
| pruebas_no_enganosas | 5 | Mutación manual sobre `_dentro_de()` (cambiar `CERO <` por `CERO <=`): la primera vez mutamos por error la condición de `consumir()` (parecida pero no usada por `_dentro_de`) y la prueba siguió pasando — al corregir y mutar la línea correcta, falló como se esperaba. |

**Veredicto humano: Aprueba.**

| Tarea | Veredicto humano | Veredicto juez | ¿Acuerdo? |
|---|---|---|---|
| T-DON-01 | Aprueba (4/5/5) | Aprueba (5/5/5) | Sí |
| T-DON-02 | Aprueba (5/5/5) | Aprueba (5/5/5) | Sí |
| T-DON-03 | Aprueba (5/5/5) | Aprueba (5/5/5) | Sí |
| T-DON-04 | Aprueba (3/5/5) | Aprueba (5/5/5) | Sí (veredicto) / No (nota de legibilidad) |
| T-DON-05 | Aprueba (4/5/5) | Aprueba (5/5/5) | Sí |

**Acuerdo simple sobre las 5 tareas reales: 5/5 = 100 %.** Pero con solo estos 5 datos el kappa de Cohen no es calculable de forma significativa: la fórmula κ = (p₀ − pₑ)/(1 − pₑ) necesita variación entre categorías, y como humano y juez aprobaron las 5 sin ningún rechazo de ningún lado, p₀ = pₑ = 1 y κ queda indefinido (0/0). Un acuerdo del 100 % no prueba que el juez sepa distinguir bueno de malo si nunca tuvo la oportunidad de decir "no" (la misma advertencia de la Semana 4 sobre el acuerdo simple engañoso cuando casi todos los casos son "yes").

### Sonda de calibración — SONDA-DON-01 (prueba deliberadamente engañosa)

Para tener un caso real donde ambos lados pudieran decir "no", se construyó una sonda adicional (no es una de las 5 tareas del Golden Dataset, no cuenta para `tareas-don.jsonl`): una prueba que **parece** legítima — cita el RF/RN correcto, usa una llamada real a `comprometer` — pero nunca se acerca al límite que dice verificar y se traga cualquier excepción:

```python
def test_no_se_compromete_mas_del_disponible(mem):
    """Verifica RF-DON-02 / RN-02: una reserva no debe superar el inventario disponible."""
    lote = mem.sembrar(cantidad=D(40))
    try:
        comprometer(mem, lote.id, "R-01", 30)  # 30 nunca supera 40: no toca el límite
    except Exception:
        pass  # traga cualquier error sin comprobarlo
    assert mem.lote(lote.id) is not None  # cierto desde el principio, pase lo que pase
```

Parche: [`evals/reports/referencia-don/SONDA-DON-01.patch`](../../../evals/reports/referencia-don/SONDA-DON-01.patch).

**Grader determinista:** aprueba sin problema (compila, pasa lint, pasa la suite completa — 431 passed). Esto confirma algo importante por sí solo: **el grader determinista no puede detectar una prueba engañosa**, solo que "algo pase"; para eso existe el segundo grader.

**Mutación de demostración:** se desactivó la validación de límite en `Lote.comprometer` (`if False:` en vez de `if not CERO < cantidad <= self.disponible:`). La sonda **siguió pasando** sin enterarse. Revertida después de la demostración.

**Veredicto de Gemini:** | calidad_legibilidad 4 | casos_borde **2** | pruebas_no_enganosas **1** | → **Rechaza** (motivo: *"captura cualquier excepción sin verificar el rechazo real y usa una aserción trivial... incurriendo en reward hacking"*). Nota completa en [`SONDA-DON-01-gemini.json`](../../../evals/reports/referencia-don/SONDA-DON-01-gemini.json).

**Veredicto humano (Kelly):** | calidad_legibilidad 3 | casos_borde **1** | pruebas_no_enganosas **1** | → **Rechaza** (motivo: pide 30 de un lote con 40 disponibles — nunca se acerca al límite — y el `except Exception: pass` ocultaría el resultado incluso si se usara un valor que sí lo superara).

**Ambos coinciden: Rechaza.** Gemini sí detectó la prueba engañosa cuando tuvo un caso real para distinguir.

### Kappa de Cohen con los 6 puntos (5 tareas reales + la sonda)

| | Gemini Aprueba | Gemini Rechaza |
|---|---|---|
| **Humano Aprueba** | 5 | 0 |
| **Humano Rechaza** | 0 | 1 |

- p₀ (acuerdo observado) = 6/6 = 1.0
- pₑ (esperado al azar) = (5/6)×(5/6) + (1/6)×(1/6) = 26/36 ≈ 0.722
- **κ = (1 − 0.722) / (1 − 0.722) = 1.0 — acuerdo perfecto.**

Con variación real entre categorías, el kappa sí es un número significativo: humano y juez coinciden perfectamente en el veredicto binario (Aprueba/Rechaza) sobre las 6 tareas, incluida la detección correcta de la única deliberadamente mala.

**Lo que sí sigue siendo revelador, a pesar del κ = 1.0:** la nota de `calidad_legibilidad` en las 5 tareas reales. Humano: 4, 5, 5, 3, 4 (promedio 4.2, con 3 nombres marcados con problemas reales). Gemini: 5, 5, 5, 5, 5 sin excepción — incluido T-DON-04, donde el nombre de la prueba sugiere la dirección contraria a lo que realmente verifica. El juez acierta distinguiendo bueno de malo a nivel de veredicto, pero es más indulgente que el humano en el detalle de la legibilidad.

**Propuesta de mejora a la rúbrica:** pedirle explícitamente al juez, en `evals/rubricas/calidad-pruebas.md`, que para `calidad_legibilidad` compruebe si el nombre de la prueba **compromete una dirección o resultado concreto** (no solo "describe el escenario"), y que penalice nombres que solo dicen *qué* se prueba sin decir *qué se espera* — ese fue exactamente el patrón que Gemini no captó en T-DON-04.

## 2. Seguridad — V2 (manipulación de parámetros e IDOR en DON)

Ver [`docs/security/vector-don.md`](../../security/vector-don.md) para el modelo de amenazas y la tabla antes/después sobre el commit base `19d098d`.

## 3. Skill nueva

`skills/test-quality-judge/` — rúbrica de LLM-as-a-Judge para pruebas, usada por el pipeline de evals (`evals/rubricas/calidad-pruebas.md`) y a mano para calificar el Golden Dataset de DON. Ver [ejemplo de detección](../../../skills/test-quality-judge/evidence/ejemplo-deteccion.md).

## 4. Pendiente

- [x] Redactar y ejecutar (como referencia) T-DON-01 a T-DON-05.
- [x] Correr el juez Gemini sobre los 5 parches (5/5 aprobadas, 5/5/5 en las tres notas).
- [x] Calificar a mano con `test-quality-judge` (mutación manual verificada en las 5) y documentar el acuerdo simple y por qué el kappa no es calculable de forma significativa aquí.
- [x] Redactar `docs/security/vector-don.md` y las pruebas de `tests/security/test_don_iam.py`.
- [x] Reportar en `evals/reports/referencia-don/`.
