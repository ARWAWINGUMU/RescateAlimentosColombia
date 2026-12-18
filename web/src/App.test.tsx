// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { act, cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { App } from "./App";

vi.mock("./reservas/Reservas", () => ({ Reservas: ({ sesion }: { sesion: { organizacion: string } }) => <div data-testid="reservas">Vista RES: {sesion.organizacion}</div> }));
const org = {
  id: "e6f2f96a-21fe-4f5b-9117-f3ed879700c5", nombre: "Receptora fixture", perfil: "RECEPTORA",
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

function red(administradorGlobal = false) {
  const fetch = vi.fn(async (ruta: string, opciones?: RequestInit) => {
    if (ruta === "/api/iam/sesiones") return new Response(JSON.stringify({
      accessToken: "fixture-token-no-real", tokenType: "bearer", expiraEn: new Date(Date.now() + 1_800_000).toISOString(),
    }), { status: 201 });
    if (ruta === "/api/iam/sesiones/actual" && opciones?.method !== "DELETE") return Response.json({ usuarioId: "24b31081-e6d5-4b27-8dd2-81265ab86aa1", nombre: "Fixture", administradorGlobal });
    if (ruta === "/api/iam/organizaciones/propias") return Response.json({ organizaciones: [org, { ...org, id: "6fe2f96a-21fe-4f5b-9117-f3ed879700c5", nombre: "Otra organización fixture" }] });
    if (ruta === "/api/iam/revision/solicitudes?pagina=0&orden=recientes&estado=Pendiente") return Response.json({ organizaciones: [{ ...org, fechaSolicitud: null }], total: 1 });
    if (opciones?.method === "DELETE") return new Response(null, { status: 204 });
    if (ruta === "/api/iam/revision/solicitudes/" + org.id) return Response.json({ organizacion: org, conflictoInteres: false, solicitanteId: null, solicitanteNombre: null, representanteAsignado: true });
    if (ruta === "/api/iam/organizaciones/" + org.id) return new Response(JSON.stringify(org));
    return new Response("{}", { status: 404 });
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

it("comparte con RES la organización consultada y desmonta al cambiarla", async () => {
  const fetch = red(); render(<App />); const usuario = await ingresar();
  await usuario.click(await screen.findByRole("button", { name: "Entrar a " + org.nombre }));
  expect((await screen.findByTestId("reservas")).textContent).toContain(org.id);
  expect(fetch).toHaveBeenCalledWith("/api/iam/organizaciones/" + org.id, expect.objectContaining({ headers: { Authorization: "Bearer fixture-token-no-real" } }));
  await usuario.click(screen.getByRole("button", { name: /Menú de cuenta de/ }));
  await usuario.click(screen.getByRole("button", { name: "Cambiar organización" }));
  expect(screen.queryByTestId("reservas")).toBeNull();
  expect(localStorage.length).toBe(0); expect(sessionStorage.length).toBe(0);
});

it("revoca la sesión al salir y elimina las vistas protegidas", async () => {
  const fetch = red(); render(<App />); const usuario = await ingresar();
  await usuario.click(screen.getByRole("button", { name: /Menú de cuenta de/ }));
  await usuario.click(screen.getByRole("button", { name: "Cerrar sesión" }));
  await screen.findByText("Sesión cerrada.");
  expect(screen.queryByRole("button", { name: "Continuar" })).toBeNull();
  expect(fetch).toHaveBeenCalledWith("/api/iam/sesiones/actual", expect.objectContaining({ method: "DELETE" }));
});

it("un 401 en una petición autenticada vuelve al acceso", async () => {
  red(); render(<App />); await ingresar();
  act(() => window.dispatchEvent(new Event("iam:sesion-vencida")));
  expect(screen.getByRole("button", { name: "Ingresar" })).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Continuar" })).toBeNull();
});

it("el acceso administrativo abre revisión sin selector de organizaciones ni vistas de donante", async () => {
  red(true); render(<App />); const usuario = userEvent.setup();
  await usuario.type(screen.getByLabelText("Correo electrónico"), "admin@example.org");
  await usuario.type(screen.getByLabelText("Contraseña"), "fixture");
  await usuario.click(screen.getByRole("button", { name: "Ingresar" }));
  expect(await screen.findByRole("heading", { name: "Solicitudes", level: 1 })).toBeTruthy();
  expect(screen.queryByLabelText("Consultar expediente por identificador")).toBeNull();
  expect(screen.queryByRole("button", { name: "Mis lotes" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Continuar" })).toBeNull();
});

it("una cuenta normal no ve entradas administrativas después de autenticar", async () => {
  red(false); render(<App />); await ingresar();
  expect(screen.queryByRole("button", { name: "Revisión administrativa" })).toBeNull();
  expect(screen.queryByText("Acceso para administradores de la plataforma")).toBeNull();
  expect(screen.queryByRole("button", { name: "Abrir revisión administrativa" })).toBeNull();
});

it("el administrador entra a la bandeja también desde el ingreso común", async () => {
  red(true); render(<App />); const usuario = userEvent.setup();
  await usuario.type(screen.getByLabelText("Correo electrónico"), "admin@example.org");
  await usuario.type(screen.getByLabelText("Contraseña"), "fixture");
  await usuario.click(screen.getByRole("button", { name: "Ingresar" }));
  await usuario.click(await screen.findByRole("button", { name: "Revisar Receptora fixture" }));
  expect(await screen.findByRole("heading", { name: "Verificación de solicitud" })).toBeTruthy();
  expect(screen.getByRole("heading", { name: "Solicitudes", level: 1 })).toBeTruthy();
  expect(screen.queryByRole("heading", { name: "Mis organizaciones" })).toBeNull();
  expect(screen.queryByRole("button", { name: "Mis reservas" })).toBeNull();
});
