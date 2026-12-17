// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { DonacionesRecientes } from "./DonacionesRecientes";
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
const lote = { loteId: "lote-1", alimento: "Pan integral", categoria: "CAT-01", estado: "Publicado", disponible: "40", comprometida: "0", unidad: "unidad", vigente: true, plazoAprovechamiento: "2026-12-18T23:00:00Z", fechaLimite: "2026-12-22" };
it("usa saldos y plazo reales, diferencia reservado de agotado y enlaza la trazabilidad", async () => {
  const fetch = vi.fn().mockResolvedValue(Response.json({ lotes: [lote,
    { ...lote, loteId: "lote-2", alimento: "Frutas", categoria: "CAT-04", disponible: "12", comprometida: "3" },
    { ...lote, loteId: "lote-3", alimento: "Arepas", disponible: "0", comprometida: "5" },
    { ...lote, loteId: "lote-4", alimento: "Lote cerrado", disponible: "0", comprometida: "0" },
    { ...lote, loteId: "lote-5", alimento: "Lote vencido", vigente: false },
  ], total: 5 }));
  vi.stubGlobal("fetch", fetch); const usuario = userEvent.setup(); const ver = vi.fn(), todos = vi.fn();
  render(<DonacionesRecientes token="fixture" organizacion="org-fixture" alVerTodos={todos} alVerLote={ver} />);
  await screen.findByText("Pan integral");
  expect(screen.getByText("Parcialmente reservada")).toBeTruthy();
  expect(screen.getByText("Reservada")).toBeTruthy();
  expect(screen.getByText("Agotada")).toBeTruthy();
  expect(screen.getByText("Vencida")).toBeTruthy();
  expect(document.querySelector("time")?.getAttribute("datetime")).toBe(lote.plazoAprovechamiento);
  expect(fetch.mock.calls[0][1].headers).toEqual({ Authorization: "Bearer fixture", "X-Organizacion-Id": "org-fixture" });
  await usuario.click(screen.getByRole("button", {name:"Ver trazabilidad de Pan integral"}));
  expect(ver).toHaveBeenCalledWith("lote-1");
  await usuario.click(screen.getByRole("button", {name:/Ver todos/})); expect(todos).toHaveBeenCalledOnce();
});
it("no presenta un fallo como tabla vacía y permite reintentar", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValueOnce(Response.json({}, {status:503})).mockResolvedValueOnce(Response.json({lotes:[], total:0})));
  const usuario=userEvent.setup(); render(<DonacionesRecientes token="fixture" organizacion="fixture" alVerTodos={vi.fn()} alVerLote={vi.fn()} />);
  expect(await screen.findByRole("alert")).toBeTruthy();
  expect(screen.queryByText(/Todavía no tienes donaciones/)).toBeNull();
  await usuario.click(screen.getByRole("button", {name:"Reintentar"}));
  expect(await screen.findByText(/Todavía no tienes donaciones/)).toBeTruthy();
});
