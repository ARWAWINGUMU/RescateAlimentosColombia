---
name: security-auditor
description: Audita defensivamente cambios generados con IA en RescateAlimentos. Usar al revisar código o configuración que maneje autorización por recurso, datos sensibles, persistencia o dependencias y al registrar hallazgos para la Entrega 3.
---

# Auditoría de seguridad del código generado

1. Identificar el commit base y revisar el diff. Consultar el modelo de amenazas y la especificación del contexto para localizar los datos protegidos y las operaciones afectadas.
2. Trazar cada operación desde el adaptador hasta el servicio. Verificar que la organización autorizada coincida con la titular del recurso y que las decisiones se apliquen antes de cambios persistentes. Cuando intervengan varias transacciones, registrar qué garantía de orden ofrece el diseño y qué sigue pendiente de corroborar.
3. Revisar DTO, errores, eventos y logs para comprobar que sus campos sean necesarios. Registrar ubicación y tipo de una exposición sin copiar secretos ni datos personales. Revisar el manifiesto y el lockfile si el cambio añade dependencias.
4. Para un hallazgo, proponer el cambio defensivo más acotado y el resultado observable que comprobaría el control. Reutilizar las pruebas existentes de invariantes y registrar por separado la evidencia estática, la evidencia de ejecución y las hipótesis pendientes.
5. Entregar una tabla con contexto, archivo y símbolo, control esperado, evidencia observada, impacto y acción. Incluir el commit revisado. Registrar la intervención humana en `skills/revision-humana.md` cuando exista confirmación del equipo.

Consultar [la revisión estática de RES](evidence/res-linea-base.md) como ejemplo de evidencia.
