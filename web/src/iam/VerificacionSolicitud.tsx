import { useEffect, useRef, useState, type FormEvent } from "react";
import { pedir, type Esquemas } from "./api";
import { BandejaRevision } from "./BandejaRevision";
import { EstadoBadge } from "./EstadoBadge";
import { Identificador } from "./Identificador";

type Expediente = Esquemas["ExpedienteRevisionRespuesta"];
const criterios = { IDENTIDAD: "Identidad", REPRESENTACION: "Representación", ESAL: "Constitución ESAL", OBJETO_SOCIAL: "Objeto social", LOGISTICA: "Capacidad logística" } as const;
export function VerificacionSolicitud({ token }: { token: string }) {
  const [id, elegir] = useState("");
  const [expediente, mostrar] = useState<Expediente>();
  const [ocupado, bloquear] = useState(false);
  const [desactualizado, marcarDesactualizado] = useState(false);
  const [error, fallar] = useState("");
  const [mensaje, informar] = useState("");
  const [panel, abrir] = useState<"" | "validacion" | "representante" | "suspender">("");
  const [nota, anotar] = useState("");
  const [revision, actualizar] = useState(0);
  const [validacionUsuario, vincular] = useState("");
  const peticion = useRef<AbortController>();
  const titulo = useRef<HTMLHeadingElement>(null);
  const aviso = useRef<HTMLDivElement>(null);
  useEffect(() => { if (error || mensaje) aviso.current?.scrollIntoView?.({ block: "center", behavior: "smooth" }); }, [error, mensaje]);
  const org = expediente?.organizacion;
  const conflicto = expediente?.conflictoInteres ?? true;
  const aceptadas = org?.evidencias.filter(e => e.resultado === "Aceptada") ?? [];
  const requeridos = org?.perfil === "RECEPTORA" ? ["ESAL", "OBJETO_SOCIAL", "LOGISTICA"] : ["IDENTIDAD", "REPRESENTACION"];
  const faltantes = requeridos.filter(c => !aceptadas.some(e => e.criterio === c));
  const faltaRepresentante = org?.perfil === "DONANTE" && !expediente?.representanteAsignado;
  const siguienteValidacion = [...new Set(["IDENTIDAD", "REPRESENTACION", ...requeridos])]
    .find(c => !aceptadas.some(e => e.criterio === c)) || "IDENTIDAD";
  useEffect(() => {
    if (!id) { mostrar(undefined); return; }
    const controlador = new AbortController(); peticion.current = controlador;
    bloquear(true); marcarDesactualizado(false); fallar(""); informar(""); mostrar(undefined); abrir(""); anotar("");
    void pedir<Expediente>(`/iam/revision/solicitudes/${id}`, { token, signal: controlador.signal })
      .then(dato => { if (!controlador.signal.aborted) { mostrar(dato); vincular(dato.solicitanteId || ""); } })
      .catch(e => { if (!controlador.signal.aborted) fallar(e instanceof Error ? e.message : "No se pudo abrir la solicitud."); })
      .finally(() => { if (!controlador.signal.aborted) bloquear(false); });
    return () => controlador.abort();
  }, [id, token]);
  useEffect(() => { if (org) { titulo.current?.focus({ preventScroll: true }); titulo.current?.scrollIntoView?.({ block: "start" }); } }, [org?.id]);
  async function guardar(ruta: string, datos: unknown, exito: string) {
    if (ocupado || desactualizado || !org) return;
    const controlador = new AbortController(); peticion.current = controlador;
    bloquear(true); fallar(""); informar("");
    try {
      await pedir(ruta, { method: "POST", token, datos, signal: controlador.signal });
      if (controlador.signal.aborted) return;
      informar(exito); abrir(""); anotar(""); actualizar(n => n + 1);
      try { const actual = await pedir<Expediente>(`/iam/revision/solicitudes/${id}`, { token, signal: controlador.signal }); if (!controlador.signal.aborted) mostrar(actual); }
      catch { if (!controlador.signal.aborted) { marcarDesactualizado(true); fallar("El cambio se guardó, pero no pudimos actualizar el expediente. Pulsa Actualizar expediente antes de continuar."); } }
    } catch (e) { if (!controlador.signal.aborted) fallar(e instanceof Error ? e.message : "No se pudo guardar el cambio."); }
    finally { if (!controlador.signal.aborted) bloquear(false); }
  }
  useEffect(() => () => peticion.current?.abort(), []);
  function registrarValidacion(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); if (!org || conflicto) return;
    const f = new FormData(e.currentTarget); const v = (k: string) => String(f.get(k) ?? "").trim();
    const datos: Esquemas["EvidenciaEntrada"] = { versionEsperada: org.version, criterio: v("criterio") as Esquemas["EvidenciaEntrada"]["criterio"], referencia: v("referencia"), tipo: v("tipo"), emisor: v("emisor"), fechaEmision: v("fecha"), resultado: v("resultado") as Esquemas["EvidenciaEntrada"]["resultado"], ...(v("usuario") ? { usuarioRepresentadoId: v("usuario") } : {}), ...(v("vigencia") ? { vigencia: v("vigencia") } : {}) };
    void guardar(`/iam/organizaciones/${org.id}/evidencias`, datos, "Validación registrada.");
  }
  function asignar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); if (!org || conflicto) return;
    const f = new FormData(e.currentTarget); const ids = f.getAll("evidencia").map(String);
    if (ids.length !== 2) { fallar("Selecciona una validación de identidad y una de representación."); return; }
    void guardar(`/iam/organizaciones/${org.id}/representantes`, { versionEsperada: org.version, usuarioId: String(f.get("usuario")), evidenciaIds: ids, motivo: String(f.get("motivo")).trim() }, "Representante asignado.");
  }
  function decidir(aprobar: boolean) {
    if (!org || conflicto || !nota.trim() || (aprobar && (faltantes.length > 0 || faltaRepresentante))) return;
    void guardar(`/iam/organizaciones/${org.id}/decisiones`, { versionEsperada: org.version, aprobar, motivo: nota.trim(), evidenciaIds: aceptadas.map(e => e.id) }, aprobar ? "Organización verificada." : "Solicitud rechazada. La justificación ya está disponible para el solicitante.");
  }
  return <section className="revision-producto">
    <header className="producto-titulo"><div><span className="producto-ceja">Administración</span><h1>Solicitudes</h1><p>Revisa las organizaciones que quieren sumarse a la red.</p></div></header>
    <div hidden={!!id}><BandejaRevision key={revision} token={token} bloqueada={ocupado} alAbrir={elegir} /></div>
    {id && <><div className="producto-acciones"><button className="secundario" disabled={ocupado} onClick={() => { elegir(""); fallar(""); informar(""); }}>← Volver a solicitudes</button><button className="secundario" disabled={ocupado} onClick={async () => { bloquear(true); fallar(""); try { mostrar(await pedir<Expediente>(`/iam/revision/solicitudes/${id}`, { token })); marcarDesactualizado(false); } catch (e) { fallar(e instanceof Error ? e.message : "No se pudo actualizar."); } finally { bloquear(false); } }}>Actualizar expediente</button></div>
      {ocupado && <p role="status">Actualizando solicitud…</p>}
      {org && expediente && <div className="expediente-dividido"><section className="producto-card"><div className="producto-titulo"><h2 tabIndex={-1} ref={titulo}>{org.nombre}</h2><EstadoBadge estado={org.estado} /></div><h3>Datos de la solicitud</h3><p className="muted">Información enviada al registrar la organización.</p><dl className="producto-datos"><div><dt>Participación</dt><dd>{org.perfil === "DONANTE" ? "Donante" : "Receptora"}</dd></div><div><dt>Identificación</dt><dd>{org.identificacionTipo} {org.identificacionValor}</dd></div><div><dt>Municipio</dt><dd>{org.municipio}</dd></div><div><dt>Contacto</dt><dd>{org.contacto}</dd></div></dl>
      {expediente.solicitanteNombre && <p><strong>Solicitante:</strong> {expediente.solicitanteNombre}</p>}
      {!!org.evidencias.length && <details className="producto-detalles"><summary>Verificaciones registradas ({org.evidencias.length})</summary>{org.evidencias.map(e => <article key={e.id}><strong>{criterios[e.criterio as keyof typeof criterios] || e.criterio}</strong> <EstadoBadge estado={e.resultado} /><p>{e.tipo} · {e.emisor}</p><small>{e.referencia}</small></article>)}</details>}
      <details className="producto-detalles"><summary>Datos de referencia</summary><Identificador etiqueta="Identificador de organización" valor={org.id} /></details></section>
      <aside className="producto-card verificacion-panel"><fieldset className="producto-fieldset" disabled={desactualizado}><h2>Verificación de solicitud</h2>
        {conflicto && <p className="producto-banner peligro" role="alert">Esta solicitud está vinculada a tu cuenta. Otra persona administradora debe revisarla; no puedes validar, asignar representante ni decidir sobre ella.</p>}
        {org.estado === "Pendiente" && !conflicto && <><p className="producto-banner">Valida la información por los canales del piloto. No se solicitaron archivos en el registro.</p>
        {(faltantes.length > 0 || faltaRepresentante) && <div className="producto-requisitos"><strong>Para habilitar esta organización falta:</strong><ul>{faltantes.map(c => <li key={c}>{criterios[c as keyof typeof criterios]}</li>)}{faltaRepresentante && <li>Asignar un representante con validaciones aceptadas.</li>}</ul></div>}</>}
        <div className="producto-acciones vertical">
          {!conflicto && ["Pendiente", "Rechazada"].includes(org.estado) && <button className="secundario" disabled={ocupado} onClick={() => abrir(panel === "validacion" ? "" : "validacion")}>Registrar validación</button>}
          {!conflicto && ["Pendiente", "Verificada"].includes(org.estado) && !expediente.representanteAsignado && <button className="secundario" disabled={ocupado} onClick={() => abrir(panel === "representante" ? "" : "representante")}>Asignar representante</button>}
          {expediente.representanteAsignado && <p className="producto-banner exito">Representante asignado.</p>}
        </div>
        {panel === "validacion" && !conflicto && <form onSubmit={registrarValidacion} onInvalidCapture={e => { const campo = e.target as HTMLInputElement; fallar(`No se guardó la validación. Revisa ${campo.labels?.[0]?.textContent || "el campo marcado"}: ${campo.validationMessage}`); }} className="producto-form"><fieldset disabled={ocupado}><legend>Registrar una comprobación externa</legend><p className="muted">Estos datos describen lo que revisaste fuera de la plataforma. La nota no sustituye los respaldos exigidos.</p><label>Aspecto verificado<select name="criterio" defaultValue={siguienteValidacion}>{Object.entries(criterios).map(([c, texto]) => <option key={c} value={c}>{texto}</option>)}</select></label><label>Resultado de la validación<select name="resultado" required defaultValue=""><option value="" disabled>Selecciona un resultado</option><option>Aceptada</option><option>Pendiente</option><option>Rechazada</option></select></label><label>Referencia de la comprobación<input name="referencia" required maxLength={2048} /></label><label>Tipo de respaldo<input name="tipo" required maxLength={255} /></label><label>Emisor o fuente<input name="emisor" required maxLength={255} /></label><label>Fecha del respaldo<input name="fecha" type="date" required /></label><label>Persona representada<input name="usuario" value={validacionUsuario} onChange={e => vincular(e.target.value)} placeholder="Identificador de la persona, si aplica" pattern="[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}" /></label><details><summary>Vigencia, si aplica</summary><label>Vigencia<input name="vigencia" type="date" /></label></details><button>Guardar validación</button></fieldset></form>}
        {panel === "representante" && !conflicto && <form onSubmit={asignar} className="producto-form"><fieldset disabled={ocupado}><legend>Asignar representante</legend><p>{expediente.solicitanteNombre || "Persona que operará por la organización"}</p><label>Identificador del representante<input name="usuario" required defaultValue={expediente.solicitanteId || ""} pattern="[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}" /></label><p className="muted">Selecciona una validación de Identidad y otra de Representación de esta persona. Dos registros de Identidad no sustituyen Representación.</p>{aceptadas.filter(e => ["IDENTIDAD", "REPRESENTACION"].includes(e.criterio)).map(e => <label className="producto-checkbox" key={e.id}><input type="checkbox" name="evidencia" value={e.id} />{criterios[e.criterio as keyof typeof criterios]} · {e.tipo}</label>)}{!aceptadas.some(e => e.criterio === "IDENTIDAD") || !aceptadas.some(e => e.criterio === "REPRESENTACION") ? <p className="producto-banner">Para habilitar Guardar representante: cierra este paso y pulsa Registrar validación. En Aspecto verificado elige el criterio faltante: Identidad o Representación. Completa el respaldo real y guárdalo; después vuelve aquí y selecciona ambos.</p> : null}<label>Motivo de la representación<textarea name="motivo" required maxLength={2048} /></label><button disabled={!aceptadas.some(e => e.criterio === "IDENTIDAD") || !aceptadas.some(e => e.criterio === "REPRESENTACION")}>Guardar representante</button></fieldset></form>}
        {org.estado === "Pendiente" && <section className="producto-decision"><label>Nota / justificación de verificación<textarea value={nota} onChange={e => anotar(e.target.value)} maxLength={2048} disabled={ocupado || conflicto} placeholder="Explica cómo verificaste la solicitud o qué debe corregirse." /></label><p className="ayuda-campo">{conflicto ? "Otra persona administradora debe decidir." : faltantes.length > 0 || faltaRepresentante ? "Aprobar se habilitará al completar los requisitos indicados arriba y escribir la justificación." : !nota.trim() ? "Escribe la justificación para habilitar la decisión." : "Revisa la justificación antes de confirmar."}</p>{!conflicto && (faltantes.length > 0 || faltaRepresentante) && <div className="producto-requisitos" aria-label="Pendientes para aprobar"><strong>Siguiente paso para aprobar</strong><ul>{faltantes.map(c => <li key={c}>Guardar una validación aceptada de {criterios[c as keyof typeof criterios]}.</li>)}{faltaRepresentante && <li>Asignar un representante con Identidad y Representación aceptadas.</li>}</ul><button className="secundario" type="button" disabled={ocupado} onClick={() => { abrir(faltantes.length ? "validacion" : "representante"); informar(""); fallar(""); }}> {faltantes.length ? "Completar validaciones pendientes" : "Completar asignación de representante"}</button></div>}<div className="producto-acciones"><button disabled={ocupado || conflicto || !nota.trim() || faltantes.length > 0 || faltaRepresentante} onClick={() => decidir(true)}>Aprobar</button><button className="peligro-boton" disabled={ocupado || conflicto || !nota.trim()} onClick={() => decidir(false)}>Rechazar</button></div></section>}
        {org.estado === "Verificada" && <details className="producto-detalles"><summary>Suspender organización</summary><p>Bloquea nuevas operaciones. Los cierres en curso conservan sus reglas.</p><form onSubmit={e => { e.preventDefault(); void guardar(`/iam/organizaciones/${org.id}/suspensiones`, { versionEsperada: org.version, motivo: String(new FormData(e.currentTarget).get("motivo")).trim() }, "Organización suspendida."); }}><label>Justificación de suspensión<textarea name="motivo" required maxLength={2048} /></label><button className="peligro-boton" disabled={ocupado}>Confirmar suspensión</button></form></details>}
        {["Rechazada", "Suspendida"].includes(org.estado) && <p className="producto-banner">No hay una aprobación disponible en este estado.</p>}
      </fieldset></aside></div>}
    </>}
    <div ref={aviso}>{mensaje && <p className="producto-banner exito" role="status">{mensaje}</p>}{error && <p className="producto-banner peligro" role="alert">{error}</p>}</div>
  </section>;
}
