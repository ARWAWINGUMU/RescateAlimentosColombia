// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MisOrganizaciones } from "./MisOrganizaciones";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
const org = { id: "e6f2f96a-21fe-4f5b-9117-f3ed879700c5", nombre: "Fundación fixture", perfil: "RECEPTORA", estado: "Verificada", version: 1, evidencias: [], municipio: "Funza", identificacionTipo: "NIT", identificacionValor: "fixture", contacto: "Fixture" };

it("con una sola organización revalida el detalle y entra automáticamente", async () => {
  const fetch = vi.fn().mockResolvedValueOnce(Response.json({ organizaciones: [org] })).mockResolvedValueOnce(Response.json(org));
  vi.stubGlobal("fetch", fetch); const elegir = vi.fn();
  render(<MisOrganizaciones token="fixture" alElegir={elegir} alRegistrar={vi.fn()} />);
  await waitFor(() => expect(elegir).toHaveBeenCalledWith(org));
  expect(fetch.mock.calls[1][0]).toBe(`/api/iam/organizaciones/${org.id}`);
  expect(fetch.mock.calls[1][1].headers).toEqual({ Authorization: "Bearer fixture" });
});

it("con varias espera la elección y consulta exactamente la organización seleccionada", async () => {
  const otra = { ...org, id: "6fe2f96a-21fe-4f5b-9117-f3ed879700c5", nombre: "Donante fixture", perfil: "DONANTE", estado: "Suspendida" };
  const fetch = vi.fn().mockResolvedValueOnce(Response.json({ organizaciones: [org, otra] })).mockResolvedValueOnce(Response.json(otra));
  vi.stubGlobal("fetch", fetch); const elegir = vi.fn(); const usuario = userEvent.setup();
  render(<MisOrganizaciones token="fixture" alElegir={elegir} alRegistrar={vi.fn()} />);
  const boton = await screen.findByRole("button", { name: "Entrar a Donante fixture" });
  expect(elegir).not.toHaveBeenCalled();
  expect(screen.getByText("Suspendida")).toBeTruthy();
  await usuario.click(boton);
  await waitFor(() => expect(elegir).toHaveBeenCalledWith(otra));
  expect(fetch.mock.calls[1][0]).toBe(`/api/iam/organizaciones/${otra.id}`);
});

it("al cambiar organización no fuerza la entrada automática aunque solo haya una", async () => {
  const fetch = vi.fn().mockResolvedValue(Response.json({ organizaciones: [org] }));
  vi.stubGlobal("fetch", fetch); const elegir = vi.fn();
  render(<MisOrganizaciones token="fixture" seleccionarUnica={false} alElegir={elegir} alRegistrar={vi.fn()} />);
  await screen.findByRole("button", { name: `Entrar a ${org.nombre}` });
  expect(elegir).not.toHaveBeenCalled();
  expect(fetch).toHaveBeenCalledTimes(1);
});

it("sin membresías ofrece registrar y no inventa una organización", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json({ organizaciones: [] })));
  const elegir = vi.fn(); const registrar = vi.fn(); const usuario = userEvent.setup();
  render(<MisOrganizaciones token="fixture" alElegir={elegir} alRegistrar={registrar} />);
  await usuario.click(await screen.findByRole("button", { name: "Registrar mi organización" }));
  expect(registrar).toHaveBeenCalledTimes(1);
  expect(elegir).not.toHaveBeenCalled();
});

it("si revocaron el acceso entre la lista y la selección no abre el contexto", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValueOnce(Response.json({ organizaciones: [org] })).mockResolvedValueOnce(new Response("{}", { status: 404 })));
  const elegir = vi.fn(); const usuario = userEvent.setup();
  render(<MisOrganizaciones token="fixture" seleccionarUnica={false} alElegir={elegir} alRegistrar={vi.fn()} />);
  await usuario.click(await screen.findByRole("button", { name: `Entrar a ${org.nombre}` }));
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(elegir).not.toHaveBeenCalled();
});

it("un fallo del listado no equivale a no tener organizaciones y permite reintentar", async () => {
  const fetch = vi.fn().mockResolvedValueOnce(new Response("{}", { status: 503 })).mockResolvedValueOnce(Response.json({ organizaciones: [] }));
  vi.stubGlobal("fetch", fetch); const usuario = userEvent.setup();
  render(<MisOrganizaciones token="fixture" alElegir={vi.fn()} alRegistrar={vi.fn()} />);
  await screen.findByRole("alert");
  expect(screen.queryByText("Aún no tienes organizaciones asignadas")).toBeNull();
  await usuario.click(screen.getByRole("button", { name: "Actualizar organizaciones" }));
  expect(await screen.findByText("Aún no tienes organizaciones asignadas")).toBeTruthy();
});
