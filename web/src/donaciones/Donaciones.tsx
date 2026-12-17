import React, {useEffect, useState, useRef} from "react";
import type {components} from "./contrato";
import {prevalidar, type Solicitud as SolicitudCum, type Prevalidacion as ResultadoCum} from "../cumplimiento/api";
import {ResultadoPrevalidacion} from "../cumplimiento/Prevalidacion";
import "./donaciones.css";
import {EstadoBadge} from "../iam/EstadoBadge";

type S = components["schemas"];
type Sesion = { organizacion: string; token: string; perfil: "DONANTE"|"RECEPTORA" };
type LoteElegido = {id:string; alimento:string; disponible:string; unidad:string};
type Props = {
  sesion: Sesion;
  alSeleccionarLote?: (lote: LoteElegido) => void;
  revisionCatalogo?: number;
  abrirPublicacion?: number;
  alVerExpediente?: (id:string) => void;
};

const municipios = ["Funza","Mosquera","Madrid"] as const;
const unidades = ["unidad","kg","litro","paquete"] as const;
const categorias: Record<string,string> = {
  "CAT-01":"Panadería seca (sin rellenos refrigerados)",
  "CAT-02":"Granos, cereales, harinas y pastas secas",
  "CAT-03":"Enlatados y conservas cerradas",
  "CAT-04":"Frutas y hortalizas frescas a temperatura ambiente",
  "CAT-05":"Snacks y confitería empacados",
  "CAT-06":"Bebidas y lácteos UHT cerrados",
};
const tiposFecha = [
  {valor:"vencimiento", texto:"Fecha de vencimiento"},
  {valor:"duracionMinima", texto:"Duración mínima"},
  {valor:"estimada", texto:"Fecha estimada"},
] as const;
const motivosTexto: Record<string,string> = {
  fecha_limite_vencida:"La fecha límite ya pasó.",
  categoria_no_admitida:"La categoría no está admitida (CAT-01 a CAT-06).",
  plazo_posterior_a_fecha_limite:"El plazo de aprovechamiento termina después de la fecha límite.",
  plazo_vencido:"El plazo de aprovechamiento ya venció.",
  ventana_invalida:"La ventana de recogida no es válida.",
  unidad_no_admitida:"La unidad no está admitida.",
  cantidad_invalida:"La cantidad debe ser mayor que cero.",
  declaracion_requerida:"Falta declarar la aptitud para consumo humano.",
};
const mensajes: Record<number,string> = {
  401:"Inicia sesión de nuevo.",403:"Tu organización no tiene permiso para esta operación.",
  409:"La clave de idempotencia ya se usó con otro cuerpo. Actualiza e intenta de nuevo.",
  422:"Revisa los datos: alguno no cumple el formato esperado.",
  503:"Servicio temporalmente no disponible. Reintenta con los mismos datos."
};
const fecha = new Intl.DateTimeFormat("es-CO",{timeZone:"America/Bogota",dateStyle:"medium",timeStyle:"short"});
const soloFecha = new Intl.DateTimeFormat("es-CO",{timeZone:"UTC",dateStyle:"medium"});

export function Donaciones(props:Props){
  const {organizacion,perfil}=props.sesion;
  return <Panel key={organizacion+":"+perfil} {...props}/>;
}

function Panel({sesion,alSeleccionarLote,revisionCatalogo,abrirPublicacion,alVerExpediente}:Props){
  const donante = sesion.perfil==="DONANTE";
  const headers={Authorization:"Bearer "+sesion.token,"X-Organizacion-Id":sesion.organizacion};
  return <section className="don-panel">
    <h2>{donante?"Mis lotes":"Explorar alimentos"}</h2>
    {donante?<PanelDonante headers={headers} sesion={sesion} abrirPublicacion={abrirPublicacion} alVerExpediente={alVerExpediente}/>:<PanelReceptora headers={headers} alSeleccionarLote={alSeleccionarLote} revisionCatalogo={revisionCatalogo}/>}
  </section>;
}

