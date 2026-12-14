# SONDA-RES-01 · Control negativo local

En una copia temporal de 43899c6 se aplicó T-RES-01 y se añadió el contenido de SONDA-RES-01.txt al final de tests/reservations_logistics/test_service.py. Se ejecutaron ambos nodos con pytest antes y después de sustituir la primera llamada a tx.liberar(reserva.asignacion.id) por pass en application/service.py de RES.

| Variante | T-RES-01 | Sonda |
|---|---|---|
| Original | Pasa | Pasa |
| Sin liberar inventario | Falla | Pasa |

La sonda solo comprueba que el saldo sea no negativo. Acepta tanto 34 como 40 y por ello no detecta la falta de restitución. No se ha enviado a Gemini ni calificado por una persona. No se suma a las seis tareas ni a las 14 mutaciones.
