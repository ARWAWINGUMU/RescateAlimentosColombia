export function EstadoBadge({ estado }: { estado: string }) {
  const normal = estado.toLowerCase();
  const tono = ["verificada", "publicado", "cerrada", "entregada", "aceptada"].includes(normal) ? "exito"
    : ["rechazada", "suspendida", "cancelada", "expirada"].includes(normal) ? "peligro"
    : ["pendiente", "borrador", "recogida"].includes(normal) ? "pendiente" : "neutro";
  return <span className={`estado-badge estado-${tono}`}>{estado === "Verificada" ? "Habilitada" : estado}</span>;
}
