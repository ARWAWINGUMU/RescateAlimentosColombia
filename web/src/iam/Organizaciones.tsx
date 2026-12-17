import { useEffect, useRef, useState, type FormEvent } from "react";
import { consultarOrganizacion, pedir, type Esquemas, type Organizacion } from "./api";
import { Identificador } from "./Identificador";
import { MisSolicitudes } from "./MisSolicitudes";
import { BandejaRevision } from "./BandejaRevision";

export function Organizaciones({ token, administrativa = false, modo, organizacionInicial, alSolicitar }: { token: string; administrativa?: boolean; modo?: "solicitar" | "consultar"; organizacionInicial?: Organizacion; alSolicitar?: () => void }) {
  const [org, mostrar] = useState<Organizacion | undefined>(organizacionInicial);
  const [error, fallar] = useState("");
  const [mensaje, informar] = useState("");
  const [ocupado, bloquear] = useState(false);
  const [opcion, elegirOpcion] = useState<"solicitar" | "consultar" | "organizacion">(organizacionInicial ? "organizacion" : "consultar");
  const [tipoIdentificacion, elegirTipo] = useState("");
  const [pasoRevision, elegirPaso] = useState<"documentos" | "representante" | "decision">("documentos");
  const vista = modo ?? opcion;
  const controlador = useRef<AbortController>();
  const tituloExpediente = useRef<HTMLHeadingElement>(null);
  useEffect(() => () => controlador.current?.abort(), []);
  useEffect(() => {
    if (administrativa && org) { tituloExpediente.current?.focus({ preventScroll: true }); tituloExpediente.current?.scrollIntoView?.({ block: "start" }); }
  }, [administrativa, org?.id]);

  async function ejecutar(accion: (signal: AbortSignal) => Promise<Organizacion>, mensaje: string) {
    if (ocupado) return;
    const intento = new AbortController(); controlador.current = intento;
    bloquear(true); fallar(""); informar("");
    try {
      const resultado = await accion(intento.signal);
      if (!intento.signal.aborted) { mostrar(resultado); informar(mensaje); return true; }
    } catch (e) {
      if (!intento.signal.aborted) fallar(e instanceof Error ? e.message : "No se pudo completar.");
    } finally { if (!intento.signal.aborted) bloquear(false); }
    return false;
  }

  function consultar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const id = String(new FormData(e.currentTarget).get("id") ?? "").trim();
    mostrar(undefined);
    elegirPaso("documentos");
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
      "Recibimos tu solicitud. Puedes seguir su estado en Mis solicitudes, sin escribir códigos. La representación y la verificación se gestionan por separado.").then(correcto => { if (correcto) { if (alSolicitar) alSolicitar(); else if (!modo) elegirOpcion("consultar"); } });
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
    void ejecutar(signal => pedir<Organizacion>(`/iam/organizaciones/${org.id}/representantes`, { method: "POST", token, datos, signal }), "Representante asignado. El usuario puede seleccionar la organización con su identificador.").then(correcto => { if (correcto) elegirPaso("decision"); });
  }

  return <section className="tarjeta">
    <h2>{administrativa ? "Revisión de organizaciones" : vista === "solicitar" ? "Registra tu organización" : vista === "organizacion" ? "Mi organización" : "Seguimiento de solicitudes"}</h2>
    {administrativa && <details className="guia-administrativa" open={!org}><summary>¿Cómo se verifica una organización?</summary>
      <p>Este espacio es para verificar <strong>organizaciones</strong> y asignar sus representantes. No crea ni aprueba cuentas administrativas. Necesitas una cuenta administrativa habilitada para registrar revisiones y decisiones.</p>
      <ol><li><strong>Abre una solicitud</strong><span>Elige una tarjeta en la bandeja de solicitudes para abrir su expediente.</span></li><li><strong>Revisa los documentos</strong><span>Registra su referencia, resultado y a quién corresponden.</span></li><li><strong>Asigna al representante</strong><span>Vincula su usuario con las evidencias de identidad y representación aceptadas.</span></li><li><strong>Aprueba o rechaza</strong><span>Selecciona las evidencias y explica el motivo. La organización solo se verifica si cumple las reglas.</span></li></ol>
    </details>}
    {!administrativa && !modo && <div className="acciones">{organizacionInicial && <button type="button" className="secundario" aria-pressed={vista === "organizacion"} onClick={() => elegirOpcion("organizacion")}>Mi organización</button>}<button type="button" className="secundario" aria-pressed={vista === "consultar"} onClick={() => elegirOpcion("consultar")}>Mis solicitudes</button><button type="button" className="secundario" aria-pressed={vista === "solicitar"} onClick={() => elegirOpcion("solicitar")}>Registrar una organización</button></div>}
    {error && <p role="alert" className="error">{error}</p>}
    {mensaje && <p role="status" className="aviso">{mensaje}</p>}
    {administrativa && <BandejaRevision token={token} bloqueada={ocupado} alAbrir={id => { mostrar(undefined); elegirPaso("documentos"); void ejecutar(signal => consultarOrganizacion(id, token, signal), "Expediente actualizado."); }} />}
    {administrativa && <details className="organizacion-codigo"><summary>Otras opciones: consultar por código</summary><form onSubmit={consultar}>
      <label>Consultar expediente por identificador<input name="id" required placeholder="Pega el identificador de la organización" pattern="[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}" /></label>
      <button disabled={ocupado}>{ocupado ? "Consultando…" : "Consultar expediente"}</button>
    </form></details>}
    {!administrativa && vista === "consultar" && <MisSolicitudes token={token} alRegistrar={() => elegirOpcion("solicitar")} />}
    {!administrativa && <form onSubmit={solicitar} hidden={vista !== "solicitar"} className="organizacion-formulario">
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
    {org && (administrativa || vista !== "consultar") && <div className="solo-lectura">
      <h3 ref={tituloExpediente} tabIndex={-1}>{org.nombre} · {org.estado}</h3>
      <dl className="organizacion-datos"><div><dt>Participación</dt><dd>{org.perfil === "DONANTE" ? "Donante" : "Organización receptora"}</dd></div><div><dt>Municipio</dt><dd>{org.municipio}</dd></div><div><dt>Identificación</dt><dd>{org.identificacionTipo} {org.identificacionValor}</dd></div><div><dt>Contacto</dt><dd>{org.contacto}</dd></div></dl>
      <Identificador etiqueta="Identificador de organización" valor={org.id} />
      <p className="siguiente-paso"><strong>Siguiente paso: </strong>{org.estado === "Pendiente" ? administrativa ? "Revisa las evidencias y la representación antes de registrar la decisión." : "Comparte el código con quien realiza la revisión. La verificación y la representación se gestionan por separado." : org.estado === "Verificada" ? "La organización está verificada. Cada usuario necesita además su representación activa para operar." : org.estado === "Suspendida" ? "No se permiten nuevas operaciones. Las entregas en curso siguen las reglas de cierre acordadas." : "Contacta a quien realizó la revisión para conocer las correcciones necesarias antes de reenviar."}</p>
      <h4>Evidencias registradas</h4>
      {!org.evidencias.length && <p>No hay evidencias registradas.</p>}
      <ul>{org.evidencias.map(e => <li key={e.id}>{e.criterio} · {e.resultado} · {e.tipo} · {e.emisor}<br /><small>Referencia: {e.referencia}</small></li>)}</ul>
      {administrativa && <>
        <div className="revision-etapas" role="group" aria-label="Pasos de revisión">
          {([['documentos', '1. Documentos'], ['representante', '2. Representante'], ['decision', '3. Decisión']] as const).map(([paso, titulo]) => <button key={paso} type="button" className="secundario" aria-pressed={pasoRevision === paso} onClick={() => elegirPaso(paso)}>{titulo}</button>)}
        </div>
        <section id="iam-documentos" className="revision-paso" hidden={pasoRevision !== "documentos"}><h4>1. Revisa y registra los documentos</h4>
        <p className="ayuda-campo">Donante: identidad y representación. Receptora: ESAL, objeto social y logística; para asignar un representante también necesitas identidad y representación. Registra el UUID del usuario en la evidencia de representación.</p>
        {!(["Pendiente", "Rechazada"].includes(org.estado)) && <p className="aviso">El registro documental está disponible en estado Pendiente o Rechazada.</p>}
        <form onSubmit={evidencia}><fieldset disabled={ocupado || !["Pendiente", "Rechazada"].includes(org.estado)}><legend>Documento y resultado de su revisión</legend>
          <label>Criterio<select name="criterio">{Object.entries({IDENTIDAD: "Identidad de la persona", REPRESENTACION: "Facultad para representar a la organización", ESAL: "Constitución de entidad sin ánimo de lucro", OBJETO_SOCIAL: "Objeto social", LOGISTICA: "Capacidad y certificación logística"}).map(([c, texto]) => <option value={c} key={c}>{c} — {texto}</option>)}</select></label>
          <label>Referencia documental<input name="referencia" required maxLength={2048} /></label>
          <label>Tipo de documento<input name="tipo" required maxLength={255} /></label>
          <label>Emisor<input name="emisor" required maxLength={255} /></label>
          <label>Fecha de emisión<input name="fecha" type="date" required /></label>
          <label>Vigencia (si aplica)<input name="vigencia" type="date" /></label>
          <label>Identificador del representante (si aplica)<input name="usuario" pattern="[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}" /></label>
          <label>Resultado<select name="resultado"><option>Pendiente</option><option>Aceptada</option><option>Rechazada</option></select></label>
          <button disabled={ocupado}>Registrar evidencia</button>
        </fieldset></form></section>
        <section className="revision-paso" hidden={pasoRevision !== "representante"}><h4>2. Asigna al representante</h4>
          <p className="ayuda-campo">Verificar la organización no crea una representación. Selecciona exactamente dos documentos aceptados: uno de IDENTIDAD y uno de REPRESENTACION. El documento de representación debe corresponder al usuario indicado.</p>
          {!["Pendiente", "Verificada"].includes(org.estado) && <p className="aviso">La representación se asigna con la organización Pendiente o Verificada.</p>}
          <form onSubmit={representar}><fieldset disabled={ocupado || !["Pendiente", "Verificada"].includes(org.estado)}><legend>Usuario que operará por esta organización</legend>
            <label>Identificador del usuario<input name="usuario" required pattern="[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}" placeholder="UUID recibido al registrar su cuenta" /></label>
            {!org.evidencias.some(e => e.resultado === "Aceptada" && e.criterio === "REPRESENTACION") && <p className="ayuda-campo">Primero registra y acepta las evidencias de identidad y representación en el paso 1.</p>}
            {org.evidencias.filter(e => e.resultado === "Aceptada" && ["IDENTIDAD", "REPRESENTACION"].includes(e.criterio)).map(e =>
              <label key={e.id}><span><input type="checkbox" name="evidencia" value={e.id} /> {e.criterio} · Usuario {e.usuarioRepresentadoId || "sin vínculo indicado"}</span></label>)}
            <label>Motivo de la representación<textarea name="motivo" required maxLength={2048} /></label>
            <button disabled={ocupado}>Asignar representante</button>
          </fieldset></form>
        </section>
        <section className="revision-paso" hidden={pasoRevision !== "decision"}><h4>3. Registra la decisión</h4>
        {org.estado !== "Pendiente" && <p className="aviso">La decisión ya no está disponible: la organización está {org.estado.toLowerCase()}. No se enviará otra aprobación.</p>}
        <form key={org.id + ":" + org.version} onSubmit={decidir}><fieldset disabled={ocupado || org.estado !== "Pendiente"}><legend>Decisión administrativa</legend>
          <p className="muted">Selecciona las evidencias que respaldan la decisión. IAM verifica su suficiencia y el conflicto de interés.</p>
          {org.evidencias.map(e => <div key={e.id}><label><span><input type="checkbox" name="evidencia" value={e.id} /> {e.criterio} · {e.resultado}</span></label><small className="ayuda-campo">{e.tipo} · {e.emisor} · Referencia: {e.referencia}</small></div>)}
          <label>Decisión<select name="decision" required defaultValue=""><option value="" disabled>Selecciona una decisión</option><option value="aprobar">Aprobar — verificar organización</option><option value="rechazar">Rechazar — requiere correcciones</option></select></label>
          <label>Motivo<textarea name="motivo" required maxLength={2048} /></label>
          <button disabled={ocupado}>Registrar decisión</button>
        </fieldset></form></section>
      </>}
    </div>}
  </section>;
}
