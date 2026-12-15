## Aporte de Jose (RES)

**Balance.** Entre E1 y E3 pasamos de definir las reglas de Reservas a comprobarlas con pruebas de integración y de carga. Con IAM acordamos que una recogida autorizada antes de la suspensión puede finalizar. La distinción clave fue precisar en qué momento se verifica la autorización.

**Limitaciones.**
- José y Gemini aprobaron las seis tareas RES y coincidieron en 16 de 18 notas. Al faltar rechazos, el kappa del veredicto quedó indefinido. En una sonda aparte, José aprobó y Gemini rechazó una prueba que aceptaba tanto 34 como 40 unidades cuando correspondían 40. Al omitir la devolución, la prueba siguió pasando.
- Las 12.000 solicitudes de carga de RES permiten evaluar latencia en el entorno ensayado. El piloto de disponibilidad registró 69 éxitos y un fallo. Falta observar un mes calendario para evaluar la meta mensual.

**Lecciones.**
- Las pruebas detectaron 13 de 14 cambios deliberados. En T-RES-06, dos cantidades equivalentes seguían generando la misma huella, aunque esta había cambiado frente a la versión anterior. Para comprobar compatibilidad conviene conservar una solicitud histórica y su huella esperada.
- Para verificar la devolución de inventario hay que comprobar el saldo exacto tras cancelar y repetir la operación para descartar una segunda devolución.

[Evidencia y condiciones de las pruebas](e3-seccion-3-borrador.md)
