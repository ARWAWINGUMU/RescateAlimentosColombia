import { useState, type FormEvent } from "react";
import {
  consultarPrevalidacion,
  fechaColombia,
  PATRON_ID,
  prevalidar,
  type Imagen,
  type Prevalidacion as Datos,
  type SesionCum,
  type Solicitud,
} from "./api";

// Provisionales en CUM hasta que DON exponga su catálogo (domain/reglas.py).
const CATEGORIAS = ["CAT-01", "CAT-02", "CAT-03", "CAT-04", "CAT-05", "CAT-06"];
const UNIDADES = ["unidad", "kg", "g", "l", "ml", "paquete", "caja", "bolsa", "lata", "botella", "pan"];
const TIPOS_FECHA: [Solicitud["tipoFecha"], string][] = [
  ["vencimiento", "Fecha de vencimiento"],
  ["duracionMinima", "Consumir preferentemente antes de"],
  ["estimada", "Estimada por el donante"],
];
const SEVERIDADES: Record<string, string> = { IncumpleRegla: "Incumple regla" };
const MIMES = ["image/jpeg", "image/png", "image/webp"];
const MAX_IMAGEN_BYTES = 5 * 1024 * 1024;

/** Lote que DON puede pasar para prellenar el formulario al publicar. */
export type LoteDeclarado = Partial<Omit<Solicitud, "imagen">>;

type Props = { sesion: SesionCum; lote?: LoteDeclarado; alPrevalidar?: (resultado: Datos) => void };

/**
 * Prevalidación consultiva de un lote (RF-CUM-04). El donante la solicita; el dueño o un
 * administrador la consultan por identificador. Nunca aprueba ni rechaza (RN-12).
 */
export function Prevalidacion({ sesion, lote, alPrevalidar }: Props) {
  const [resultado, mostrar] = useState<Datos>();
  const [error, fallar] = useState("");
  const [ocupado, bloquear] = useState(false);
  const donante = sesion.perfil === "DONANTE";

  async function ejecutar(operacion: () => Promise<Datos>, alTerminar?: (r: Datos) => void) {
    if (ocupado) return;
    bloquear(true);
    fallar("");
    mostrar(undefined);
    try {
      const obtenido = await operacion();
      mostrar(obtenido);
      alTerminar?.(obtenido);
    } catch (e) {
      fallar((e as Error).message);
    } finally {
      bloquear(false);
    }
  }

  async function solicitar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const campos = new FormData(evento.currentTarget);
    const texto = (nombre: string) => String(campos.get(nombre) ?? "").trim();
    const archivo = (evento.currentTarget.elements.namedItem("imagen") as HTMLInputElement).files?.[0];
    let imagen: Imagen | undefined;
    if (archivo) {
      if (!MIMES.includes(archivo.type)) return fallar("La imagen debe ser JPEG, PNG o WebP.");
      if (archivo.size > MAX_IMAGEN_BYTES) return fallar("La imagen supera los 5 MB permitidos.");
      try {
        imagen = { mime: archivo.type as Imagen["mime"], base64: await aBase64(archivo) };
      } catch (e) {
        return fallar((e as Error).message);
      }
    }
    const solicitud: Solicitud = {
      categoria: texto("categoria"),
      descripcion: texto("descripcion"),
      cantidad: texto("cantidad"), // como texto: la API lo trata como decimal exacto
      unidad: texto("unidad"),
      fechaLimite: texto("fechaLimite"),
      tipoFecha: texto("tipoFecha") as Solicitud["tipoFecha"],
      ...(texto("conservacion") && { conservacion: texto("conservacion") }),
      ...(texto("loteId") && { loteId: texto("loteId") }),
      ...(imagen && { imagen }),
    };
    await ejecutar(() => prevalidar(sesion, solicitud), alPrevalidar);
  }

  async function consultar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const id = String(new FormData(evento.currentTarget).get("prevalidacionId") ?? "").trim();
    await ejecutar(() => consultarPrevalidacion(sesion, id));
  }

  return (
    <section className="cum-panel" aria-labelledby="cum-prevalidacion">
      <h2 id="cum-prevalidacion">Prevalidación de lotes</h2>
      <p className="muted">
        Revisión consultiva de los datos del lote frente a las reglas y la normativa. No aprueba ni rechaza la
        donación.
      </p>

      {donante && (
        <form onSubmit={solicitar} className="cum-campos" key={lote?.loteId ?? "manual"}>
          <label>
            Categoría
            <select name="categoria" required defaultValue={lote?.categoria ?? ""}>
              <option value="" disabled>
                Selecciona…
              </option>
              {CATEGORIAS.map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </label>
          <label className="cum-ancho">
            Descripción del alimento
            <textarea name="descripcion" required maxLength={500} rows={2} defaultValue={lote?.descripcion} />
          </label>
          <label>
            Cantidad
            <input
              name="cantidad"
              required
              type="number"
              min="0"
              step="any"
              defaultValue={lote?.cantidad === undefined ? undefined : String(lote.cantidad)}
            />
          </label>
          <label>
            Unidad
            <select name="unidad" required defaultValue={lote?.unidad ?? ""}>
              <option value="" disabled>
                Selecciona…
              </option>
              {UNIDADES.map((u) => (
                <option key={u}>{u}</option>
              ))}
            </select>
          </label>
          <label>
            Fecha límite
            <input name="fechaLimite" required type="date" defaultValue={lote?.fechaLimite} />
          </label>
          <label>
            Tipo de fecha
            <select name="tipoFecha" required defaultValue={lote?.tipoFecha ?? "vencimiento"}>
              {TIPOS_FECHA.map(([valor, etiqueta]) => (
                <option key={valor} value={valor}>
                  {etiqueta}
                </option>
              ))}
            </select>
          </label>
          <label>
            Condiciones de conservación (opcional)
            <input name="conservacion" maxLength={200} defaultValue={lote?.conservacion ?? undefined} />
          </label>
          <label>
            Identificador del lote (opcional)
            <input name="loteId" maxLength={128} pattern={PATRON_ID} defaultValue={lote?.loteId ?? undefined} />
          </label>
          <label className="cum-ancho">
            Foto de la etiqueta (opcional, JPEG, PNG o WebP, máximo 5 MB)
            <input name="imagen" type="file" accept={MIMES.join(",")} />
          </label>
          <div className="cum-ancho">
            <button disabled={ocupado}>{ocupado ? "Prevalidando…" : "Prevalidar lote"}</button>
          </div>
        </form>
      )}

      <form onSubmit={consultar} className="cum-consulta">
        <label>
          Identificador de una prevalidación existente
          <input name="prevalidacionId" required maxLength={128} pattern={PATRON_ID} autoComplete="off" />
        </label>
        <button className="secundario" disabled={ocupado}>
          Consultar prevalidación
        </button>
      </form>

      {error && <p role="alert" className="error">{error}</p>}
      {resultado && <ResultadoPrevalidacion resultado={resultado} />}
    </section>
  );
}

