// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { BandejaRevision } from "./BandejaRevision";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
it("abre un expediente desde la tarjeta sin introducir códigos", async () => {
  const fetch = vi.fn().mockResolvedValue(Response.json({ organizaciones: [{ id: "fixture", nombre: "Fundación fixture", perfil: "RECEPTORA", estado: "Pendiente" }] }));
  vi.stubGlobal("fetch", fetch); const abrir = vi.fn(); const usuario = userEvent.setup();
  render(<BandejaRevision token="fixture" alAbrir={abrir} />);
  await usuario.click(await screen.findByRole("button", { name: "Revisar Fundación fixture" }));
  expect(abrir).toHaveBeenCalledWith("fixture");
  expect(screen.queryByRole("textbox")).toBeNull();
  expect(fetch.mock.calls[0][0]).toBe("/api/iam/revision/solicitudes?pagina=0");
  expect(screen.getByText("Pendiente")).toBeTruthy();
});
it("no presenta un rechazo de permisos como bandeja vacía", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json({ codigo: "administrador_requerido" }, { status: 403 })));
  render(<BandejaRevision token="fixture" alAbrir={vi.fn()} />);
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(screen.queryByText("No hay solicitudes en esta página.")).toBeNull();
});
