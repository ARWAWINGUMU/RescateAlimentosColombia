// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { VerificacionSolicitud } from "./VerificacionSolicitud";
vi.mock("./BandejaRevision", () => ({ BandejaRevision: ({alAbrir}: {alAbrir:(id:string)=>void}) => <button onClick={() => alAbrir("e6f2f96a-21fe-4f5b-9117-f3ed879700c5")}>Revisar Fixture</button> }));
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
const id = "e6f2f96a-21fe-4f5b-9117-f3ed879700c5";
const usuarioId = "24b31081-e6d5-4b27-8dd2-81265ab86aa1";
const org = { id, nombre: "Fixture", perfil: "RECEPTORA", estado: "Pendiente", version: 4, municipio: "Funza", contacto: "fixture@example.org", identificacionTipo: "NIT", identificacionValor: "901fixture", evidencias: [] as object[] };
const validaciones = ["ESAL", "OBJETO_SOCIAL", "LOGISTICA"].map((criterio, i) => ({ id: `evidencia-${i}`, criterio, resultado: "Aceptada", tipo: "Respaldo", emisor: "Fuente", referencia: "ref-fixture", usuarioRepresentadoId: usuarioId, revisadaPor: "otro-admin", fechaEmision: "2026-12-01", vigencia: null }));
function red(cambios: Record<string, unknown> = {}, respuestaPost?: Response) {
  const expediente = { organizacion: org, conflictoInteres: false, solicitanteId: usuarioId, solicitanteNombre: "Persona fixture", representanteAsignado: false, ...cambios };
  const fetch = vi.fn(async (_ruta: string, opciones?: RequestInit) => opciones?.method === "POST" ? respuestaPost ?? Response.json({ organizacion: org, decisionId: "fixture" }) : Response.json(expediente));
  vi.stubGlobal("fetch", fetch); return fetch;
}
async function abrir() { const usuario = userEvent.setup(); render(<VerificacionSolicitud token="fixture" />); await usuario.click(screen.getByRole("button", {name:"Revisar Fixture"})); await screen.findByRole("heading", {name:"Verificación de solicitud"}); return usuario; }
it("muestra datos enviados, sin adjuntos vacíos, y no permite aprobar con una nota sin respaldo", async () => {
  const fetch = red(); const usuario = await abrir();
  expect(screen.getByText("901fixture", {exact:false})).toBeTruthy();
  expect(screen.queryByText("No hay evidencias registradas.")).toBeNull();
  expect(screen.queryByLabelText("Referencia de la comprobación")).toBeNull();
  await usuario.type(screen.getByLabelText("Nota / justificación de verificación"), "Nota de verificación");
  expect((screen.getByRole("button", {name:"Aprobar"}) as HTMLButtonElement).disabled).toBe(true);
  expect(fetch.mock.calls.every(([,o])=>o?.method!=="POST")).toBe(true);
});
it("rechaza con justificación y sin convertirlo en aprobación", async () => {
  const fetch=red();const usuario=await abrir();
  await usuario.type(screen.getByLabelText("Nota / justificación de verificación"),"Falta corregir el contacto");
  await usuario.click(screen.getByRole("button",{name:"Rechazar"}));
  await screen.findByText(/Solicitud rechazada/);
  const post=fetch.mock.calls.find(([,o])=>o?.method==="POST")!;
  expect(post[0]).toBe(`/api/iam/organizaciones/${id}/decisiones`);
  expect(JSON.parse(String(post[1]?.body))).toEqual({versionEsperada:4,aprobar:false,motivo:"Falta corregir el contacto",evidenciaIds:[]});
});
it("bloquea la revisión propia antes de enviar acciones", async () => {
  const fetch=red({conflictoInteres:true});await abrir();
  expect((await screen.findByRole("alert")).textContent).toContain("Otra persona administradora");
  expect((screen.getByRole("button",{name:"Aprobar"}) as HTMLButtonElement).disabled).toBe(true);
  expect(screen.queryByRole("button",{name:"Asignar representante"})).toBeNull();
  expect(screen.queryByRole("button",{name:"Registrar validación"})).toBeNull();
  expect(fetch).toHaveBeenCalledTimes(1);
});

