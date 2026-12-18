// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { App } from "./App";
vi.mock("./donaciones/Donaciones",()=>({Donaciones:()=> <p>Operaciones nuevas DON</p>}));
vi.mock("./reservas/Reservas",()=>({Reservas:({lote}:{lote?:unknown})=> <p>{lote?"Nueva reserva":"Cierres RES"}</p>}));
vi.mock("./cumplimiento/Cumplimiento",()=>({Cumplimiento:()=> <p>Historial CUM</p>}));
afterEach(()=>{cleanup();vi.unstubAllGlobals();});
const org={id:"e6f2f96a-21fe-4f5b-9117-f3ed879700c5",nombre:"Organización fixture",perfil:"RECEPTORA",estado:"Verificada",version:1,evidencias:[],municipio:"Funza",contacto:"fixture",identificacionTipo:"NIT",identificacionValor:"fixture"};
function red(organizaciones:object[],activa=org, administradorGlobal=false){
 const fetch=vi.fn(async(ruta:string,opciones?:RequestInit)=>{
  if(ruta==="/api/iam/sesiones")return Response.json({accessToken:"fixture",expiraEn:new Date(Date.now()+1800000).toISOString(),tokenType:"bearer"});
  if(ruta==="/api/iam/sesiones/actual")return Response.json({usuarioId:"fixture",nombre:"Yeiner",administradorGlobal});
  if(ruta==="/api/iam/organizaciones/propias")return Response.json({organizaciones});
  if(ruta==="/api/iam/solicitudes/propias")return Response.json({solicitudes:[]});
  if(ruta===`/api/iam/organizaciones/${org.id}`)return Response.json(activa);
  return new Response(null,{status:404});
 });vi.stubGlobal("fetch",fetch);return fetch;
}
async function ingresar(){const u=userEvent.setup();await u.type(screen.getByLabelText("Correo electrónico"),"fixture@example.org");await u.type(screen.getByLabelText("Contraseña"),"fixture");await u.click(screen.getByRole("button",{name:"Ingresar"}));return u;}
it("sin organización aterriza en solicitudes sin mostrar operaciones de otros roles",async()=>{
 red([]);render(<App/>);await ingresar();
 expect(await screen.findByRole("heading",{name:"Mis solicitudes"})).toBeTruthy();
 expect(screen.getByRole("button",{name:"Registrar organización"})).toBeTruthy();
 expect(screen.queryByRole("button",{name:"Explorar alimentos"})).toBeNull();
 expect(screen.queryByRole("button",{name:"Mis reservas"})).toBeNull();
 expect(screen.queryByText("Operaciones nuevas DON")).toBeNull();
});
it("una sola organización entra directamente y no ofrece cambiar a otra inexistente",async()=>{
 const fetch=red([org]);render(<App/>);const u=await ingresar();
 expect(await screen.findByText("Operaciones nuevas DON")).toBeTruthy();
 expect(screen.queryByRole("heading",{name:"Mis organizaciones"})).toBeNull();
 await u.click(screen.getByRole("button",{name:"Menú de cuenta de Yeiner"}));
 expect(screen.queryByRole("button",{name:"Cambiar organización"})).toBeNull();
 expect(fetch.mock.calls.some(([r])=>r===`/api/iam/organizaciones/${org.id}`)).toBe(true);
});
it.each(["Pendiente","Rechazada","Suspendida"])("organización %s no monta publicaciones ni nuevas reservas",async estado=>{
 const actual={...org,estado};red([actual],actual);render(<App/>);await ingresar();
 expect(await screen.findByRole("heading",{name:"Mi organización"})).toBeTruthy();
 expect(screen.queryByText("Operaciones nuevas DON")).toBeNull();
 expect(screen.queryByText("Nueva reserva")).toBeNull();
 if(estado==="Suspendida")expect(screen.getByText("Cierres RES")).toBeTruthy();
 else expect(screen.queryByText("Cierres RES")).toBeNull();
 expect(screen.queryByRole("button",{name:"Explorar alimentos"})).toBeNull();
});
it("un administrador puede entrar a su única organización y volver a revisión",async()=>{
 red([org],org,true);render(<App/>);const u=await ingresar();
 const menu=()=>u.click(screen.getByRole("button",{name:"Menú de cuenta de Yeiner"}));
 const accion=async(name:string)=>u.click(await screen.findByRole("button",{name}));
 await menu();await accion("Prevalidación de lotes");
 expect(await screen.findByRole("heading",{name:"Prevalidación de lotes"})).toBeTruthy();
 await menu();await accion("Mis organizaciones");await accion("Entrar a "+org.nombre);
 expect(await screen.findByText("Operaciones nuevas DON")).toBeTruthy();
 await menu();expect(screen.queryByRole("button",{name:"Prevalidación de lotes"})).toBeNull();
 await accion("Cambiar organización");await menu();await accion("Revisión administrativa");
 expect(screen.queryByText("Operaciones nuevas DON")).toBeNull();
 expect(screen.getByRole("button",{name:"Solicitudes"})).toBeTruthy();
});
