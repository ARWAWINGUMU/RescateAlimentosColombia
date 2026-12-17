import { useRef, useState } from "react";
import { Organizaciones } from "./Organizaciones";
import { MisOrganizaciones } from "./MisOrganizaciones";
import { MisSolicitudes } from "./MisSolicitudes";
import type { Organizacion } from "./api";

export function OrganizacionInicial({ token, alElegir, seleccionarUnica = true, alContar }: {
  token: string; alElegir: (org: Organizacion) => void; alAdministrar?: () => void; seleccionarUnica?: boolean; alContar?: (cantidad: number) => void;
}) {
  const [accion, cambiarAccion] = useState<"entrar" | "solicitar" | "consultar">("entrar");
  const [cantidad, contar] = useState<number>();
  const eleccionManual = useRef(false);
  const elegir = (destino: "entrar" | "solicitar" | "consultar") => { eleccionManual.current = true; cambiarAccion(destino); };
  return <section className="organizacion-inicial producto-onboarding">
    <div className="producto-acciones">
      {!!cantidad && accion !== "entrar" && <button key="organizaciones" className="secundario" onClick={() => elegir("entrar")}>Mis organizaciones</button>}
      {accion !== "consultar" && <button key="solicitudes" className="secundario" onClick={() => elegir("consultar")}>Mis solicitudes</button>}
      {accion !== "solicitar" && <button key="registrar" onClick={() => elegir("solicitar")}>Registrar organización</button>}
      {accion === "solicitar" && <button key="volver" className="secundario" onClick={() => elegir(cantidad ? "entrar" : "consultar")}>← Volver</button>}
    </div>
    <div hidden={accion !== "entrar"}><MisOrganizaciones token={token} alElegir={alElegir} activa={accion === "entrar"} seleccionarUnica={seleccionarUnica} alCargar={n => { contar(n); alContar?.(n); if (n === 0 && !eleccionManual.current) cambiarAccion("consultar"); }} alRegistrar={() => elegir("solicitar")} /></div>
    <div hidden={accion !== "solicitar"}><Organizaciones token={token} modo="solicitar" alSolicitar={() => elegir("consultar")} /></div>
    {accion === "consultar" && <MisSolicitudes token={token} mostrarRegistro={false} alRegistrar={() => elegir("solicitar")} />}
  </section>;
}
