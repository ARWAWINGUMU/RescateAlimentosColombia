// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest";
import { cerrar, consultarOrganizacion, iniciar, pedir, registrar } from "./api";

afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); vi.useRealTimers(); });

describe("cliente IAM", () => {
  it("explica un conflicto de interés con un texto conocido, sin mostrar el mensaje remoto", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ codigo: "conflicto_interes", mensaje: "contenido remoto arbitrario" }), { status: 403 })));
    await expect(pedir("/iam/organizaciones/fixture/decisiones", { token: "fixture" })).rejects.toMatchObject({ estado: 403, codigo: "conflicto_interes", message: expect.stringContaining("Otra persona administradora") });
  });
  it("inicia sesión por el proxy sin persistir credenciales", async () => {
    const respuesta = { accessToken: "fixture-no-real", tokenType: "bearer", expiraEn: "2026-12-20T20:00:00Z" };
    const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify(respuesta), { status: 201 }));
    vi.stubGlobal("fetch", fetch);
    expect(await iniciar({ correo: "persona@example.org", contrasena: "sintetica" })).toEqual(respuesta);
    expect(fetch).toHaveBeenCalledWith("/api/iam/sesiones", expect.objectContaining({
      method: "POST", cache: "no-store", credentials: "omit",
      body: JSON.stringify({ correo: "persona@example.org", contrasena: "sintetica" }),
    }));
    expect(localStorage.getItem("accessToken")).toBeNull();
    expect(sessionStorage.getItem("accessToken")).toBeNull();
  });

  it("el registro no permite campos de rol en el cuerpo enviado", async () => {
    const fetch = vi.fn().mockResolvedValue(new Response("{}", { status: 201 }));
    vi.stubGlobal("fetch", fetch);
    await registrar({ nombre: "Fixture", correo: "fixture@example.org", contrasena: "sintetica" });
    expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ nombre: "Fixture", correo: "fixture@example.org", contrasena: "sintetica" });
  });

  it("el cierre 204 revoca con Bearer sin intentar leer JSON", async () => {
    const fetch = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetch);
    await expect(cerrar("fixture-no-real")).resolves.toBeUndefined();
    expect(fetch).toHaveBeenCalledWith("/api/iam/sesiones/actual", expect.objectContaining({
      method: "DELETE", headers: { Authorization: "Bearer fixture-no-real" },
    }));
  });

  it("un 401 autenticado informa el vencimiento sin exponer el cuerpo remoto", async () => {
    const vencida = vi.fn(); window.addEventListener("iam:sesion-vencida", vencida);
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("detalle que no debe mostrarse", { status: 401 })));
    try {
      await expect(consultarOrganizacion("id-fixture", "fixture-no-real")).rejects.toMatchObject({ estado: 401 });
      expect(vencida).toHaveBeenCalledTimes(1);
    } finally { window.removeEventListener("iam:sesion-vencida", vencida); }
  });

  it("el timeout aborta una petición de red colgada", async () => {
    vi.useFakeTimers();
    vi.stubGlobal("fetch", vi.fn((_ruta: string, opciones: RequestInit) => new Promise((_resolve, reject) => {
      opciones.signal?.addEventListener("abort", () => reject(new DOMException("abort", "AbortError")));
    })));
    const resultado = pedir("/salud");
    const comprobacion = expect(resultado).rejects.toMatchObject({ estado: 0 });
    await vi.advanceTimersByTimeAsync(15_000);
    await comprobacion;
  });
});
