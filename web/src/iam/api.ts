import type { components } from "./contrato";

export type Esquemas = components["schemas"];
export type Sesion = Esquemas["SesionPublica"];
export type Organizacion = Esquemas["OrganizacionRespuesta"];

export class ErrorApi extends Error {
  constructor(public estado: number, mensaje: string, public requestId?: string) {
    super(mensaje);
  }
}

const mensajes: Record<number, string> = {
  401: "La sesión no es válida o venció. Revisa tus credenciales o vuelve a ingresar.",
  403: "No tienes permiso para esta operación.",
  404: "No se encontró el recurso o no está disponible para tu cuenta.",
  409: "El estado cambió o el registro ya existe. Actualiza y revisa los datos.",
  422: "Revisa los campos: alguno está vacío, excede el límite o tiene un formato inválido.",
  503: "El servicio no está disponible temporalmente. Intenta de nuevo.",
};

export async function pedir<T>(
  ruta: string,
  opciones: { method?: string; datos?: unknown; token?: string; signal?: AbortSignal } = {},
): Promise<T> {
  const controlador = new AbortController();
  const cancelar = () => controlador.abort();
  if (opciones.signal?.aborted) cancelar();
  opciones.signal?.addEventListener("abort", cancelar, { once: true });
  const limite = setTimeout(cancelar, 15_000);
  try {
    const respuesta = await fetch("/api" + ruta, {
      method: opciones.method ?? "GET",
      headers: {
        ...(opciones.token ? { Authorization: "Bearer " + opciones.token } : {}),
        ...(opciones.datos !== undefined ? { "Content-Type": "application/json" } : {}),
      },
      body: opciones.datos !== undefined ? JSON.stringify(opciones.datos) : undefined,
      signal: controlador.signal,
      cache: "no-store",
      credentials: "omit",
    });
    if (!respuesta.ok) {
      if (respuesta.status === 401 && opciones.token) {
        window.dispatchEvent(new Event("iam:sesion-vencida"));
      }
      throw new ErrorApi(
        respuesta.status,
        mensajes[respuesta.status] ?? "No se pudo completar la operación.",
        respuesta.headers.get("X-Request-Id") ?? undefined,
      );
    }
    return respuesta.status === 204 ? (undefined as T) : respuesta.json();
  } catch (error) {
    if (error instanceof ErrorApi) throw error;
    if (opciones.signal?.aborted) throw error;
    throw new ErrorApi(0, "No se pudo confirmar el resultado. Revisa tu conexión y actualiza antes de repetir una operación.");
  } finally {
    clearTimeout(limite);
    opciones.signal?.removeEventListener("abort", cancelar);
  }
}

export const registrar = (datos: Esquemas["Registro"], signal?: AbortSignal) =>
  pedir<Esquemas["UsuarioPublico"]>("/iam/usuarios", { method: "POST", datos, signal });

export const iniciar = (datos: Esquemas["Credenciales"], signal?: AbortSignal) =>
  pedir<Sesion>("/iam/sesiones", { method: "POST", datos, signal });

export const cerrar = (token: string) =>
  pedir<void>("/iam/sesiones/actual", { method: "DELETE", token });

export const consultarOrganizacion = (id: string, token: string, signal?: AbortSignal) =>
  pedir<Organizacion>("/iam/organizaciones/" + encodeURIComponent(id), { token, signal });
