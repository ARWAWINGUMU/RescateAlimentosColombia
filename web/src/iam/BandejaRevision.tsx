import { useEffect, useState } from "react";
import { pedir, type Esquemas } from "./api";

export function BandejaRevision({ token, alAbrir, bloqueada = false }: { token: string; alAbrir: (id: string) => void; bloqueada?: boolean }) {
  const [pagina, cambiarPagina] = useState(0);
  const [revision, actualizar] = useState(0);
  const [lista, mostrar] = useState<Esquemas["OrganizacionPropiaRespuesta"][]>([]);
  const [ocupada, bloquear] = useState(true);
  const [error, fallar] = useState("");
  useEffect(() => {
    const intento = new AbortController(); bloquear(true); fallar(""); mostrar([]);
    void pedir<Esquemas["OrganizacionesPropiasRespuesta"]>(`/iam/revision/solicitudes?pagina=${pagina}`, { token, signal: intento.signal })
      .then(respuesta => { if (!Array.isArray(respuesta.organizaciones)) throw new Error("La bandeja no devolvió un listado válido."); if (!intento.signal.aborted) mostrar(respuesta.organizaciones); })
      .catch(error => { if (!intento.signal.aborted) fallar(error instanceof Error ? error.message : "No se pudo cargar la bandeja."); })
      .finally(() => { if (!intento.signal.aborted) bloquear(false); });
    return () => intento.abort();
  }, [token, pagina, revision]);
  return <section className="mis-organizaciones" aria-label="Bandeja administrativa">
    <div className="mis-organizaciones-cabecera"><div><h3>Solicitudes de organizaciones</h3><p>Revisa las pendientes o consulta las decisiones anteriores. Abre una tarjeta para gestionar su expediente.</p></div><button className="secundario" disabled={ocupada || bloqueada} onClick={() => actualizar(n => n + 1)}>Actualizar bandeja</button></div>
    {ocupada && <p role="status">Cargando solicitudes…</p>}
    {error && <p role="alert" className="error">{error}</p>}
    {!ocupada && !error && !lista.length && <p>No hay solicitudes en esta página.</p>}
    <div className="organizaciones-tarjetas">{lista.map(solicitud => <article className="tarjeta" key={solicitud.id}><h4>{solicitud.nombre}</h4><p>{solicitud.perfil === "DONANTE" ? "Donante" : "Organización receptora"}</p><span className="espacio-estado" data-estado={solicitud.estado}>{solicitud.estado}</span><button disabled={ocupada || bloqueada} onClick={() => alAbrir(solicitud.id)} aria-label={`Revisar ${solicitud.nombre}`}>Abrir expediente</button></article>)}</div>
    <div className="acciones"><button className="secundario" disabled={pagina === 0 || ocupada || bloqueada} onClick={() => cambiarPagina(p => p - 1)}>Anterior</button><span>Página {pagina + 1}</span><button className="secundario" disabled={lista.length < 50 || ocupada || bloqueada} onClick={() => cambiarPagina(p => p + 1)}>Siguiente</button></div>
  </section>;
}
