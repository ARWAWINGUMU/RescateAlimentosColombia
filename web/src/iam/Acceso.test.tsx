// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Acceso } from "./Acceso";

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

it("el acceso administrativo elige la vista pero no envía roles ni concede permisos", async () => {
  const sesion = { accessToken: "fixture-token", tokenType: "bearer", expiraEn: "2026-12-20T00:00:00Z" };
  const identidad = { usuarioId: "fixture-usuario", nombre: "Admin", administradorGlobal: true };
  const fetch = vi.fn().mockResolvedValueOnce(Response.json(sesion, { status: 201 })).mockResolvedValueOnce(Response.json(identidad));
  vi.stubGlobal("fetch", fetch);
  const recibir = vi.fn(); const usuario = userEvent.setup();
  render(<Acceso alIngresar={recibir} />);
  await usuario.click(screen.getByRole("button", { name: "Acceso para revisión administrativa" }));
  expect(screen.queryByRole("button", { name: "Registrarme" })).toBeNull();
  await usuario.type(screen.getByLabelText("Correo electrónico"), "admin@example.org");
  await usuario.type(screen.getByLabelText("Contraseña"), "fixture");
  await usuario.click(screen.getByRole("button", { name: "Ingresar a revisión" }));
  expect(recibir).toHaveBeenCalledWith(sesion, identidad, true);
  expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ correo: "admin@example.org", contrasena: "fixture" });
});

it("mantiene visible el UUID del registro al alternar entre acceso y registro", async () => {
  const id = "566e94fb-ac92-42ab-b4b6-295793bdc5dd";
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ id }), { status: 201 })));
  const usuario = userEvent.setup();
  render(<Acceso alIngresar={vi.fn()} />);
  await usuario.click(screen.getByRole("button", { name: "Registrarme" }));
  await usuario.type(screen.getByLabelText("Nombre"), "Persona fixture");
  await usuario.type(screen.getByLabelText("Correo electrónico"), "persona@example.org");
  await usuario.type(screen.getByLabelText("Contraseña"), "sintetica");
  await usuario.click(screen.getByRole("button", { name: "Crear cuenta" }));
  expect(await screen.findByText(id)).toBeTruthy();
  await usuario.click(screen.getByRole("button", { name: "Registrarme" }));
  expect(screen.getByText(id)).toBeTruthy();
  expect(screen.getByRole("button", { name: "Copiar identificador de usuario" })).toBeTruthy();
});

it("el formulario usa la sesión devuelta por IAM, no un perfil declarado", async () => {
  const sesion = { accessToken: "token-fixture", tokenType: "bearer", expiraEn: "2026-12-20T00:00:00Z" };
  const identidad = { usuarioId: "fixture-usuario", nombre: "Persona", administradorGlobal: false };
  const fetch = vi.fn().mockResolvedValueOnce(Response.json(sesion, { status: 201 })).mockResolvedValueOnce(Response.json(identidad));
  vi.stubGlobal("fetch", fetch);
  const recibir = vi.fn(); const usuario = userEvent.setup();
  render(<Acceso alIngresar={recibir} />);
  await usuario.type(screen.getByLabelText("Correo electrónico"), "persona@example.org");
  await usuario.type(screen.getByLabelText("Contraseña"), "sintetica");
  await usuario.click(screen.getByRole("button", { name: "Ingresar" }));
  expect(recibir).toHaveBeenCalledWith(sesion, identidad, false);
  expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ correo: "persona@example.org", contrasena: "sintetica" });
});

it("credenciales rechazadas no abren una sesión", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("{}", { status: 401 })));
  const recibir = vi.fn(); const usuario = userEvent.setup();
  render(<Acceso alIngresar={recibir} />);
  await usuario.type(screen.getByLabelText("Correo electrónico"), "persona@example.org");
  await usuario.type(screen.getByLabelText("Contraseña"), "incorrecta");
  await usuario.click(screen.getByRole("button", { name: "Ingresar" }));
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(recibir).not.toHaveBeenCalled();
});

it.each([false, "true", undefined])("no abre administración si el servidor no confirma el permiso: %s", async permiso => {
  const sesion = { accessToken: "fixture", tokenType: "bearer", expiraEn: "2026-12-20T00:00:00Z" };
  const fetch = vi.fn().mockResolvedValueOnce(Response.json(sesion, { status: 201 }))
    .mockResolvedValueOnce(Response.json({ usuarioId: "fixture", nombre: "Persona", administradorGlobal: permiso }))
    .mockResolvedValueOnce(new Response(null, { status: 204 }));
  vi.stubGlobal("fetch", fetch); const usuario = userEvent.setup(); const recibir = vi.fn();
  render(<Acceso alIngresar={recibir} />);
  await usuario.click(screen.getByRole("button", { name: "Acceso para revisión administrativa" }));
  await usuario.type(screen.getByLabelText("Correo electrónico"), "admin@example.org");
  await usuario.type(screen.getByLabelText("Contraseña"), "fixture");
  await usuario.click(screen.getByRole("button", { name: "Ingresar a revisión" }));
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(recibir).not.toHaveBeenCalled();
  expect(fetch.mock.calls[2][0]).toBe("/api/iam/sesiones/actual");
  expect(fetch.mock.calls[2][1].method).toBe("DELETE");
});
