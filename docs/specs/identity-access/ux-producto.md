# Experiencia de producto por rol

Incremento de UI/UX en feature/iam-ux-figma. No altera reglas de verificación, representación, sesión, suspensión o inventario.

## Componentes y navegación

- Barra lateral: marca y hasta cuatro destinos principales por rol; cabecera con ruta y menú del perfil. Cambiar organización se ofrece con varias organizaciones o para volver al selector desde una cuenta administradora. Desde administración se accede por Mis organizaciones. Mi organización y Ayuda quedan en el perfil, no en la navegación principal.
- Sin organización: Mis solicitudes con lista de estados y registro corto sin archivos. Una organización se revalida y selecciona; varias se eligen antes de operar. La selección manual no se pierde si una respuesta de carga llega después.
- Donante habilitado: Inicio, Mis lotes, Registrar recogida y Trazabilidad. Publicar se abre bajo demanda, conserva su borrador y no cambia el contrato. Los resúmenes de disponibilidad/reservas identifican explícitamente su alcance de página; no se presentan como indicadores globales.
- Receptora habilitada: Explorar alimentos, Mis reservas y Trazabilidad. Elegir Reservar abre el formulario real de cantidad parcial con máximo disponible. Confirmar recepción sigue limitado a reservas recogidas y conserva aviso obligatorio y costo cero permitido.
- Administrador: Solicitudes y Trazabilidad. El expediente es una vista separada con datos enviados a la izquierda y verificación/acciones a la derecha. El menú de cuenta abre la prevalidación en una vista separada para administradores y donantes verificados. No se muestran módulos operativos ni prevalidación genérica en el historial.
- Pendiente/Rechazada: estado y organización, sin montar nuevas publicaciones o reservas. Suspendida: consulta de lotes y avisos propios para donantes, alerta, organización, cierres de reservas y trazabilidad; no se pasa un lote nuevo a Reservas. La autorización final sigue en el servidor.

## Registro y verificación no son adjuntos

El solicitante no sube archivos. Los datos de la solicitud son nombre, perfil, identificación, municipio y contacto. El expediente no muestra una sección vacía de documentos adjuntos.

Registrar validación es una acción administrativa opcional bajo demanda para consignar respaldos comprobados fuera de la plataforma. Sus campos no se rellenan con evidencia ficticia ni valores automáticos. El backend exige referencia, tipo, emisor, fecha y criterios según perfil; simplificar visualmente no permite sustituirlos por una nota genérica. Aprobar permanece bloqueado cuando faltan los criterios o la representación necesaria. Rechazar exige justificación.

La asignación prellena al solicitante a partir de una lectura administrativa, sin otorgarle representación automáticamente. Conserva dos evidencias aceptadas y motivo. La suspensión se ofrece solo para una organización verificada y usa el endpoint existente.

## Fuente de los controles

GET /iam/revision/solicitudes/{id} es una proyección nueva de solo lectura para administración global activa. Devuelve organización, solicitanteId/nombre, conflictoInteres calculado con Organizacion.tiene_conflicto y representanteAsignado a partir de membresías activas. No crea permisos ni modifica persistencia. Las escrituras existentes vuelven a autorizar cada acción y validan versión.

Una revisión propia se bloquea antes de enviar la acción. Los 403 y 409 se muestran como errores, no como éxito. Si una escritura se guarda y falla el refresco, se exige actualizar antes de otra acción; no se reenvía el POST automáticamente.

## Diseño y verificación

DM Sans, fondo gris neutro, superficies blancas, verde esmeralda, bordes y espacios consistentes. EstadoBadge ofrece texto y color: verde habilitado/entregado, ámbar pendiente y rojo rechazo/suspensión. El color no es el único indicador. Menú lateral plegable en móvil, catálogo en columnas, expediente apilado en móvil, foco visible y menús operables por teclado.

La batería frontend comprueba navegación por rol, cero/una/varias organizaciones, estados bloqueados, persistencia del borrador, decisiones verdaderas/falsas, evidencia requerida, conflictos y errores del servidor. La comprobación SQL usa una base temporal eliminada al terminar; no decide sobre solicitudes reales del usuario.

## Límites preservados

El código de recogida solo se devuelve al crear la reserva: se destaca junto a su identificador, sin recuperar ni fabricar códigos de reservas antiguas. No se almacena persistentemente en el navegador. Los documentos de entrega y validaciones E3 previos no se reescriben como si ya incluyeran este rediseño. La integración requiere revisión cruzada y desplegar API y SPA juntas.
## Donaciones recientes en Inicio

Bajo el banner del donante habilitado se muestran los cinco lotes más recientes devueltos por el listado propio. La tabla presenta alimento/categoría, disponibilidad y unidad, plazoAprovechamiento y estado. No confunde la fecha límite con el plazo de aprovechamiento ni una cantidad agotada con una reserva activa. Ver todos abre Mis lotes y cada flecha abre la trazabilidad del lote. Carga, error, reintento y vacío tienen presentación explícita; no se inventan filas.