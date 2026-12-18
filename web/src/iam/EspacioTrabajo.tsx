import { useEffect, useRef, useState, type ReactNode } from "react";
import type { Organizacion } from "./api";
import { Cosecha } from "./Cosecha";

export type Vista = "inicio" | "donaciones" | "reservas" | "organizacion" | "cumplimiento" | "prevalidacion" | "ayuda";
const iconos = {
  inicio: "m3 10 9-7 9 7v10H3z M9 20v-7h6v7",
  donaciones: "m3 7 9-4 9 4v10l-9 4-9-4z M3 7l9 4 9-4M12 11v10",
  reservas: "M5 5h14v16H5zM8 2v6m8-6v6M5 11h14",
  organizacion: "M4 21h16M6 21V5l10-2v18m0-12h3v12M9 8h4m-4 4h4m-4 4h4",
  cumplimiento: "M12 22s7-3 7-10V5l-7-3-7 3v7c0 7 7 10 7 10m-3-10 2 2 4-4",
  prevalidacion: "M4 12l5 5L20 6",
  ayuda: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20m-3-13a3 3 0 1 1 4 2.8c-.7.3-1 .7-1 1.7m0 3.5h.01",
};
function Icono({ vista }: { vista: Vista }) {
  return <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={iconos[vista]} /></svg>;
}

export function EspacioTrabajo({ vista, navegar, organizacion, perfil, nombreUsuario, acciones, children }: {
  vista: Vista; navegar: (vista: Vista) => void; organizacion?: Organizacion;
  perfil?: string; nombreUsuario?: string; acciones: ReactNode; children: ReactNode;
}) {
  const nombreCuenta = nombreUsuario?.trim() || "Tu cuenta";
  const [menuAbierto, abrirMenu] = useState(false);
  const [lateralAbierto, abrirLateral] = useState(false);
  const controlLateral = useRef<HTMLButtonElement>(null);
  const lateral = useRef<HTMLElement>(null);
  const menu = useRef<HTMLDivElement>(null);
  const disparador = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (!menuAbierto) return;
    const fuera = (e: PointerEvent) => { if (e.target instanceof Node && !menu.current?.contains(e.target)) abrirMenu(false); };
    const escape = (e: KeyboardEvent) => { if (e.key === "Escape") { abrirMenu(false); disparador.current?.focus(); } };
    document.addEventListener("pointerdown", fuera); document.addEventListener("keydown", escape);
    return () => { document.removeEventListener("pointerdown", fuera); document.removeEventListener("keydown", escape); };
  }, [menuAbierto]);
  useEffect(() => {
    if (!lateralAbierto) return;
    lateral.current?.querySelector<HTMLButtonElement>("button")?.focus();
    const cerrar = (e: KeyboardEvent) => { if (e.key === "Escape") { abrirLateral(false); controlLateral.current?.focus(); } };
    document.addEventListener("keydown", cerrar);
    return () => document.removeEventListener("keydown", cerrar);
  }, [lateralAbierto]);
  const etiquetas: Record<Vista, string> = {
    inicio: "Inicio", donaciones: perfil === "DONANTE" ? "Mis lotes" : "Explorar alimentos",
    reservas: perfil === "DONANTE" ? "Registrar recogida" : "Mis reservas",
    organizacion: perfil === "ADMINISTRADOR" ? "Solicitudes" : perfil ? "Mi organización" : "Mis solicitudes",
    cumplimiento: "Trazabilidad", prevalidacion: "Prevalidación", ayuda: "Ayuda y recursos",
  };
  const habilitada = organizacion?.estado === "Verificada";
  const suspendida = organizacion?.estado === "Suspendida";
  const principales: Vista[] = perfil === "ADMINISTRADOR" ? ["organizacion", "cumplimiento"]
    : perfil === "DONANTE" && habilitada ? ["inicio", "donaciones", "reservas", "cumplimiento"]
    : perfil === "RECEPTORA" && habilitada ? ["donaciones", "reservas", "cumplimiento"]
    : suspendida && perfil === "DONANTE" ? ["organizacion", "donaciones", "reservas", "cumplimiento"]
    : suspendida ? ["organizacion", "reservas", "cumplimiento"] : ["organizacion"];
  const boton = (destino: Vista) => <button key={destino} type="button" aria-current={vista === destino ? "page" : undefined}
    onClick={() => { navegar(destino); abrirLateral(false); }}><Icono vista={destino} /><span>{etiquetas[destino]}</span>{vista === destino && <i aria-hidden="true" />}</button>;
  return <div className={`app espacio espacio-referencia${lateralAbierto ? " lateral-abierto" : ""}`}>
    <a className="salto-contenido" href="#contenido-principal">Ir al contenido</a>
    <aside ref={lateral} className="espacio-lateral" id="navegacion-lateral">
      <div className="marca producto-marca">Rescate<span>Alimentos</span><small>COLOMBIA</small></div>
      <nav className="producto-navegacion" aria-label="Navegación principal"><p>Espacio de trabajo</p>{principales.map(boton)}</nav>
      <nav className="producto-recursos" aria-label="Organización y recursos"><p>Organización</p>{perfil && perfil !== "ADMINISTRADOR" && !principales.includes("organizacion") && boton("organizacion")}{boton("ayuda")}</nav>
      <div className="espacio-piloto"><strong>Cada alimento cuenta</strong><small>Funza · Mosquera · Madrid</small></div>
    </aside>
    <div className="espacio-principal">
      <header className="espacio-cabecera">
        <button ref={controlLateral} className="secundario control-lateral" aria-expanded={lateralAbierto} aria-controls="navegacion-lateral" onClick={() => abrirLateral(a => !a)}>☰ Menú</button>
        <div className="espacio-ruta">Espacio de trabajo <span aria-hidden="true">›</span><strong>{etiquetas[vista]}</strong></div>
        <div className="espacio-cuenta perfil-desplegable" ref={menu}><button ref={disparador} type="button" className="perfil-disparador" aria-label={`Menú de cuenta de ${nombreCuenta}`} aria-expanded={menuAbierto} aria-controls="opciones-cuenta" onClick={() => abrirMenu(a => !a)}><span className="espacio-avatar" aria-hidden="true">{nombreCuenta.split(/\s+/).slice(0, 2).map(p => p[0]).join("").toLocaleUpperCase("es-CO")}</span>
          <div><strong>{nombreCuenta}</strong>{organizacion && <small>{organizacion.nombre}</small>}<small>{perfil === "DONANTE" ? "Donante" : perfil === "RECEPTORA" ? "Organización receptora" : perfil === "ADMINISTRADOR" ? "Acceso de revisión" : "Mi cuenta"}</small></div>
          <span aria-hidden="true">⌄</span></button>
          <div id="opciones-cuenta" className="espacio-controles perfil-opciones" hidden={!menuAbierto} onClick={e => { if (e.target instanceof Element && e.target.closest("button")) abrirMenu(false); }}>{organizacion && <span className="espacio-estado">{organizacion.estado}</span>}{acciones}</div>
        </div>
      </header>
      <main id="contenido-principal" className="espacio-contenido" tabIndex={-1}>{children}</main>
    </div>
  </div>;
}

