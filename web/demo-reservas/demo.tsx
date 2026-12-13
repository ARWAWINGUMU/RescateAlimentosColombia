import React,{useState} from "react";
import {createRoot} from "react-dom/client";
import {Reservas} from "../src/reservas/Reservas";
import "./demo.css";

const lote={id:"PAN-042",alimento:"Pan artesanal",unidad:"kg",disponible:"10"};
let libre=10;
const filas:any[]=[];
const claves=new Map<string,string>();
const json=(value:unknown,status=200)=>new Response(JSON.stringify(value),{status});
window.fetch=async(input,opts={})=>{
 const url=new URL(String(input),"https://demo.invalid");
 const path=url.pathname;
 if(!path.startsWith("/api/reservas"))return json({},404);
 if(!opts.method){
   const estado=url.searchParams.get("estado");
   const lista=filas.filter(r=>!estado||r.estado===estado);
   const i=(Number(url.searchParams.get("pagina"))-1)*10;
   return json({reservas:lista.slice(i,i+10),total:lista.length});
 }
 const body=JSON.parse(String(opts.body||"{}"));
 if(path==="/api/reservas"){
   if(!(body.cantidad>0&&body.cantidad<=libre))return json({},422);
   libre=Number((libre-body.cantidad).toFixed(6));
   const reservaId="RES-"+(101+filas.length);
   const codigo=String(100000+Math.floor(Math.random()*900000));
   const r={reservaId,loteId:lote.id,estado:"activa",cantidadReservada:String(body.cantidad),
     unidad:"kg",venceEn:new Date(Date.now()+1800000).toISOString()};
   filas.unshift(r);claves.set(reservaId,codigo);
   return json({...r,codigo},201);
 }
 const r=filas.find(x=>x.reservaId===path.split("/")[3]);
 if(!r)return json({},404);
 if(r.estado==="activa"&&path.endsWith("cancelaciones")){
   libre=Number((libre+Number(r.cantidadReservada)).toFixed(6));r.estado="cancelada";
 }else if(r.estado==="activa"&&path.endsWith("recogidas")){
   if(claves.get(r.reservaId)!==body.codigo||!(body.cantidadEntregada>0&&body.cantidadEntregada<=Number(r.cantidadReservada)))return json({},422);
   r.estado="recogida";r.cantidadEntregada=String(body.cantidadEntregada);
   r.cantidadFaltante=String(Number(r.cantidadReservada)-body.cantidadEntregada);
 }else if(r.estado==="recogida"&&path.endsWith("confirmaciones")){
   r.estado="cerrada";r.cantidadRecibida=String(body.cantidadRecibida);
 }else return json({},409);
 claves.delete(r.reservaId);
 return json(r);
};

function Demo(){
 const [donante,cambiar]=useState(false);
 const [rev,refrescar]=useState(0);
 const ultima=filas.find(r=>r.estado==="activa");
 return <main><header><b>◒ &nbsp; Rescate Alimentos</b><button onClick={()=>location.reload()}>Reiniciar demo</button></header>
 <div className="hero"><small>FUNZA &nbsp; / &nbsp; SIMULACIÓN LOCAL</small>
 <h1>Del horno a la mesa</h1>
 <p>Panadería La Espiga &nbsp; → &nbsp; Fundación Semillas</p>
 <div className="cifras"><div><b>{libre} kg</b>Disponibles</div>
 <div><b>{filas.filter(r=>r.estado==="activa").length}</b>Por recoger</div>
 <div><b>{filas.filter(r=>r.estado==="cerrada").length}</b>Completadas</div></div></div>
 <div className="roles">{["Receptora","Donante"].map((s,i)=><button key={s} aria-pressed={donante===!!i} onClick={()=>cambiar(!!i)}>{s}</button>)}</div>
 <p className="guia">{donante?ultima?"Usa "+ultima.reservaId+" y el código que guardaste. Después vuelve a Receptora para confirmar.":"No hay recogidas pendientes. Crea una reserva como Receptora.":filas.some(r=>r.estado==="recogida")?"Confirma la cantidad recibida y el costo de transporte.":ultima?"Anota el identificador y el código antes de cambiar a Donante.":"Prueba reservando 2 kg. Puedes cancelar o completar la entrega."}</p>
 <Reservas sesion={{perfil:donante?"DONANTE":"RECEPTORA",organizacion:donante?"espiga":"semillas",token:"demo"}}
 lote={{...lote,disponible:String(libre)}} aviso={{version:"v1",texto:"Confirmo la recepción de esta entrega de prueba."}}
 alCambiar={()=>refrescar(rev+1)}/>
 <footer>Datos ficticios · Sin conexión al servidor · Recargar borra la simulación</footer></main>
}
createRoot(document.getElementById("root")!).render(<Demo/>);
