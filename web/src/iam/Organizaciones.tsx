import { useEffect, useRef, useState, type FormEvent } from "react";
import { pedir, type Esquemas, type Organizacion } from "./api";
import { Identificador } from "./Identificador";
import { MisSolicitudes } from "./MisSolicitudes";
import { VerificacionSolicitud } from "./VerificacionSolicitud";
import { EstadoBadge } from "./EstadoBadge";

type Props = { token: string; administrativa?: boolean; modo?: "solicitar" | "consultar"; organizacionInicial?: Organizacion; alSolicitar?: () => void };
export function Organizaciones(props: Props) {
  return props.administrativa ? <VerificacionSolicitud token={props.token} /> : <OrganizacionPersonal {...props} />;
}
function OrganizacionPersonal({ token, modo, organizacionInicial, alSolicitar }: Props) {
  const [org, mostrar] = useState(organizacionInicial);
  const [error, fallar] = useState("");
  const [mensaje, informar] = useState("");
  const [ocupado, bloquear] = useState(false);
  const [opcion, elegirOpcion] = useState<"solicitar" | "consultar" | "organizacion">(organizacionInicial ? "organizacion" : "consultar");
  const [tipoIdentificacion, elegirTipo] = useState("");
  const vista = modo ?? opcion;
  const controlador = useRef<AbortController>();
  useEffect(() => () => controlador.current?.abort(), []);
  async function solicitar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); if (ocupado) return;
    const f = new FormData(e.currentTarget); const texto = (k: string) => String(f.get(k) ?? "").trim();
    const datos: Esquemas["Solicitud"] = { nombre: texto("nombre"), perfil: texto("perfil") as Esquemas["Solicitud"]["perfil"], identificacionTipo: texto("tipo") === "OTRO" ? texto("tipoOtro") : texto("tipo"), identificacionValor: texto("identificacion"), municipio: texto("municipio"), contacto: texto("contacto") };
    const intento = new AbortController(); controlador.current = intento; bloquear(true); fallar(""); informar("");
    try {
      const resultado = await pedir<Organizacion>("/iam/organizaciones", { method: "POST", token, datos, signal: intento.signal });
      if (intento.signal.aborted) return;
      mostrar(resultado); informar("Recibimos tu solicitud. Puedes seguir su estado en Mis solicitudes.");
      if (alSolicitar) alSolicitar(); else if (!modo) elegirOpcion("consultar");
    } catch (e) { if (!intento.signal.aborted) fallar(e instanceof Error ? e.message : "No se pudo enviar la solicitud."); }
    finally { if (!intento.signal.aborted) bloquear(false); }
  }
  return <section className="tarjeta organizacion-personal">
    <h2>{vista === "solicitar" ? "Registra tu organización" : vista === "organizacion" ? "Mi organización" : "Seguimiento de solicitudes"}</h2>
    {!modo && <div className="producto-acciones">{organizacionInicial && <button className="secundario" onClick={() => elegirOpcion("organizacion")}>Mi organización</button>}<button className="secundario" onClick={() => elegirOpcion("consultar")}>Mis solicitudes</button></div>}
    {error && <p role="alert" className="error">{error}</p>}{mensaje && <p role="status" className="producto-banner exito">{mensaje}</p>}
    {vista === "consultar" && <MisSolicitudes token={token} alRegistrar={() => elegirOpcion("solicitar")} />}
    {<form onSubmit={solicitar} hidden={vista !== "solicitar"} className="organizacion-formulario">
        <p>Cuéntanos a quién representas. Al enviarla, podrás seguir el estado en Mis solicitudes.</p>
        <p className="ayuda-campo">Si la organización ya existe, no la registres de nuevo: usa «Entrar a mi organización». El tipo de participación describe a la organización, no te asigna un rol personal.</p>
        <fieldset><legend>1. Datos de la organización</legend>
        <label>Nombre de la organización<input name="nombre" required maxLength={255} placeholder="Nombre del establecimiento o entidad" autoComplete="organization" /></label>
        <label>¿Cómo participará?<select name="perfil" required defaultValue=""><option value="" disabled>Selecciona cómo participará</option><option value="DONANTE">Donante — quiero compartir excedentes</option><option value="RECEPTORA">Receptora — quiero recibir alimentos</option></select></label>
        <label>Tipo de identificación<select name="tipo" required value={tipoIdentificacion} onChange={evento => elegirTipo(evento.target.value)}><option value="" disabled>Selecciona el tipo de identificación</option><option value="NIT">NIT — Identificación tributaria</option><option value="CC">CC — Cédula de ciudadanía</option><option value="CE">CE — Cédula de extranjería</option><option value="OTRO">Otro tipo de identificación</option></select></label>
        {tipoIdentificacion === "OTRO" && <label>Indica el tipo de identificación<input name="tipoOtro" required maxLength={255} /></label>}
        <label>Número de identificación<input name="identificacion" required maxLength={255} placeholder="Número del documento seleccionado" /></label>
        </fieldset><fieldset><legend>2. Ubicación y contacto</legend>
        <label>Municipio<select name="municipio"><option>Funza</option><option>Mosquera</option><option>Madrid</option></select></label>
        <label>Contacto<input name="contacto" required maxLength={255} placeholder="Correo o teléfono de contacto" /></label>
        </fieldset>
        <p className="ayuda-campo">Enviar esta solicitud no verifica la organización ni concede permisos. La revisión y la asignación de representantes se realizan por separado.</p>
        <button disabled={ocupado}>{ocupado ? "Enviando…" : "Enviar solicitud de registro"}</button>
      </form>}

    {org && vista === "organizacion" && <><EstadoBadge estado={org.estado} /><h3>{org.nombre}</h3><dl className="producto-datos"><div><dt>Participación</dt><dd>{org.perfil === "DONANTE" ? "Donante" : "Receptora"}</dd></div><div><dt>Municipio</dt><dd>{org.municipio}</dd></div><div><dt>Identificación</dt><dd>{org.identificacionTipo} {org.identificacionValor}</dd></div><div><dt>Contacto</dt><dd>{org.contacto}</dd></div></dl><details className="producto-detalles"><summary>Datos de referencia</summary><Identificador etiqueta="Identificador de organización" valor={org.id} /></details></>}
  </section>;
}