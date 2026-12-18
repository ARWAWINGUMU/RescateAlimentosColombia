// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { EspacioTrabajo } from "./EspacioTrabajo";
afterEach(cleanup);
it("abre la navegación lateral y permite cerrarla con Escape o al elegir", async () => {
  const navegar = vi.fn(); const usuario = userEvent.setup();
  render(<EspacioTrabajo vista="organizacion" navegar={navegar} nombreUsuario="Yeiner" acciones={null}><p>Contenido</p></EspacioTrabajo>);
  const control = screen.getByRole("button", { name: "☰ Menú" });
  await usuario.click(control);
  expect(control.getAttribute("aria-expanded")).toBe("true");
  await usuario.keyboard("{Escape}");
  expect(control).toBe(document.activeElement);
  expect(control.getAttribute("aria-expanded")).toBe("false");
  await usuario.click(control);
  await usuario.click(screen.getByRole("button", { name: "Mis solicitudes" }));
  expect(navegar).toHaveBeenCalledWith("organizacion");
  expect(control.getAttribute("aria-expanded")).toBe("false");
});
it("agrupa las acciones y cierra el desplegable con Escape, fuera y al elegir", async () => {
  const salir = vi.fn(); const usuario = userEvent.setup();
  render(<EspacioTrabajo vista="inicio" navegar={vi.fn()} nombreUsuario="Yeiner" acciones={<button onClick={salir}>Cerrar sesión</button>}><p>Contenido</p></EspacioTrabajo>);
  expect(screen.queryByRole("button", { name: "Cerrar sesión" })).toBeNull();
  const perfil = screen.getByRole("button", { name: "Menú de cuenta de Yeiner" });
  await usuario.click(perfil);
  expect(perfil.getAttribute("aria-expanded")).toBe("true");
  await usuario.keyboard("{Escape}");
  expect(perfil).toBe(document.activeElement);
  expect(screen.queryByRole("button", { name: "Cerrar sesión" })).toBeNull();
  await usuario.click(perfil); await usuario.click(screen.getByText("Contenido"));
  expect(perfil.getAttribute("aria-expanded")).toBe("false");
  await usuario.click(perfil); await usuario.click(screen.getByRole("button", { name: "Cerrar sesión" }));
  expect(salir).toHaveBeenCalledOnce();
  expect(perfil.getAttribute("aria-expanded")).toBe("false");
});
