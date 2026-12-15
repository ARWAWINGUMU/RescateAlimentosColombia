# Datos de demostración para la sustentación

Desde la raíz del repositorio, con Docker local, Compose 2.24.4 o superior y uv con las dependencias de desarrollo, ejecutar una sola vez por escenario a la vez.

```sh
uv run --locked python scripts/semilla.py
```

Abrir la URL indicada (por defecto http://127.0.0.1:18085). En la carpeta privada
`~/.rescate-demo` del usuario, abrir `escenario-1.accesos.json`. Cada integrante
genera sus propias claves. Para el donante y la receptora copiar el identificador
de organización de ese archivo después del ingreso. Para el administrador elegir
la opción administrativa. No proyectar ni compartir los archivos de esa carpeta.
Contienen secretos locales en texto plano, incluidos los de la base y la firma IAM
en el archivo de estado. No versionarlos ni usar datos reales.

## Recorrido

1. Como receptora, abrir el catálogo de Funza. Hay 20 unidades de pan, 13 de arepas y 10 de galletas disponibles al inicio.
2. Reservar dos panes. Conservar el código de recogida que se muestra una sola vez. Abrir una ventana privada como donante y registrar la recogida usando el ID de la reserva, el código y la cantidad entregada.
3. Volver a Mis reservas y actualizar. Hay además una recogida de arepas y una reserva cerrada de galletas. El expediente de esta última incluye creación, recogida y confirmación. Copiar el ID en Cumplimiento o usar «Ver expediente» si la versión desplegada incluye ese botón.
4. Como administrador se pueden revisar las organizaciones y los expedientes. Los datos, evidencias, declaraciones y aceptaciones de la semilla son ficticios.

## Repetir y detener

```sh
uv run --locked python scripts/semilla.py --detener
uv run --locked python scripts/semilla.py --escenario 2
uv run --locked python scripts/semilla.py --escenario 2 --detener
```

Repetir el mismo número conserva la actividad manual, los identificadores y los saldos.
Si se interrumpe una petición justo antes de guardar su resultado, puede hacer falta
otro número. Las ventanas de recogida duran seis días desde la creación del escenario.
Para volver al inicio o renovar fechas, detener el escenario y elegir un número nuevo.
Se pueden mantener dos escenarios activos en puertos distintos configurando
`WEB_PUERTO` en la terminal. Detener conserva los volúmenes. Conservar el archivo
de estado que vincula el escenario con su proyecto Compose.

Se construye la rama actual en un proyecto Compose propio. Solo nginx publica puerto
en 127.0.0.1. La semilla utiliza la API a través de nginx y el comando oficial de
bootstrap dentro de su propio contenedor. No borra tablas ni reutiliza la base de
desarrollo. No se configura Gemini. Los expedientes se comprueban con las credenciales
de la receptora y un máximo de 30 rondas de consulta para esperar al outbox.
