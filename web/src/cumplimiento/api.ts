import type { components } from "./contrato";

export type Esquemas = components["schemas"];
export type Expediente = Esquemas["ExpedienteRespuesta"];
export type Registro = Esquemas["RegistroRespuesta"];
export type Prevalidacion = Esquemas["PrevalidacionRespuesta"];
export type Solicitud = Esquemas["SolicitudPrevalidacion"];
export type Imagen = Esquemas["ImagenEtiqueta"];

/** Lo que CUM necesita de la sesión compartida; `organizacion` vacía = revisión administrativa. */
export type SesionCum = { token: string; organizacion: string; perfil: string };

const mensajes: Record<number, string> = {
  401: "La sesión no es válida o venció. Vuelve a ingresar.",
  403: "Tu perfil u organización no tiene permiso para esta consulta.",
  404: "No se encontró o no está disponible para tu organización.",
  413: "La imagen supera el tamaño permitido.",
  422: "Revisa los datos: alguno está vacío, excede el límite o tiene un formato inválido.",
  503: "El servicio no está disponible temporalmente. Intenta de nuevo.",
};

// El agente de prevalidación tiene su propio límite y nginx corta a los 35 s.
const LIMITE_MS = 35_000;

export async function pedir<T>(sesion: SesionCum, ruta: string, datos?: unknown): Promise<T> {
  const headers: Record<string, string> = { Authorization: "Bearer " + sesion.token };
  if (sesion.organizacion) headers["X-Organizacion-Id"] = sesion.organizacion;
  if (datos !== undefined) headers["Content-Type"] = "application/json";

  let respuesta: Response;
  try {
    respuesta = await fetch("/api" + ruta, {
      method: datos === undefined ? "GET" : "POST",
      headers,
      body: datos === undefined ? undefined : JSON.stringify(datos),
      cache: "no-store",
      signal: AbortSignal.timeout(LIMITE_MS),
    });
  } catch {
    throw new Error("No hubo respuesta del servidor. Revisa la conexión e intenta de nuevo.");
  }
  if (respuesta.status === 401) window.dispatchEvent(new Event("iam:sesion-vencida"));
  if (!respuesta.ok) throw new Error(mensajes[respuesta.status] ?? "No se pudo completar la consulta.");
  return respuesta.json();
}

export const consultarExpediente = (sesion: SesionCum, identificador: string) =>
  pedir<Expediente>(sesion, "/auditoria/expedientes/" + encodeURIComponent(identificador));

export const consultarPrevalidacion = (sesion: SesionCum, id: string) =>
  pedir<Prevalidacion>(sesion, "/prevalidaciones/" + encodeURIComponent(id));

export const prevalidar = (sesion: SesionCum, solicitud: Solicitud) =>
  pedir<Prevalidacion>(sesion, "/prevalidaciones", solicitud);

/** Mismo patrón que valida la API para ids de lote, donación, reserva y prevalidación. */
export const PATRON_ID = "[A-Za-z0-9._:\\-]+";

const fecha = new Intl.DateTimeFormat("es-CO", {
  timeZone: "America/Bogota",
  dateStyle: "medium",
  timeStyle: "short",
});

export function fechaColombia(iso: string) {
  const instante = new Date(iso);
  return Number.isNaN(instante.getTime()) ? iso : fecha.format(instante);
}
