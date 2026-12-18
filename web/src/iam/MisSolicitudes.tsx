import { useEffect, useRef, useState } from "react";
import { consultarMiSolicitud, listarMisSolicitudes, type SolicitudDetalle, type SolicitudResumen } from "./api";
import { Identificador } from "./Identificador";
import { EstadoBadge } from "./EstadoBadge";

export function MisSolicitudes({ token, alRegistrar, mostrarRegistro = true }: { token: string; alRegistrar: () => void; mostrarRegistro?: boolean }) {
  const [solicitudes, mostrar] = useState<SolicitudResumen[]>();
  const [detalle, abrir] = useState<SolicitudDetalle>();
  const [error, fallar] = useState("");
  const [ocupado, bloquear] = useState(true);
  const [cargandoDetalle, cargarDetalle] = useState(false);
  const [revision, actualizar] = useState(0);
  const peticionDetalle = useRef<AbortController>();
  useEffect(() => {
    const intento = new AbortController();
    bloquear(true); fallar(""); abrir(undefined);
    void listarMisSolicitudes(token, intento.signal).then(lista => {
      if (!intento.signal.aborted) mostrar(lista.solicitudes);
    }).catch(error => { if (!intento.signal.aborted) fallar(error instanceof Error ? error.message : "No se pudieron cargar tus solicitudes."); })
      .finally(() => { if (!intento.signal.aborted) bloquear(false); });
    return () => { intento.abort(); peticionDetalle.current?.abort(); };
  }, [token, revision]);

  async function ver(id: string) {
    if (ocupado || cargandoDetalle) return;
    const intento = new AbortController(); peticionDetalle.current = intento;
    cargarDetalle(true); fallar("");
    try {
      const solicitud = await consultarMiSolicitud(id, token, intento.signal);
      if (!intento.signal.aborted) abrir(solicitud);
    } catch (error) { if (!intento.signal.aborted) fallar(error instanceof Error ? error.message : "No se pudo abrir la solicitud."); }
    finally { if (!intento.signal.aborted) cargarDetalle(false); }
  }

  return <section className="mis-organizaciones" aria-labelledby="titulo-mis-solicitudes">
    <div className="mis-organizaciones-cabecera"><div><h2 id="titulo-mis-solicitudes">Mis solicitudes</h2><p className="muted">Consulta las solicitudes que creaste y su estado actual. No necesitas escribir ningún código.</p></div>
      <div className="producto-acciones">{mostrarRegistro && <button type="button" onClick={alRegistrar}>Registrar organización</button>}<button type="button" className="secundario" disabled={ocupado || cargandoDetalle} onClick={() => actualizar(n => n + 1)}>Actualizar solicitudes</button></div></div>
    {!detalle && <p className="producto-banner">Para operar necesitas una organización habilitada y una representación asignada. Consulta aquí el estado de tu solicitud.</p>}
    {(ocupado || cargandoDetalle) && <p role="status">{cargandoDetalle ? "Abriendo los detalles…" : "Cargando tus solicitudes…"}</p>}
    {error && <p role="alert" className="error">{error}</p>}
    {!detalle && solicitudes?.length === 0 && !error && !ocupado && <div className="tarjeta organizaciones-vacio"><h3>Aún no has enviado solicitudes</h3><p>Cuando registres una organización, su solicitud aparecerá aquí para que puedas seguir la revisión.</p><button onClick={alRegistrar}>Registrar mi organización</button></div>}
    {!detalle && !!solicitudes?.length && <div className="solicitudes-lista">{solicitudes.map(solicitud => <article className="solicitud-fila" key={solicitud.id}>
      <span className="organizacion-participacion">{solicitud.perfil === "DONANTE" ? "Donante" : "Organización receptora"}</span><h3>{solicitud.nombre}</h3>
      <EstadoBadge estado={solicitud.estado} />
      <button type="button" disabled={ocupado || cargandoDetalle} aria-label={`Ver detalles de ${solicitud.nombre}`} onClick={() => void ver(solicitud.id)}>Ver detalles <span aria-hidden="true">→</span></button>
    </article>)}</div>}
    {detalle && <article className="tarjeta solicitud-detalle"><button type="button" className="secundario" onClick={() => abrir(undefined)}>← Volver a mis solicitudes</button>
      <h3>{detalle.nombre}</h3><EstadoBadge estado={detalle.estado} />
      <dl className="organizacion-datos"><div><dt>Participación</dt><dd>{detalle.perfil === "DONANTE" ? "Donante" : "Organización receptora"}</dd></div><div><dt>Municipio</dt><dd>{detalle.municipio}</dd></div><div><dt>Identificación</dt><dd>{detalle.identificacionTipo} {detalle.identificacionValor}</dd></div><div><dt>Contacto</dt><dd>{detalle.contacto}</dd></div></dl>
      <h4>Última decisión de revisión</h4><p>{detalle.motivoDecision || "Todavía no hay una decisión registrada."}</p>
      <p className="ayuda-campo">Este seguimiento es de solo lectura. Una solicitud verificada no asigna representación automáticamente; tus accesos operativos se muestran en Mis organizaciones.</p>
      <details className="organizacion-codigo"><summary>Compartir la solicitud con quien realiza la revisión</summary><Identificador etiqueta="Código para revisión" valor={detalle.id} /></details>
    </article>}
  </section>;
}
