import { useEffect, useRef, useState, type FormEvent } from "react";
import { consultarOrganizacion, type Organizacion } from "./api";

export function SeleccionarContexto({ token, alElegir, alAdministrar }: {
  token: string; alElegir: (org: Organizacion) => void; alAdministrar: () => void;
}) {
  const [error, fallar] = useState("");
  const [ocupado, bloquear] = useState(false);
  const controlador = useRef<AbortController>();
  useEffect(() => () => controlador.current?.abort(), []);
  async function elegir(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (ocupado) return;
    const id = String(new FormData(evento.currentTarget).get("organizacion") ?? "").trim();
    const intento = new AbortController(); controlador.current = intento;
    bloquear(true); fallar("");
    try {
      const org = await consultarOrganizacion(id, token, intento.signal);
      if (!intento.signal.aborted) alElegir(org);
    } catch (e) {
      if (!intento.signal.aborted) fallar(e instanceof Error ? e.message : "No se pudo seleccionar.");
    } finally { if (!intento.signal.aborted) bloquear(false); }
  }
  return <section className="tarjeta">
    <h2>¿Con qué organización vas a trabajar?</h2>
    <p>Ingresa el identificador que te compartió tu organización. El sistema comprobará tu acceso.</p>
    {error && <p role="alert" className="error">{error}</p>}
    <form onSubmit={elegir}>
      <label>Identificador de organización<input name="organizacion" required pattern="[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}" placeholder="UUID de la organización" /></label>
      <button disabled={ocupado}>{ocupado ? "Consultando…" : "Continuar"}</button>
    </form>
    <hr />
    <p className="muted">¿Realizas la revisión administrativa de organizaciones?</p>
    <button className="secundario" onClick={alAdministrar}>Abrir revisión administrativa</button>
    <p className="muted">Esta opción abre la vista; los permisos se verifican en cada operación.</p>
  </section>;
}
