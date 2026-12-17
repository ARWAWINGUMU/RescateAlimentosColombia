// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Organizaciones } from "./Organizaciones";

vi.mock("./BandejaRevision", () => ({ BandejaRevision: () => null }));

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
const id = "e6f2f96a-21fe-4f5b-9117-f3ed879700c5";
const evidencia = "10b3fe01-cb92-41b5-952d-4f693e1a2414";
const org = { id, nombre: "Fixture", perfil: "RECEPTORA", estado: "Pendiente", version: 4, municipio: "Funza", evidencias: [
  { id: evidencia, criterio: "ESAL", resultado: "Aceptada", tipo: "Fixture", emisor: "Fixture", referencia: "ref-fixture", usuarioRepresentadoId: null },
] };

it.each([["NIT", "NIT"], ["CC", "CC"], ["CE", "CE"], ["OTRO", "Documento fixture"]])("envía el tipo %s escogido sin cambiar el contrato de solicitud", async (opcion, esperado) => {
  const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify(org), { status: 201 }));
  vi.stubGlobal("fetch", fetch);
  const usuario = userEvent.setup();
  render(<Organizaciones token="fixture-token" modo="solicitar" />);
  await usuario.type(screen.getByLabelText("Nombre de la organización"), "Fundación fixture");
  await usuario.selectOptions(screen.getByLabelText("¿Cómo participará?"), "RECEPTORA");
  await usuario.selectOptions(screen.getByLabelText("Tipo de identificación"), opcion);
  if (opcion === "OTRO") await usuario.type(screen.getByLabelText("Indica el tipo de identificación"), esperado);
  await usuario.type(screen.getByLabelText("Número de identificación"), "901000123");
  await usuario.type(screen.getByLabelText("Contacto"), "fixture@example.org");
  await usuario.click(screen.getByRole("button", { name: "Enviar solicitud de registro" }));
  expect(await screen.findByText(/Recibimos tu solicitud/)).toBeTruthy();
  const [ruta, opciones] = fetch.mock.calls[0];
  expect(ruta).toBe("/api/iam/organizaciones");
  expect(JSON.parse(opciones.body)).toEqual({ nombre: "Fundación fixture", perfil: "RECEPTORA", identificacionTipo: esperado, identificacionValor: "901000123", municipio: "Funza", contacto: "fixture@example.org" });
  expect(screen.getByText(id)).toBeTruthy();
});

it("la vista administrativa respeta el 403 del backend y no habilita decisiones", async () => {
  const fetch = vi.fn().mockResolvedValue(new Response("{}", { status: 403 }));
  vi.stubGlobal("fetch", fetch);
  const usuario = userEvent.setup();
  render(<Organizaciones token="fixture-token" administrativa />);
  await usuario.click(screen.getByText("Otras opciones: consultar por código"));
  await usuario.type(screen.getByLabelText("Consultar expediente por identificador"), id);
  await usuario.click(screen.getByRole("button", { name: "Consultar expediente" }));
  expect((await screen.findByRole("alert")).textContent).toContain("No tienes permiso");
  expect(screen.queryByRole("button", { name: "Registrar decisión" })).toBeNull();
  expect(fetch).toHaveBeenCalledTimes(1);
});

it("envía la versión consultada, la evidencia y la decisión explícita", async () => {
  const fetch = vi.fn().mockImplementation(async (_ruta: string, opciones: RequestInit) => {
    return new Response(JSON.stringify(opciones.method === "POST"
      ? { organizacion: { ...org, estado: "Verificada", version: 5 }, decisionId: "decision-fixture" }
      : org));
  });
  vi.stubGlobal("fetch", fetch); const usuario = userEvent.setup();
  render(<Organizaciones token="fixture-token" administrativa />);
  await usuario.click(screen.getByText("Otras opciones: consultar por código"));
  await usuario.type(screen.getByLabelText("Consultar expediente por identificador"), id);
  await usuario.click(screen.getByRole("button", { name: "Consultar expediente" }));
  await usuario.click(await screen.findByRole("button", { name: "3. Decisión" }));
  await screen.findByRole("button", { name: "Registrar decisión" });
  await usuario.click(screen.getByRole("checkbox", { name: "ESAL · Aceptada" }));
  await usuario.type(screen.getByLabelText("Motivo", { exact: true }), "Revisión fixture");
  await usuario.selectOptions(screen.getByLabelText("Decisión"), "aprobar");
  await usuario.click(screen.getByRole("button", { name: "Registrar decisión" }));
  expect(await screen.findByText("Decisión registrada con su historial de auditoría.")).toBeTruthy();
  const [ruta, opciones] = fetch.mock.calls[1];
  expect(ruta).toBe(`/api/iam/organizaciones/${id}/decisiones`);
  expect(JSON.parse(opciones.body)).toEqual({ versionEsperada: 4, aprobar: true, motivo: "Revisión fixture", evidenciaIds: [evidencia] });
  expect(screen.getByText(/Fixture · Verificada/)).toBeTruthy();
});