export function InicioTrabajo({ organizacion, perfil, navegar, alPublicar, resumen }: { organizacion?: Organizacion; perfil?: string; navegar: (vista: Vista) => void; alPublicar?: () => void; resumen?: ReactNode }) {
  const donante = perfil === "DONANTE";
  const requiereRevision = organizacion && organizacion.estado !== "Verificada";
  return <section className="espacio-inicio">
    <h1>{organizacion ? `Hola, ${organizacion.nombre}` : perfil ? "Revisión administrativa" : "Bienvenido a tu espacio de trabajo"}</h1>
    <p className="muted">{donante ? "Este es tu espacio para donar excedentes y coordinar sus recogidas." : perfil === "RECEPTORA" ? "Encuentra alimentos disponibles y acompaña las reservas de tu organización." : perfil === "ADMINISTRADOR" ? "Revisa organizaciones, registra evidencias y toma decisiones justificadas con tu cuenta administrativa." : "Selecciona una organización o consulta tus solicitudes para continuar."}</p>
    <section className="espacio-destacado">
      <Cosecha /><div><span>Rescate de alimentos</span><h2>{requiereRevision ? `Tu organización está ${organizacion.estado.toLowerCase()}` : donante ? "Dale una segunda vida a tus alimentos" : "Conectamos alimentos con nuevas oportunidades"}</h2>
        <p>{requiereRevision ? "Las nuevas publicaciones y reservas requieren una organización verificada. Consulta su estado; las entregas ya iniciadas conservan sus reglas de cierre." : donante ? "Publica tus excedentes para que una organización verificada pueda reservarlos y recogerlos directamente." : "Cada publicación, reserva y entrega tiene un lugar en este espacio de trabajo."}</p>
        <button onClick={() => { if (donante && !requiereRevision && alPublicar) alPublicar(); else navegar(!requiereRevision && perfil && perfil !== "ADMINISTRADOR" ? "donaciones" : "organizacion"); }}>{requiereRevision ? "Ver estado de mi organización" : donante ? "+ Publicar donación" : perfil === "RECEPTORA" ? "Explorar alimentos" : perfil === "ADMINISTRADOR" ? "Revisar una organización" : "Gestionar mi organización"}</button>
      </div>
    </section>
    {resumen}
    {perfil && perfil !== "ADMINISTRADOR" && <div className="espacio-atajos">
      {(["donaciones", "reservas", "organizacion"] as Vista[]).map((destino, i) => <button className="secundario" key={destino} onClick={() => navegar(destino)}>
        <Icono vista={destino} /><strong>{i === 0 ? donante ? "Ver mis donaciones" : "Alimentos disponibles" : i === 1 ? donante ? "Coordinar recogidas" : "Consultar mis reservas" : "Consultar mi organización"}</strong>
        <span>{i === 0 ? "Consulta y gestiona los lotes" : i === 1 ? "Acompaña cada entrega" : "Consulta y copia tu identificador"}</span>
      </button>)}
    </div>}
  </section>;
}
