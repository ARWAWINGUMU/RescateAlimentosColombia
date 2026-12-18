import type { components } from "./contrato";

export type Esquemas = components["schemas"];
export type Sesion = Esquemas["SesionPublica"];
export type Organizacion = Esquemas["OrganizacionRespuesta"];
export type IdentidadSesion = Esquemas["IdentidadSesionPublica"];
export type OrganizacionPropia = Esquemas["OrganizacionPropiaRespuesta"];
export type SolicitudResumen = Esquemas["SolicitudPropiaResumen"];
export type SolicitudDetalle = Esquemas["SolicitudPropiaDetalle"];

export class ErrorApi extends Error {
    constructor(public estado: number, mensaje: string, public requestId?: string, public codigo?: string) {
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

// Solo códigos conocidos: no mostramos mensajes arbitrarios del servidor.
const mensajesCodigo: Record<string, string> = {
  administrador_requerido: "Tu cuenta no tiene permisos administrativos. Vuelve al espacio de organizaciones o contacta al administrador de la plataforma.",
  revision_administrativa_requerida: "Solo una cuenta administrativa habilitada puede aceptar o rechazar evidencias.",
  conflicto_interes: "No puedes revisar una organización que solicitaste o representas. Otra persona administradora debe realizar esta revisión.",
  evidencia_incompleta: "Faltan evidencias aceptadas o su vínculo con el representante. Revisa los documentos seleccionados y la asignación de representación antes de aprobar.",
  referencia_evidencia_invalida: "Revisa los documentos seleccionados y el identificador del representante: alguna referencia no es válida.",
  version_organizacion_desactualizada: "Otra operación actualizó la organización. Consulta otra vez el expediente antes de registrar tu decisión.",
  organizacion_no_encontrada: "No hay una organización disponible para tu cuenta con ese código. Si enviaste una solicitud, puedes seguir su estado en Mis solicitudes sin necesitar representación.",
  solicitud_no_encontrada: "Esa solicitud no está disponible para tu cuenta. Actualiza Mis solicitudes para consultar las que creaste.",
  membresia_existente: "Ese usuario ya tiene una representación registrada en esta organización.",
  usuario_no_encontrado: "No se encontró al usuario indicado. Usa el identificador que recibió al crear su cuenta, no el código de organización.",
  estado_organizacion_incompatible: "Esta operación no corresponde al estado actual de la organización. Consulta de nuevo y revisa el siguiente paso indicado.",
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
      const detalle: unknown = await respuesta.json().catch(() => null);
      const codigo = detalle && typeof detalle === "object" && "codigo" in detalle && typeof detalle.codigo === "string" ? detalle.codigo : undefined;
      if (respuesta.status === 401 && opciones.token) {
        window.dispatchEvent(new Event("iam:sesion-vencida"));
      }
      throw new ErrorApi(
        respuesta.status,
        (codigo && mensajesCodigo[codigo]) || mensajes[respuesta.status] || "No se pudo completar la operación.",
        respuesta.headers.get("X-Request-Id") ?? undefined,
        codigo,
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

export async function consultarSesion(token: string, signal?: AbortSignal): Promise<IdentidadSesion> {
  const identidad = await pedir<IdentidadSesion>("/iam/sesiones/actual", { token, signal });
  if (!identidad || typeof identidad.administradorGlobal !== "boolean" || typeof identidad.usuarioId !== "string" || typeof identidad.nombre !== "string") {
    throw new ErrorApi(0, "No se pudieron verificar los permisos de tu cuenta. Vuelve a ingresar.");
  }
  return identidad;
}

export const cerrar = (token: string) =>
  pedir<void>("/iam/sesiones/actual", { method: "DELETE", token });

export const consultarOrganizacion = (id: string, token: string, signal?: AbortSignal) =>
  pedir<Organizacion>("/iam/organizaciones/" + encodeURIComponent(id), { token, signal });

export async function listarMisOrganizaciones(token: string, signal?: AbortSignal) {
  const lista = await pedir<Esquemas["OrganizacionesPropiasRespuesta"]>("/iam/organizaciones/propias", { token, signal });
  if (!lista || !Array.isArray(lista.organizaciones)) throw new ErrorApi(0, "No se pudo verificar la lista de tus organizaciones.");
  return lista;
}

export async function listarMisSolicitudes(token: string, signal?: AbortSignal) {
  const lista = await pedir<Esquemas["SolicitudesPropiasRespuesta"]>("/iam/solicitudes/propias", { token, signal });
  if (!lista || !Array.isArray(lista.solicitudes)) throw new ErrorApi(0, "No se pudo verificar la lista de tus solicitudes.");
  return lista;
}

export const consultarMiSolicitud = (id: string, token: string, signal?: AbortSignal) =>
  pedir<SolicitudDetalle>("/iam/solicitudes/propias/" + encodeURIComponent(id), { token, signal });
