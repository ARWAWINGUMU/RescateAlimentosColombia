import { useEffect, useState } from "react";
import { Acceso } from "./iam/Acceso";
import { EspacioTrabajo, InicioTrabajo, type Vista } from "./iam/EspacioTrabajo";
import { OrganizacionInicial } from "./iam/OrganizacionInicial";
import { cerrar, type IdentidadSesion, type Organizacion, type Sesion } from "./iam/api";
import { ProveedorSesion, representar, type SesionTrabajo } from "./iam/sesion";
import { avisoRecepcion } from "./reservas/aviso";
import { Reservas } from "./reservas/Reservas";
import { Donaciones } from "./donaciones/Donaciones";
import { DonacionesRecientes } from "./donaciones/DonacionesRecientes";
import { Organizaciones } from "./iam/Organizaciones";
import { Prevalidacion } from "./cumplimiento/Prevalidacion";
import { Cumplimiento } from "./cumplimiento/Cumplimiento";

export function App() {
  const [sesion, autenticar] = useState<Sesion>();
  const [identidad, identificar] = useState<IdentidadSesion>();
  const [contexto, seleccionar] = useState<SesionTrabajo>();
  const [org, mostrarOrg] = useState<Organizacion>();
  const [lote, elegirLote] = useState<{id:string; alimento:string; disponible:string; unidad:string}>();
  const [revisionCatalogo, actualizarCatalogo] = useState(0);
  const [aviso, informar] = useState("");
  const [saliendo, bloquear] = useState(false);
  const [vista, navegar] = useState<Vista>("inicio");
  const [seleccionAutomatica, permitirAutomatica] = useState(true);
  const [cantidadOrganizaciones, contarOrganizaciones] = useState(0);
  const [publicacion, abrirPublicacion] = useState(0);

  const [expediente, abrirExpediente] = useState<{ id: string; visita: number }>();
  useEffect(() => {
    if (!sesion) return;
    const contenido = document.getElementById("contenido-principal");
    contenido?.focus({ preventScroll: true });
    contenido?.scrollIntoView?.({ block: "start" });
  }, [vista, sesion]);
  useEffect(() => {
    if (!expediente) return;
    const titulo = document.getElementById("cum-expediente");
    if (titulo) {
      titulo.tabIndex = -1;
      titulo.focus();
      titulo.scrollIntoView?.({ block: "start" });
    }
  }, [expediente]);

  function limpiar(mensaje: string) {
    abrirExpediente(undefined); abrirPublicacion(0);
    navegar("inicio");
    autenticar(undefined); identificar(undefined); seleccionar(undefined); mostrarOrg(undefined); elegirLote(undefined); informar(mensaje);
  }
  useEffect(() => {
    if (!sesion) return;
    const verificar = () => {
      if (!Number.isFinite(Date.parse(sesion.expiraEn)) || Date.now() >= Date.parse(sesion.expiraEn)) {
        limpiar("Tu sesión finalizó. Vuelve a ingresar para continuar.");
      }
    };
    const invalida = () => limpiar("La sesión ya no es válida. Vuelve a ingresar.");
    const espera = Math.max(0, Math.min(Date.parse(sesion.expiraEn) - Date.now(), 30 * 60_000));
    const temporizador = setTimeout(() => limpiar("Tu sesión finalizó. Vuelve a ingresar para continuar."), espera);
    window.addEventListener("focus", verificar);
    window.addEventListener("iam:sesion-vencida", invalida);
    document.addEventListener("visibilitychange", verificar);
    return () => {
      clearTimeout(temporizador);
      window.removeEventListener("focus", verificar);
      window.removeEventListener("iam:sesion-vencida", invalida);
      document.removeEventListener("visibilitychange", verificar);
    };
  }, [sesion]);

  async function salir() {
    if (!sesion || saliendo) return;
    const token = sesion.accessToken;
    bloquear(true);
    // Desmontar vistas y borrar códigos/contexto inmediatamente, incluso sin conexión.
    limpiar("Cerrando sesión…");
    try { await cerrar(token); informar("Sesión cerrada."); }
    catch { informar("Se cerró el acceso en este navegador, pero no se pudo confirmar la revocación en el servidor."); }
    finally { bloquear(false); }
  }

  if (!sesion) return <Acceso aviso={aviso} bloqueado={saliendo} alIngresar={(s, cuenta) => {
    if (saliendo) return;
    autenticar(s); identificar(cuenta); seleccionar(undefined); mostrarOrg(undefined); informar("");
    permitirAutomatica(true); contarOrganizaciones(0);
    if (cuenta.administradorGlobal) { seleccionar({ token: s.accessToken, expiraEn: s.expiraEn, organizacion: "", perfil: "ADMINISTRADOR" }); navegar("organizacion"); }
  }} />;

  const puedePrevalidar = contexto?.perfil === "ADMINISTRADOR" || (contexto?.perfil === "DONANTE" && org?.estado === "Verificada");
  const cambiar = () => { abrirExpediente(undefined); abrirPublicacion(0); seleccionar(undefined); mostrarOrg(undefined); elegirLote(undefined); permitirAutomatica(false); navegar("organizacion"); };
  return <EspacioTrabajo vista={vista} navegar={navegar} organizacion={org} perfil={contexto?.perfil} nombreUsuario={identidad?.nombre} acciones={<>
        <span className="muted">Sesión hasta {new Date(sesion.expiraEn).toLocaleTimeString("es-CO", { hour: "2-digit", minute: "2-digit" })}</span>
        {contexto && (cantidadOrganizaciones > 1 || identidad?.administradorGlobal) && <button className="secundario" onClick={cambiar}>{contexto.perfil === "ADMINISTRADOR" ? "Mis organizaciones" : "Cambiar organización"}</button>}
        {puedePrevalidar && <button className="secundario" onClick={() => navegar("prevalidacion")}>Prevalidación de lotes</button>}
        {contexto && contexto.perfil !== "ADMINISTRADOR" && <button className="secundario" onClick={() => navegar("organizacion")}>Mi organización</button>}
        <button className="secundario" onClick={() => navegar("ayuda")}>Ayuda</button>
        {!contexto && identidad?.administradorGlobal && <button className="secundario" onClick={() => { seleccionar({ token: sesion.accessToken, expiraEn: sesion.expiraEn, organizacion: "", perfil: "ADMINISTRADOR" }); navegar("organizacion"); }}>Revisión administrativa</button>}
        <button className="secundario" onClick={salir} disabled={saliendo}>Cerrar sesión</button>
    </>}>
      {org && org.estado !== "Verificada" && <div className={`producto-banner ${org.estado === "Suspendida" || org.estado === "Rechazada" ? "peligro" : ""}`} role="status"><strong>{org.estado === "Suspendida" ? "Organización suspendida" : org.estado === "Rechazada" ? "Solicitud rechazada" : "Verificación pendiente"}</strong><p>{org.estado === "Suspendida" ? "Las nuevas operaciones están bloqueadas. Puedes completar los cierres en curso que estén autorizados." : "No puedes publicar ni reservar todavía. Revisa el estado de tu organización."}</p></div>}
      {vista === "inicio" && contexto && <InicioTrabajo organizacion={org} perfil={contexto.perfil} navegar={navegar} alPublicar={() => { abrirPublicacion(n => n + 1); navegar("donaciones"); }} resumen={contexto.perfil === "DONANTE" && org?.estado === "Verificada" ? <DonacionesRecientes key={org.id} token={contexto.token} organizacion={org.id} alVerTodos={() => navegar("donaciones")} alVerLote={id => { abrirExpediente(prev => ({ id, visita: (prev?.visita ?? 0) + 1 })); navegar("cumplimiento"); }} /> : undefined} />}
      {vista === "ayuda" && <section className="tarjeta"><h1>Ayuda y recursos</h1><p>Elige tu organización al ingresar. Consulta sus datos desde el menú de tu cuenta; si todavía no tienes una asignada, sigue el estado en Mis solicitudes.</p><p>Usa el catálogo o tus donaciones para gestionar alimentos, las reservas para la recogida y recepción, y cumplimiento para consultar la trazabilidad. Los permisos de cada operación los comprueba el servidor.</p><button className="secundario" onClick={() => navegar("organizacion")}>Ir a mi organización</button></section>}
      {!contexto ? <div hidden={vista !== "inicio" && vista !== "organizacion"} className="espacio-preparacion"><OrganizacionInicial key={sesion.accessToken} token={sesion.accessToken} seleccionarUnica={seleccionAutomatica} alContar={contarOrganizaciones}
        alElegir={organizacion => { mostrarOrg(organizacion); seleccionar(representar(sesion.accessToken, sesion.expiraEn, organizacion)); navegar(organizacion.estado !== "Verificada" ? "organizacion" : organizacion.perfil === "RECEPTORA" ? "donaciones" : "inicio"); }}
        />
        </div> :
      <ProveedorSesion sesion={contexto} key={contexto.organizacion + ":" + contexto.perfil}>
        <div hidden={vista !== "organizacion"}>
        <Organizaciones token={contexto.token} administrativa={contexto.perfil === "ADMINISTRADOR"} organizacionInicial={org} />
        </div>
        {contexto.perfil !== "ADMINISTRADOR" && <>
          <div id="donaciones" hidden={vista !== "donaciones"}>

          {(org?.estado === "Verificada" || (org?.estado === "Suspendida" && contexto.perfil === "DONANTE")) && <Donaciones soloLectura={org.estado === "Suspendida"} sesion={{ token: contexto.token, organizacion: contexto.organizacion, perfil: contexto.perfil }}
            alSeleccionarLote={contexto.perfil === "RECEPTORA" ? seleccionado => { elegirLote(seleccionado); navegar("reservas"); } : undefined} revisionCatalogo={revisionCatalogo} abrirPublicacion={publicacion} alVerExpediente={id => { abrirExpediente(prev => ({ id, visita: (prev?.visita ?? 0) + 1 })); navegar("cumplimiento"); }} />}
          </div>
          <div id="reservas" hidden={vista !== "reservas"}>

          {(org?.estado === "Verificada" || org?.estado === "Suspendida") && <Reservas sesion={{ token: contexto.token, organizacion: contexto.organizacion, perfil: contexto.perfil }}
            aviso={contexto.perfil === "RECEPTORA" ? avisoRecepcion : undefined}
            alVerExpediente={contexto.perfil === "RECEPTORA"
              ? id => { abrirExpediente(prev => ({ id, visita: (prev?.visita ?? 0) + 1 })); navegar("cumplimiento"); }
              : undefined}
            lote={org?.estado === "Verificada" ? lote : undefined} alCambiar={() => { elegirLote(undefined); actualizarCatalogo(n => n + 1); }} />}
          </div>
        </>}
      </ProveedorSesion>}
      {contexto && puedePrevalidar && vista === "prevalidacion" && <div className="cum"><Prevalidacion sesion={contexto} /></div>}
      {contexto && <div id="cumplimiento" hidden={vista !== "cumplimiento"}><Cumplimiento key={"cum:" + contexto.organizacion + ":" + contexto.perfil + ":" + (expediente?.visita ?? 0)}
        expediente={expediente?.id} sesion={contexto} soloTrazabilidad /></div>}
  </EspacioTrabajo>;
}