it("sugiere Representación cuando Identidad ya está aceptada, sin crear respaldos", async()=>{
  const fetch=red({organizacion:{...org,evidencias:[{...validaciones[0],criterio:"IDENTIDAD"}]}});
  const usuario=await abrir();
  await usuario.click(screen.getByRole("button",{name:"Registrar validación"}));
  expect((screen.getByLabelText("Aspecto verificado") as HTMLSelectElement).value).toBe("REPRESENTACION");
  expect(fetch.mock.calls.filter(([,o])=>o?.method==="POST")).toHaveLength(0);
  expect(screen.getByText(/Aprobar se habilitará al completar/)).toBeTruthy();
});
it.each([403,409])("respeta el rechazo %s del servidor sin simular una aprobación", async estado => {
  const fetch=red({organizacion:{...org,evidencias:validaciones}},Response.json({codigo:estado===403?"administrador_requerido":"organizacion_desactualizada"},{status:estado}));const usuario=await abrir();
  await usuario.type(screen.getByLabelText("Nota / justificación de verificación"),"Validado por canales del piloto");
  await usuario.click(screen.getByRole("button",{name:"Aprobar"}));
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(screen.queryByText("Organización verificada.")).toBeNull();
  expect(JSON.parse(String(fetch.mock.calls[1][1]?.body)).evidenciaIds).toEqual(validaciones.map(e=>e.id));
});
it.each(["Aceptada", "Pendiente", "Rechazada"])("registra una validación %s", async resultado => {
  const fetch=red();const usuario=await abrir();await usuario.click(screen.getByRole("button",{name:"Registrar validación"}));
  await usuario.selectOptions(screen.getByLabelText("Resultado de la validación"),resultado);
  await usuario.selectOptions(screen.getByLabelText("Aspecto verificado"),"REPRESENTACION");
  await usuario.type(screen.getByLabelText("Referencia de la comprobación"),"ref-fixture");
  await usuario.type(screen.getByLabelText("Tipo de respaldo"),"Autorización");
  await usuario.type(screen.getByLabelText("Emisor o fuente"),"Fuente fixture");
  await usuario.type(screen.getByLabelText("Fecha del respaldo"),"2026-12-01");
  await usuario.click(screen.getByRole("button",{name:"Guardar validación"}));
  await screen.findByText(/registrada/);
  const post=fetch.mock.calls.find(([,o])=>o?.method==="POST")!;
  expect(post[0]).toBe(`/api/iam/organizaciones/${id}/evidencias`);
  expect(JSON.parse(String(post[1]?.body))).toEqual({versionEsperada:4,criterio:"REPRESENTACION",referencia:"ref-fixture",tipo:"Autorización",emisor:"Fuente fixture",fechaEmision:"2026-12-01",resultado,usuarioRepresentadoId:usuarioId});
});
it("asigna representación con dos validaciones aceptadas y el solicitante prellenado", async () => {
  const evidencias=validaciones.slice(0,2).map((e,i)=>({...e,criterio:i?"REPRESENTACION":"IDENTIDAD"}));
  const fetch=red({organizacion:{...org,evidencias}});const usuario=await abrir();await usuario.click(screen.getByRole("button",{name:"Asignar representante"}));
  expect((screen.getByLabelText("Identificador del representante") as HTMLInputElement).value).toBe(usuarioId);
  for(const checkbox of screen.getAllByRole("checkbox"))await usuario.click(checkbox);
  await usuario.type(screen.getByLabelText("Motivo de la representación"),"Facultad verificada");
  await usuario.click(screen.getByRole("button",{name:"Guardar representante"}));
  await waitFor(()=>expect(fetch.mock.calls.some(([ruta])=>ruta.endsWith("/representantes"))).toBe(true));
  const post=fetch.mock.calls.find(([ruta])=>ruta.endsWith("/representantes"))!;
  expect(JSON.parse(String(post[1]?.body))).toEqual({versionEsperada:4,usuarioId,evidenciaIds:evidencias.map(e=>e.id),motivo:"Facultad verificada"});
});
it("solo ofrece suspensión en estado habilitado y exige justificación",async()=>{
  const fetch=red({organizacion:{...org,estado:"Verificada"},representanteAsignado:true});const usuario=await abrir();
  expect(screen.queryByRole("button",{name:"Aprobar"})).toBeNull();
  await usuario.click(screen.getByText("Suspender organización",{exact:true}));
  await usuario.type(screen.getByLabelText("Justificación de suspensión"),"Revisión pendiente");
  await usuario.click(screen.getByRole("button",{name:"Confirmar suspensión"}));
  await waitFor(()=>expect(fetch.mock.calls.some(([ruta])=>ruta.endsWith("/suspensiones"))).toBe(true));
});

it("no reenvía una escritura guardada si falla la actualización posterior", async()=>{
  let lecturas=0;
  const expediente={organizacion:org,conflictoInteres:false,solicitanteId:usuarioId,solicitanteNombre:"Persona",representanteAsignado:false};
  const fetch=vi.fn(async(_ruta:string,o?:RequestInit)=>o?.method==="POST"?Response.json({organizacion:org}):++lecturas===1?Response.json(expediente):Response.json({},{status:503}));
  vi.stubGlobal("fetch",fetch);const usuario=await abrir();
  await usuario.type(screen.getByLabelText("Nota / justificación de verificación"),"Corregir contacto");
  await usuario.click(screen.getByRole("button",{name:"Rechazar"}));
  expect((await screen.findByRole("alert")).textContent).toContain("El cambio se guardó");
  await usuario.click(screen.getByRole("button",{name:"Rechazar"}));
  expect(fetch.mock.calls.filter(([,o])=>o?.method==="POST")).toHaveLength(1);
});

it("explica junto a Aprobar los criterios pendientes y permite abrir su formulario", async () => {
  red(); const usuario = await abrir();
  const pendientes = screen.getByLabelText("Pendientes para aprobar");
  expect(pendientes.textContent).toContain("Constitución ESAL");
  expect(pendientes.textContent).toContain("Capacidad logística");
  await usuario.click(screen.getByRole("button", {name:"Completar validaciones pendientes"}));
  expect(screen.getByRole("button", {name:"Guardar validación"})).toBeTruthy();
});
