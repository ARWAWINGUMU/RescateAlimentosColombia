import { useEffect, useRef, useState, type FormEvent } from "react";
import { consultarOrganizacion, pedir, type Esquemas, type Organizacion } from "./api";
import { Identificador } from "./Identificador";

export function Organizaciones({ token, administrativa = false, modo }: { token: string; administrativa?: boolean; modo?: "solicitar" | "consultar" }) {
  const [org, mostrar] = useState<Organizacion>();
  const [error, fallar] = useState("");
  const [mensaje, informar] = useState("");
  const [ocupado, bloquear] = useState(false);
  const [opcion, elegirOpcion] = useState<"solicitar" | "consultar">("consultar");
  const [tipoIdentificacion, elegirTipo] = useState("");
  const vista = modo ?? opcion;
  const controlador = useRef<AbortController>();
  useEffect(() => () => controlador.current?.abort(), []);

  async function ejecutar(accion: (signal: AbortSignal) => Promise<Organizacion>, mensaje: string) {
    if (ocupado) return;
    const intento = new AbortController(); controlador.current = intento;
    bloquear(true); fallar(""); informar("");
    try {
      const resultado = await accion(intento.signal);
      if (!intento.signal.aborted) { mostrar(resultado); informar(mensaje); }
    } catch (e) {
      if (!intento.signal.aborted) fallar(e instanceof Error ? e.message : "No se pudo completar.");
    } finally { if (!intento.signal.aborted) bloquear(false); }
  }

  function consultar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const id = String(new FormData(e.currentTarget).get("id") ?? "").trim();
    mostrar(undefined);
    void ejecutar(signal => consultarOrganizacion(id, token, signal), "Expediente actualizado.");
  }

  function solicitar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const texto = (campo: string) => String(form.get(campo) ?? "").trim();
    const datos: Esquemas["Solicitud"] = {
      nombre: texto("nombre"), perfil: texto("perfil") as Esquemas["Solicitud"]["perfil"],
      identificacionTipo: texto("tipo") === "OTRO" ? texto("tipoOtro") : texto("tipo"), identificacionValor: texto("identificacion"),
      municipio: texto("municipio"), contacto: texto("contacto"),
    };
    void ejecutar(signal => pedir<Organizacion>("/iam/organizaciones", { method: "POST", token, datos, signal }),
      "Recibimos tu solicitud. Copia y conserva el código de organización que aparece abajo para revisar su estado. El equipo debe verificarla y asignar sus representantes antes de que puedas operar.");
  }

  function evidencia(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); if (!org) return;
    const form = new FormData(e.currentTarget);
    const texto = (campo: string) => String(form.get(campo) ?? "").trim();
    const datos: Esquemas["EvidenciaEntrada"] = {
      versionEsperada: org.version,
      criterio: texto("criterio") as Esquemas["EvidenciaEntrada"]["criterio"],
      referencia: texto("referencia"), tipo: texto("tipo"), emisor: texto("emisor"),
      fechaEmision: texto("fecha"), resultado: texto("resultado") as Esquemas["EvidenciaEntrada"]["resultado"],
      ...(texto("usuario") ? { usuarioRepresentadoId: texto("usuario") } : {}),
      ...(texto("vigencia") ? { vigencia: texto("vigencia") } : {}),
    };
    void ejecutar(signal => pedir<Organizacion>(`/iam/organizaciones/${org.id}/evidencias`, { method: "POST", token, datos, signal }), "Evidencia registrada.");
  }

  function decidir(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); if (!org) return;
    const form = new FormData(e.currentTarget);
    const datos: Esquemas["DecisionEntrada"] = {
      versionEsperada: org.version,
      aprobar: form.get("decision") === "aprobar",
      motivo: String(form.get("motivo") ?? "").trim(),
      evidenciaIds: form.getAll("evidencia").map(String),
    };
    void ejecutar(async signal => {
      const resultado = await pedir<Esquemas["DecisionRespuesta"]>(`/iam/organizaciones/${org.id}/decisiones`, { method: "POST", token, datos, signal });
      return resultado.organizacion;
    }, "Decisión registrada con su historial de auditoría.");
  }

  function representar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); if (!org) return;
    const form = new FormData(e.currentTarget);
    const datos: Esquemas["RepresentanteEntrada"] = {
      versionEsperada: org.version,
      usuarioId: String(form.get("usuario") ?? "").trim(),
      motivo: String(form.get("motivo") ?? "").trim(),
      evidenciaIds: form.getAll("evidencia").map(String),
    };
    if (datos.evidenciaIds.length !== 2) { fallar("Selecciona una evidencia de identidad y una de representación."); return; }
    void ejecutar(signal => pedir<Organizacion>(`/iam/organizaciones/${org.id}/representantes`, { method: "POST", token, datos, signal }), "Representante asignado. El usuario puede seleccionar la organización con su identificador.");
  }

  return <section className="tarjeta">
    <h2>{administrativa ? "Revisión de organizaciones" : vista === "solicitar" ? "Registra tu organización" : "Revisa el estado de tu solicitud"}</h2>
    {!administrativa && !modo && <div className="acciones"><button type="button" className="secundario" aria-pressed={vista === "consultar"} onClick={() => elegirOpcion("consultar")}>Consultar una solicitud</button><button type="button" className="secundario" aria-pressed={vista === "solicitar"} onClick={() => elegirOpcion("solicitar")}>Registrar una organización</button></div>}
    {error && <p role="alert" className="error">{error}</p>}
    {mensaje && <p role="status" className="aviso">{mensaje}</p>}
    <form onSubmit={consultar} hidden={!administrativa && vista !== "consultar"}>
      {!administrativa && <p>Usa el código que recibiste al enviar la solicitud. Aquí podrás ver si está pendiente, verificada o suspendida.</p>}
      <label>{administrativa ? "Consultar expediente por identificador" : "Código de la solicitud"}<input name="id" required aria-describedby={!administrativa ? "ayuda-codigo-solicitud" : undefined} placeholder="Pega el identificador de la organización" pattern="[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}" /></label>
      {!administrativa && <p id="ayuda-codigo-solicitud" className="ayuda-campo">El código de la solicitud es el mismo UUID de la organización. No ingreses aquí tu NIT.</p>}
      <button disabled={ocupado}>{ocupado ? "Consultando…" : administrativa ? "Consultar expediente" : "Ver estado de mi solicitud"}</button>
    </form>
    {!administrativa && <form onSubmit={solicitar} hidden={vista !== "solicitar"} className="organizacion-formulario">
        <p>Cuéntanos a quién representas. Después de enviar la solicitud, recibirás un código para consultar la revisión.</p>
        <fieldset><legend>1. Datos de la organización</legend>
        <label>Nombre de la organización<input name="nombre" required maxLength={255} placeholder="Nombre del establecimiento o entidad" autoComplete="organization" /></label>
        <label>¿Cómo participará?<select name="perfil"><option value="DONANTE">Donante — quiero compartir excedentes</option><option value="RECEPTORA">Receptora — quiero recibir alimentos</option></select></label>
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
    {org && <div className="solo-lectura">
      <h3>{org.nombre} · {org.estado}</h3><p>{org.perfil} · {org.municipio} · Versión {org.version}</p>
      <Identificador etiqueta="Identificador de organización" valor={org.id} />
      <h4>Evidencias registradas</h4>
      {!org.evidencias.length && <p>No hay evidencias registradas.</p>}
      <ul>{org.evidencias.map(e => <li key={e.id}>{e.criterio} · {e.resultado} · {e.tipo} · {e.emisor}<br /><small>Referencia: {e.referencia}</small></li>)}</ul>
      {administrativa && <>
        <details><summary>Registrar revisión documental</summary><form onSubmit={evidencia}>
          <label>Criterio<select name="criterio">{["IDENTIDAD", "REPRESENTACION", "ESAL", "OBJETO_SOCIAL", "LOGISTICA"].map(c => <option key={c}>{c}</option>)}</select></label>
          <label>Referencia documental<input name="referencia" required maxLength={2048} /></label>
          <label>Tipo de documento<input name="tipo" required maxLength={255} /></label>
          <label>Emisor<input name="emisor" required maxLength={255} /></label>
          <label>Fecha de emisión<input name="fecha" type="date" required /></label>
          <label>Vigencia (si aplica)<input name="vigencia" type="date" /></label>
          <label>Identificador del representante (si aplica)<input name="usuario" pattern="[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}" /></label>
          <label>Resultado<select name="resultado"><option>Pendiente</option><option>Aceptada</option><option>Rechazada</option></select></label>
          <button disabled={ocupado}>Registrar evidencia</button>
        </form></details>
        <form key={org.id + ":" + org.version} onSubmit={decidir}>
          <h4>Decisión administrativa</h4>
          <p className="muted">Selecciona las evidencias que respaldan la decisión. IAM verifica su suficiencia y el conflicto de interés.</p>
          {org.evidencias.map(e => <label key={e.id}><span><input type="checkbox" name="evidencia" value={e.id} /> {e.criterio} · {e.resultado}</span></label>)}
          <label>Decisión<select name="decision"><option value="aprobar">Aprobar</option><option value="rechazar">Rechazar</option></select></label>
          <label>Motivo<textarea name="motivo" required maxLength={2048} /></label>
          <button disabled={ocupado}>Registrar decisión</button>
        </form>
        <details><summary>Asignar representante</summary>
          <p className="muted">Prepara las evidencias de identidad y representación aceptadas para ese usuario antes de verificar la organización.</p>
          <form onSubmit={representar}>
            <label>Identificador del usuario<input name="usuario" required pattern="[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}" /></label>
            {org.evidencias.filter(e => e.resultado === "Aceptada" && ["IDENTIDAD", "REPRESENTACION"].includes(e.criterio)).map(e =>
              <label key={e.id}><span><input type="checkbox" name="evidencia" value={e.id} /> {e.criterio} · Usuario {e.usuarioRepresentadoId || "sin vínculo indicado"}</span></label>)}
            <label>Motivo del alta<textarea name="motivo" required maxLength={2048} /></label>
            <button disabled={ocupado}>Asignar representante</button>
          </form>
        </details>
      </>}
    </div>}
  </section>;
}
