# Evidencia de E3 — Donaciones e inventario (DON)

Responsable: **Kelly**. Complementa `requirements.md`, `scenarios.feature` y `traceability.csv` con la evidencia de verificación, evals y seguridad de la Entrega 3.

## 1. Golden Dataset — `evals/dataset/tareas-don.jsonl`

Ejecución por tarea:

```text
uv run python -m evals.pipeline --generar --base HEAD --tarea T-DON-NN --salida .venv/e3-don-NN
```

| Tarea | Tipo | Grader determinista | Juez Gemini | Calificación humana (`test-quality-judge`) |
|---|---|---|---|---|
| T-DON-01 | | | | |
| T-DON-02 | | | | |
| T-DON-03 | | | | |
| T-DON-04 | | | | |
| T-DON-05 | | | | |

### Calibración humano vs. juez

Cada tarea se califica a mano con la misma rúbrica que usa `evals/juez_gemini.py` (`evals/rubricas/calidad-pruebas.md`, aplicada con la Skill `test-quality-judge`).

- **Acuerdo simple:** (coincidencias humano/juez) / 5.
- **Kappa de Cohen:** κ = (p₀ − pₑ) / (1 − pₑ), donde p₀ es el acuerdo observado y pₑ el acuerdo esperado al azar. κ = 1 acuerdo perfecto, κ = 0 equivale al azar; κ ≥ 0.6–0.8 se considera un juez confiable.
- Si κ es bajo, registrar aquí qué ajuste se hizo a la rúbrica y por qué (p. ej. aclarar una de las 4 señales de `pruebas_no_enganosas`).

| Tarea | Veredicto humano | Veredicto juez | ¿Acuerdo? |
|---|---|---|---|
| T-DON-01 | | | |
| T-DON-02 | | | |
| T-DON-03 | | | |
| T-DON-04 | | | |
| T-DON-05 | | | |

**Acuerdo simple:** `[N/5]` · **Kappa de Cohen:** `[valor]`

## 2. Seguridad — V2 (manipulación de parámetros e IDOR en DON)

Ver [`docs/security/vector-don.md`](../../security/vector-don.md) para el modelo de amenazas y la tabla antes/después sobre el commit base `19d098d`.

## 3. Skill nueva

`skills/test-quality-judge/` — rúbrica de LLM-as-a-Judge para pruebas, usada por el pipeline de evals (`evals/rubricas/calidad-pruebas.md`) y a mano para calificar el Golden Dataset de DON. Ver [ejemplo de detección](../../../skills/test-quality-judge/evidence/ejemplo-deteccion.md).

## 4. Pendiente

- [ ] Redactar y ejecutar T-DON-01 a T-DON-05.
- [ ] Calificar a mano y calcular kappa.
- [ ] Redactar `docs/security/vector-don.md` y las pruebas de `tests/security/test_don_iam.py`.
- [ ] Reportar en `evals/reports/artefactos-don/`.
