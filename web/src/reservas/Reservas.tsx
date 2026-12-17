import React, {useEffect, useState, useRef} from "react";
import type {components} from "./contrato";
import "./reservas.css";
import {EstadoBadge} from "../iam/EstadoBadge";
import {Identificador} from "../iam/Identificador";

type S = components["schemas"];
type Sesion = { organizacion: string; token: string; perfil: "DONANTE"|"RECEPTORA" };
type Props = {
  sesion: Sesion;
  lote?: {id:string; alimento:string; disponible:string; unidad:string};
  aviso?: {version:string; texto:string};
  alVerExpediente?: (reservaId: string) => void;
  alCambiar?: () => void;
};
const estados = ["activa","recogida","cerrada","cancelada","expirada"] as const;
const mensajes: Record<number,string> = {
  401:"Inicia sesión de nuevo.",403:"Tu organización no tiene permiso para esta operación.",
  404:"Reserva no encontrada.",409:"La operación entra en conflicto con el estado actual. Actualiza la lista.",
  422:"Revisa los datos ingresados.",503:"Servicio temporalmente no disponible. Reintenta con los mismos datos."
};
const fecha = new Intl.DateTimeFormat("es-CO",{timeZone:"America/Bogota",dateStyle:"medium",timeStyle:"short"});

export function Reservas(props:Props){
  const {organizacion,perfil}=props.sesion;
  return <Panel key={organizacion+":"+perfil} {...props}/>;
}

