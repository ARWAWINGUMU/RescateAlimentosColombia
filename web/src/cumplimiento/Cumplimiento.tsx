import type { SesionCum } from "./api";
import { Expediente } from "./Expediente";
import { Prevalidacion, type LoteDeclarado } from "./Prevalidacion";
import "./cumplimiento.css";

/**
 * Vistas de Cumplimiento y trazabilidad para el contexto elegido.
 * La receptora no prevalida ni es dueña de prevalidaciones: solo ve el expediente.
 * `lote` prellena la prevalidación y `expediente` abre el historial de ese identificador,
 * para que DON y RES enlacen desde sus tarjetas sin que el usuario copie ids.
 */
type Props = { sesion: SesionCum; lote?: LoteDeclarado; expediente?: string; soloTrazabilidad?: boolean };

export function Cumplimiento({ sesion, lote, expediente, soloTrazabilidad = false }: Props) {
  return (
    <div className="cum">
      {!soloTrazabilidad && sesion.perfil !== "RECEPTORA" && <Prevalidacion sesion={sesion} lote={lote} />}
      <Expediente sesion={sesion} identificador={expediente} />
    </div>
  );
}
