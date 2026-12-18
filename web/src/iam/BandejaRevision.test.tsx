// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { BandejaRevision } from "./BandejaRevision";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
const solicitud = { id: "fixture", nombre: "Fundación fixture", perfil: "RECEPTORA", estado: "Pendiente", fechaSolicitud: "2026-12-17T10:00:00Z" };
it("lista solicitudes, busca y filtra en el servidor antes de paginar", async () => {
  const fetch = vi.fn().mockImplementation(async () => Response.json({ organizaciones: [solicitud], total: 1001 }));
  vi.stubGlobal("fetch", fetch); const abrir = vi.fn(); const usuario = userEvent.setup();
  render(<BandejaRevision token="fixture" alAbrir={abrir} />);
  await usuario.click(await screen.findByRole("button", { name: "Revisar Fundación fixture" }));
  expect(abrir).toHaveBeenCalledWith("fixture");
  expect(screen.getByRole("table")).toBeTruthy();
  expect(screen.getByText("Página 1 de 21")).toBeTruthy();
  await usuario.click(screen.getByRole("button", { name: "Página siguiente" }));
  await waitFor(() => expect(fetch.mock.lastCall?.[0]).toContain("pagina=1"));
  await screen.findByText("1001 solicitudes encontradas");
  await usuario.type(screen.getByRole("searchbox", { name: "Buscar organización" }), "pan & fruta");
  await usuario.click(screen.getByRole("button", { name: "Buscar" }));
  await waitFor(() => expect(fetch.mock.lastCall?.[0]).toContain("pagina=0&orden=recientes&busqueda=pan+%26+fruta&estado=Pendiente"));
  await usuario.click(screen.getByRole("button", { name: "Aprobadas" }));
  await waitFor(() => expect(fetch.mock.lastCall?.[0]).toContain("estado=Verificada"));
  await usuario.selectOptions(screen.getByLabelText("Ordenar por fecha"), "antiguas");
  await waitFor(() => expect(fetch.mock.lastCall?.[0]).toContain("orden=antiguas"));
  expect(fetch.mock.lastCall?.[1].headers).toEqual({ Authorization: "Bearer fixture" });
});
it("no presenta un rechazo de permisos como lista vacía", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json({ codigo: "administrador_requerido" }, { status: 403 })));
  render(<BandejaRevision token="fixture" alAbrir={vi.fn()} />);
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(screen.queryByText(/No hay solicitudes que coincidan/)).toBeNull();
});
it("ofrece recorrer los expedientes de la página y no inventa fechas", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json({ organizaciones: [solicitud, { ...solicitud, id: "segunda", nombre: "Segunda", fechaSolicitud: null }], total: 2 })));
  const abrir = vi.fn(); const usuario = userEvent.setup();
  render(<BandejaRevision token="fixture" alAbrir={abrir} />);
  await usuario.click(await screen.findByRole("button", { name: "Revisar Fundación fixture" }));
  await usuario.click(screen.getByRole("button", { name: "Siguiente solicitud" }));
  expect(abrir).toHaveBeenLastCalledWith("segunda");
  expect(screen.getByText("Sin fecha registrada")).toBeTruthy();
});