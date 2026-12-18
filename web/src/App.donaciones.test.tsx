// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { App } from "./App";

const org = {
  id: "e6f2f96a-21fe-4f5b-9117-f3ed879700c5", nombre: "Receptora fixture", perfil: "RECEPTORA",
  estado: "Verificada", version: 1, evidencias: [], identificacionTipo: "SINTETICA",
  identificacionValor: "fixture", municipio: "Funza", contacto: "Fixture",
};
const lote = {
  loteId: "8f3a1e2c-0000-4000-8000-000000000001", alimento: "Arroz", categoria: "CAT-01",
  municipio: "Funza", direccion: "Calle 1", unidad: "kg", pesoUnitarioKg: "1",
  fechaLimite: "2026-12-20", conservacion: "Ambiente",
};

afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.restoreAllMocks(); localStorage.clear(); sessionStorage.clear(); });

async function ingresar() {
  const usuario = userEvent.setup();
  await usuario.type(screen.getByLabelText("Correo electrónico"), "fixture@example.org");
  await usuario.type(screen.getByLabelText("Contraseña"), "sintetica");
  await usuario.click(screen.getByRole("button", { name: "Ingresar" }));
  await screen.findByRole("heading", { name: "Mis organizaciones" });
  return usuario;
}

function red(actual=org, conLotes=true) {
  let consultasCatalogo = 0;
  const fetch = vi.fn(async (ruta: string, opciones?: RequestInit) => {
    if (ruta === "/api/iam/sesiones") return new Response(JSON.stringify({
      accessToken: "fixture-token-no-real", tokenType: "bearer", expiraEn: new Date(Date.now() + 1_800_000).toISOString(),
    }), { status: 201 });
    if (ruta === "/api/iam/sesiones/actual" && opciones?.method !== "DELETE") return Response.json({ usuarioId: "24b31081-e6d5-4b27-8dd2-81265ab86aa1", nombre: "Fixture", administradorGlobal: false });
    if (ruta === "/api/iam/organizaciones/propias") return Response.json({ organizaciones: [actual, { ...org, id: "6fe2f96a-21fe-4f5b-9117-f3ed879700c5", nombre: "Otra organización fixture" }] });
    if (opciones?.method === "DELETE") return new Response(null, { status: 204 });
    if (ruta === "/api/iam/organizaciones/" + org.id) return new Response(JSON.stringify(actual));
    if (ruta.startsWith("/api/lotes/propios?")) return Response.json({
      total: conLotes ? 1 : 0, lotes: conLotes ? [{ ...lote, estado: "Publicado", motivos: [], vigente: true,
        cantidadTotal: "10", disponible: "8", comprometida: "2", entregada: "0", faltante: "0", noAprovechada: "0" }] : [],
    });
    if (ruta.startsWith("/api/avisos?")) return Response.json({
      total: conLotes ? 1 : 0, avisos: conLotes ? [{ avisoId: "aviso-1", loteId: lote.loteId, tipo: "alertaVencimiento",
        disponible: "8", fechaLimite: lote.fechaLimite, creadoEn: "2026-12-18T12:00:00Z" }] : [],
    });
    if (ruta.startsWith("/api/lotes?")) {
      consultasCatalogo += 1;
      const disponible = consultasCatalogo === 1 ? "10" : "8";
      return new Response(JSON.stringify({ lotes: [{ ...lote, disponible }], total: 1 }));
    }
    if (ruta.startsWith("/api/reservas?")) return new Response(JSON.stringify({ reservas: [], total: 0 }));
    if (ruta === "/api/reservas" && opciones?.method === "POST") return new Response(JSON.stringify({
      reservaId: "r-1", loteId: lote.loteId, cantidadReservada: "2", unidad: "kg",
      estado: "activa", venceEn: new Date(Date.now() + 86_400_000).toISOString(), codigo: "123456",
    }), { status: 201 });
    return new Response("{}", { status: 404 });
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

it("al reservar un lote, el catálogo vuelve a consultarse y muestra el disponible actualizado", async () => {
  const fetch = red(); render(<App />); const usuario = await ingresar();
  await usuario.click(await screen.findByRole("button", { name: "Entrar a " + org.nombre }));
  await usuario.click(await screen.findByRole("button", { name: "Explorar alimentos" }));
  await screen.findByText("Disponible 10 kg", { exact: false });
  expect(screen.getByText(/Fecha límite/).textContent).toMatch(/Fecha límite 20\b/);
  await usuario.click(screen.getByRole("button", { name: "Reservar" }));
  const cantidad = await screen.findByLabelText("Cantidad a reservar");
  await usuario.type(cantidad, "2");
  await usuario.click(within(cantidad.closest("form")!).getByRole("button", { name: "Reservar" }));
  await screen.findByText("Reserva creada.");
  await screen.findByText("Disponible 8 kg", { exact: false });
  expect(fetch.mock.calls.filter(([ruta]) => String(ruta).startsWith("/api/lotes?")).length).toBe(2);
});

it.each([true, false])("donante suspendido en solo lectura, con lotes %s", async conLotes => {
  red({...org, perfil:"DONANTE", estado:"Suspendida"}, conLotes);
  render(<App/>);
  const u=await ingresar();
  await u.click(await screen.findByRole("button",{name:"Entrar a "+org.nombre}));
  await u.click(await screen.findByRole("button",{name:"Mis lotes"}));
  await u.click(screen.getByText("Avisos de vencimiento"));
  if (conLotes) {
    expect(await screen.findByRole("button", { name: "Ver trazabilidad de Arroz" })).toBeTruthy();
    expect(await screen.findByText("Alerta de vencimiento")).toBeTruthy();
  } else {
    expect(await screen.findByText("Todavía no has publicado lotes.")).toBeTruthy();
    expect(await screen.findByText("No tienes avisos.")).toBeTruthy();
  }
  expect(document.querySelector(".don-publicacion")).toBeNull();
  expect(screen.queryByText(/Publicar donación/)).toBeNull();
});
