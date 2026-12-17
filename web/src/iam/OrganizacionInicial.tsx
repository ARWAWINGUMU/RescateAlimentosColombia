import { useState } from "react";
import { SeleccionarContexto } from "./Contexto";
import { Organizaciones } from "./Organizaciones";
import type { Organizacion } from "./api";

export function OrganizacionInicial({ token, alElegir, alAdministrar }: {
  token: string; alElegir: (org: Organizacion) => void; alAdministrar?: () => void;
}) {
  const [accion, elegir] = useState<"entrar" | "solicitar" | "consultar">("entrar");
  const opciones = [
    { id: "entrar" as const, titulo: "Entrar a mi organización", descripcion: "Ya represento a una organización y tengo su código de organización." },
    { id: "solicitar" as const, titulo: "Registrar mi organización", descripcion: "Quiero solicitar el registro de un donante o una organización receptora." },
    { id: "consultar" as const, titulo: "Consultar mi solicitud", descripcion: "Tengo el código y ya cuento con representación activa o permisos administrativos." },
  ];
  return <section className="organizacion-inicial" aria-labelledby="titulo-organizacion">
    <div className="espacio-titulo"><h2 id="titulo-organizacion">Comencemos con tu organización</h2><p className="muted">Elige la opción que corresponda a tu caso. Crear una cuenta y registrar una organización son pasos diferentes.</p></div>
    <div className="organizacion-opciones" role="group" aria-label="¿Qué quieres hacer?">
      {opciones.map((opcion, i) => <button type="button" className="secundario" key={opcion.id} aria-pressed={accion === opcion.id} onClick={() => elegir(opcion.id)}>
        <span className="organizacion-numero">0{i + 1}</span><strong>{opcion.titulo}</strong><span>{opcion.descripcion}</span>
      </button>)}
    </div>
    <div hidden={accion !== "entrar"}><SeleccionarContexto token={token} alElegir={alElegir} alAdministrar={alAdministrar} /></div>
    <div hidden={accion === "entrar"}><Organizaciones token={token} modo={accion === "solicitar" ? "solicitar" : "consultar"} /></div>
  </section>;
}
