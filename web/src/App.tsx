import { useEffect, useState } from "react";
import { Acceso } from "./iam/Acceso";
import { Identificador } from "./iam/Identificador";
import { EspacioTrabajo, InicioTrabajo, type Vista } from "./iam/EspacioTrabajo";
import { OrganizacionInicial } from "./iam/OrganizacionInicial";
import { cerrar, type IdentidadSesion, type Organizacion, type Sesion } from "./iam/api";
import { ProveedorSesion, representar, type SesionTrabajo } from "./iam/sesion";
import { avisoRecepcion } from "./reservas/aviso";
import { Reservas } from "./reservas/Reservas";
import { Donaciones } from "./donaciones/Donaciones";
import { Organizaciones } from "./iam/Organizaciones";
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
    abrirExpediente(undefined);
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

  if (!sesion) return <Acceso aviso={aviso} bloqueado={saliendo} alIngresar={(s, cuenta, administrativa) => {
    if (saliendo) return;
    autenticar(s); identificar(cuenta); seleccionar(undefined); mostrarOrg(undefined); informar("");
    permitirAutomatica(true);
    if (administrativa && cuenta.administradorGlobal) { seleccionar({ token: s.accessToken, expiraEn: s.expiraEn, organizacion: "", perfil: "ADMINISTRADOR" }); navegar("organizacion"); }
  }} />;

  const cambiar = () => { abrirExpediente(undefined); seleccionar(undefined); mostrarOrg(undefined); elegirLote(undefined); permitirAutomatica(false); navegar("organizacion"); };
  return <EspacioTrabajo vista={vista} navegar={navegar} organizacion={org} perfil={contexto?.perfil} nombreUsuario={identidad?.nombre} acciones={<>
        <span className="muted">Sesión hasta {new Date(sesion.expiraEn).toLocaleTimeString("es-CO", { hour: "2-digit", minute: "2-digit" })}</span>
        {contexto && <button className="secundario" onClick={cambiar}>Cambiar organización</button>}
        {!contexto && identidad?.administradorGlobal && <button className="secundario" onClick={() => { seleccionar({ token: sesion.accessToken, expiraEn: sesion.expiraEn, organizacion: "", perfil: "ADMINISTRADOR" }); navegar("organizacion"); }}>Revisión administrativa</button>}
        <button className="secundario" onClick={salir} disabled={saliendo}>Cerrar sesión</button>
    </>}>
      {vista === "inicio" && contexto && <InicioTrabajo organizacion={org} perfil={contexto.perfil} navegar={navegar} />}
      {vista === "ayuda" && <section className="tarjeta"><h1>Ayuda y recursos</h1><p>Selecciona tu organización usando su UUID. En «Mi organización» puedes consultar y copiar el identificador; el registro no verifica una organización automáticamente.</p><p>Usa el catálogo o tus donaciones para gestionar alimentos, las reservas para la recogida y recepción, y cumplimiento para consultar la trazabilidad. Los permisos de cada operación los comprueba el servidor.</p><button className="secundario" onClick={() => navegar("organizacion")}>Ir a mi organización</button></section>}
      {!contexto ? <div hidden={vista !== "inicio" && vista !== "organizacion"} className="espacio-preparacion"><OrganizacionInicial key={sesion.accessToken} token={sesion.accessToken} seleccionarUnica={seleccionAutomatica}
        alElegir={organizacion => { mostrarOrg(organizacion); seleccionar(representar(sesion.accessToken, sesion.expiraEn, organizacion)); navegar("inicio"); }}
        alAdministrar={identidad?.administradorGlobal ? () => { seleccionar({ token: sesion.accessToken, expiraEn: sesion.expiraEn, organizacion: "", perfil: "ADMINISTRADOR" }); navegar("organizacion"); } : undefined} />
        </div> :
      <ProveedorSesion sesion={contexto} key={contexto.organizacion + ":" + contexto.perfil}>
        <div hidden={vista !== "organizacion"}>
        <div className="contexto"><strong>{org?.nombre ?? "Revisión administrativa"}</strong>
          <div>{contexto.perfil === "ADMINISTRADOR" ? "Área de revisión" : contexto.perfil === "DONANTE" ? "Donante" : "Organización receptora"} {org && "· " + org.estado}</div>
          {org && <Identificador etiqueta="Identificador de organización" valor={org.id} />}
        </div>
        {org && <p className="ayuda-campo">Ahora trabajas con <strong>{org.nombre}</strong>. Cambiar de organización no crea una nueva ni concede permisos: cada operación requiere una representación activa. Si tu cuenta representa varias, elige una a la vez.</p>}
        <Organizaciones token={contexto.token} administrativa={contexto.perfil === "ADMINISTRADOR"} organizacionInicial={org} />
        </div>
        {contexto.perfil !== "ADMINISTRADOR" && <>
          <div id="donaciones" hidden={vista !== "donaciones"}>
          <p className="guia-contexto">{contexto.perfil === "DONANTE" ? "Publica uno o varios lotes y consulta su resultado más abajo en «Mis lotes». La prevalidación es una ayuda opcional: no publica ni aprueba el alimento." : "Busca un lote y pulsa «Reservar». Elegir un lote abre Mis reservas; la reserva solo se crea cuando confirmas la cantidad."}</p>
          <Donaciones sesion={{ token: contexto.token, organizacion: contexto.organizacion, perfil: contexto.perfil }}
            alSeleccionarLote={contexto.perfil === "RECEPTORA" ? seleccionado => { elegirLote(seleccionado); navegar("reservas"); } : undefined} revisionCatalogo={revisionCatalogo} />
          </div>
          <div id="reservas" hidden={vista !== "reservas"}>
          <p className="guia-contexto">{contexto.perfil === "DONANTE" ? "Al recoger los alimentos, pide a la receptora el identificador de su reserva y el código de recogida. Registra la cantidad realmente entregada; no es el código de organización." : "Aquí acompañas cada reserva: guarda el código de recogida, compártelo al retirar y confirma después lo recibido, las novedades y el costo de transporte, incluso si fue cero."}</p>
          <Reservas sesion={{ token: contexto.token, organizacion: contexto.organizacion, perfil: contexto.perfil }}
            aviso={contexto.perfil === "RECEPTORA" ? avisoRecepcion : undefined}
            alVerExpediente={contexto.perfil === "RECEPTORA"
              ? id => { abrirExpediente(prev => ({ id, visita: (prev?.visita ?? 0) + 1 })); navegar("cumplimiento"); }
              : undefined}
            lote={lote} alCambiar={() => { elegirLote(undefined); actualizarCatalogo(n => n + 1); }} />
          </div>
        </>}
      </ProveedorSesion>}
      {contexto && <div id="cumplimiento" hidden={vista !== "cumplimiento"}><p className="guia-contexto">Consulta la trazabilidad con el identificador de una donación, lote o reserva. {contexto.perfil === "RECEPTORA" ? "También puedes abrirla desde «Ver expediente» en tus reservas, sin volver a copiar el código." : "La prevalidación orienta la revisión del lote: no reemplaza la declaración del donante ni certifica la inocuidad."}</p><Cumplimiento key={"cum:" + contexto.organizacion + ":" + contexto.perfil + ":" + (expediente?.visita ?? 0)}
        expediente={expediente?.id} sesion={contexto} /></div>}
  </EspacioTrabajo>;
}