function PanelDonante({headers,sesion,abrirPublicacion,alVerExpediente}:{headers:Record<string,string>; sesion:Sesion; abrirPublicacion?:number; alVerExpediente?:(id:string)=>void}){
  const [publicando,mostrarFormulario]=useState(false);
  useEffect(()=>{if(abrirPublicacion)mostrarFormulario(true)},[abrirPublicacion]);
  const [filas,fijarFilas]=useState<string[]>([crypto.randomUUID()]);
  const [resultado,mostrarResultado]=useState<S["ResultadoPublicacion"]>();
  const [errorPublicar,fallarPublicar]=useState("");
  const [ocupado,bloquear]=useState(false);
  const intento=useRef<{cuerpo:string; clave:string}>();

  const [prevalidando,marcarPrevalidando]=useState<Record<string,boolean>>({});
  const [errorPrevalidar,fallarPrevalidar]=useState<Record<string,string>>({});
  const [prevalidaciones,fijarPrevalidaciones]=useState<Record<string,ResultadoCum>>({});

  const [pagina,paginar]=useState(1);
  const [revision,actualizar]=useState(0);
  const [lotes,mostrarLotes]=useState<S["PaginaLotesPropios"]>();
  const [errorLotes,fallarLotes]=useState("");

  const [avisos,mostrarAvisos]=useState<S["PaginaAvisos"]>();
  const [errorAvisos,fallarAvisos]=useState("");

  useEffect(()=>{
    const controlador=new AbortController();
    mostrarLotes(undefined); fallarLotes("");
    const q=new URLSearchParams({pagina:String(pagina),tamanoPagina:"10"});
    fetch("/api/lotes/propios?"+q,{headers,signal:controlador.signal,cache:"no-store"})
      .then(async r=>{
        if(!r.ok)throw Error(mensajes[r.status]||"No se pudieron consultar tus lotes.");
        const d:S["PaginaLotesPropios"]=await r.json();
        if(controlador.signal.aborted)return;
        if(!d.lotes.length && pagina>1)paginar(1);
        else mostrarLotes(d);
      }).catch(e=>{if(!controlador.signal.aborted)fallarLotes(e.message)});
    return ()=>controlador.abort();
  },[pagina,revision,headers.Authorization,headers["X-Organizacion-Id"]]);

  useEffect(()=>{
    const controlador=new AbortController();
    fetch("/api/avisos?pagina=1&tamanoPagina=10",{headers,signal:controlador.signal,cache:"no-store"})
      .then(async r=>{
        if(!r.ok)throw Error(mensajes[r.status]||"No se pudieron consultar los avisos.");
        const d:S["PaginaAvisos"]=await r.json();
        if(!controlador.signal.aborted)mostrarAvisos(d);
      }).catch(e=>{if(!controlador.signal.aborted)fallarAvisos(e.message)});
    return ()=>controlador.abort();
  },[revision,headers.Authorization,headers["X-Organizacion-Id"]]);

  async function prevalidarLote(id:string,form:HTMLFormElement){
    if(prevalidando[id])return;
    const campos=new FormData(form);
    const valor=(k:string)=>String(campos.get(k+"__"+id)??"").trim();
    marcarPrevalidando(p=>({...p,[id]:true}));
    fallarPrevalidar(p=>({...p,[id]:""}));
    try{
      const solicitud:SolicitudCum={
        categoria:valor("categoria"), descripcion:valor("alimento"), cantidad:valor("cantidad"),
        unidad:valor("unidad"), fechaLimite:valor("fechaLimite"), tipoFecha:valor("tipoFecha") as SolicitudCum["tipoFecha"],
        ...(valor("conservacion")&&{conservacion:valor("conservacion")}),
      };
      const dato=await prevalidar({token:sesion.token,organizacion:sesion.organizacion,perfil:sesion.perfil},solicitud);
      fijarPrevalidaciones(p=>({...p,[id]:dato}));
    }catch(e){fallarPrevalidar(p=>({...p,[id]:(e as Error).message}))}
    finally{marcarPrevalidando(p=>({...p,[id]:false}))}
  }

  async function publicar(e:React.FormEvent<HTMLFormElement>){
    e.preventDefault();
    if(ocupado)return;
    const form=e.currentTarget;
    const campos=new FormData(form);
    const valor=(k:string)=>String(campos.get(k)??"").trim();
    const aIso=(v:string)=>v?new Date(v).toISOString():"";
    const cuerpo:S["PublicarDonacion"]={
      puntoRecogida:{direccion:valor("direccion"), municipio:valor("municipio") as S["PuntoRecogida"]["municipio"]},
      lotes:filas.map(id=>({
        alimento:valor("alimento__"+id),
        categoria:valor("categoria__"+id),
        cantidad:valor("cantidad__"+id),
        unidad:valor("unidad__"+id),
        pesoUnitarioKg:valor("pesoUnitarioKg__"+id),
        fechaLimite:valor("fechaLimite__"+id),
        tipoFecha:valor("tipoFecha__"+id) as S["LoteNuevo"]["tipoFecha"],
        plazoAprovechamiento:aIso(valor("plazoAprovechamiento__"+id)),
        ventanaRecogida:{inicio:aIso(valor("ventanaInicio__"+id)), fin:aIso(valor("ventanaFin__"+id))},
        conservacion:valor("conservacion__"+id),
        declaracionAptitud:campos.get("declaracionAptitud__"+id)==="on",
      })),
    };
    const texto=JSON.stringify(cuerpo);
    if(intento.current?.cuerpo!==texto)intento.current={cuerpo:texto,clave:crypto.randomUUID()};
    bloquear(true); fallarPublicar("");
    try{
      const res=await fetch("/api/donaciones",{method:"POST",headers:{...headers,"Content-Type":"application/json","Idempotency-Key":intento.current.clave},body:texto});
      if(!res.ok){fallarPublicar(mensajes[res.status]||"No se pudo confirmar el resultado. Reintenta con los mismos datos."); return;}
      const d:S["ResultadoPublicacion"]=await res.json();
      intento.current=undefined;
      mostrarResultado(d);
      fijarFilas([crypto.randomUUID()]);
      form.reset();
      actualizar(n=>n+1);
    }catch{fallarPublicar("No se pudo confirmar el resultado. Reintenta con los mismos datos.")}
    finally{bloquear(false)}
  }

  return <>
    <div className="producto-acciones"><button type="button" onClick={()=>mostrarFormulario(!publicando)}>{publicando?"Volver a mis lotes":"+ Publicar donación"}</button></div>
    <form hidden={!publicando} className="don-publicacion" onSubmit={publicar} autoComplete="off">
      <h3>Publicar donación</h3>
      <label>Dirección del punto de recogida<input required name="direccion"/></label>
      <label>Municipio<select required name="municipio" defaultValue="">
        <option value="" disabled>Elige un municipio</option>
        {municipios.map(m=><option key={m}>{m}</option>)}
      </select></label>
      {filas.map((id,i)=><fieldset key={id}>
        <legend>Lote {i+1}</legend>
        <label>Alimento<input required name={"alimento__"+id}/></label>
        <label>Categoría<select required name={"categoria__"+id} defaultValue=""><option value="" disabled>Elige una categoría</option>{Object.entries(categorias).map(([codigo,nombre])=><option key={codigo} value={codigo}>{nombre}</option>)}</select></label>
        <label>Cantidad<input required name={"cantidad__"+id} type="number" min="0" step="any"/></label>
        <label>Unidad<select required name={"unidad__"+id} defaultValue="">
          <option value="" disabled>Elige una unidad</option>
          {unidades.map(u=><option key={u}>{u}</option>)}
        </select></label>
        <label>Peso unitario (kg)<input required name={"pesoUnitarioKg__"+id} type="number" min="0" step="any"/></label>
        <label>Fecha límite<input required name={"fechaLimite__"+id} type="date"/></label>
        <label>Tipo de fecha<select required name={"tipoFecha__"+id} defaultValue="">
          <option value="" disabled>Elige un tipo</option>
          {tiposFecha.map(t=><option key={t.valor} value={t.valor}>{t.texto}</option>)}
        </select></label>
        <label>Plazo de aprovechamiento<input required name={"plazoAprovechamiento__"+id} type="datetime-local"/></label>
        <label>Ventana de recogida — inicio<input required name={"ventanaInicio__"+id} type="datetime-local"/></label>
        <label>Ventana de recogida — fin<input required name={"ventanaFin__"+id} type="datetime-local"/></label>
        <label>Condiciones de conservación<input required name={"conservacion__"+id}/></label>
        <label><input type="checkbox" name={"declaracionAptitud__"+id}/> Declaro la aptitud para consumo humano</label>
        <button type="button" disabled={prevalidando[id]} onClick={e=>prevalidarLote(id,e.currentTarget.form!)}>
          {prevalidando[id]?"Prevalidando…":"Prevalidar este lote"}
        </button>
        {errorPrevalidar[id]&&<p role="alert">{errorPrevalidar[id]}</p>}
        {prevalidaciones[id]&&<ResultadoPrevalidacion resultado={prevalidaciones[id]}/>}
        {filas.length>1&&<button type="button" onClick={()=>fijarFilas(filas.filter(f=>f!==id))}>Quitar este lote</button>}
      </fieldset>)}
      <button type="button" onClick={()=>fijarFilas([...filas,crypto.randomUUID()])}>+ Agregar otro lote</button>
      <button disabled={ocupado}>{ocupado?"Publicando…":"Publicar donación"}</button>
    </form>
    {errorPublicar&&<p role="alert">{errorPublicar}</p>}
    {resultado&&<aside>
      <strong>Donación {resultado.donacionId}</strong>
      {resultado.lotes.map(l=><div key={l.loteId} className={l.estado==="Publicado"?"lote-ok":"lote-borrador"} role={l.estado==="Publicado"?"status":"alert"}>
        Lote {l.loteId} · <strong>{l.estado==="Publicado"?"Publicado":"Borrador — revisa los motivos"}</strong>{l.alertaVencimiento&&" · con alerta de vencimiento"}
        {l.motivos.length>0&&<ul>{l.motivos.map(m=><li key={m}>{motivosTexto[m]||m}</li>)}</ul>}
      </div>)}
    </aside>}

    <div hidden={publicando} className="don-listado"><h3>Mis lotes</h3>
    <nav aria-label="Actualizar lotes"><button onClick={()=>actualizar(n=>n+1)}>Actualizar</button></nav>
    {errorLotes?<p role="alert">{errorLotes}</p>:!lotes?<p>Cargando tus lotes…</p>:<>
    {!lotes.total&&<p>Todavía no has publicado lotes. Publica tu primera donación para compartir excedentes.</p>}
    {!!lotes.total&&<div className="producto-metricas"><div><strong>{lotes.total}</strong><span>Lotes registrados</span></div><div><strong>{lotes.lotes.filter(l=>Number(l.disponible)>0).length}</strong><span>Con disponibilidad en esta página</span></div><div><strong>{lotes.lotes.filter(l=>Number(l.comprometida)>0).length}</strong><span>Con reservas en esta página</span></div></div>}
    {lotes.lotes.map(l=><article key={l.loteId}>
      <strong>{l.alimento} · <EstadoBadge estado={l.estado}/></strong>
      <div>Total {l.cantidadTotal} {l.unidad} · Disponible {l.disponible} · Comprometida {l.comprometida}</div>
      <div>Entregada {l.entregada} · Faltante {l.faltante} · No aprovechada {l.noAprovechada}</div>
      <div>Fecha límite {soloFecha.format(new Date(l.fechaLimite))} ({l.vigente?"vigente":"vencida"})</div>
      {alVerExpediente&&<button className="secundario" onClick={()=>alVerExpediente(l.loteId)} aria-label={`Ver trazabilidad de ${l.alimento}`}>Ver trazabilidad</button>}
      {l.motivos.length>0&&<ul>{l.motivos.map(m=><li key={m}>{motivosTexto[m]||m}</li>)}</ul>}
    </article>)}
    {lotes.total>10&&<nav aria-label="Paginación"><button disabled={pagina===1} onClick={()=>paginar(pagina-1)}>Anterior</button>
      Página {pagina} de {Math.ceil(lotes.total/10)}
      <button disabled={pagina*10>=lotes.total} onClick={()=>paginar(pagina+1)}>Siguiente</button></nav>}
    </>}

    <details className="producto-detalles"><summary>Avisos de vencimiento</summary>
    {errorAvisos?<p role="alert">{errorAvisos}</p>:!avisos?<p>Cargando avisos…</p>:
    !avisos.total?<p>No tienes avisos.</p>:avisos.avisos.map(a=><article key={a.avisoId}>
      <strong>{a.tipo==="alertaVencimiento"?"Alerta de vencimiento":"Recordatorio final"}</strong>
      <div>Lote {a.loteId} · Disponible {a.disponible} · Fecha límite {soloFecha.format(new Date(a.fechaLimite))}</div>
      <div>Generado el {fecha.format(new Date(a.creadoEn))} (Colombia)</div>
    </article>)}</details></div>
  </>;
}

