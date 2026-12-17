import { useEffect, useState } from "react";
import { Acceso } from "./iam/Acceso";
import { Identificador } from "./iam/Identificador";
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

  const cambiar = () => { abrirExpediente(undefined); seleccionar(undefined); mostrarOrg(undefined); elegirLote(undefined); };
  return <div className="app">
    <header className="cabecera"><div className="marca">Rescate<span>Alimentos</span><small>COLOMBIA</small></div>
      <div className="acciones">
        <span className="muted">Sesión hasta {new Date(sesion.expiraEn).toLocaleTimeString("es-CO", { hour: "2-digit", minute: "2-digit" })}</span>
        {contexto && <button className="secundario" onClick={cambiar}>Cambiar organización</button>}
        <button className="secundario" onClick={salir} disabled={saliendo}>Cerrar sesión</button>
      </div>
    </header>
    <main>
      {!contexto ? <div className="rejilla"><SeleccionarContexto key={sesion.accessToken} token={sesion.accessToken}
        alElegir={organizacion => { mostrarOrg(organizacion); seleccionar(representar(sesion.accessToken, sesion.expiraEn, organizacion)); }}
        alAdministrar={() => seleccionar({ token: sesion.accessToken, expiraEn: sesion.expiraEn, organizacion: "", perfil: "ADMINISTRADOR" })} />
        <Organizaciones token={sesion.accessToken} /></div> :
      <ProveedorSesion sesion={contexto} key={contexto.organizacion + ":" + contexto.perfil}>
        <div className="contexto"><strong>{org?.nombre ?? "Revisión administrativa"}</strong>
          <div>{contexto.perfil} {org && "· " + org.estado}</div>
          {org && <Identificador etiqueta="Identificador de organización" valor={org.id} />}
        </div>
        <nav className="navegacion-trabajo" aria-label="Secciones de trabajo">
          {contexto.perfil === "ADMINISTRADOR" ? <a href="#organizaciones">Organizaciones</a> : <>
            <a href="#donaciones">{contexto.perfil === "DONANTE" ? "Mis donaciones" : "Catálogo de alimentos"}</a>
            <a href="#reservas">{contexto.perfil === "DONANTE" ? "Recogidas y entregas" : "Mis reservas"}</a>
          </>}
          <a href="#cumplimiento">Cumplimiento y trazabilidad</a>
        </nav>
        {contexto.perfil === "ADMINISTRADOR" ? <div id="organizaciones"><Organizaciones token={contexto.token} administrativa /></div> : <>
          <div id="donaciones">
          <Donaciones sesion={{ token: contexto.token, organizacion: contexto.organizacion, perfil: contexto.perfil }}
            alSeleccionarLote={contexto.perfil === "RECEPTORA" ? elegirLote : undefined} revisionCatalogo={revisionCatalogo} />
          </div>
          <div id="reservas">
          <Reservas sesion={{ token: contexto.token, organizacion: contexto.organizacion, perfil: contexto.perfil }}
            aviso={contexto.perfil === "RECEPTORA" ? avisoRecepcion : undefined}
            alVerExpediente={contexto.perfil === "RECEPTORA"
              ? id => abrirExpediente(prev => ({ id, visita: (prev?.visita ?? 0) + 1 }))
              : undefined}
            lote={lote} alCambiar={() => { elegirLote(undefined); actualizarCatalogo(n => n + 1); }} />
          </div>
        </>}
      </ProveedorSesion>}
      {contexto && <div id="cumplimiento"><Cumplimiento key={"cum:" + contexto.organizacion + ":" + contexto.perfil + ":" + (expediente?.visita ?? 0)}
        expediente={expediente?.id} sesion={contexto} /></div>}
    </main>
  </div>;
}