it("un conflicto de versión conserva el expediente y solicita actualizar", async () => {
  const fetch = vi.fn().mockResolvedValueOnce(new Response(JSON.stringify(org)))
    .mockResolvedValueOnce(new Response("{}", { status: 409 }));
  vi.stubGlobal("fetch", fetch); const usuario = userEvent.setup();
  render(<Organizaciones token="fixture-token" administrativa />);
  await usuario.click(screen.getByText("Otras opciones: consultar por código"));
  await usuario.type(screen.getByLabelText("Consultar expediente por identificador"), id);
  await usuario.click(screen.getByRole("button", { name: "Consultar expediente" }));
  await usuario.click(await screen.findByRole("button", { name: "3. Decisión" }));
  await screen.findByRole("button", { name: "Registrar decisión" });
  await usuario.type(screen.getByLabelText("Motivo", { exact: true }), "Revisión fixture");
  await usuario.selectOptions(screen.getByLabelText("Decisión"), "aprobar");
  await usuario.click(screen.getByRole("button", { name: "Registrar decisión" }));
  expect((await screen.findByRole("alert")).textContent).toContain("Actualiza");
  expect(screen.getByText(/Fixture · Pendiente/)).toBeTruthy();
  expect(fetch).toHaveBeenCalledTimes(2);
});

it("un intento de decisión sin rol administrativo no confirma una aprobación ni cambia el expediente", async () => {
  const fetch = vi.fn().mockResolvedValueOnce(new Response(JSON.stringify(org)))
    .mockResolvedValueOnce(new Response(JSON.stringify({ codigo: "administrador_requerido" }), { status: 403 }));
  vi.stubGlobal("fetch", fetch); const usuario = userEvent.setup();
  render(<Organizaciones token="fixture-token" administrativa />);
  await usuario.click(screen.getByText("Otras opciones: consultar por código"));
  await usuario.type(screen.getByLabelText("Consultar expediente por identificador"), id);
  await usuario.click(screen.getByRole("button", { name: "Consultar expediente" }));
  await usuario.click(await screen.findByRole("button", { name: "3. Decisión" }));
  await screen.findByRole("button", { name: "Registrar decisión" });
  await usuario.type(screen.getByLabelText("Motivo", { exact: true }), "Intento fixture");
  await usuario.selectOptions(screen.getByLabelText("Decisión"), "aprobar");
  await usuario.click(screen.getByRole("button", { name: "Registrar decisión" }));
  expect((await screen.findByRole("alert")).textContent).toContain("no tiene permisos administrativos");
  expect(screen.queryByText("Decisión registrada con su historial de auditoría.")).toBeNull();
  expect(screen.getByText(/Fixture · Pendiente/)).toBeTruthy();
});

it("rechazar envía false y no se convierte en una aprobación por defecto", async () => {
  const fetch = vi.fn().mockResolvedValueOnce(new Response(JSON.stringify(org)))
    .mockResolvedValueOnce(new Response(JSON.stringify({ organizacion: { ...org, estado: "Rechazada", version: 5 }, decisionId: "rechazo-fixture" })));
  vi.stubGlobal("fetch", fetch); const usuario = userEvent.setup();
  render(<Organizaciones token="fixture" administrativa />);
  await usuario.click(screen.getByText("Otras opciones: consultar por código"));
  await usuario.type(screen.getByLabelText("Consultar expediente por identificador"), id);
  await usuario.click(screen.getByRole("button", { name: "Consultar expediente" }));
  await usuario.click(await screen.findByRole("button", { name: "3. Decisión" }));
  await screen.findByRole("button", { name: "Registrar decisión" });
  await usuario.type(screen.getByLabelText("Motivo", { exact: true }), "Falta documentación");
  await usuario.click(screen.getByRole("button", { name: "Registrar decisión" }));
  expect(fetch).toHaveBeenCalledTimes(1);
  await usuario.selectOptions(screen.getByLabelText("Decisión"), "rechazar");
  await usuario.click(screen.getByRole("button", { name: "Registrar decisión" }));
  expect(await screen.findByText(/Fixture · Rechazada/)).toBeTruthy();
  expect(JSON.parse(fetch.mock.calls[1][1].body)).toEqual({ versionEsperada: 4, aprobar: false, motivo: "Falta documentación", evidenciaIds: [] });
});

