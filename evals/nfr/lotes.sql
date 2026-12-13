\set ON_ERROR_STOP on
BEGIN;
CREATE TEMP TABLE insumos AS
SELECT 'nfr-'||i id, (ARRAY['Funza','Madrid','Mosquera'])[1+i%3] municipio
FROM generate_series(:inicio,:fin) i WHERE :inicio=0 OR i%5<>4
UNION ALL SELECT 'nfr-s'||i,'Funza' FROM generate_series(0,99) i WHERE :inicio>0;
INSERT INTO don.donacion
SELECT id,md5('o0')::uuid::text,'Fixture',municipio,ARRAY[id],now(),now() FROM insumos;
INSERT INTO don.lote(id,donacion_id,donante_id,municipio,alimento,categoria,cantidad_total,unidad,peso_unitario_kg,fecha_limite,tipo_fecha,limite_utc,plazo_aprovechamiento,ventana_inicio,ventana_fin,conservacion,declaracion_por,declaracion_en,estado,creado_en,publicado_en)
SELECT id,id,md5('o0')::uuid::text,municipio,'Pan','CAT-01',100,'unidad',0.5,current_date+10,'duracionMinima',now()+interval '10 days',now()+interval '48 hours',now()-interval '1 hour',now()+interval '48 hours','Fresco',md5('u0'),now(),'Publicado',now(),now() FROM insumos;
COMMIT;
