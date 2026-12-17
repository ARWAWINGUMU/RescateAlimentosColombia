import { useEffect, useRef, useState, type FormEvent } from "react";
import { consultarOrganizacion, pedir, type Esquemas, type Organizacion } from "./api";
import { Identificador } from "./Identificador";

export function Organizaciones({ token, administrativa = false }: { token: string; administrativa?: boolean }) {
  const [org, mostrar] = useState<Organizacion>();
  const [error, fallar] = useState("");
  const [mensaje, informar] = useState("");
  const [ocupado, bloquear] = useState(false);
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
      identificacionTipo: texto("tipo"), identificacionValor: texto("identificacion"),
      municipio: texto("municipio"), contacto: texto("contacto"),
    };
    void ejecutar(signal => pedir<Organizacion>("/iam/organizaciones", { method: "POST", token, datos, signal }),
      "Solicitud registrada. Guarda el identificador para consultar el expediente. La solicitud no crea membresía ni habilita operaciones.");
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
    <h2>{administrativa ? "Revisión de organizaciones" : "Solicitudes de organización"}</h2>
    {error && <p role="alert" className="error">{error}</p>}
    {mensaje && <p role="status" className="aviso">{mensaje}</p>}
    <form onSubmit={consultar}>
      <label>Consultar expediente por identificador<input name="id" required pattern="[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}" /></label>
      <button disabled={ocupado}>Consultar expediente</button>
    </form>
    {!administrativa && <details><summary>Solicitar una organización nueva</summary>
      <form onSubmit={solicitar}>
        <label>Nombre de la organización<input name="nombre" required maxLength={255} /></label>
        <label>Perfil<select name="perfil"><option value="DONANTE">Donante</option><option value="RECEPTORA">Receptora</option></select></label>
        <label>Tipo de identificación<input name="tipo" required maxLength={255} placeholder="NIT" /></label>
        <label>Número de identificación<input name="identificacion" required maxLength={255} /></label>
        <label>Municipio<select name="municipio"><option>Funza</option><option>Mosquera</option><option>Madrid</option></select></label>
        <label>Contacto<input name="contacto" required maxLength={255} /></label>
        <button disabled={ocupado}>Registrar solicitud</button>
      </form>
    </details>}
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
