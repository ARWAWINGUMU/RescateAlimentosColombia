// @vitest-environment jsdom
import { expect, it } from "vitest";
import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

it("reserva, recoge y cierra una entrega simulada de dos kilos", async () => {
  document.body.innerHTML = '<div id="root"></div>';
  const original = window.fetch;
  const usuario = userEvent.setup();
  const boton = (name: string) => screen.getByRole("button", { name });
  try {
    await import("./demo");
    await usuario.type(await screen.findByLabelText("Cantidad a reservar"), "2");
    await usuario.click(boton("Reservar"));
    const codigo = (await screen.findByText(/^\d{6}$/)).textContent!;
    expect(screen.getByText("8 kg")).toBeTruthy();
    await usuario.click(boton("Donante"));
    await usuario.type(screen.getByLabelText("Identificador de reserva"), "RES-101");
    await usuario.type(screen.getByLabelText("Código de recogida"), codigo);
    await usuario.type(screen.getByLabelText("Cantidad entregada"), "2");
    await usuario.click(screen.getByRole("checkbox"));
    await usuario.click(boton("Registrar recogida"));
    await screen.findByText(/RES-101 · recogida/);
    await usuario.click(boton("Receptora"));
    await usuario.click(await screen.findByRole("checkbox"));
    await usuario.click(boton("Confirmar recepción"));
    await screen.findByText(/RES-101 · cerrada/);
    expect(screen.getByText("8 kg")).toBeTruthy();
    expect(screen.getByText("Completadas").textContent).toContain("1");
  } finally {
    window.fetch = original;
  }
});
