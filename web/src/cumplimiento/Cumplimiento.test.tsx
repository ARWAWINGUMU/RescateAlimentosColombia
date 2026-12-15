// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Cumplimiento } from "./Cumplimiento";
import { ResultadoPrevalidacion } from "./Prevalidacion";
import type { Expediente, Prevalidacion } from "./api";

const donante = { token: "fixture", organizacion: "org-donante", perfil: "DONANTE" };
const administrador = { token: "fixture", organizacion: "", perfil: "ADMINISTRADOR" };

const prevalidacion: Prevalidacion = {
  prevalidacionId: "pre-1", loteId: "lote-1", modo: "IA", estado: "Completada", motivoDegradacion: null,
  datosExtraidos: { producto: "Pan tajado", fechaLimite: "2026-12-20", tipoFecha: "vencimiento", porConfirmar: true },
  creadaEn: "2026-12-14T15:00:00+00:00",
  aviso: "Resultado consultivo: no aprueba ni rechaza el lote (RN-12).",
  hallazgos: [
    { codigo: "fecha_cercana", origen: "Regla", severidad: "Advertencia", mensaje: "Vence en menos de 5 días", regla: "RN-10",
      citas: [{ fragmentoId: "f1", norma: "Ley 1990 de 2019", seccion: "Art. 8", url: "https://example.org/ley" }] },
    { codigo: "cita_rara", origen: "IA", severidad: "Informativo", mensaje: "Revisar rotulado", regla: null,
      citas: [{ fragmentoId: "f2", norma: "Norma sintética", seccion: "Art. 1", url: "javascript:alert(1)" }] },
  ],
};
const registro = {
  secuencia: 1, idEvento: "ev-1", tipo: "DonacionPublicada", contexto: "DON", agregadoId: "don-1", actorId: "usuario-1",
  ocurridoEn: "2026-12-14T15:00:00+00:00", registradoEn: "2026-12-14T15:00:01+00:00",
  datos: { cantidad: "8" }, huellaAnterior: "0".repeat(8), huella: "abc123",
};
const expediente = (integra: boolean): Expediente => ({
  identificador: "don-1", registros: [registro],
  integridad: { integra, primerRegistroRoto: integra ? null : 1, verificados: integra ? 1 : 0 },
});

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

function red(respuesta: () => Response) {
  const fetch = vi.fn(async (_ruta: string, _opciones: RequestInit) => respuesta());
  vi.stubGlobal("fetch", fetch);
  return { fetch, usuario: userEvent.setup() };
}

it("el donante prevalida con su organización y ve el resultado consultivo con sus fuentes", async () => {
  const { fetch, usuario } = red(() => Response.json(prevalidacion, { status: 201 }));
  render(<Cumplimiento sesion={donante} />);
  await usuario.selectOptions(screen.getByLabelText("Categoría"), "CAT-01");
  await usuario.type(screen.getByLabelText("Descripción del alimento"), "Pan tajado");
  await usuario.type(screen.getByLabelText("Cantidad"), "8.5");
  await usuario.selectOptions(screen.getByLabelText("Unidad"), "kg");
  await usuario.type(screen.getByLabelText("Fecha límite"), "2026-12-20");
  await usuario.click(screen.getByRole("button", { name: "Prevalidar lote" }));

  await screen.findByText(/no aprueba ni rechaza el lote/);
  const [ruta, opciones] = fetch.mock.calls[0];
  expect(ruta).toBe("/api/prevalidaciones");
  expect(opciones.method).toBe("POST");
  expect(opciones.headers).toMatchObject({ Authorization: "Bearer fixture", "X-Organizacion-Id": "org-donante" });
  expect(JSON.parse(String(opciones.body))).toEqual({
    categoria: "CAT-01", descripcion: "Pan tajado", cantidad: "8.5", unidad: "kg",
    fechaLimite: "2026-12-20", tipoFecha: "vencimiento",
  });
  expect(screen.getByText(/Advertencia · Vence en menos de 5 días/)).toBeTruthy();
  expect(screen.getByText(/por confirmar/)).toBeTruthy();
  expect(screen.getByRole("link", { name: "Ley 1990 de 2019, Art. 8" }).getAttribute("href")).toBe("https://example.org/ley");
});