it("asignar representante envía el UUID del usuario y las dos evidencias, no el perfil elegido en la UI", async () => {
  const usuarioId = "24b31081-e6d5-4b27-8dd2-81265ab86aa1";
  const identidadId = "10b3fe01-cb92-41b5-952d-4f693e1a2414";
  const representacionId = "64b31081-e6d5-4b27-8dd2-81265ab86aa1";
  const expediente = { ...org, evidencias: [
    { ...org.evidencias[0], id: identidadId, criterio: "IDENTIDAD", usuarioRepresentadoId: usuarioId },
    { ...org.evidencias[0], id: representacionId, criterio: "REPRESENTACION", usuarioRepresentadoId: usuarioId },
  ] };
  const fetch = vi.fn().mockResolvedValueOnce(new Response(JSON.stringify(expediente)))
    .mockResolvedValueOnce(new Response(JSON.stringify({ ...expediente, version: 5 })));
  vi.stubGlobal("fetch", fetch); const usuario = userEvent.setup();
  render(<Organizaciones token="fixture" administrativa />);
  await usuario.click(screen.getByText("Otras opciones: consultar por código"));
  await usuario.type(screen.getByLabelText("Consultar expediente por identificador"), id);
  await usuario.click(screen.getByRole("button", { name: "Consultar expediente" }));
  await usuario.click(await screen.findByRole("button", { name: "2. Representante" }));
  await screen.findByRole("button", { name: "Asignar representante" });
  await usuario.type(screen.getByLabelText("Identificador del usuario"), usuarioId);
  await usuario.click(screen.getByRole("checkbox", { name: `IDENTIDAD · Usuario ${usuarioId}` }));
  await usuario.click(screen.getByRole("checkbox", { name: `REPRESENTACION · Usuario ${usuarioId}` }));
  await usuario.type(screen.getByLabelText("Motivo de la representación"), "Documentación revisada");
  await usuario.click(screen.getByRole("button", { name: "Asignar representante" }));
  expect(await screen.findByText(/Representante asignado/)).toBeTruthy();
  expect(fetch.mock.calls[1][0]).toBe(`/api/iam/organizaciones/${id}/representantes`);
  expect(JSON.parse(fetch.mock.calls[1][1].body)).toEqual({ versionEsperada: 4, usuarioId, motivo: "Documentación revisada", evidenciaIds: [identidadId, representacionId] });
});

it("registrar evidencia envía su revisión y su vínculo al usuario", async () => {
  const usuarioId = "24b31081-e6d5-4b27-8dd2-81265ab86aa1";
  const fetch = vi.fn().mockResolvedValueOnce(new Response(JSON.stringify(org)))
    .mockResolvedValueOnce(new Response(JSON.stringify({ ...org, version: 5 })));
  vi.stubGlobal("fetch", fetch); const usuario = userEvent.setup();
  render(<Organizaciones token="fixture" administrativa />);
  await usuario.click(screen.getByText("Otras opciones: consultar por código"));
  await usuario.type(screen.getByLabelText("Consultar expediente por identificador"), id);
  await usuario.click(screen.getByRole("button", { name: "Consultar expediente" }));
  await screen.findByRole("button", { name: "Registrar evidencia" });
  await usuario.selectOptions(screen.getByLabelText("Criterio"), "REPRESENTACION");
  await usuario.type(screen.getByLabelText("Referencia documental"), "Referencia sintética");
  await usuario.type(screen.getByLabelText("Tipo de documento"), "Autorización");
  await usuario.type(screen.getByLabelText("Emisor"), "Entidad fixture");
  await usuario.type(screen.getByLabelText("Fecha de emisión"), "2026-12-16");
  await usuario.type(screen.getByLabelText("Identificador del representante (si aplica)"), usuarioId);
  await usuario.selectOptions(screen.getByLabelText("Resultado"), "Aceptada");
  await usuario.click(screen.getByRole("button", { name: "Registrar evidencia" }));
  expect(await screen.findByText("Evidencia registrada.")).toBeTruthy();
  expect(fetch.mock.calls[1][0]).toBe(`/api/iam/organizaciones/${id}/evidencias`);
  expect(JSON.parse(fetch.mock.calls[1][1].body)).toEqual({ versionEsperada: 4, criterio: "REPRESENTACION", referencia: "Referencia sintética", tipo: "Autorización", emisor: "Entidad fixture", fechaEmision: "2026-12-16", resultado: "Aceptada", usuarioRepresentadoId: usuarioId });
});
