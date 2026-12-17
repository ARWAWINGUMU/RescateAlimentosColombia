// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { OrganizacionInicial } from "./OrganizacionInicial";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

it("separa entrar, registrar y consultar y mantiene el borrador sin enviar solicitudes al navegar", async () => {
  const fetch = vi.fn(); vi.stubGlobal("fetch", fetch);
  const usuario = userEvent.setup();
  render(<OrganizacionInicial token="fixture-token" alElegir={vi.fn()} alAdministrar={vi.fn()} />);
  expect(screen.getByRole("button", { name: "Continuar" })).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Enviar solicitud de registro" })).toBeNull();
  await usuario.click(screen.getByRole("button", { name: /Registrar mi organización/ }));
  expect(screen.queryByRole("button", { name: "Continuar" })).toBeNull();
  await usuario.type(screen.getByLabelText("Nombre de la organización"), "Borrador fixture");
  await usuario.selectOptions(screen.getByLabelText("Tipo de identificación"), "NIT");
  await usuario.click(screen.getByRole("button", { name: /Consultar mi solicitud/ }));
  expect(screen.getByRole("button", { name: "Ver estado de mi solicitud" })).toBeTruthy();
  expect(screen.queryByRole("button", { name: "Enviar solicitud de registro" })).toBeNull();
  await usuario.click(screen.getByRole("button", { name: /Registrar mi organización/ }));
  expect((screen.getByLabelText("Nombre de la organización") as HTMLInputElement).value).toBe("Borrador fixture");
  expect((screen.getByLabelText("Tipo de identificación") as HTMLSelectElement).value).toBe("NIT");
  expect(fetch).not.toHaveBeenCalled();
});
