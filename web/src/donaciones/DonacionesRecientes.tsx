import { useEffect, useState } from "react";
import type { components } from "./contrato";
import { categorias } from "./categorias";

type Lote = components["schemas"]["LotePropio"];
const fecha = new Intl.DateTimeFormat("es-CO", { timeZone: "America/Bogota", day: "numeric", month: "short" });
function estado(lote: Lote) {
  if (lote.estado === "Borrador") return ["Borrador", "neutro"];
  if (!lote.vigente) return ["Vencida", "peligro"];
  const disponible = Number(lote.disponible) > 0, reservada = Number(lote.comprometida) > 0;
  if (disponible && reservada) return ["Parcialmente reservada", "pendiente"];
  if (!disponible && reservada) return ["Reservada", "azul"];
  return disponible ? ["Disponible", "exito"] : ["Agotada", "neutro"];
}
export function DonacionesRecientes({ token, organizacion, alVerTodos, alVerLote }: {
  token: string; organizacion: string; alVerTodos: () => void; alVerLote: (id: string) => void;
}) {
  const [lotes, mostrar] = useState<Lote[]>();
  const [error, fallar] = useState("");
  const [revision, actualizar] = useState(0);
  useEffect(() => {
    const intento = new AbortController(); mostrar(undefined); fallar("");
    void fetch("/api/lotes/propios?pagina=1&tamanoPagina=5", {
      headers: { Authorization: "Bearer " + token, "X-Organizacion-Id": organizacion }, signal: intento.signal, cache: "no-store",
    }).then(async respuesta => {
      if (respuesta.status === 401) window.dispatchEvent(new Event("iam:sesion-vencida"));
      if (!respuesta.ok) throw new Error("No pudimos cargar tus donaciones recientes. Puedes intentarlo de nuevo.");
      const datos: components["schemas"]["PaginaLotesPropios"] = await respuesta.json();
      if (!Array.isArray(datos.lotes)) throw new Error("No pudimos leer el listado de donaciones.");
      if (!intento.signal.aborted) mostrar(datos.lotes);
    }).catch(e => { if (!intento.signal.aborted) fallar(e instanceof Error ? e.message : "No se pudieron cargar las donaciones."); });
    return () => intento.abort();
  }, [token, organizacion, revision]);
  return <section className="inicio-donaciones" aria-labelledby="titulo-donaciones-recientes">
    <div className="inicio-donaciones-cabecera"><div><h2 id="titulo-donaciones-recientes">Donaciones recientes</h2><p>Consulta la disponibilidad y el estado de tus lotes.</p></div><button type="button" className="secundario" onClick={alVerTodos}>Ver todos <span aria-hidden="true">→</span></button></div>
    {error ? <div className="inicio-donaciones-vacio"><p role="alert">{error}</p><button className="secundario" onClick={() => actualizar(n => n + 1)}>Reintentar</button></div>
      : !lotes ? <p className="inicio-donaciones-vacio" role="status">Cargando tus donaciones…</p>
      : !lotes.length ? <div className="inicio-donaciones-vacio"><p>Todavía no tienes donaciones. Tus lotes aparecerán aquí cuando los registres.</p><button onClick={alVerTodos}>Ir a mis lotes</button></div>
      : <div className="inicio-donaciones-scroll"><table><caption className="solo-lectores">Últimos cinco lotes de tu organización</caption><thead><tr><th scope="col">Alimento</th><th scope="col">Disponible</th><th scope="col">Aprovechar hasta</th><th scope="col">Estado</th><th scope="col"><span className="solo-lectores">Detalle</span></th></tr></thead><tbody>{lotes.map(lote => {
        const [texto, tono] = estado(lote);
        const plazo = Date.parse(lote.plazoAprovechamiento);
        return <tr key={lote.loteId}><td><div className="inicio-alimento"><span className={`inicio-alimento-icono categoria-${lote.categoria}`} aria-hidden="true"><svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">{lote.categoria === "CAT-04" ? <path d="M12 8c-8-6-12 8-5 12 2 1 3-1 5-1s3 2 5 1c7-4 3-18-5-12m0 0c0-4 3-6 5-6" /> : <path d="M6 9c-5-6 17-6 12 0v11H6zm3 1 2 3m2-4 2 3" />}</svg></span><div><strong>{lote.alimento}</strong><small>{categorias[lote.categoria] || lote.categoria}</small></div></div></td><td><strong>{lote.disponible}</strong> <span>{lote.unidad}</span></td><td>{Number.isFinite(plazo) ? <time dateTime={lote.plazoAprovechamiento} title={new Date(plazo).toLocaleString("es-CO", {timeZone: "America/Bogota"})}>{fecha.format(new Date(plazo))}</time> : "Sin plazo registrado"}</td><td><span className={`estado-badge estado-${tono}`}>{texto}</span></td><td><button type="button" className="inicio-lote-detalle" aria-label={`Ver trazabilidad de ${lote.alimento}`} onClick={() => alVerLote(lote.loteId)}><span aria-hidden="true">›</span></button></td></tr>;
      })}</tbody></table></div>}
  </section>;
}
