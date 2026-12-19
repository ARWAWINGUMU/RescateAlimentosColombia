-- Escenario sintético para demostración; no guarda credenciales ni códigos de recogida.
CREATE TABLE IF NOT EXISTS shared.demo_escenarios (
    id text PRIMARY KEY,
    iniciado_en timestamptz NOT NULL,
    completado_en timestamptz
);
