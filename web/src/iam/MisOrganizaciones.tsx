import { useEffect, useRef, useState } from "react";
import { consultarOrganizacion, listarMisOrganizaciones, type Organizacion, type OrganizacionPropia } from "./api";

export function MisOrganizaciones({ token, alElegir, alRegistrar, alCargar, seleccionarUnica = true, activa = true }: {
  token: string; alElegir: (org: Organizacion) => void; alRegistrar: () => void; alCargar?: (cantidad: number) => void; seleccionarUnica?: boolean; activa?: boolean;
}) {
  const [organizaciones, mostrar] = useState<OrganizacionPropia[]>();
  const [error, fallar] = useState("");
  const [ocupado, bloquear] = useState(true);
  const [revision, actualizar] = useState(0);
  const peticion = useRef<AbortController>();
  const automaticaIntentada = useRef(false);
  const recibir = useRef(alElegir);
  const notificar = useRef(alCargar); notificar.current = alCargar;
  recibir.current = alElegir;
  const automatica = useRef(seleccionarUnica); automatica.current = seleccionarUnica;
  const visible = useRef(activa); visible.current = activa;
  useEffect(() => {
    const intento = new AbortController(); peticion.current = intento;
    bloquear(true); fallar("");
    void listarMisOrganizaciones(token, intento.signal).then(async lista => {
      if (intento.signal.aborted) return;
      mostrar(lista.organizaciones);
      notificar.current?.(lista.organizaciones.length);
      if (lista.organizaciones.length === 1 && automatica.current && visible.current && !automaticaIntentada.current) {
        automaticaIntentada.current = true;
        const org = await consultarOrganizacion(lista.organizaciones[0].id, token, intento.signal);
        if (!intento.signal.aborted && visible.current) recibir.current(org);
      }
    }).catch(error => { if (!intento.signal.aborted) fallar(error instanceof Error ? error.message : "No se pudieron cargar tus organizaciones."); })
      .finally(() => { if (!intento.signal.aborted) bloquear(false); });
    return () => { intento.abort(); peticion.current?.abort(); };
  }, [token, revision]);

  async function entrar(id: string) {
    if (ocupado) return;
    const intento = new AbortController(); peticion.current = intento;
    bloquear(true); fallar("");
    try {
      const org = await consultarOrganizacion(id, token, intento.signal);
      if (!intento.signal.aborted && visible.current) recibir.current(org);
    } catch (error) { if (!intento.signal.aborted) fallar(error instanceof Error ? error.message : "No se pudo confirmar tu acceso."); }
    finally { if (!intento.signal.aborted) bloquear(false); }
  }

  return <section className="mis-organizaciones" aria-labelledby="titulo-mis-organizaciones">
    <div className="mis-organizaciones-cabecera"><div><h2 id="titulo-mis-organizaciones">Mis organizaciones</h2><p className="muted">Elige con cuál vas a trabajar. Solo aparecen aquellas que tienes autorización activa para representar.</p></div>
      <button type="button" className="secundario" disabled={ocupado} onClick={() => actualizar(n => n + 1)}>Actualizar organizaciones</button></div>
    {ocupado && <p role="status">{organizaciones ? "Comprobando tu acceso…" : "Cargando tus organizaciones…"}</p>}
    {error && <p role="alert" className="error">{error} Puedes actualizar la lista o volver a elegir una organización.</p>}
    {organizaciones?.length === 0 && !error && !ocupado && <div className="tarjeta organizaciones-vacio"><h3>Aún no tienes organizaciones asignadas</h3><p>Puedes solicitar el registro de una nueva. Si ya existe, pide a su administrador que te asigne como representante; conocer el código no concede acceso.</p><button type="button" onClick={alRegistrar}>Registrar mi organización</button></div>}
    {!!organizaciones?.length && <div className="organizaciones-tarjetas">{organizaciones.map(org => <article key={org.id} className="tarjeta">
      <span className="organizacion-participacion">{org.perfil === "DONANTE" ? "Donante" : "Organización receptora"}</span><h3>{org.nombre}</h3>
      <span className="espacio-estado" data-estado={org.estado}>{org.estado}</span>
      {org.estado !== "Verificada" && <p className="ayuda-campo">Puedes consultar su estado. Las nuevas operaciones requieren verificación.</p>}
      <button type="button" disabled={ocupado} aria-label={`Entrar a ${org.nombre}`} onClick={() => void entrar(org.id)}>Entrar a esta organización <span aria-hidden="true">→</span></button>
    </article>)}</div>}
  </section>;
}
