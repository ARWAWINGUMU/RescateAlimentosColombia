import { useEffect, useState, type FormEvent } from "react";
import { pedir, type Esquemas } from "./api";

const estados = [["Pendiente", "Pendientes"], ["Verificada", "Aprobadas"], ["Rechazada", "Rechazadas"], ["Suspendida", "Suspendidas"], ["", "Todas"]] as const;
export function BandejaRevision({ token, alAbrir, bloqueada = false }: { token: string; alAbrir: (id: string) => void; bloqueada?: boolean }) {
  const [filtros, filtrar] = useState({ pagina: 0, busqueda: "", estado: "Pendiente", orden: "recientes" });
  const [revision, actualizar] = useState(0);
  const [lista, mostrar] = useState<Esquemas["SolicitudRevisionRespuesta"][]>([]);
  const [total, contar] = useState(0);
  const [ocupada, bloquear] = useState(true);
  const [error, fallar] = useState("");
  const [seleccionada, seleccionar] = useState("");
  useEffect(() => {
    const intento = new AbortController(); bloquear(true); fallar(""); mostrar([]); contar(0); seleccionar("");
    const consulta = new URLSearchParams({ pagina: String(filtros.pagina), orden: filtros.orden });
    if (filtros.busqueda) consulta.set("busqueda", filtros.busqueda);
    if (filtros.estado) consulta.set("estado", filtros.estado);
    void pedir<Esquemas["BandejaRevisionRespuesta"]>(`/iam/revision/solicitudes?${consulta}`, { token, signal: intento.signal })
      .then(respuesta => {
        if (!Array.isArray(respuesta.organizaciones) || !Number.isInteger(respuesta.total)) throw new Error("La bandeja no devolvió un listado válido.");
        if (!intento.signal.aborted) { mostrar(respuesta.organizaciones); contar(respuesta.total); }
      })
      .catch(error => { if (!intento.signal.aborted) fallar(error instanceof Error ? error.message : "No se pudo cargar la bandeja."); })
      .finally(() => { if (!intento.signal.aborted) bloquear(false); });
    return () => intento.abort();
  }, [token, filtros, revision]);
  function buscar(e: FormEvent<HTMLFormElement>) { e.preventDefault(); const busqueda = String(new FormData(e.currentTarget).get("busqueda") ?? "").trim(); filtrar(f => ({ ...f, pagina: 0, busqueda })); }
  function abrir(id: string) { seleccionar(id); alAbrir(id); }
  const indice = lista.findIndex(s => s.id === seleccionada);
  return <section className="bandeja-revision" aria-label="Bandeja administrativa">
    <div className="mis-organizaciones-cabecera"><div><h3>Solicitudes de organizaciones</h3><p>Busca una organización o filtra las solicitudes que necesitas revisar.</p></div><button className="secundario" disabled={ocupada || bloqueada} onClick={() => actualizar(n => n + 1)}>Actualizar bandeja</button></div>
    <div className="revision-filtros" role="group" aria-label="Filtrar por estado">{estados.map(([valor, titulo]) => <button type="button" className="secundario" key={valor} aria-pressed={filtros.estado === valor} disabled={bloqueada} onClick={() => filtrar(f => ({ ...f, pagina: 0, estado: valor }))}>{titulo}</button>)}</div>
    <form className="revision-busqueda" onSubmit={buscar}><label>Buscar organización<input name="busqueda" type="search" maxLength={255} placeholder="Escribe el nombre" /></label><button disabled={bloqueada}>Buscar</button><label>Ordenar por fecha<select value={filtros.orden} onChange={e => filtrar(f => ({ ...f, pagina: 0, orden: e.target.value }))}><option value="recientes">Más recientes primero</option><option value="antiguas">Más antiguas primero</option></select></label></form>
    {ocupada && <p role="status">Cargando solicitudes…</p>}
    {error && <p role="alert" className="error">{error}</p>}
    {!ocupada && !error && <p role="status">{total} {total === 1 ? "solicitud encontrada" : "solicitudes encontradas"}{filtros.busqueda && ` para «${filtros.busqueda}»`}</p>}
    {!ocupada && !error && !lista.length && <p>No hay solicitudes que coincidan con estos filtros. Prueba otro nombre o selecciona Todas.</p>}
    {!!lista.length && <div className="revision-tabla-contenedor"><table className="revision-tabla"><caption className="solo-lectores">Resultados de la búsqueda de solicitudes</caption><thead><tr><th scope="col">Organización</th><th scope="col">Participación</th><th scope="col">Fecha de solicitud</th><th scope="col">Estado</th><th scope="col">Revisión</th></tr></thead><tbody>{lista.map(s => <tr key={s.id} data-seleccionada={seleccionada === s.id}><td><strong>{s.nombre}</strong></td><td>{s.perfil === "DONANTE" ? "Donante" : "Receptora"}</td><td>{s.fechaSolicitud ? <time dateTime={s.fechaSolicitud}>{new Date(s.fechaSolicitud).toLocaleString("es-CO", { dateStyle: "medium", timeStyle: "short" })}</time> : "Sin fecha registrada"}</td><td><span className="espacio-estado" data-estado={s.estado}>{s.estado === "Verificada" ? "Aprobada" : s.estado}</span></td><td><button disabled={ocupada || bloqueada} onClick={() => abrir(s.id)} aria-label={`Revisar ${s.nombre}`}>Revisar</button></td></tr>)}</tbody></table></div>}
    <div className="revision-paginacion"><button className="secundario" disabled={filtros.pagina === 0 || ocupada || bloqueada} onClick={() => filtrar(f => ({ ...f, pagina: f.pagina - 1 }))}>Página anterior</button><span>Página {filtros.pagina + 1} de {Math.max(1, Math.ceil(total / 50))}</span><button className="secundario" disabled={(filtros.pagina + 1) * 50 >= total || ocupada || bloqueada} onClick={() => filtrar(f => ({ ...f, pagina: f.pagina + 1 }))}>Página siguiente</button></div>
    {indice >= 0 && <div className="acciones" aria-label="Recorrer expedientes de esta página"><button className="secundario" disabled={indice === 0 || bloqueada} onClick={() => abrir(lista[indice - 1].id)}>Solicitud anterior</button><span>{indice + 1} de {lista.length} en esta página</span><button className="secundario" disabled={indice === lista.length - 1 || bloqueada} onClick={() => abrir(lista[indice + 1].id)}>Siguiente solicitud</button></div>}
  </section>;
}