function Panel({sesion,lote,aviso,alCambiar,alVerExpediente}:Props){
  const [pagina,paginar]=useState(1);
  const [estado,filtrar]=useState("");
  const [datos,mostrar]=useState<S["PaginaReservas"]>();
  const [revision,actualizar]=useState(0);
  const [errorLista,fallo]=useState("");
  const [mensaje,avisar]=useState("");
  const [codigo,guardar]=useState("");
  const [codigoReserva,vincularCodigo]=useState("");
  const [ocupado,bloquear]=useState(false);
  const [accion,elegir]=useState("");
  const intento=useRef<{ruta:string; cuerpo:string; clave:string}>();
  const headers={Authorization:"Bearer "+sesion.token,"X-Organizacion-Id":sesion.organizacion};
  const donante=sesion.perfil==="DONANTE";
  const vigente=useRef(false);
  useEffect(()=>{
    vigente.current=true;
    return ()=>{vigente.current=false};
  },[]);
  useEffect(()=>{
    if(donante)return;
    const controlador=new AbortController();
    mostrar(undefined); fallo("");
    const q=new URLSearchParams({pagina:String(pagina),tamanoPagina:"10"});
    if(estado)q.set("estado",estado);
    fetch("/api/reservas?"+q,{headers,signal:controlador.signal,cache:"no-store"})
      .then(async r=>{
        if(controlador.signal.aborted)return;
        if(r.status===401)window.dispatchEvent(new Event("iam:sesion-vencida"));
        if(!r.ok)throw Error(mensajes[r.status]||"No se pudieron consultar las reservas.");
        const d:S["PaginaReservas"]=await r.json();
        if(controlador.signal.aborted)return;
        if(!d.reservas.length && pagina>1)paginar(1);
        else mostrar(d);
      }).catch(e=>{if(!controlador.signal.aborted)fallo(e.message)});
    return ()=>controlador.abort();
  },[pagina,estado,revision,sesion.token,sesion.organizacion,donante]);

  async function enviar(e:React.FormEvent<HTMLFormElement>,tipo:string,r?:S["Reserva"]){
    e.preventDefault();
    if(ocupado)return;
    const form=e.currentTarget;
    const campos=new FormData(form);
    const valor=(k:string)=>String(campos.get(k)??"").trim();
    const id=r?.reservaId||valor("id");
    const ruta="/api/reservas"+(tipo==="crear"?"":"/"+encodeURIComponent(id)+"/"+tipo);
    let cuerpo: S["CrearReserva"]|S["RegistrarRecogida"]|S["ConfirmarRecepcion"]|undefined;
    if(tipo==="crear" && lote)cuerpo={loteId:lote.id,cantidad:Number(valor("cantidad"))};
    if(tipo==="recogidas")cuerpo={codigo:valor("codigo"),cantidadEntregada:Number(valor("cantidad")),condicionesConfirmadas:true};
    if(tipo==="confirmaciones"){
      if(!aviso || valor("aceptacion")!==aviso.version){
        avisar("Acepta el aviso de responsabilidad para confirmar la recepción.");return;
      }
      const cantidadRecibida=Number(valor("cantidad"));
      const motivo=valor("novedad");
      if(cantidadRecibida!==Number(r?.cantidadEntregada)&&!motivo){
        avisar("Describe el faltante para confirmar una cantidad diferente.");return;
      }
      cuerpo={cantidadRecibida,costoTransporte:Number(valor("costo")),versionAvisoAceptada:aviso.version,
        ...(motivo?{novedad:{tipo:"faltante",descripcion:motivo}}:{})};
    }
    const texto=JSON.stringify(cuerpo??null);
    if(intento.current?.ruta!==ruta||intento.current.cuerpo!==texto)
      intento.current={ruta,cuerpo:texto,clave:crypto.randomUUID()};
    bloquear(true);avisar("");
    try{
      const res=await fetch(ruta,{method:"POST",headers:{...headers,"Content-Type":"application/json",
        "Idempotency-Key":intento.current.clave},body:cuerpo?texto:undefined});
      if(!vigente.current)return;
      if(res.status===401)window.dispatchEvent(new Event("iam:sesion-vencida"));
      if(!res.ok){
        avisar(mensajes[res.status]||"No se pudo confirmar el resultado. Reintenta con los mismos datos.");
        return;
      }
      const dato:S["Reserva"]|S["ReservaCreada"]=await res.json();
      intento.current=undefined;
      if(tipo==="crear"){
        guardar("codigo" in dato?dato.codigo:"");
        vincularCodigo(dato.reservaId);
        avisar("codigo" in dato?"Reserva creada.":"Reserva ya registrada. El código solo se muestra al crearla.");
        filtrar("");paginar(1);
      }else avisar("Reserva "+dato.reservaId+" · "+dato.estado);
      elegir("");form.reset();actualizar(n=>n+1);
    }catch{avisar("No se pudo confirmar el resultado. Reintenta con los mismos datos.");return}
    finally{bloquear(false)}
    alCambiar?.();
  }

  return <section className="res-panel">
    <h2>{donante?"Registrar recogida":"Mis reservas"}</h2>
    {mensaje&&<p role="status">{mensaje}</p>}
    {codigo&&<aside><h3>Código de recogida</h3><p>Reserva {codigoReserva}. Guárdalo para presentarlo al donante: solo se muestra al crear la reserva.</p>
      <strong>{codigo}</strong><button onClick={()=>guardar("")}>Ya lo guardé</button></aside>}
    {donante?<form onSubmit={e=>enviar(e,"recogidas")} autoComplete="off">
      <label>Identificador de reserva<input required name="id"/></label>
      <label>Código de recogida<input required name="codigo" type="password"/></label>
      <label>Cantidad entregada<input required name="cantidad" type="number" min="0" step="any"/></label>
      <label><input required type="checkbox"/> Confirmo las condiciones de entrega</label>
      <button disabled={ocupado}>Registrar recogida</button></form>:<>
    {lote&&<form key={lote.id} onSubmit={e=>enviar(e,"crear")}>
      <strong>{lote.alimento} · Disponible {lote.disponible} {lote.unidad}</strong>
      <label>Cantidad a reservar<input required type="number" min="0" step="any" max={lote.disponible} name="cantidad"/></label>
      <button disabled={ocupado||!!codigo||Number(lote.disponible)<=0}>Reservar</button></form>}
    <nav aria-label="Filtros de reservas"><label>Estado <select value={estado} onChange={e=>{filtrar(e.target.value);paginar(1)}}>
      <option value="">Todos</option>{estados.map(s=><option key={s}>{s}</option>)}</select></label>
      <button onClick={()=>actualizar(n=>n+1)}>Actualizar</button></nav>
    {errorLista?<p role="alert">{errorLista}</p>:!datos?<p>Cargando reservas…</p>:<>
    {!datos.total&&<p>No hay reservas para esta selección.</p>}
    {datos.reservas.map(r=><article key={r.reservaId} data-estado={r.estado}>
      <strong>{r.cantidadReservada} {r.unidad} · <EstadoBadge estado={r.estado}/></strong>
      <details className="producto-detalles"><summary>Datos de la reserva</summary><Identificador etiqueta="Identificador de reserva" valor={r.reservaId}/><div>Lote {r.loteId}</div></details>
      {alVerExpediente && <button type="button" className="secundario"
        aria-label={`Ver expediente de reserva ${r.reservaId}`}
        onClick={() => alVerExpediente(r.reservaId)}>Ver expediente</button>}
      {r.estado==="activa"&&<><div>Vence el {fecha.format(new Date(r.venceEn))} (Colombia)</div>
      {accion===r.reservaId?<form onSubmit={e=>enviar(e,"cancelaciones",r)}>
        ¿Cancelar esta reserva?<button disabled={ocupado}>Sí, cancelar</button>
        <button type="button" onClick={()=>elegir("")}>Volver</button></form>:
        <button onClick={()=>elegir(r.reservaId)}>Cancelar reserva</button>}</>}
      {r.cantidadEntregada&&<div>Entregada {r.cantidadEntregada} · Faltante {r.cantidadFaltante}</div>}
      {r.cantidadRecibida&&<div>Recibida {r.cantidadRecibida}</div>}
      {r.estado==="recogida"&&(aviso?.texto.trim() && aviso.version.trim()?<form key={aviso.version} onSubmit={e=>enviar(e,"confirmaciones",r)}>
        <label>Cantidad recibida<input name="cantidad" required type="number" min="0" step="any" max={r.cantidadEntregada} defaultValue={r.cantidadEntregada}/></label>
        <label>Costo de transporte (COP)<input name="costo" required type="number" min="0" step="any" defaultValue="0"/></label>
        <label>Descripción del faltante<input name="novedad"/></label>
        <fieldset className="res-aviso">
          <legend>Aviso de responsabilidad · {aviso.version}</legend>
          <p>{aviso.texto}</p>
          <label><input type="checkbox" required name="aceptacion" value={aviso.version}/>
            He leído y acepto el aviso de responsabilidad.</label>
        </fieldset>
        <button disabled={ocupado}>Confirmar recepción</button></form>:<p>Falta el aviso vigente para confirmar la recepción.</p>)}
    </article>)}
    {datos.total>10&&<nav aria-label="Paginación"><button disabled={pagina===1} onClick={()=>paginar(pagina-1)}>Anterior</button>
      Página {pagina} de {Math.ceil(datos.total/10)}
      <button disabled={pagina*10>=datos.total} onClick={()=>paginar(pagina+1)}>Siguiente</button></nav>}</>}
    </>}
  </section>
}
