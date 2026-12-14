import { createContext, useContext, type ReactNode } from "react";
import type { Organizacion } from "./api";

export type Perfil = "DONANTE" | "RECEPTORA" | "ADMINISTRADOR";
export type SesionTrabajo = {
  token: string;
  expiraEn: string;
  organizacion: string;
  perfil: Perfil;
};

const Contexto = createContext<SesionTrabajo | null>(null);
export function ProveedorSesion({ sesion, children }: { sesion: SesionTrabajo; children: ReactNode }) {
  return <Contexto.Provider value={sesion}>{children}</Contexto.Provider>;
}
export function useSesion() {
  const sesion = useContext(Contexto);
  if (!sesion) throw new Error("La vista necesita una sesión y un contexto seleccionados.");
  return sesion;
}

export function representar(token: string, expiraEn: string, org: Organizacion): SesionTrabajo {
  return { token, expiraEn, organizacion: org.id, perfil: org.perfil };
}
