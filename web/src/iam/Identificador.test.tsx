// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Identificador } from "./Identificador";

afterEach(() => { cleanup(); vi.restoreAllMocks(); });

it("copia exactamente el UUID mostrado, sin modificarlo", async () => {
  const usuario = userEvent.setup();
  const copiar = vi.spyOn(navigator.clipboard, "writeText").mockResolvedValue();
  const id = "566e94fb-ac92-42ab-b4b6-295793bdc5dd";
  render(<Identificador etiqueta="Identificador de usuario" valor={id} />);
  await usuario.click(screen.getByRole("button", { name: "Copiar identificador de usuario" }));
  expect(copiar).toHaveBeenCalledWith(id);
  expect(screen.getByRole("status").textContent).toBe("Identificador copiado.");
  expect(screen.getByText(id)).toBeTruthy();
});

it("conserva el ID y ofrece copia manual si el portapapeles falla", async () => {
  const usuario = userEvent.setup();
  vi.spyOn(navigator.clipboard, "writeText").mockRejectedValue(new Error("denegado"));
  render(<Identificador etiqueta="Identificador de organización" valor="id-publico" />);
  await usuario.click(screen.getByRole("button", { name: "Copiar identificador de organización" }));
  expect(screen.getByRole("status").textContent).toContain("manualmente");
  expect(screen.getByText("id-publico")).toBeTruthy();
});
