// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { App } from "./App";

const org = {
  id: "8f3a1e2c-0000-4000-8000-00000000000a", nombre: "Donante fixture", perfil: "DONANTE",
  estado: "Verificada", version: 1, evidencias: [], identificacionTipo: "SINTETICA",
  identificacionValor: "fixture", municipio: "Funza", contacto: "Fixture",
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

function red() {
  const fetch = vi.fn(async (ruta: string, opciones?: RequestInit) => {
    if (ruta === "/api/iam/sesiones") return new Response(JSON.stringify({
      accessToken: "fixture-token-no-real", tokenType: "bearer", expiraEn: new Date(Date.now() + 1_800_000).toISOString(),
    }), { status: 201 });
    if (ruta === "/api/iam/sesiones/actual" && opciones?.method !== "DELETE") return Response.json({ usuarioId: "24b31081-e6d5-4b27-8dd2-81265ab86aa1", nombre: "Fixture", administradorGlobal: false });
    if (ruta === "/api/iam/organizaciones/propias") return Response.json({ organizaciones: [org, { ...org, id: "6fe2f96a-21fe-4f5b-9117-f3ed879700c5", nombre: "Otra organización fixture" }] });
    if (opciones?.method === "DELETE") return new Response(null, { status: 204 });
    if (ruta === "/api/iam/organizaciones/" + org.id) return new Response(JSON.stringify(org));
    if (ruta.startsWith("/api/lotes/propios?")) return new Response(JSON.stringify({ lotes: [], total: 0 }));
    if (ruta.startsWith("/api/avisos?")) return new Response(JSON.stringify({ avisos: [], total: 0 }));
    if (ruta.startsWith("/api/reservas?")) return new Response(JSON.stringify({ reservas: [], total: 0 }));
    if (ruta === "/api/prevalidaciones" && opciones?.method === "POST") return new Response(JSON.stringify({
      prevalidacionId: "pv-1", loteId: null, modo: "Reglas", estado: "Completada", motivoDegradacion: null,
      datosExtraidos: null, hallazgos: [], creadaEn: new Date().toISOString(),
      aviso: "Resultado consultivo: no aprueba ni rechaza el lote (RN-12).",
    }), { status: 201 });
    return new Response("{}", { status: 404 });
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

it("al prevalidar un lote desde el formulario de publicar, se consulta CUM y se muestra el resultado sin publicar", async () => {
  const fetch = red(); render(<App />); const usuario = await ingresar();
  await usuario.click(await screen.findByRole("button", { name: "Entrar a " + org.nombre }));
  await usuario.click(await screen.findByRole("button", { name: "Mis lotes" }));
  await usuario.click(screen.getByRole("button", { name: "+ Publicar donación" }));
  const alimento = await screen.findByLabelText("Alimento");
  const lote = within(alimento.closest("fieldset")!);
  await usuario.type(alimento, "Arroz");
  await usuario.click(screen.getByRole("button", { name: "Inicio" }));
  await usuario.click(screen.getByRole("button", { name: "Mis lotes" }));
  expect((screen.getByLabelText("Alimento") as HTMLInputElement).value).toBe("Arroz");
  await usuario.selectOptions(lote.getByLabelText("Categoría"), "CAT-01");
  await usuario.type(lote.getByLabelText("Cantidad"), "5");
  await usuario.selectOptions(lote.getByLabelText("Unidad"), "kg");
  await usuario.type(lote.getByLabelText("Fecha límite"), "2026-12-20");
  await usuario.selectOptions(lote.getByLabelText("Tipo de fecha"), "vencimiento");
  await usuario.click(lote.getByRole("button", { name: "Prevalidar este lote" }));
  await lote.findByText(/Resultado consultivo/);
  expect(fetch).toHaveBeenCalledWith("/api/prevalidaciones", expect.objectContaining({
    method: "POST",
    body: JSON.stringify({ categoria: "CAT-01", descripcion: "Arroz", cantidad: "5", unidad: "kg", fechaLimite: "2026-12-20", tipoFecha: "vencimiento" }),
  }));
  expect(fetch.mock.calls.some(([ruta]) => ruta === "/api/donaciones")).toBe(false);
});
