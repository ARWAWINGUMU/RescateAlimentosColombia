# 3. Estrategia de pruebas y evaluación del desarrollo

## Cobertura y criterios de aceptación

La línea base [19d098d](../../evals/reports/cobertura-base-19d098d.json) cubrió 1.399 de 1.455 líneas de dominio y aplicación (96,15 %). IAM alcanzó 94,02 %, DON 97,76 %, RES 94,74 % y CUM 97,34 %. Los cuatro superaron el mínimo del 80 %. En [877ac13](https://github.com/kellysolanomt/RescateAlimentosColombia/actions/runs/49106890199) pasaron el grader y la integración con PostgreSQL. En la [integración temporal del 14 de diciembre](../../evals/reports/corte-temporal-14.json), coverage 7.8.2 registró 1.551/1.615 líneas (96,04 %) en las mismas capas. El alcance del código cambió entre mediciones. La verificación de la rama de entrega debe repetirse tras las fusiones.

| Contexto | Líneas cubiertas / totales | Cobertura |
|---|---:|---:|
| IAM | 409/435 | 94,02 % |
| DON | 481/492 | 97,76 % |
| RES | 185/195 | 94,87 % |
| CUM | 476/493 | 96,55 % |

El grader comprueba compilación, Ruff, arquitectura, esquemas, concordancia de contratos, pruebas y cobertura. Para cada tarea comprueba también el alcance y la ejecución de la prueba de aceptación en una copia aislada. En el [corte inicial de evals](../../evals/reports/consolidado-e3.json) aprobaron seis tareas RES, cinco casos de borde y una refactorización de la normalización decimal en código productivo. La sexta tarea se evaluó sobre 43899c6 con coverage 7.8.2 y obtuvo 96,22 % sin regresiones. El parche se conserva como evidencia.

## Calibración humano–Gemini en Reservas

El [corte de seis tareas](../../evals/reports/calibracion-res.json) obtuvo 6/6 aprobaciones conjuntas del grader determinista y Gemini 3.5 Flash Lite. José asignó las notas sin conocer los resultados de Gemini. Recibió explicaciones funcionales y había visto una propuesta de IA y resultados de mutación. La revisión fue asistida. Solo las notas de José se cuentan como humanas.

| Criterio | Coincidencias | Kappa de Cohen |
|---|---:|---:|
| Legibilidad | 6/6 | Indefinido |
| Casos de borde | 6/6 | Indefinido |
| Pruebas no engañosas | 4/6 | 0 |
| Veredicto | 6/6 | Indefinido |

Gemini dio 5 en todos los criterios. José dio 4 en efectividad a T-RES-01 por la dificultad de reproducir manualmente el instante, aunque la prueba controla el reloj, y a T-RES-06 por no verificar la compatibilidad histórica. Coincidieron 16 de 18 notas. Sin rechazos no se puede estimar el kappa del veredicto. En efectividad el acuerdo observado iguala al esperado por las frecuencias marginales.

Las pruebas detectaron [13 de 14 mutaciones seleccionadas](../../evals/reports/mutaciones-res14.json). Cambiar los separadores de la serialización en T-RES-06 conservó la equivalencia decimal pero alteró la huella histórica de solicitudes con varios campos. Una aserción experimental con la huella previa detectó el cambio. Se propone exigir una salida histórica conocida en refactorizaciones de compatibilidad. La rúbrica original y las notas permanecen intactas. La [sonda complementaria](../../evals/reports/sonda-res/README.md) se excluye del dataset y de la calibración. Gemini la rechazó por aceptar un saldo de 34 cuando se esperaban 40. El evaluador humano la aprobó sin puntuar los criterios. La mutación confirmó que la sonda no detecta la falta de restitución.

### Calibración complementaria de IAM

La [evidencia de Yeiner en 71e6dba, integrada en develop mediante el PR #40](https://github.com/kellysolanomt/RescateAlimentosColombia/blob/71e6dbaf94a870a94f179891aaf417b004d3902a/evals/reports/calibracion-iam.json) se verificó por separado con `python -m evals.consolidar --referencias`. Los cinco parches de referencia pasaron el grader y el juez. La revisión humana aprobó tres y rechazó dos. El acuerdo de veredicto fue 3/5 (60 %, κ = 0). Gemini aprobó todos los casos, de modo que el acuerdo observado coincide con el esperado por los márgenes. Este seguimiento posterior al corte temporal no altera la tasa de las seis corridas RES.

## Exactitud de prevalidación de etiquetas · NFR-CUM-03

En la [medición de CUM con Gemini 3.5 Flash Lite](../../evals/reports/nfr-cum-03/medicion-gemini-3.5-flash-lite-20261213T165539Z.json) del 13 de diciembre, la fecha límite coincidió en 33 de 34 etiquetas sintéticas (97,06 %, meta ≥ 90 %). Se detectaron las seis discrepancias sembradas (100 %, meta ≥ 90 %). Hubo cero hallazgos sin cita válida y cero decisiones de aprobación o rechazo. Un límite de solicitudes HTTP 429 impidió procesar una etiqueta, que se mantuvo en el denominador. Se comprobó la huella del archivo de anotaciones. Estos resultados describen el conjunto sintético y no permiten inferir exactitud sobre fotografías reales.

La [corrida previa con Gemini 3.8 Flash](../../evals/reports/nfr-cum-03/medicion-gemini-3.8-flash-20261213T155706Z.json) tuvo 33 respuestas degradadas por errores del proveedor y otra versión de las anotaciones. Se conserva como incidencia operativa y no se utiliza para ordenar los modelos por calidad.

## Rendimiento anterior al ajuste de conexiones

FastAPI y PostgreSQL en Docker Desktop con 2 vCPU y 2 GiB cada uno. k6 midió 600 s por serie tras 60 s de calentamiento. Los percentiles se calcularon sobre respuestas recibidas. Las series tuvieron 100 % de resultados esperados sobre las solicitudes evaluadas. Se usaron las [series iniciales](../../evals/reports/nfr12/) de 43899c6 y las [repeticiones](../../evals/reports/rep13/) de 4dd8a24 para RES, su tramo DON y eventos.

| Contexto y operación | Carga objetivo/s | P95 / P99 en ms | Límites en ms |
|---|---:|---:|---:|
| IAM sesión | 2 | 66 / 119 | 500 / 1.000 |
| IAM habilitación | 20 | 10 / 12 | 100 / 200 |
| DON catálogo | 15 | 12 / 13 | 500 / 1.000 |
| DON compromiso dentro de RES | 20 | 2,348 / 2,629 | 100 / 250 |
| RES creación | 20 | 17 / 18 | 300 / 600 |
| CUM historial experimental | 5 | 16 / 21 | 500 / 1.200 |
| CUM reglas | 20 | 13 / 15 | 300 / 800 |
| Eventos por sonda | 50 | 10 / 13 | 200 / 500 |

RES completó 12.000 solicitudes con distribución 80/20 y eventos 30.000 sin omisiones. Habilitación y eventos usaron sondas internas. Habilitación evaluó 12.000 de 12.001 respuestas. La prevalidación por reglas no acredita exactitud del modelo de IA.

## Integridad y recuperación

Cuatro [pruebas HTTP con IAM](../security/vector-res.md) confirmaron controles existentes en E2 y E3. Una recogida autorizada antes de la suspensión puede terminar después. IAM y RES acordaron el 14 de diciembre que la autorización previa permite finalizar la recogida en curso. La suspensión bloquea nuevas reservas y recogidas de la organización suspendida.

Antes del ajuste, el 503 excedía dos segundos. Ante un corte de PostgreSQL de 30 s, el 503 tardó 3,9732 s y 2,0242 s con DNS experimental. Ambos ensayos recuperaron la misma reserva en 0,5 s sin duplicar asignaciones. [David, en el PR #32](https://github.com/kellysolanomt/RescateAlimentosColombia/pull/32), midió 3,83 s al resolver el nombre db y 3,85 s al conectar. El tiempo de conexión por sí solo no limita la resolución DNS. Un corte reactivo tampoco garantiza la primera respuesta.
La [repetición de ESC-RES-16](../../evals/reports/rep13/recuperacion-corregida.json) con IAM y DNS normal de Compose limitó la espera al abrir conexiones nuevas a 1,25 s. Durante 30 s sin PostgreSQL, las tres solicitudes recibieron 503 en 1,2733, 1,2685 y 1,2674 s. Desde el inicio del arranque hasta recuperar la reserva transcurrieron 0,453 s. Dos reintentos devolvieron el mismo ID y una sola asignación. Se cumple el escenario de recuperación en este ensayo. Falta una ventana mensual real para evaluar disponibilidad.

[Anexo técnico con mediciones históricas, método y límites](e3-seccion-3-anexo.md).

## Verificación sobre e1df55b

[Siete series](../../evals/reports/final13/corte.json) después de acotar la apertura de conexiones. Cada serie tuvo 60 s de calentamiento y 600 s de carga, con 2 vCPU y 2 GiB por servicio. El piloto de disponibilidad usó otra API y BD en el mismo host. Historial mantiene carga experimental.

| Serie | Respuestas/s | P95 / P99 ms | Esperadas | Omitidas |
|---|---:|---:|---:|---:|
| sesion | 2.0 | 71 / 85 | 1200/1200 | 0 |
| habilitacion | 20.0 | 10 / 11 | 12000/12000 | 0 |
| catalogo | 15.0 | 11 / 12 | 9000/9000 | 0 |
| historial | 5.0 | 14 / 16 | 3000/3000 | 0 |
| reserva | 20.0 | 17 / 18 | 12000/12000 | 0 |
| reglas | 20.0 | 13 / 15 | 12000/12000 | 0 |
| eventos | 50.0 | 12 / 13 | 30000/30000 | 0 |

Las 79.200 respuestas evaluadas fueron las esperadas. RES mantuvo los percentiles de 17 y 18 ms. El tramo interno de DON registró 2,391 y 2,740 ms. Los [controles HTTP con PostgreSQL](../../evals/reports/seguridad-res/http-postgres-e1df55b.json) confirmaron una sola asignación y restitución del inventario tras cancelar.

El [piloto](../../evals/reports/final13/sondas.jsonl) registró 69 éxitos, 1 fallo y 0 minutos ausentes. La primera sonda repitió la clave del ensayo manual del mismo minuto y recibió 200 en lugar de 201. Se conserva como fallo del piloto. Falta un mes calendario para calificar disponibilidad.

### Corte temporal del 14 de diciembre · base 77f8b16

El [corte temporal](../../evals/reports/corte-temporal-14.json) combina la rama de RES con las propuestas IAM y DON y el CUM de develop. Las 21 tareas superan el mínimo de 20 y comprenden 13 casos de borde, 2 correcciones de defectos, 4 refactorizaciones y 2 reglas de negocio. La distribución de evidencias determina el denominador de cada tasa.

| Contexto | Tareas | Evidencia determinista | Aprobación conjunta documentada |
|---|---:|---|---|
| RES | 6 | 6/6 corridas | 6/6 corridas |
| IAM | 5 | 5/5 referencias | 5/5 referencias en el seguimiento 71e6dba |
| DON | 5 | 5/5 referencias | 5/5 referencias |
| CUM | 5 | 5/5 referencias | 5/5 referencias (PR #49, posterior al corte) |

El acuerdo de RES no se extrapola al equipo. DON documenta su revisión humana en su propia evidencia. El consolidador solo agrega notas estructuradas con huellas verificables. El corte definitivo depende de la integración de ramas.

### Corte de cierre del 15 de diciembre · develop 8d3329d

Con los PR #32 a #52 fusionados se regeneraron los dos cortes con `python -m evals.consolidar`: el de [corridas del agente](../../evals/reports/consolidado-e3.json) y el de [soluciones de referencia](../../evals/reports/consolidado-e3-referencias.json) (`--referencias`). Reconocen las 21 tareas y no se suman entre sí.

| Corte | Contexto | Tareas | Determinista | Gemini | Humano | Conjunta |
|---|---|---:|---:|---:|---:|---:|
| Agente | RES | 6 | 6/6 | 6/6 | 6/6 | 6/6 |
| Referencias | IAM | 5 | 5/5 | 5/5 | 3/5 | 5/5 |
| Referencias | DON | 5 | 5/5 | 5/5 | 5/5, en su [evidencia](../specs/donations-inventory/evidencia-e3.md) | 5/5 |
| Referencias | CUM | 5 | 5/5 | 5/5 | 5/5 | 5/5 |

La aprobación conjunta exige grader determinista y Gemini. La revisión humana de DON no está en el formato del consolidador, que la muestra como pendiente. Calibración humano–Gemini sobre las diez referencias con notas estructuradas (IAM y CUM): acuerdo de veredicto 8/10 (κ = 0), legibilidad 6/10 (κ = 0), casos de borde 8/10 (κ = 0,41) y pruebas no engañosas 6/10 (κ = 0). Gemini aprobó todo; los dos rechazos son de la revisión humana de IAM. En CUM, David aplicó 42 mutaciones al código y las pruebas de referencia detectaron 39.

Verificación del mismo commit con el sistema levantado desde cero en un proyecto Compose aislado: 573 pruebas sin integración y 87 omitidas; 48 de integración con PostgreSQL y 2 omitidas de IAM que requieren HTTP; 60 de seguridad por HTTP, 1 fallo esperado (SEG-CUM-08) y ninguna omitida, que incluyen esas dos; 13 de evals; 35 de la web con build. El grader determinista aprobó sus seis controles y la cobertura fue 1.551/1.615 (96,04 %), con los mismos valores por contexto de la tabla inicial. Las selecciones se solapan y no deben sumarse.

Se verificó el listado de reservas activas por nginx, IAM y PostgreSQL con dos receptoras verificadas. La titular vio su reserva sin código y la segunda recibió lista vacía y total cero. Para reproducir, usar las variables de tests/security/README.md con RESCATE_API_URL apuntando a la URL web seguida de /api y ejecutar `python -m pytest tests/security/test_res_listado.py -m seguridad`. Las pruebas de React usan HTTP simulado y cubren filtro, cambio de organización, 401 y 403. No se midió rendimiento en este recorrido.

### Reintentos de Reservas · 13 de diciembre

En el entorno local con nginx, IAM y PostgreSQL, la prueba
`tests/security/test_res_listado.py::test_reserva_y_cancelacion_repetidas_conservan_inventario`
publicó 10 unidades. La reserva de 3 obtuvo 201 y su reintento obtuvo 200 con
el mismo identificador, sin devolver el código. Quedaron 7 unidades. Ambas
cancelaciones con la misma clave devolvieron 200 y dejaron 10 unidades.
En el ensayo independiente de solape con PostgreSQL, una recogida autorizada antes de la suspensión terminó después. Las operaciones nuevas recibieron 403. El saldo final conservó 6 unidades disponibles, 2 comprometidas y 2 entregadas. El resultado coincide con el acuerdo IAM/RES.

## Recorrido RES con auditoría · 14 de diciembre

La [prueba HTTP](../../tests/security/test_res_listado.py) publicó un lote de diez unidades con IAM y PostgreSQL a través de nginx. Tras reservar tres, repitió la recogida y la confirmación con la misma clave por operación. Quedaron siete disponibles, cero comprometidas y tres entregadas. El expediente íntegro mostró una creación, una recogida y una confirmación.

Las [pruebas React](../../web/src/reservas/Reservas.test.tsx) simulan HTTP y el aviso de aceptación. Verifican el bloqueo sin aviso, la aceptación obligatoria, la justificación de faltantes y el reintento tras 503. El recorrido HTTP utiliza la versión v1. Falta proporcionar a la interfaz el texto aprobado del aviso para demostrar la confirmación en navegador.

## Reproducción del corte temporal

En una copia desechable se combinaron, en orden, RES 5ea2adc, IAM 1bfe1f2 y 97b4d22, y DON 2bed06e. Se conservaron ambas entradas de la bitácora IAM y las variables de CUM y del juez en .env.example. Se añadió la prueba HTTP de recogida de este cambio. No se fusionaron ramas remotas.

La medición sin integración registró 567 pruebas aprobadas y 37 omitidas. La selección de integración pasó 48 con PostgreSQL y omitió dos de IAM que también requieren HTTP. Al ejecutar la suite de seguridad en Compose con IAM configurado para pruebas, se aprobaron 38 sin omisiones, incluidas esas dos. SEG-CUM-08 sigue marcado como fallo esperado por falta de anclaje externo de la cadena. Las selecciones se solapan y no deben sumarse. En la rama RES pasaron 13 pruebas de evals. En el cierre web pasaron 21 pruebas con jsdom, incluida la verificación del estado textual de la tarjeta de reserva. La [simulación de reserva y entrega](e3-vistas-res.md) se documenta por separado.
