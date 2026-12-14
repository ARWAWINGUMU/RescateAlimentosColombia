# PL-IAM-29 — V1 contra API real, antes/después

2026-12-13 COT · Yeiner · Codex (modelo específico no verificado).

Solicitud literal: «listo, sigamos trabajando», después de acordar commits separados y el avance de seguridad IAM.

Se comprueba #34: sus cuatro controles están verdes y falta revisión de Kelly. Se crea feature/iam-seguridad-e3 desde develop 471f3e2, separado de la UI. Se aplican security-auditor y python-fact-grounded-coding, leyendo rutas, servicios, JWT, esquema y CI antes de generar pruebas. No se repite como pendiente la validación de textos que José ya corrigió en #32.

Se generan siete escenarios V1 con nueve ejecuciones (JWT sub/exp/perfil parametrizado): elevación por registro, JWT alterado, cabeceras fake, logout, expediente ajeno, receptora Pendiente con membresía y sesión firmada vencida. Cuentas y solicitudes reales por HTTP. SQL solo prepara estado de fixture/fechas y verifica ausencia de reserva. La prueba de expiración valida previamente la clave y exige una sesión persistida afectada, evitando dar por buena una denegación causada por otra BD/firma.

Primera corrida local posterior: 9 pasan contra la API de humo sobre 7e05888, cuyo código IAM/shared coincide con 471f3e2. La API completa nueva de CUM no se declara ejecutada en esa imagen antigua. Se prepara antes con extracción de 19d098d y BD temporal. La tubería binaria git archive → tar en PowerShell daña el tar; se corrige a archivo y se comprueba hash. Un reporte temporal también tuvo bloqueo de escritura; se guardan reportes válidos separados en UTF-8, sin convertir errores de preparación en fallos de seguridad del producto.

Antes E2: nueve pasan. Después: nueve pasan. Los controles ya estaban mitigados; E3 agrega prueba negativa reproducible, tabla y CI, sin inventar defectos nuevos ni inspección humana. Se añade al job existente la clave JWT sintética para el caso de expiración. La calificación humana de tareas y la Skill nueva siguen como incrementos separados.
