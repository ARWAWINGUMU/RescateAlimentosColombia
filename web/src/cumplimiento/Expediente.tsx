import { useEffect, useState, type FormEvent } from "react";
import { consultarExpediente, fechaColombia, PATRON_ID, type Expediente as Datos, type SesionCum } from "./api";

/**
 * Auditoría: historial encadenado de una donación, lote o reserva (RF-CUM-01 y RF-CUM-02).
 * `identificador` permite abrirlo desde otra vista (p. ej. la tarjeta de un lote) sin copiar el id.
 */
export function Expediente({ sesion, identificador }: { sesion: SesionCum; identificador?: string }) {
  const [expediente, mostrar] = useState<Datos>();
  const [error, fallar] = useState("");
  const [ocupado, bloquear] = useState(false);

  async function buscar(id: string, vigente: () => boolean = () => true) {
    bloquear(true);
    fallar("");
    mostrar(undefined);
    try {
      const obtenido = await consultarExpediente(sesion, id);
      if (vigente()) mostrar(obtenido);
    } catch (e) {
      if (vigente()) fallar((e as Error).message);
    } finally {
      if (vigente()) bloquear(false);
    }
  }

  useEffect(() => {
    if (!identificador) return;
    let vigente = true;
    void buscar(identificador, () => vigente);
    return () => {
      vigente = false;
    };
    // Solo se vuelve a consultar cuando cambia el identificador recibido o la sesión.
  }, [identificador, sesion.token, sesion.organizacion]);

  function consultar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (ocupado) return;
    void buscar(String(new FormData(evento.currentTarget).get("identificador") ?? "").trim());
  }

  return (
    <section className="cum-panel" aria-labelledby="cum-expediente">
      <h2 id="cum-expediente">Expediente de auditoría</h2>
      <p className="muted">
        {sesion.perfil === "ADMINISTRADOR"
          ? "Consulta el historial completo de una donación, lote o reserva."
          : "Consulta el historial de una donación, lote o reserva en la que participa tu organización."}
      </p>
      <form onSubmit={consultar} className="cum-consulta" key={identificador ?? ""}>
        <label>
          Identificador de donación, lote o reserva
          <input
            name="identificador"
            required
            maxLength={128}
            pattern={PATRON_ID}
            autoComplete="off"
            defaultValue={identificador}
          />
        </label>
        <button disabled={ocupado}>{ocupado ? "Consultando…" : "Consultar expediente"}</button>
      </form>
      {error && <p role="alert" className="error">{error}</p>}
      {expediente && <Historial expediente={expediente} />}
    </section>
  );
}

function Historial({ expediente }: { expediente: Datos }) {
  const { integridad, registros } = expediente;
  return (
    <div>
      <p role="status" className={integridad.integra ? "aviso" : "error"}>
        {integridad.integra
          ? `Cadena de auditoría íntegra: ${integridad.verificados} registros verificados en total.`
          : `Cadena alterada desde el registro ${integridad.primerRegistroRoto}. No uses este historial como soporte.`}
      </p>
      <h3>
        {registros.length} {registros.length === 1 ? "registro" : "registros"} de <code>{expediente.identificador}</code>
      </h3>
      <ol className="cum-registros">
        {registros.map((registro) => (
          <li key={registro.secuencia}>
            <strong>
              #{registro.secuencia} · {registro.tipo}
            </strong>
            <div>
              {registro.contexto} · {fechaColombia(registro.ocurridoEn)} (Colombia)
            </div>
            <div>
              Agregado <code>{registro.agregadoId}</code>
              {registro.actorId && (
                <>
                  {" "}
                  · Actor <code>{registro.actorId}</code>
                </>
              )}
            </div>
            <details>
              <summary>Datos y huella</summary>
              <pre>{JSON.stringify(registro.datos, null, 2)}</pre>
              <div>
                Huella <code>{registro.huella}</code>
              </div>
              <div>
                Anterior <code>{registro.huellaAnterior}</code>
              </div>
            </details>
          </li>
        ))}
      </ol>
    </div>
  );
}
