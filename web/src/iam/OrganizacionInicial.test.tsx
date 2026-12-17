// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { OrganizacionInicial } from "./OrganizacionInicial";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

it("separa entrar, registrar y consultar y mantiene el borrador sin enviar solicitudes al navegar", async () => {
  const fetch = vi.fn().mockImplementation(async (ruta: string) => Response.json(ruta.includes('/solicitudes/') ? { solicitudes: [] } : { organizaciones: [
    { id: "o-1", nombre: "Fixture 1", perfil: "DONANTE", estado: "Verificada" },
    { id: "o-2", nombre: "Fixture 2", perfil: "RECEPTORA", estado: "Pendiente" },
  ] })); vi.stubGlobal("fetch", fetch);
  const usuario = userEvent.setup();
  render(<OrganizacionInicial token="fixture-token" alElegir={vi.fn()} alAdministrar={vi.fn()} />);
  expect(await screen.findByRole("button", { name: "Entrar a Fixture 1" })).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Enviar solicitud de registro" })).toBeNull();
  await usuario.click(screen.getByRole("button", { name: /Registrar organización/ }));
  expect(screen.queryByRole("button", { name: "Continuar" })).toBeNull();
  await usuario.type(screen.getByLabelText("Nombre de la organización"), "Borrador fixture");
  await usuario.selectOptions(screen.getByLabelText("Tipo de identificación"), "NIT");
  await usuario.click(screen.getByRole("button", { name: "Mis solicitudes" }));
  expect(await screen.findByRole("heading", { name: "Mis solicitudes" })).toBeTruthy();
  expect(screen.queryByLabelText("Código de la solicitud")).toBeNull();
  expect(screen.queryByRole("button", { name: "Enviar solicitud de registro" })).toBeNull();
  await usuario.click(screen.getByRole("button", { name: /Registrar organización/ }));
  expect((screen.getByLabelText("Nombre de la organización") as HTMLInputElement).value).toBe("Borrador fixture");
  expect((screen.getByLabelText("Tipo de identificación") as HTMLSelectElement).value).toBe("NIT");
  expect(fetch).toHaveBeenCalledTimes(2);
  expect(fetch.mock.calls[0][0]).toBe("/api/iam/organizaciones/propias");
});

it("tras enviar el registro abre la tarjeta de la solicitud sin pedir un código", async () => {
  const id = "e6f2f96a-21fe-4f5b-9117-f3ed879700c5";
  const solicitud = { id, nombre: "Nueva fundación", perfil: "RECEPTORA", estado: "Pendiente", version: 1, evidencias: [], identificacionTipo: "NIT", identificacionValor: "901fixture", municipio: "Funza", contacto: "fixture@example.org" };
  const fetch = vi.fn(async (ruta: string, opciones?: RequestInit) => {
    if (ruta === "/api/iam/organizaciones" && opciones?.method === "POST") return Response.json(solicitud, { status: 201 });
    if (ruta === "/api/iam/solicitudes/propias") return Response.json({ solicitudes: [solicitud] });
    return Response.json({ organizaciones: [] });
  });
  vi.stubGlobal("fetch", fetch); const usuario = userEvent.setup();
  render(<OrganizacionInicial token="fixture" alElegir={vi.fn()} />);
  await usuario.click(screen.getByRole("button", { name: "Registrar organización" }));
  await usuario.type(screen.getByLabelText("Nombre de la organización"), solicitud.nombre);
  await usuario.selectOptions(screen.getByLabelText("¿Cómo participará?"), "RECEPTORA");
  await usuario.selectOptions(screen.getByLabelText("Tipo de identificación"), "NIT");
  await usuario.type(screen.getByLabelText("Número de identificación"), "901fixture");
  await usuario.type(screen.getByLabelText("Contacto"), "fixture@example.org");
  await usuario.click(screen.getByRole("button", { name: "Enviar solicitud de registro" }));
  expect(await screen.findByRole("button", { name: "Ver detalles de Nueva fundación" })).toBeTruthy();
  expect(screen.getByText("Pendiente")).toBeTruthy();
  expect(screen.queryByLabelText("Código de la solicitud")).toBeNull();
  expect(fetch.mock.calls.some(([ruta]) => ruta === `/api/iam/organizaciones/${id}`)).toBe(false);
});
