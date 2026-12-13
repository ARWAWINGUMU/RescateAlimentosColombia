# Ensayo local de Entrega 3

Escenario aislado de un solo uso. Aplicación 43899c6. No usar con datos reales.
El controlador supone que ya se inició la primera serie. No lanzarlo dos veces.
El proyecto Compose exclusivo es rescatenfr12, sin archivos .env ni clave de Gemini.
Las rutas /sonda solo existen en la red de la prueba, sin puerto HTTP publicado.

## Preparación en Windows

1. Guardar en .venv/activos-nfr.txt los nombres de los contenedores previos activos
   y detener solo los proyectos acordados. Verificar que no queden competidores.
2. Configurar POSTGRES_PUERTO=127.0.0.1:55433, API_PUERTO=127.0.0.1:18080,
   AUTENTICACION=iam, NIVEL_LOG=WARNING. Ejecutar desde la raíz
   `docker compose -p rescatenfr12 up -d --build --wait` sobre volumen nuevo.
3. Registrar por POST /iam/usuarios al usuario de prueba nfr0@example.org con
   nombre Carga y la clave sintética de login() en carga.js. Ejecutar iam.sql
   por psql dentro de rescatenfr12-db-1. Verificar 1000 usuarios, 100 organizaciones
   verificadas y 1000 membresías. Ninguna identidad corresponde a datos reales.
4. Lanzar desde PowerShell la primera serie y el controlador con acceso a Docker.

~~~powershell
$dir=(Resolve-Path evals/nfr).Path
docker run -d --name nfr-sesion --network rescatenfr12_default --mount "type=bind,source=$dir,target=/nfr,readonly" -e CASO=sesion grafana/k6:0.57.0 run -q --out json=/tmp/raw.json /nfr/carga.js
.venv/Scripts/python.exe evals/nfr/ejecutar.py
~~~

Las muestras en .venv/nfr12 se conservan fuera de Git. El controlador agrega JSON
en evals/reports/nfr12 y actualiza la sección 3 al terminar cada serie.
Al completar la secuencia detiene el Compose dedicado y arranca los contenedores
anteriores registrados de Grupo 7, Chatwoot y la base de integración. Si se interrumpe
el proceso, comprobar el estado de los contenedores antes de restaurar. No elimina volúmenes.

## Lectura

- k6, llegadas constantes, 12 VU preasignados y hasta 50. Latencia del cliente
  entre inicio y retorno HTTP con resolución de 1 ms. Timeout 5 s. La tasa es
  respuestas por 600 s de llegadas, con hasta 8 s de gracia para completar.
  Verificar omitidas, códigos, conteo y primera/última respuesta antes de acreditar.
- IAM sesión rota 1000 cuentas y habilitación reparte 100 sesiones entre las
  100 organizaciones, alternando PUBLICAR y RESERVAR. Se exige PERMITIDO.
- Catálogo pide 20 lotes en Funza con CAT-01 sobre 2000 lotes en tres municipios.
- Historial usa 100 eventos de una referencia. Se eligieron 5/s sin meta oficial
  de caudal. Valida integridad y presencia de registros.
- RES añade lotes hasta cubrir 80 % de referencias individuales y 20 % compartidas
  entre 100 lotes. La duración de compromiso se toma dentro de RES antes del log.
  Solo se calcula si aparecen 13200 tramos y 12000 respuestas esperadas,
  excluyendo los primeros 1200 tramos por orden de terminación.
- Reglas sin imagen ni proveedor. Eventos usa el servicio de auditoría con
  ReservaCreada sintética y sesión real, sin medir el retraso del outbox.
  Los tiempos incluyen autenticación y transporte. Las series comparten BD
  acumulativa. No se ensaya IA externa ni disponibilidad mensual.
- Para el dictamen contrastar los resultados con docs/specs de cada contexto.
  No equiparar el ritmo programado al caudal efectivamente conseguido.

## Control de solicitudes adicionales

Ejecutar `uv run python evals/nfr/verificar.py` desde la raíz para contrastar
las series cerradas con las muestras k6. La columna iniciadas del JSON cuenta
operaciones evaluadas. En sesión se incluyeron 1201. En habilitación se observaron
12001 HTTP 200, con 12000 evaluadas por contenido y tiempo. El último HTTP 200
no tiene validación funcional y se excluye de los percentiles. En catálogo
rige el mismo filtro posterior al envío. Desde historial, el límite se aplica
antes del envío en ambas fases, para impedir solicitudes adicionales.

## ESC-RES-16 tras el ajuste

En un Compose de ensayo con IAM, usar la imagen reconstruida con el cambio de shared/bd.py, sin dns_opt y con un lote sintético libre (nfr-14 en rep13). Desde la red de prueba iniciar sesión y reservar una unidad. Conservar el ID para el contraste, simulando que el cliente perdió la respuesta. Detener solo la BD de ensayo durante 30 s. Cronometrar tres POST consecutivos con el mismo cuerpo, sesión, organización y clave. Reiniciar la BD y reintentar hasta 60 s. Confirmar dos respuestas 200 con el mismo ID y verificar count(*) y sum(cantidad) en don.asignacion para ese lote. Ver [resultado](../reports/rep13/recuperacion-corregida.json).

La espera de apertura se limita a 1,25 s o al valor configurado si es inferior. El controlador puede terminar en segundo plano. Se permiten 20 aperturas concurrentes por proceso y se cierran las conexiones tardías. El límite no cubre la espera en el pool, consultas lentas ni el tiempo total de cualquier solicitud. Las series k6 publicadas son anteriores al cambio.

## Piloto de disponibilidad y control HTTP

Usar solo la instancia de ensayo con los usuarios de iam.sql y lotes nfr-19 y nfr-24 vigentes. Ejecutar dentro del contenedor API con el montaje de compose.yml. No mezclar con la instancia de k6.

~~~text
docker exec rep13-api-1 python /sonda/control_res.py
docker exec rep13-api-1 python /sonda/sonda_res.py 70
~~~

Guardar la salida de la segunda orden en JSONL UTF-8. Cada minuto UTC se inicia sesión, se reserva una unidad de nfr-19 y se cancela con otra clave. Cuenta como éxito si se recibe 201 en estado activo y 200 al cancelar la misma reserva. El reloj del cliente asigna una clave por minuto. Reiniciar en el mismo minuto puede devolver un 200 de repetición. Las credenciales son sintéticas y la salida omite tokens e identificadores. Renovar los lotes de ensayo antes de su vencimiento para una observación prolongada.

Para el corte e1df55b se usó final13 con una base nueva, ambos puertos sin publicar, API instrumentada desde el arranque y las siete series consecutivas en el orden de ejecutar.py. El piloto en rep13 y la BD de integración compartieron el host. Cada servicio de la carga tuvo 2 vCPU y 2 GiB. El directorio de entrada contiene los siete resúmenes y las muestras k6 en raw/. La salida debe ser nueva.

~~~text
python -m evals.nfr.corte .venv/final13 .venv/sondas13.jsonl evals/reports/final13
~~~

El piloto informa minutos observados, ausentes, fallidos y correctos. Solo disponibilidad.consolidar permite calcular el indicador de un mes calendario cerrado en Colombia.
