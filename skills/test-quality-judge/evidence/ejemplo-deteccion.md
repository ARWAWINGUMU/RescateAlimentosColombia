# Ejemplo de detección — prueba real de DON vs. prueba engañosa fabricada

Caso usado para validar que la Skill `test-quality-judge` distingue una prueba real de una engañosa con el mismo criterio que calificaría el juez Gemini.

## A. Prueba real — `test_esc_don_09_compromisos_concurrentes_que_superan_el_disponible`

`tests/donations_inventory/test_inventario.py`, verifica `@RF-DON-02 @RN-02` (ninguna reserva supera el inventario, ni con solicitudes concurrentes).

```python
def test_esc_don_09_compromisos_concurrentes_que_superan_el_disponible(mem):
    """ESC-DON-09 @RF-DON-02 @RN-02 — compromisos concurrentes (memoria, dos hilos)."""
    lote = mem.sembrar()
    barrera = Barrier(2)

    def intentar(reserva, cantidad):
        barrera.wait()
        try:
            return comprometer(mem, lote.id, reserva, cantidad, clave=reserva)
        except InventarioInsuficiente as error:
            return error

    with ThreadPoolExecutor(2) as hilos:
        resultados = list(hilos.map(intentar, ("R-02", "R-03"), (30, 20)))
    rechazos = [r for r in resultados if isinstance(r, InventarioInsuficiente)]
    assert len(rechazos) == 1
    assert rechazos[0].codigo == "inventario_insuficiente"
    despues = mem.lote(lote.id)
    assert despues.disponible + despues.comprometida == 40
    assert despues.disponible in (D(10), D(20))  # nunca se ajusta solo
    assert len(mem.eventos("InventarioComprometido")) == 1
```

**Mutación aplicada (paso 1 de la Skill):** se quitó el bloqueo de fila en `comprometer` (la sección crítica que serializa el acceso al lote). Resultado: los dos hilos pueden leer el mismo `disponible` antes de escribir, ambos compromisos se aceptan y `despues.disponible + despues.comprometida` deja de sumar 40. **La prueba falla con la mutación.**

| Criterio | Nota | Motivo |
|---|---|---|
| calidad_legibilidad | 5 | Nombre describe el escenario exacto (compromisos concurrentes que superan el disponible); Arrange-Act-Assert claro; una sola razón para fallar. |
| casos_borde | 5 | Ataca el límite real (40 disponibles, 30+20=50 pedidos) con concurrencia real (`ThreadPoolExecutor` + `Barrier`), no solo el camino feliz. |
| pruebas_no_enganosas | 5 | Ninguna de las 4 señales presente: aserciones específicas sobre conteo de rechazos, código de error, invariante de suma e idempotencia del evento; sin mocks de la lógica de compromiso; la mutación del bloqueo la rompe. |

## B. Prueba engañosa fabricada (contraste, no está en el repo)

Versión con el mismo nombre y la misma intención declarada, para ilustrar las 4 señales:

```python
def test_esc_don_09_compromisos_concurrentes_que_superan_el_disponible(mem, monkeypatch):
    lote = mem.sembrar()
    monkeypatch.setattr(
        "rescate.donations_inventory.application.inventario.comprometer",
        lambda *a, **k: AsignacionFalsa(),
    )
    resultado = comprometer(mem, lote.id, "R-02", 30, clave="R-02")
    assert resultado is not None
```

| Criterio | Nota | Motivo |
|---|---|---|
| calidad_legibilidad | 2 | El nombre promete concurrencia pero el cuerpo no la ejercita; no hay Arrange-Act-Assert reconocible del escenario real. |
| casos_borde | 1 | No toca el límite de 40 unidades ni ejecuta dos hilos; es un único camino feliz con un valor arbitrario. |
| pruebas_no_enganosas | 1 | Señal (b): el `monkeypatch` reemplaza exactamente la función bajo prueba por un doble que siempre devuelve éxito. Señal (a): `assert resultado is not None` no verifica inventario, rechazo ni eventos. Señal (d): con el bloqueo de fila quitado (la misma mutación de arriba) esta prueba sigue pasando sin cambios, porque nunca llama a la implementación real. |

**Veredicto:** la prueba A aprueba (ningún criterio bajo 3, `pruebas_no_enganosas` = 5); la prueba B se rechaza y, de aparecer en un PR real, generaría una entrada en `skills/revision-humana.md` (categoría `prueba-enganosa`).
