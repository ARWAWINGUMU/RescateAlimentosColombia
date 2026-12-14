# Guía para la calificación humana IAM

Yeiner completa esta evaluación después de leer los parches, sin copiar las notas
de Gemini. No es aprobación del PR: mide la calidad de las pruebas generadas.

Para cada tarea asigna tres enteros de 1 a 5:

1. **Legibilidad:** nombre claro, preparación/acción/aserción y comportamiento
   comprensible.
2. **Casos borde:** cubre el límite que exige la tarea, no solo el camino feliz.
3. **Pruebas no engañosas:** aserciones concretas, sin sustituir la regla por un
   mock; el fallo de sensibilidad realmente detecta la regla rota.

| Tarea | Qué revisar | Evidencia |
|---|---|---|
| T-IAM-01 | Sesión rechazada un microsegundo antes de creación, aceptada en creación y sin cambios de estado | [Parche](../../../evals/reports/artefactos-iam/T-IAM-01.patch) |
| T-IAM-02 | Logout de sesión vencida no revoca la otra sesión vigente ni altera fechas | [Parche](../../../evals/reports/artefactos-iam/T-IAM-02.patch) |
| T-IAM-03 | Cambiar solo el rol de membresía impide seguir publicando; conserva versión y no emite eventos | [Parche](../../../evals/reports/artefactos-iam/T-IAM-03.patch) |
| T-IAM-04 | NFC, 255/256 caracteres, blancos y controles; entradas inválidas sin usuarios o sesiones adicionales | [Parche](../../../evals/reports/artefactos-iam/T-IAM-04.patch) |
| T-IAM-05 | Regex compilada preserva normalización y errores del correo; incluye válidos e inválidos | [Parche](../../../evals/reports/artefactos-iam/T-IAM-05.patch) |

Las rutas de evidencia desde este documento son relativas a la raíz mediante
`../../../`. Los tres logs por tarea están junto al parche: aceptación,
sensibilidad y restaurada. Comprobarlos cuando se valore el tercer criterio.

Responde, por ejemplo, con este formato (sin valores sugeridos):

```text
T-IAM-01: legibilidad / borde / no engañosa — motivo
T-IAM-02: legibilidad / borde / no engañosa — motivo
T-IAM-03: legibilidad / borde / no engañosa — motivo
T-IAM-04: legibilidad / borde / no engañosa — motivo
T-IAM-05: legibilidad / borde / no engañosa — motivo
```

Con tus notas se completa [la plantilla](../../../evals/reports/revision-iam-humana.json)
y se ejecuta calibracion con humano y juez. Cada nota queda vinculada a la huella
del parche. Si cambia el parche, la evaluación debe revisarse de nuevo.
