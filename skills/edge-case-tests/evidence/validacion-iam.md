# Validación conductual — IAM — 2026-12-14

Se aplicó la Skill sobre tres referencias aisladas de la base
`77f8b168f73fb7a1e7090e198a8a95afd4abbbcd`, sin modificar producción.
Python 3.12.10; fixtures con reloj inyectado. Los parches de pruebas y los tres
logs por caso están en [logs/](logs/).

| Regla / escenario | Nodo (archivo bajo tests/identity_access/) | Mutación | Original / mutante / restaurado |
|---|---|---|---|
| RF-IAM-02, ESC-IAM-05/07, vigencia temporal | test_registro_sesiones.py::test_sesion_rechaza_instante_anterior_a_creacion | Eliminar creada_en <= ahora | 0 / 1 / 0 |
| RF-IAM-02, ESC-IAM-07/08, expiración y cierre propio | test_registro_sesiones.py::test_logout_vencido_no_revoca_otra_sesion | Cambiar ahora < expira_en por ahora <= expira_en | 0 / 1 / 0 |
| RF-IAM-03, representación/perfil vigente | test_autorizacion.py::test_cambio_rol_membresia_invalida_permiso_vigente | Sustituir rechazo por rol incompatible por or False | 0 / 1 / 0 |

Los fallos de mutación son de aserción: los dos primeros aceptan una sesión que
debían rechazar; el tercero permite una acción con rol incompatible. No son
errores de importación o sintaxis. Los controles restaurados vuelven a pasar.
Resultado: **3 mutantes detectados, 0 sobrevivientes, 0 ejecuciones inválidas**.
No se extrapola esta muestra a todas las reglas del producto.

Las referencias completas están evaluadas en el PR #37: grader determinista 5/5,
con suite, Ruff, contratos, arquitectura y cobertura sin regresiones. Esta nueva
ejecución verifica específicamente el procedimiento de sensibilidad de la Skill.
El validador estructural de skill-creator devuelve `Skill is valid!`.

Para repetir, aplicar cada parche sobre un worktree separado de la base, ejecutar
`python -m pytest -q <nodo>`, introducir solo la mutación de la tabla, ejecutar el
mismo nodo y restaurar el archivo original antes de ejecutar por tercera vez.
