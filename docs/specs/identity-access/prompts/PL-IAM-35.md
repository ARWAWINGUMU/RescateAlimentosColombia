# PL-IAM-35 — Mutaciones semánticas de 04 y 05

2026-12-14 · Yeiner · Codex (modelo específico no verificado).

Solicitud literal: «dale, sigamos». Se aplica edge-case-tests para resolver la
carencia observada por la revisión humana sin modificar las notas recibidas.

En copias de las referencias originales se mantienen las funciones y constantes
importables. Cuatro mutaciones: quitar NFC, permitir 256 caracteres, sustituir el
patrón compilado por .* y quitar lower() del correo. Cada nodo pasa antes, falla
por aserción con la mutación y vuelve a pasar después de restaurar bytes originales.
Resultado: 4 detectados, 0 sobrevivientes, 0 ejecuciones inválidas. Se guardan diffs,
12 logs y huellas del parche original. No cambian los parches de referencia.

No se repite Gemini, no se usa la clave y no se mejora automáticamente la nota
humana. El informe externo conserva la discrepancia y añade el seguimiento.
