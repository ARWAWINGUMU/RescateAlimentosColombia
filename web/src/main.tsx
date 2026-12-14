import React from "react";
import { createRoot } from "react-dom/client";
import "./estilos.css";

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <main className="portada">
      <div className="marca">Rescate<span>Alimentos</span> <small>COLOMBIA</small></div>
      <h1>Más alimento.<br />Más oportunidades.</h1>
      <p>Un espacio para conectar excedentes con quienes pueden aprovecharlos.</p>
    </main>
  </React.StrictMode>,
);
