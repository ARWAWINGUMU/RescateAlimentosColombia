import http from 'k6/http';
import exec from 'k6/execution';
import { Counter, Trend } from 'k6/metrics';
import crypto from 'k6/crypto';

const caso=__ENV.CASO;
const rate={sesion:2,catalogo:15,reserva:20,reglas:20,historial:5,habilitacion:20,eventos:50}[caso];
const base='http://api:8000';
const ms=new Trend('latencia');
const correctas=new Counter('correctas');
const recibido=new Counter('recibido');
const serie=(startTime,duration)=>({executor:'constant-arrival-rate',rate,timeUnit:'1s',duration,startTime,preAllocatedVUs:12,maxVUs:50,gracefulStop:'8s'});
export const options={scenarios:{previo:serie('0s','60s'),formal:serie('60s','600s')}};
function login(i){
 return http.post(base+'/iam/sesiones',JSON.stringify({correo:'nfr'+i+'@example.org',contrasena:'fixture-nfr12'}),{headers:{'Content-Type':'application/json'},timeout:'5s'});
}
export function setup(){
 if(caso==='sesion')return {};
 if(caso==='habilitacion')return Array.from({length:100},(_,i)=>login(i).json('accessToken'));
 const i=caso==='reglas'?0:1;
 const hex=crypto.md5('o'+i,'hex');
 return {Authorization:'Bearer '+login(i).json('accessToken'),'X-Organizacion-Id':hex.replace(/(.{8})(.{4})(.{4})(.{4})(.{12})/,'$1-$2-$3-$4-$5')};
}
export default function(data){
 const formal=exec.scenario.name==='formal';
 if(exec.scenario.iterationInTest>=rate*(formal?600:60))return;
 const i=exec.scenario.iterationInTest+(formal?rate*60:0);
 const opts={headers:{...(caso==='habilitacion'?{}:data),'Content-Type':'application/json','Idempotency-Key':caso+'-'+i},timeout:'5s'};
 if(caso==='habilitacion'){
  const j=i%100;
  opts.headers={Authorization:'Bearer '+data[j],'X-Organizacion-Id':crypto.md5('o'+j,'hex').replace(/(.{8})(.{4})(.{4})(.{4})(.{12})/,'$1-$2-$3-$4-$5')};
 }
 const t=Date.now();
 let r;
 if(caso==='habilitacion')r=http.get(base+'/sonda/habilitacion?accion='+(i%2?'RESERVAR':'PUBLICAR'),opts);
 if(caso==='eventos')r=http.post(base+'/sonda/eventos?lote=serie-'+i,null,opts);
 if(caso==='sesion')r=login(i%1000);
 if(caso==='catalogo')r=http.get(base+'/lotes?municipio=Funza&categoria=CAT-01&tamanoPagina=20',opts);
 if(caso==='reserva')r=http.post(base+'/reservas',JSON.stringify({loteId:'nfr-'+(i%5===4?'s'+(Math.floor(i/5)%100):i),cantidad:'1'}),opts);
 if(caso==='reglas')r=http.post(base+'/prevalidaciones',JSON.stringify({loteId:'borrador-'+i,categoria:'CAT-01',descripcion:'Pan',cantidad:'20',unidad:'paquete',fechaLimite:'2027-01-01',tipoFecha:'duracionMinima'}),opts);
 if(caso==='historial')r=http.get(base+'/auditoria/expedientes/'+__ENV.LOTE,opts);
 const elapsed=Date.now()-t;
 let ok=false;
 try{
 ok=caso==='habilitacion'?r.status===200 && r.json()==='PERMITIDO' && elapsed<=2000:
 caso==='eventos'?r.status===200 && r.json()===true:
 caso==='sesion'?r.status===201 && !!r.json('accessToken') && elapsed<=2000:
 caso==='catalogo'?r.status===200 && r.json('lotes').length===20:
 caso==='reserva'?r.status===201 && !!r.json('reservaId'):
 caso==='reglas'?r.status===201 && r.json('modo')==='Reglas':
 r.status===200 && r.json('integridad.integra')===true && r.json('registros').length>0;
 }catch(e){}
 if(formal){
   if(r.status)ms.add(elapsed);
   recibido.add(r.status?1:0);
   correctas.add(ok?1:0,{status:String(r.status)});
 }
 if(!ok && i<3)console.warn(caso,r.status);
}
