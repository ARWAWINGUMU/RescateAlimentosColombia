import { useState } from "react";

/** Solo identificadores públicos: nunca tokens, claves ni códigos de recogida. */
export function Identificador({ etiqueta, valor }: { etiqueta: string; valor: string }) {
  const [mensaje, informar] = useState("");
  async function copiar() {
    try {
      await navigator.clipboard.writeText(valor);
      informar("Identificador copiado.");
    } catch {
      informar("No se pudo copiar automáticamente. Selecciona el identificador y cópialo manualmente.");
    }
  }
  return <div className="identificador">
    <strong>{etiqueta}</strong>
    <div className="identificador-fila"><code>{valor}</code>
      <button type="button" className="secundario" aria-label={`Copiar ${etiqueta.toLowerCase()}`} onClick={copiar}>Copiar ID</button>
    </div>
    <small role="status">{mensaje}</small>
  </div>;
}
