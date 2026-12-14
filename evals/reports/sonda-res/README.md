# SONDA-RES-01 · Control negativo local

En una copia temporal de 43899c6 se aplicó T-RES-01 y se añadió el contenido de SONDA-RES-01.txt al final de tests/reservations_logistics/test_service.py. Se ejecutaron ambos nodos con pytest antes y después de sustituir la primera llamada a tx.liberar(reserva.asignacion.id) por pass en application/service.py de RES.

| Variante | T-RES-01 | Sonda |
|---|---|---|
| Original | Pasa | Pasa |
| Sin liberar inventario | Falla | Pasa |

La sonda solo comprueba que el saldo sea no negativo. Acepta tanto 34 como 40 y por ello no detecta la falta de restitución. [Gemini 3.5 Flash Lite](SONDA-RES-01-gemini.json) rechazó la prueba con 2/5 en legibilidad, 4/5 en casos de borde y 1/5 en pruebas no engañosas. Identificó que comprobar un saldo no negativo no garantiza recuperar 40. Se verificaron las huellas de la sonda y de la rúbrica de DON (2bed06e).

El veredicto humano directo fue «Apruebo», sin notas por criterio. La propuesta de puntuación de Codex no se atribuye al evaluador humano. El desacuerdo confirma que el juez detectó este defecto concreto, sin demostrar su capacidad general. La sonda no se suma a las seis tareas ni a las 14 mutaciones. El acuerdo oficial sigue siendo 6/6 con kappa indefinido.
