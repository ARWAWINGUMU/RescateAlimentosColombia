// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MisSolicitudes } from "./MisSolicitudes";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
const solicitud = { id: "e6f2f96a-21fe-4f5b-9117-f3ed879700c5", nombre: "Fundación fixture", perfil: "RECEPTORA", estado: "Pendiente" };

it("muestra estado por tarjeta y carga detalles al elegir, sin pedir código", async () => {
  const fetch = vi.fn().mockResolvedValueOnce(Response.json({ solicitudes: [solicitud] }))
    .mockResolvedValueOnce(Response.json({ ...solicitud, estado: "Rechazada", municipio: "Funza", identificacionTipo: "NIT", identificacionValor: "fixture", contacto: "fixture@example.org", motivoDecision: "Corrige el contacto" }));
  vi.stubGlobal("fetch", fetch); const usuario = userEvent.setup();
  render(<MisSolicitudes token="fixture" alRegistrar={vi.fn()} />);
  expect(await screen.findByText("Pendiente")).toBeTruthy();
  expect(screen.queryByRole("textbox")).toBeNull();
  expect(fetch).toHaveBeenCalledTimes(1);
  await usuario.click(screen.getByRole("button", { name: "Ver detalles de Fundación fixture" }));
  expect(await screen.findByText("Corrige el contacto")).toBeTruthy();
  expect(screen.getByText("Rechazada")).toBeTruthy();
  expect(fetch.mock.calls[1][0]).toBe(`/api/iam/solicitudes/propias/${solicitud.id}`);
  expect(fetch.mock.calls[1][1].headers).toEqual({ Authorization: "Bearer fixture" });
  await usuario.click(screen.getByRole("button", { name: /Volver a mis solicitudes/ }));
  expect(screen.getByRole("button", { name: "Ver detalles de Fundación fixture" })).toBeTruthy();
});

it("sin solicitudes ofrece registrar y no muestra un formulario de código", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json({ solicitudes: [] })));
  const registrar = vi.fn(); const usuario = userEvent.setup();
  render(<MisSolicitudes token="fixture" alRegistrar={registrar} />);
  await usuario.click(await screen.findByRole("button", { name: "Registrar mi organización" }));
  expect(registrar).toHaveBeenCalledTimes(1);
  expect(screen.queryByRole("textbox")).toBeNull();
});

it("un detalle ajeno rechazado no se presenta como visible ni concede acceso", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValueOnce(Response.json({ solicitudes: [solicitud] }))
    .mockResolvedValueOnce(Response.json({ codigo: "solicitud_no_encontrada" }, { status: 404 })));
  const usuario = userEvent.setup();
  render(<MisSolicitudes token="fixture" alRegistrar={vi.fn()} />);
  await usuario.click(await screen.findByRole("button", { name: "Ver detalles de Fundación fixture" }));
  expect((await screen.findByRole("alert")).textContent).toContain("no está disponible para tu cuenta");
  expect(screen.queryByText("Última decisión de revisión")).toBeNull();
});
