import { useEffect, useState } from "react";
import { Acceso } from "./iam/Acceso";
import { Identificador } from "./iam/Identificador";
import { EspacioTrabajo, InicioTrabajo, type Vista } from "./iam/EspacioTrabajo";
import { SeleccionarContexto } from "./iam/Contexto";
import { cerrar, type Organizacion, type Sesion } from "./iam/api";
import { ProveedorSesion, representar, type SesionTrabajo } from "./iam/sesion";
import { avisoRecepcion } from "./reservas/aviso";
import { Reservas } from "./reservas/Reservas";
import { Donaciones } from "./donaciones/Donaciones";
import { Organizaciones } from "./iam/Organizaciones";
import { Cumplimiento } from "./cumplimiento/Cumplimiento";

export function App() {
  const [sesion, autenticar] = useState<Sesion>();
  const [contexto, seleccionar] = useState<SesionTrabajo>();
  const [org, mostrarOrg] = useState<Organizacion>();
  const [lote, elegirLote] = useState<{id:string; alimento:string; disponible:string; unidad:string}>();
  const [revisionCatalogo, actualizarCatalogo] = useState(0);
  const [aviso, informar] = useState("");
  const [saliendo, bloquear] = useState(false);
  const [vista, navegar] = useState<Vista>("inicio");

  const [expediente, abrirExpediente] = useState<{ id: string; visita: number }>();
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
    abrirExpediente(undefined);
    navegar("inicio");
    autenticar(undefined); seleccionar(undefined); mostrarOrg(undefined); elegirLote(undefined); informar(mensaje);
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

  if (!sesion) return <Acceso aviso={aviso} bloqueado={saliendo} alIngresar={s => {
    if (saliendo) return;
    autenticar(s); seleccionar(undefined); mostrarOrg(undefined); informar("");
  }} />;

  const cambiar = () => { abrirExpediente(undefined); seleccionar(undefined); mostrarOrg(undefined); elegirLote(undefined); navegar("organizacion"); };
  return <EspacioTrabajo vista={vista} navegar={navegar} organizacion={org} perfil={contexto?.perfil} acciones={<>
        <span className="muted">Sesión hasta {new Date(sesion.expiraEn).toLocaleTimeString("es-CO", { hour: "2-digit", minute: "2-digit" })}</span>
        {contexto && <button className="secundario" onClick={cambiar}>Cambiar organización</button>}
        <button className="secundario" onClick={salir} disabled={saliendo}>Cerrar sesión</button>
    </>}>
      {vista === "inicio" && <InicioTrabajo organizacion={org} perfil={contexto?.perfil} navegar={navegar} />}
      {vista === "ayuda" && <section className="tarjeta"><h1>Ayuda y recursos</h1><p>Selecciona tu organización usando su UUID. En «Mi organización» puedes consultar y copiar el identificador; el registro no verifica una organización automáticamente.</p><p>Usa el catálogo o tus donaciones para gestionar alimentos, las reservas para la recogida y recepción, y cumplimiento para consultar la trazabilidad. Los permisos de cada operación los comprueba el servidor.</p><button className="secundario" onClick={() => navegar("organizacion")}>Ir a mi organización</button></section>}
      {!contexto ? <div hidden={vista !== "inicio" && vista !== "organizacion"} className="espacio-preparacion"><div className="espacio-titulo"><h2>Conecta tu organización</h2><p className="muted">Conservamos el acceso por identificador. Elige cómo continuar.</p></div><div className="rejilla"><SeleccionarContexto key={sesion.accessToken} token={sesion.accessToken}
        alElegir={organizacion => { mostrarOrg(organizacion); seleccionar(representar(sesion.accessToken, sesion.expiraEn, organizacion)); navegar("inicio"); }}
        alAdministrar={() => { seleccionar({ token: sesion.accessToken, expiraEn: sesion.expiraEn, organizacion: "", perfil: "ADMINISTRADOR" }); navegar("organizacion"); }} />
        <Organizaciones token={sesion.accessToken} /></div></div> :
      <ProveedorSesion sesion={contexto} key={contexto.organizacion + ":" + contexto.perfil}>
        <div hidden={vista !== "organizacion"}>
        <div className="contexto"><strong>{org?.nombre ?? "Revisión administrativa"}</strong>
          <div>{contexto.perfil} {org && "· " + org.estado}</div>
          {org && <Identificador etiqueta="Identificador de organización" valor={org.id} />}
        </div>
        <Organizaciones token={contexto.token} administrativa={contexto.perfil === "ADMINISTRADOR"} />
        </div>
        {contexto.perfil !== "ADMINISTRADOR" && <>
          <div id="donaciones" hidden={vista !== "donaciones"}>
          <Donaciones sesion={{ token: contexto.token, organizacion: contexto.organizacion, perfil: contexto.perfil }}
            alSeleccionarLote={contexto.perfil === "RECEPTORA" ? seleccionado => { elegirLote(seleccionado); navegar("reservas"); } : undefined} revisionCatalogo={revisionCatalogo} />
          </div>
          <div id="reservas" hidden={vista !== "reservas"}>
          <Reservas sesion={{ token: contexto.token, organizacion: contexto.organizacion, perfil: contexto.perfil }}
            aviso={contexto.perfil === "RECEPTORA" ? avisoRecepcion : undefined}
            alVerExpediente={contexto.perfil === "RECEPTORA"
              ? id => { abrirExpediente(prev => ({ id, visita: (prev?.visita ?? 0) + 1 })); navegar("cumplimiento"); }
              : undefined}
            lote={lote} alCambiar={() => { elegirLote(undefined); actualizarCatalogo(n => n + 1); }} />
          </div>
        </>}
      </ProveedorSesion>}
      {contexto && <div id="cumplimiento" hidden={vista !== "cumplimiento"}><Cumplimiento key={"cum:" + contexto.organizacion + ":" + contexto.perfil + ":" + (expediente?.visita ?? 0)}
        expediente={expediente?.id} sesion={contexto} /></div>}
  </EspacioTrabajo>;
}
