-- CUM: corpus normativo del RAG de la prevalidación (ADR-004, E3; domain.md §3.4).
-- pgvector viene en la imagen pgvector/pgvector:pg16; la extensión es de toda la base y la
-- crea el usuario de la migración (superusuario en docker-compose). IF NOT EXISTS: si otro
-- esquema ya la creó, no se toca.
CREATE EXTENSION IF NOT EXISTS vector;

-- Un fragmento por artículo o numeral, con id estable de cita
-- (p. ej. normativa/ley-1990-2019/art-8-num-2). La huella cambia con el texto o la cita y
-- obliga a reindexar; modelo_embedding evita comparar vectores de modelos distintos.
CREATE TABLE IF NOT EXISTS cum.fragmento_normativo (
    id text PRIMARY KEY,
    documento text NOT NULL,
    norma text NOT NULL,
    seccion text NOT NULL,
    texto text NOT NULL,
    url text NOT NULL,
    huella text NOT NULL,
    modelo_embedding text NOT NULL,
    embedding vector(768) NOT NULL,
    indexado_en timestamptz NOT NULL DEFAULT now()
);

-- El corpus tiene decenas de fragmentos: una búsqueda secuencial basta. Si crece a miles,
-- agregar en otra migración un índice hnsw (embedding vector_cosine_ops).