function PanelReceptora({headers,alSeleccionarLote,revisionCatalogo}:{headers:Record<string,string>; alSeleccionarLote?: (l:LoteElegido)=>void; revisionCatalogo?: number}){
  const [pagina,paginar]=useState(1);
  const [municipio,fijarMunicipio]=useState("");
  const [categoria,fijarCategoria]=useState("");
  const [disponibleMinimo,fijarDisponibleMinimo]=useState("");
  const [revision,actualizar]=useState(0);
  const [catalogo,mostrarCatalogo]=useState<S["PaginaCatalogo"]>();
  const [error,fallar]=useState("");

  useEffect(()=>{
    const controlador=new AbortController();
    mostrarCatalogo(undefined); fallar("");
    const q=new URLSearchParams({pagina:String(pagina),tamanoPagina:"10"});
    if(municipio)q.set("municipio",municipio);
    if(categoria)q.set("categoria",categoria);
    if(disponibleMinimo)q.set("disponibleMinimo",disponibleMinimo);
    fetch("/api/lotes?"+q,{headers,signal:controlador.signal,cache:"no-store"})
      .then(async r=>{
        if(!r.ok)throw Error(mensajes[r.status]||"No se pudo consultar el catálogo.");
        const d:S["PaginaCatalogo"]=await r.json();
        if(controlador.signal.aborted)return;
        if(!d.lotes.length && pagina>1)paginar(1);
        else mostrarCatalogo(d);
      }).catch(e=>{if(!controlador.signal.aborted)fallar(e.message)});
    return ()=>controlador.abort();
  },[pagina,municipio,categoria,disponibleMinimo,revision,revisionCatalogo,headers.Authorization,headers["X-Organizacion-Id"]]);

  return <>
    <nav aria-label="Filtros del catálogo">
      <label>Municipio<select value={municipio} onChange={e=>{fijarMunicipio(e.target.value);paginar(1)}}>
        <option value="">Todos</option>{municipios.map(m=><option key={m}>{m}</option>)}
      </select></label>
      <label>Categoría<select value={categoria} onChange={e=>{fijarCategoria(e.target.value);paginar(1)}}><option value="">Todas las categorías</option>{Object.entries(categorias).map(([codigo,nombre])=><option key={codigo} value={codigo}>{nombre}</option>)}</select></label>
      <label>Disponible mínimo<input value={disponibleMinimo} onChange={e=>{fijarDisponibleMinimo(e.target.value);paginar(1)}} type="number" min="0" step="any"/></label>
      <button onClick={()=>actualizar(n=>n+1)}>Actualizar</button>
    </nav>
    {error?<p role="alert">{error}</p>:!catalogo?<p>Cargando catálogo…</p>:<>
    {!catalogo.total&&<p>No hay lotes disponibles para esta selección.</p>}
    <div className="catalogo-producto">{catalogo.lotes.map(l=><article key={l.loteId}>
      <strong>{l.alimento} · Disponible {l.disponible} {l.unidad}</strong>
      <div>{categorias[l.categoria] || l.categoria} · {l.municipio} · {l.direccion}</div>
      <div>Fecha límite {soloFecha.format(new Date(l.fechaLimite))} · Conservación: {l.conservacion}</div>
      {alSeleccionarLote&&<button disabled={Number(l.disponible)<=0} onClick={()=>alSeleccionarLote({id:l.loteId,alimento:l.alimento,disponible:l.disponible,unidad:l.unidad})}>Reservar</button>}
    </article>)}</div>
    {catalogo.total>10&&<nav aria-label="Paginación"><button disabled={pagina===1} onClick={()=>paginar(pagina-1)}>Anterior</button>
      Página {pagina} de {Math.ceil(catalogo.total/10)}
      <button disabled={pagina*10>=catalogo.total} onClick={()=>paginar(pagina+1)}>Siguiente</button></nav>}
    </>}
  </>;
}
