import type { SesionCum } from "./api";
import { Expediente } from "./Expediente";
import { Prevalidacion } from "./Prevalidacion";
import "./cumplimiento.css";

/**
 * Vistas de Cumplimiento y trazabilidad para el contexto elegido.
 * La receptora no prevalida ni es dueña de prevalidaciones: solo ve el expediente.
 */
export function Cumplimiento({ sesion }: { sesion: SesionCum }) {
  return (
    <div className="cum">
      {sesion.perfil !== "RECEPTORA" && <Prevalidacion sesion={sesion} />}
      <Expediente sesion={sesion} />
    </div>
  );
}
