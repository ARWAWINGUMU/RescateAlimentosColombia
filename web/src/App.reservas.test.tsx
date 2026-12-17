// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { App } from "./App";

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

function red(estado: number, reservas: object[]) {
  const fetch = vi.fn(async (ruta: string, opciones?: RequestInit) => {
    if (ruta === "/api/iam/sesiones") return new Response(JSON.stringify({
      accessToken: "fixture-token-no-real", tokenType: "bearer", expiraEn: new Date(Date.now() + 1_800_000).toISOString(),
    }), { status: 201 });
    if (ruta === "/api/iam/sesiones/actual" && opciones?.method !== "DELETE") return Response.json({ usuarioId: "24b31081-e6d5-4b27-8dd2-81265ab86aa1", nombre: "Fixture", administradorGlobal: false });
    if (ruta === "/api/iam/organizaciones/propias") return Response.json({ organizaciones: [org, { ...org, id: "6fe2f96a-21fe-4f5b-9117-f3ed879700c5", nombre: "Otra organización fixture" }] });
    if (opciones?.method === "DELETE") return new Response(null, { status: 204 });
    if (ruta === "/api/iam/organizaciones/" + org.id) return new Response(JSON.stringify(org));
    if (ruta.startsWith("/api/lotes?")) return new Response(JSON.stringify({ lotes: [], total: 0 }));
    if (ruta.startsWith("/api/auditoria/expedientes/")) return Response.json({
      identificador: ruta.split("/").pop(), registros: [], integridad: { integra: true, verificados: 0 },
    });
    if (ruta === "/api/reservas/r-1/confirmaciones" && opciones?.method === "POST") {
      reservas[0] = { ...reservas[0], estado: "cerrada" };
      return Response.json(reservas[0]);
    }
    if (ruta.startsWith("/api/reservas?")) return new Response(
      JSON.stringify({ reservas, total: reservas.length }), { status: estado });
    return new Response("{}", { status: 404 });
  });
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

async function abrir(estado: number, reservas: object[] = []) {
  const peticiones = red(estado, reservas);
  render(<App />);
  const usuario = await ingresar();
  await usuario.click(await screen.findByRole("button", { name: "Entrar a " + org.nombre }));
  if (estado !== 401) await usuario.click(await screen.findByRole("button", { name: "Mis reservas" }));
  return { usuario, peticiones };
}

it("consulta y filtra Mis reservas con la identidad de la organización elegida", async () => {
  const { usuario, peticiones } = await abrir(200);
  await screen.findByText("No hay reservas para esta selección.");
  await usuario.selectOptions(screen.getByLabelText("Estado"), "activa");
  expect(peticiones).toHaveBeenCalledWith("/api/reservas?pagina=1&tamanoPagina=10&estado=activa",
    expect.objectContaining({ cache: "no-store", headers: {
      Authorization: "Bearer fixture-token-no-real", "X-Organizacion-Id": org.id
    }}));
  await usuario.click(screen.getByRole("button", { name: /Menú de cuenta de/ }));
  await usuario.click(screen.getByRole("button", { name: "Cambiar organización" }));
  expect(screen.queryByText("Mis reservas")).toBeNull();
});

it("un 401 desde RES desmonta el panel y vuelve al acceso", async () => {
  const { peticiones } = await abrir(401);
  await screen.findByLabelText("Correo electrónico");
  expect(peticiones.mock.calls.some(([ruta]) => ruta.startsWith("/api/reservas?"))).toBe(true);
  expect(screen.queryByText("Mis reservas")).toBeNull();
});

it("un 403 mantiene la sesión y explica la restricción", async () => {
  await abrir(403);
  expect((await screen.findByText("Tu organización no tiene permiso para esta operación.")).textContent).toContain("no tiene permiso");
  expect(screen.getByRole("heading", { name: "Mis reservas" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "Mis reservas" }).getAttribute("aria-current")).toBe("page");
});

it("abre el expediente elegido, permite repetir la consulta y lo limpia al cambiar de organización", async () => {
  const { usuario, peticiones } = await abrir(200, ["r-1", "r-2"].map(reservaId => ({
    reservaId, loteId: "lote", estado: "cerrada", cantidadReservada: 2, unidad: "kg",
  })));
  const boton = await screen.findByRole("button", { name: "Ver expediente de reserva r-2" });
  const ruta = "/api/auditoria/expedientes/r-2";
  expect(peticiones.mock.calls.some(([url]) => url === ruta)).toBe(false);
  for (const n of [1, 2]) {
    if (n > 1) await usuario.click(screen.getByRole("button", { name: "Mis reservas" }));
    await usuario.click(boton);
    await screen.findByText(/Cadena de auditoría íntegra/);
    expect(document.activeElement).toBe(screen.getByRole("heading", { name: "Expediente de auditoría" }));
    expect(peticiones.mock.calls.filter(([url]) => url === ruta)).toHaveLength(n);
    expect(peticiones).toHaveBeenCalledWith(ruta, expect.objectContaining({
      headers: { Authorization: "Bearer fixture-token-no-real", "X-Organizacion-Id": org.id },
    }));
  }
  await usuario.click(screen.getByRole("button", { name: /Menú de cuenta de/ }));
  await usuario.click(screen.getByRole("button", { name: "Cambiar organización" }));
  expect(screen.queryByText(/Cadena de auditoría íntegra/)).toBeNull();
  await usuario.click(await screen.findByRole("button", { name: "Entrar a " + org.nombre }));
  await usuario.click(await screen.findByRole("button", { name: "Cumplimiento y trazabilidad" }));
  await screen.findByRole("heading", { name: "Expediente de auditoría" });
  expect(peticiones.mock.calls.filter(([url]) => url === ruta)).toHaveLength(2);
});

it("exige aceptar v1 por reserva y registra la cantidad y el costo al confirmar", async () => {
  const { usuario, peticiones } = await abrir(200, ["r-1", "r-2"].map(reservaId => ({
    reservaId, loteId: "lote", estado: "recogida", cantidadReservada: 6, cantidadEntregada: 6, unidad: "kg",
  })));
  const casillas = await screen.findAllByRole("checkbox", { name: /He leído y acepto/ });
  expect(screen.getAllByText(/no certifica la calidad ni la inocuidad/)).toHaveLength(2);
  expect(screen.getAllByText(/Aviso de responsabilidad · v1/)).toHaveLength(2);
  const boton = screen.getAllByRole("button", { name: "Confirmar recepción" })[0];
  const envios = () => peticiones.mock.calls.filter(([url]) => url.endsWith("/confirmaciones"));
  await usuario.click(boton);
  expect(envios()).toHaveLength(0);
  await usuario.click(casillas[0]);
  expect((casillas[1] as HTMLInputElement).checked).toBe(false);
  await usuario.click(boton);
  await screen.findByText("Reserva r-1 · cerrada");
  expect(envios()).toHaveLength(1);
  const [ruta, opciones] = envios()[0];
  expect(ruta).toBe("/api/reservas/r-1/confirmaciones");
  expect(JSON.parse(String(opciones?.body))).toEqual({
    cantidadRecibida: 6, costoTransporte: 0, versionAvisoAceptada: "v1",
  });
});