/** Solo presentación: DON puede reutilizarlo con la respuesta que ya tenga. */
export function ResultadoPrevalidacion({ resultado }: { resultado: Datos }) {
  const extraidos = resultado.datosExtraidos;
  return (
    <article className="cum-resultado" aria-label="Resultado de la prevalidación">
      <p className="aviso">{resultado.aviso ?? "Resultado consultivo: no aprueba ni rechaza el lote (RN-12)."}</p>
      <div>
        <strong>
          Modo {resultado.modo} · {resultado.estado}
        </strong>
        {resultado.motivoDegradacion && <> · {resultado.motivoDegradacion}</>}
      </div>
      <div className="muted">
        Prevalidación <code>{resultado.prevalidacionId}</code> · {fechaColombia(resultado.creadaEn)} (Colombia)
        {resultado.loteId && (
          <>
            {" "}
            · Lote <code>{resultado.loteId}</code>
          </>
        )}
      </div>

      {extraidos && (
        <div>
          <h3>Datos leídos de la etiqueta{extraidos.porConfirmar && " (por confirmar)"}</h3>
          <div>Producto: {extraidos.producto ?? "no identificado"}</div>
          <div>
            Fecha: {extraidos.fechaLimite ?? "no identificada"}
            {extraidos.tipoFecha && ` (${extraidos.tipoFecha})`}
          </div>
        </div>
      )}

      <h3>
        {resultado.hallazgos.length
          ? `${resultado.hallazgos.length} ${resultado.hallazgos.length === 1 ? "hallazgo" : "hallazgos"}`
          : "Sin hallazgos"}
      </h3>
      <ul className="cum-hallazgos">
        {resultado.hallazgos.map((hallazgo, i) => (
          <li key={hallazgo.codigo + i} data-severidad={hallazgo.severidad.toLowerCase()}>
            <strong>
              {SEVERIDADES[hallazgo.severidad] ?? hallazgo.severidad} · {hallazgo.mensaje}
            </strong>
            <div className="muted">
              Origen {hallazgo.origen}
              {hallazgo.regla && ` · ${hallazgo.regla}`} · <code>{hallazgo.codigo}</code>
            </div>
            {(hallazgo.citas ?? []).map((cita) => (
              <div key={cita.fragmentoId}>
                Fuente:{" "}
                {/^https:\/\//.test(cita.url) ? (
                  <a href={cita.url} target="_blank" rel="noopener noreferrer">
                    {cita.norma}, {cita.seccion}
                  </a>
                ) : (
                  `${cita.norma}, ${cita.seccion}`
                )}
              </div>
            ))}
          </li>
        ))}
      </ul>
    </article>
  );
}

function aBase64(archivo: File): Promise<string> {
  return new Promise((resolver, rechazar) => {
    const lector = new FileReader();
    lector.onload = () => resolver(String(lector.result).split(",")[1] ?? "");
    lector.onerror = () => rechazar(new Error("No se pudo leer la imagen."));
    lector.readAsDataURL(archivo);
  });
}
