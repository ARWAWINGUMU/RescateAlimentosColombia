import { useEffect, useRef, useState, type FormEvent } from "react";
import { cerrar, consultarSesion, iniciar, registrar, type IdentidadSesion, type Sesion } from "./api";
import { Identificador } from "./Identificador";
import { Cosecha } from "./Cosecha";

export function Acceso({ alIngresar, aviso, bloqueado = false }: { alIngresar: (sesion: Sesion, identidad: IdentidadSesion, administrativa: boolean) => void; aviso?: string; bloqueado?: boolean }) {
  const [registro, cambiar] = useState(false);
  const [ocupado, bloquear] = useState(false);
  const [error, fallar] = useState("");
  const [mensaje, informar] = useState("");
  const [usuarioCreado, guardarUsuario] = useState("");
  const [administrativa, elegirAcceso] = useState(false);
  const peticion = useRef<AbortController>();
  useEffect(() => () => peticion.current?.abort(), []);

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (ocupado || bloqueado) return;
    const formulario = evento.currentTarget;
    const datos = new FormData(formulario);
    const correo = String(datos.get("correo") ?? "").trim();
    const contrasena = String(datos.get("contrasena") ?? "");
    const controlador = new AbortController();
    peticion.current = controlador;
    bloquear(true); fallar(""); informar("");
    try {
      if (registro) {
        const usuario = await registrar({ correo, contrasena, nombre: String(datos.get("nombre") ?? "").trim() }, controlador.signal);
        if (controlador.signal.aborted) return;
        formulario.reset(); cambiar(false);
        guardarUsuario(usuario.id);
        informar("Cuenta creada. Ya puedes ingresar. Conserva tu identificador para los trámites de representación. Tu organización se verifica por separado.");
      } else {
        const sesion = await iniciar({ correo, contrasena }, controlador.signal);
        let identidad: IdentidadSesion;
        try { identidad = await consultarSesion(sesion.accessToken, controlador.signal); }
        catch (error) { await cerrar(sesion.accessToken).catch(() => undefined); throw error; }
        if (administrativa && !identidad.administradorGlobal) {
          await cerrar(sesion.accessToken).catch(() => undefined);
          if (!controlador.signal.aborted) fallar("Tu cuenta no tiene permisos administrativos. Usa «Volver al acceso de organizaciones» para ingresar como usuario.");
          return;
        }
        if (!controlador.signal.aborted) {
          alIngresar(sesion, identidad, administrativa);
        }
      }
    } catch (e) {
      if (!controlador.signal.aborted) fallar(e instanceof Error ? e.message : "No se pudo ingresar.");
    } finally {
      if (!controlador.signal.aborted) bloquear(false);
    }
  }

  return <main className="portada">
    <header className="acceso-cabecera"><div className="marca">Rescate<span>Alimentos</span><small>COLOMBIA</small></div>
      <span className="acceso-piloto">Una red local, un propósito compartido</span>
    </header>
    <div className="acceso">
      <section className="acceso-presentacion"><span className="etiqueta">Cada alimento cuenta</span>
        <h1>Lo que sobra<br />puede transformar.</h1>
        <p>Conectamos donantes y organizaciones receptoras para aprovechar los alimentos y acompañar cada entrega.</p>
        <ol className="acceso-pasos">
          <li><span>01</span><div><strong>Publica lo que puedes compartir</strong><small>Alimentos, cantidades y condiciones de recogida.</small></div></li>
          <li><span>02</span><div><strong>Conecta con organizaciones receptoras</strong><small>Reservas parciales según la disponibilidad.</small></div></li>
          <li><span>03</span><div><strong>Acompaña cada entrega</strong><small>Recogida, recepción y trazabilidad por lote.</small></div></li>
        </ol>
        <div className="acceso-territorio"><span>PILOTO LOCAL</span><p>Funza · Mosquera · Madrid</p></div>
        <Cosecha />
      </section>
      <section className="tarjeta" aria-label="Acceso">
        <h2>{registro ? "Crea tu cuenta" : administrativa ? "Revisión administrativa" : "Bienvenido de nuevo"}</h2>
        <p className="muted">{registro ? "Comienza con tus datos personales." : administrativa ? "Ingresa con una cuenta administrativa habilitada para revisar organizaciones, sus documentos y representantes." : "Ingresa para continuar con tu organización."}</p>
        {(aviso || mensaje) && <p className="aviso" role="status">{mensaje || aviso}</p>}
        {usuarioCreado && <Identificador etiqueta="Identificador de usuario" valor={usuarioCreado} />}
        {error && <p className="error" role="alert">{error}</p>}
        <form onSubmit={enviar} key={String(registro)}>
          {registro && <label>Nombre<input name="nombre" required maxLength={255} autoComplete="name" /></label>}
          <label>Correo electrónico<input name="correo" type="email" required maxLength={255} autoComplete="username" /></label>
          <label>Contraseña<input name="contrasena" type="password" required maxLength={1024} autoComplete={registro ? "new-password" : "current-password"} /></label>
          <button disabled={ocupado || bloqueado}>{ocupado || bloqueado ? "Un momento…" : registro ? "Crear cuenta" : administrativa ? "Ingresar a revisión" : "Ingresar"}</button>
          {!administrativa && <button disabled={ocupado || bloqueado} type="button" className="secundario" onClick={() => { cambiar(!registro); fallar(""); informar(""); }}>
            {registro ? "Ya tengo cuenta" : "Registrarme"}
          </button>}
        </form>
        {!registro && <button disabled={ocupado || bloqueado} type="button" className="secundario acceso-alternativo" onClick={() => { elegirAcceso(!administrativa); fallar(""); informar(""); }}>
          {administrativa ? "Volver al acceso de organizaciones" : "Acceso para revisión administrativa"}
        </button>}
        <p className="acceso-seguridad">El registro no asigna permisos administrativos ni habilita una organización automáticamente.</p>
      </section>
    </div>
  </main>;
}
