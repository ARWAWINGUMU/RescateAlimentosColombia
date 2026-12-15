// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Reservas } from "./Reservas";

const sesion = { token: "fixture", organizacion: "org", perfil: "RECEPTORA" } as const;
const aviso = { version: "v1", texto: "Aviso sintético para pruebas" };
const recogida = {
  reservaId: "res-1", loteId: "lote", estado: "recogida", unidad: "kg",
  cantidadReservada: 8, cantidadEntregada: 6, cantidadFaltante: 2
};

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

function iniciar() {
  const post = vi.fn(async (_ruta: string, _opciones: RequestInit) =>
    Response.json({ reservaId: "res-1", estado: "cerrada" }));
  vi.stubGlobal("fetch", async (ruta: string, opciones: RequestInit) =>
    opciones.method === "POST" ? post(ruta, opciones) :
      Response.json({ reservas: [recogida], total: 1 }));
  return { usuario: userEvent.setup(), post };
}

it("sin aviso vigente no permite confirmar la recepción", async () => {
  const { post } = iniciar();
  render(<Reservas sesion={sesion} />);
  await screen.findByText(/Falta el aviso vigente/);
  expect(screen.queryByRole("button", { name: "Confirmar recepción" })).toBeNull();
  expect(post).not.toHaveBeenCalled();
});

it("exige aceptación y confirma lo entregado sin duplicar el faltante", async () => {
  const { usuario, post } = iniciar();
  render(<Reservas sesion={sesion} aviso={aviso} />);
  const boton = await screen.findByRole("button", { name: "Confirmar recepción" });
  await usuario.click(boton);
  expect(post).not.toHaveBeenCalled();
  await usuario.click(screen.getByRole("checkbox"));
  await usuario.click(boton);
  expect(post).toHaveBeenCalledTimes(1);
  const [ruta, opciones] = post.mock.calls[0];
  expect(ruta).toBe("/api/reservas/res-1/confirmaciones");
  expect(JSON.parse(String(opciones.body))).toEqual({
    cantidadRecibida: 6, costoTransporte: 0, versionAvisoAceptada: "v1"
  });
});

it("impide justificar con espacios una recepción menor y acepta la descripción", async () => {
  const { usuario, post } = iniciar();
  render(<Reservas sesion={sesion} aviso={aviso} />);
  const cantidad = await screen.findByLabelText("Cantidad recibida");
  await usuario.clear(cantidad);
  await usuario.type(cantidad, "5");
  await usuario.click(screen.getByRole("checkbox"));
  const motivo = screen.getByLabelText("Descripción del faltante");
  await usuario.type(motivo, "   ");
  const boton = screen.getByRole("button", { name: "Confirmar recepción" });
  await usuario.click(boton);
  await screen.findByText(/Describe el faltante/);
  expect(post).not.toHaveBeenCalled();
  await usuario.type(motivo, "Falta un kilo");
  await usuario.click(boton);
  expect(JSON.parse(String(post.mock.calls[0][1].body))).toMatchObject({
    cantidadRecibida: 5, novedad: { tipo: "faltante", descripcion: "Falta un kilo" }
  });
});

it("reintenta la recogida tras un 503 con la misma clave y limpia el código", async () => {
  const { usuario, post } = iniciar();
  post.mockResolvedValueOnce(new Response(null, { status: 503 }))
    .mockResolvedValueOnce(Response.json(recogida));
  render(<Reservas sesion={{ ...sesion, perfil: "DONANTE" }} />);
  await usuario.type(screen.getByLabelText("Identificador de reserva"), "res-1");
  const codigo = screen.getByLabelText("Código de recogida") as HTMLInputElement;
  await usuario.type(codigo, "prueba");
  await usuario.type(screen.getByLabelText("Cantidad entregada"), "6");
  await usuario.click(screen.getByRole("checkbox"));
  const boton = screen.getByRole("button", { name: "Registrar recogida" });
  await usuario.click(boton);
  await screen.findByText(/Servicio temporalmente/);
  await usuario.click(boton);
  await screen.findByText(/res-1 · recogida/);
  expect(post).toHaveBeenCalledTimes(2);
  const claves = post.mock.calls.map(([ruta, opciones]) => {
    expect(ruta).toBe("/api/reservas/res-1/recogidas");
    return new Headers(opciones.headers).get("Idempotency-Key");
  });
  expect(claves[0]).toBeTruthy();
  expect(claves[0]).toBe(claves[1]);
  expect(codigo.value).toBe("");
});

it("conserva el estado visible y lo asocia a la tarjeta correspondiente", async () => {
  iniciar();
  render(<Reservas sesion={sesion} />);
  const tarjeta = await screen.findByRole("article");
  expect(tarjeta.dataset.estado).toBe("recogida");
  expect(tarjeta.textContent).toContain("8 kg · recogida");
});
