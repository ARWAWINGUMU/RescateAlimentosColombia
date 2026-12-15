# PL-IAM-36 — Seguimientos de revisión y amenazas consolidadas

2026-12-14 · Yeiner · Codex (modelo específico no verificado).

Solicitud: atender el mensaje de David con PR #43 y pendientes propios #37/#38.
Se leen las revisiones completas. #43 se revisa, valida con 32 pruebas web/build,
aprueba y fusiona; corrige FileReader y actualiza las instrucciones comunes a E3.

Sobre #37: evaluador humano ya estaba corregido. Se conserva el historial Gemini,
se aclara el escape literal NFC en T-IAM-04 y se vuelve a evaluar solo esa tarea
con mismo modelo/rúbrica, resultado 5/5/5. Se normalizan metadatos tarea_sha256 al
escape ASCII compartido con RES, guardando las huellas anteriores. Se añade un
verificador reproducible sin red; dataset 0 errores/0 avisos y calibración intacta.
No se modifican notas humanas ni parches de referencia.

Sobre #38: se reemplaza la cita ambigua de #36 por aceptación escrita de Jose en
e3-seccion-6-res.md y la prueba test_solape. Se alinean dominio, requisitos, plan
y propuesta Spec Kit; se preserva el retiro DON como asunto independiente y no
se afirma serialización global. No se repite ni se atribuye una corrida PostgreSQL.

Se consolida modelo-amenazas.md a partir de los cuatro vectores y reportes,
distinguendo controles E2, remediaciones reales, parametrización y riesgos residuales.
Las cifras de la corrida integrada #43 se atribuyen a su autor/CI.

Validaciones: nueve pruebas de calibración pasan. El primer intento local tuvo
seis errores de permisos temporales del sandbox; la ejecución autorizada pasa.
Ruff y formato del verificador correctos. No se publica .env ni secretos.
