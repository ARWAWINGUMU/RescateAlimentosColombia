import { useEffect, useRef, useState, type FormEvent } from "react";
import { consultarOrganizacion, type Organizacion } from "./api";

export function SeleccionarContexto({ token, alElegir, alAdministrar }: {
  token: string; alElegir: (org: Organizacion) => void; alAdministrar?: () => void;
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
    <h2>Entra al espacio de tu organización</h2>
    <p>Si ya eres representante, pega el código que te compartió la persona que administra tu organización.</p>
    {error && <p role="alert" className="error">{error}</p>}
    <form onSubmit={elegir}>
      <label>Código de tu organización<input name="organizacion" required aria-describedby="ayuda-codigo-organizacion" pattern="[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}" placeholder="Pega aquí el código de tu organización" /></label>
      <p id="ayuda-codigo-organizacion" className="ayuda-campo">Es el identificador (UUID) que se genera al registrar la organización. No es el NIT ni tu identificador de usuario. El sistema comprobará que tengas permiso para representarla.</p>
      <button disabled={ocupado}>{ocupado ? "Consultando…" : "Continuar"}</button>
    </form>
    {alAdministrar && <details className="organizacion-admin"><summary>Acceso para administradores de la plataforma</summary>
    <p className="muted">Solo para las personas encargadas de verificar organizaciones.</p>
    <button className="secundario" onClick={alAdministrar}>Abrir revisión administrativa</button>
    <p className="muted">Esta opción abre la vista; los permisos se verifican en cada operación.</p>
    </details>}
  </section>;
}