it("una cita cuya URL no es https se muestra como texto, sin enlace", () => {
  render(<ResultadoPrevalidacion resultado={prevalidacion} />);
  expect(screen.getByText(/Norma sintética, Art. 1/)).toBeTruthy();
  expect(screen.getAllByRole("link")).toHaveLength(1);
});

it("el administrador consulta un expediente sin cabecera de organización y no puede prevalidar", async () => {
  const { fetch, usuario } = red(() => Response.json(expediente(true)));
  render(<Cumplimiento sesion={administrador} />);
  expect(screen.queryByRole("button", { name: "Prevalidar lote" })).toBeNull();
  await usuario.type(screen.getByLabelText("Identificador de donación, lote o reserva"), "don-1");
  await usuario.click(screen.getByRole("button", { name: "Consultar expediente" }));

  await screen.findByText("Cadena de auditoría íntegra: 1 registros verificados en total.");
  const [ruta, opciones] = fetch.mock.calls[0];
  expect(ruta).toBe("/api/auditoria/expedientes/don-1");
  expect(opciones.method).toBe("GET");
  expect(opciones.headers).toEqual({ Authorization: "Bearer fixture" });
  expect(screen.getByText(/#1 · DonacionPublicada/)).toBeTruthy();
});

it("advierte cuando la cadena de auditoría está alterada", async () => {
  const { usuario } = red(() => Response.json(expediente(false)));
  render(<Cumplimiento sesion={administrador} />);
  await usuario.type(screen.getByLabelText("Identificador de donación, lote o reserva"), "don-1");
  await usuario.click(screen.getByRole("button", { name: "Consultar expediente" }));
  expect((await screen.findByText(/Cadena alterada desde el registro 1/)).className).toBe("error");
});

it("la receptora solo ve el expediente y un 404 no revela si el identificador existe", async () => {
  const { usuario } = red(() => Response.json({ codigo: "expediente_no_encontrado" }, { status: 404 }));
  render(<Cumplimiento sesion={{ token: "fixture", organizacion: "org-receptora", perfil: "RECEPTORA" }} />);
  expect(screen.queryByText("Prevalidación de lotes")).toBeNull();
  await usuario.type(screen.getByLabelText("Identificador de donación, lote o reserva"), "ajeno");
  await usuario.click(screen.getByRole("button", { name: "Consultar expediente" }));
  expect((await screen.findByRole("alert")).textContent).toBe("No se encontró o no está disponible para tu organización.");
});

it("un 401 avisa a la aplicación para volver al acceso", async () => {
  const { usuario } = red(() => new Response("{}", { status: 401 }));
  const vencida = vi.fn();
  window.addEventListener("iam:sesion-vencida", vencida, { once: true });
  render(<Cumplimiento sesion={administrador} />);
  await usuario.type(screen.getByLabelText("Identificador de una prevalidación existente"), "pre-1");
  await usuario.click(screen.getByRole("button", { name: "Consultar prevalidación" }));
  await screen.findByRole("alert");
  expect(vencida).toHaveBeenCalledOnce();
});

it("envía la foto de la etiqueta en base64 con su tipo", async () => {
  const { fetch, usuario } = red(() => Response.json(prevalidacion, { status: 201 }));
  render(<Cumplimiento sesion={donante} />);
  await usuario.selectOptions(screen.getByLabelText("Categoría"), "CAT-01");
  await usuario.type(screen.getByLabelText("Descripción del alimento"), "Pan");
  await usuario.type(screen.getByLabelText("Cantidad"), "1");
  await usuario.selectOptions(screen.getByLabelText("Unidad"), "kg");
  await usuario.type(screen.getByLabelText("Fecha límite"), "2026-12-20");
  await usuario.upload(screen.getByLabelText(/Foto de la etiqueta/), new File(["hola"], "etiqueta.png", { type: "image/png" }));
  await usuario.click(screen.getByRole("button", { name: "Prevalidar lote" }));
  await screen.findByLabelText("Resultado de la prevalidación");
  expect(JSON.parse(String(fetch.mock.calls[0][1].body)).imagen).toEqual({ mime: "image/png", base64: "aG9sYQ==" });
});

it("rechaza en el navegador una imagen de tipo no admitido sin llamar a la API", async () => {
  const { fetch, usuario } = red(() => Response.json(prevalidacion, { status: 201 }));
  render(<Cumplimiento sesion={donante} />);
  await usuario.selectOptions(screen.getByLabelText("Categoría"), "CAT-01");
  await usuario.type(screen.getByLabelText("Descripción del alimento"), "Pan");
  await usuario.type(screen.getByLabelText("Cantidad"), "1");
  await usuario.selectOptions(screen.getByLabelText("Unidad"), "kg");
  await usuario.type(screen.getByLabelText("Fecha límite"), "2026-12-20");
  const archivo = new File(["x"], "etiqueta.gif", { type: "image/gif" });
  await userEvent.setup({ applyAccept: false }).upload(screen.getByLabelText(/Foto de la etiqueta/), archivo);
  await usuario.click(screen.getByRole("button", { name: "Prevalidar lote" }));
  expect((await screen.findByRole("alert")).textContent).toBe("La imagen debe ser JPEG, PNG o WebP.");
  expect(fetch).not.toHaveBeenCalled();
});

it("si la foto no se puede leer, lo informa y no llama a la API", async () => {
  const { fetch, usuario } = red(() => Response.json(prevalidacion, { status: 201 }));
  vi.stubGlobal("FileReader", class {
    onerror?: () => void;
    readAsDataURL() { queueMicrotask(() => this.onerror?.()); }
  });
  render(<Cumplimiento sesion={donante} />);
  await usuario.selectOptions(screen.getByLabelText("Categoría"), "CAT-01");
  await usuario.type(screen.getByLabelText("Descripción del alimento"), "Pan");
  await usuario.type(screen.getByLabelText("Cantidad"), "1");
  await usuario.selectOptions(screen.getByLabelText("Unidad"), "kg");
  await usuario.type(screen.getByLabelText("Fecha límite"), "2026-12-20");
  await usuario.upload(screen.getByLabelText(/Foto de la etiqueta/), new File(["x"], "etiqueta.png", { type: "image/png" }));
  await usuario.click(screen.getByRole("button", { name: "Prevalidar lote" }));
  expect((await screen.findByRole("alert")).textContent).toBe("No se pudo leer la imagen.");
  expect(fetch).not.toHaveBeenCalled();
});

it("abre el expediente del identificador recibido sin que el usuario lo escriba", async () => {
  const { fetch } = red(() => Response.json(expediente(true)));
  render(<Cumplimiento sesion={administrador} expediente="don-1" />);
  await screen.findByText(/#1 · DonacionPublicada/);
  expect(fetch.mock.calls[0][0]).toBe("/api/auditoria/expedientes/don-1");
  expect((screen.getByLabelText("Identificador de donación, lote o reserva") as HTMLInputElement).value).toBe("don-1");
});

it("prellena la prevalidación con el lote recibido", () => {
  red(() => Response.json(prevalidacion, { status: 201 }));
  render(<Cumplimiento sesion={donante} lote={{ loteId: "lote-9", categoria: "CAT-02", descripcion: "Leche", cantidad: "12", unidad: "l", fechaLimite: "2026-12-24" }} />);
  expect((screen.getByLabelText("Categoría") as HTMLSelectElement).value).toBe("CAT-02");
  expect((screen.getByLabelText("Descripción del alimento") as HTMLTextAreaElement).value).toBe("Leche");
  expect((screen.getByLabelText("Cantidad") as HTMLInputElement).value).toBe("12");
  expect((screen.getByLabelText("Identificador del lote (opcional)") as HTMLInputElement).value).toBe("lote-9");
});
