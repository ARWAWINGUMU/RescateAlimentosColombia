\set ON_ERROR_STOP on
BEGIN;
INSERT INTO iam.usuarios(id,correo_normalizado,nombre,hash_credencial)
SELECT md5('u'||i)::uuid,'nfr'||i||'@example.org','Prueba',hash_credencial
FROM iam.usuarios CROSS JOIN generate_series(1,999) i WHERE correo_normalizado='nfr0@example.org';
INSERT INTO iam.organizaciones
SELECT md5('o'||i)::uuid,'Prueba',case when i%2=0 then 'DONANTE' else 'RECEPTORA' end,
'SINTETICA',i,'Funza','Prueba','Verificada',1 FROM generate_series(0,99) i;
INSERT INTO iam.membresias
SELECT u.id,o.id,o.perfil,true FROM generate_series(0,999) i
JOIN iam.usuarios u ON u.correo_normalizado='nfr'||i||'@example.org'
JOIN iam.organizaciones o ON o.id=md5('o'||(i%100))::uuid;
COMMIT;
