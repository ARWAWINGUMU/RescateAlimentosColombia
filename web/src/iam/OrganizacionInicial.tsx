import { useState } from "react";
import { SeleccionarContexto } from "./Contexto";
import { Organizaciones } from "./Organizaciones";
import { MisOrganizaciones } from "./MisOrganizaciones";
import { MisSolicitudes } from "./MisSolicitudes";
import type { Organizacion } from "./api";

export function OrganizacionInicial({ token, alElegir, alAdministrar, seleccionarUnica = true }: {
  token: string; alElegir: (org: Organizacion) => void; alAdministrar?: () => void; seleccionarUnica?: boolean;
}) {
  const [accion, elegir] = useState<"entrar" | "solicitar" | "consultar">("entrar");
  const opciones = [
    { id: "entrar" as const, titulo: "Mis organizaciones", descripcion: "Elige una de las organizaciones que tienes asignadas, sin copiar códigos." },
    { id: "solicitar" as const, titulo: "Registrar organización", descripcion: "Quiero solicitar el registro de un donante o una organización receptora." },
    { id: "consultar" as const, titulo: "Mis solicitudes", descripcion: "Consulta el estado y los detalles de las solicitudes que creaste, sin escribir códigos." },
  ];
  return <section className="organizacion-inicial" aria-labelledby="titulo-organizacion">
    <div className="espacio-titulo"><h2 id="titulo-organizacion">Tu espacio de trabajo</h2><p className="muted">Selecciona una organización para continuar o solicita el registro de una nueva.</p></div>
    <div className="organizacion-opciones organizacion-opciones-compactas" role="group" aria-label="¿Qué quieres hacer?">
      {opciones.map((opcion, i) => <button type="button" className="secundario" key={opcion.id} aria-label={opcion.titulo} aria-pressed={accion === opcion.id} onClick={() => elegir(opcion.id)}>
        <span className="organizacion-numero">0{i + 1}</span><strong>{opcion.titulo}</strong><span>{opcion.descripcion}</span>
      </button>)}
    </div>
    <div hidden={accion !== "entrar"}><MisOrganizaciones token={token} alElegir={alElegir} activa={accion === "entrar"} seleccionarUnica={seleccionarUnica} alRegistrar={() => elegir("solicitar")} />
      <details className="organizacion-codigo"><summary>Otras opciones: entrar con código</summary><SeleccionarContexto token={token} alElegir={alElegir} alAdministrar={alAdministrar} /></details>
    </div>
    <div hidden={accion !== "solicitar"}><Organizaciones token={token} modo="solicitar" alSolicitar={() => elegir("consultar")} /></div>
    {accion === "consultar" && <MisSolicitudes token={token} alRegistrar={() => elegir("solicitar")} />}
  </section>;
}
