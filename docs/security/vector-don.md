# V2. Manipulación de parámetros e IDOR en donaciones e inventario

El contexto DON expone por HTTP la publicación de donaciones (`POST /donaciones`), la consulta de lotes propios (`GET /lotes/propios`), la bandeja de avisos (`GET /avisos`) y el catálogo (`GET /lotes`). Ninguno de estos endpoints recibe un identificador de organización como parámetro: el donante se resuelve siempre desde el actor autenticado por IAM, nunca desde algo que el cliente pueda manipular. RF-DON-08 (retirar/editar un lote) es `Posterior` y no está implementado, así que el IDOR clásico de "editar el recurso de otro por su id" no tiene superficie de ataque hoy en DON — el riesgo real es que esa falta de parámetro explícito esté mal aprovechada (que el servidor filtre igual por alguna otra vía) o que el filtro del catálogo acepte entradas fuera de forma.

| Riesgo | Control observado en `19d098d` | Validación y seguimiento |
| --- | --- | --- |
| Publicar o consultar "mis lotes" sin sesión o con sesión cerrada | `obtener_actor` exige un JWT válido emitido por IAM; sin él, FastAPI responde 401 antes de llegar a `ServicioPublicacion`/`ServicioLotesDonante`. | Confirmar que ninguna donación se crea y que `/lotes/propios` no filtra datos de ninguna organización sin sesión. |
| Un donante consulta lotes de otra organización donante | `ServicioLotesDonante.listar` siempre filtra `self._lotes.listar_por_donante(uow, actor.organizacion_id, …)`: el `organizacion_id` sale del actor autenticado, no de un parámetro de la petición (I-DON-2). | Crear una segunda organización donante y comprobar en ambos sentidos que ninguna ve los lotes de la otra, en todas las páginas. |
| Un perfil distinto de Donante publica o consulta "mis lotes" | `ServicioLotesDonante.listar` rechaza con `NoAutorizado("perfil_incompatible", …)` si `actor.perfil is not Perfil.DONANTE`; la publicación exige la acción `PUBLICAR` en IAM para el perfil Donante (ESC-DON-49). | Verificar con el perfil Receptora que ambos endpoints devuelven 403 y no crean ni filtran nada. |
| Inyección o manipulación en los filtros del catálogo (`categoria`, `disponibleMinimo`, `municipio`) | El esquema HTTP de `GET /lotes` ya restringe `categoria` a `^CAT-\d{2}$`, `disponibleMinimo` a `gt=0` y `municipio` a la lista cerrada del piloto (`Literal[MUNICIPIOS]`); FastAPI/Pydantic rechaza cualquier otro valor con 422 antes de construir la consulta. | Enviar una carga tipo inyección SQL, un valor negativo y un municipio fuera del piloto; confirmar 422 en los tres casos y que la base nunca recibe la consulta. |

## Evidencia de ejecución

Las 4 pruebas de [`tests/security/test_don_iam.py`](../../tests/security/test_don_iam.py) corren contra la aplicación completa con `AUTENTICACION=iam` (JWT real emitido por IAM, no el modo `fake` de `tests/donations_inventory/test_api.py`, donde el actor sale de cabeceras y estos ataques no significan nada):

```text
uv run pytest tests/security/test_don_iam.py -v
```

| Prueba | Resultado |
| --- | --- |
| `test_sin_autenticacion_no_publica_ni_lista_lotes_propios` | PASA — 401 en ambos endpoints sin sesión |
| `test_otro_donante_jamas_ve_los_lotes_de_otra_organizacion` | PASA — ningún donante ve los lotes del otro, en ningún sentido ni página |
| `test_perfil_receptora_no_publica_ni_lista_lotes_propios` | PASA — 403 `perfil_incompatible` en ambos endpoints |
| `test_filtro_del_catalogo_rechaza_parametros_fuera_de_forma` | PASA — 422 en los tres payloads fuera de forma (inyección, negativo, municipio fuera del piloto) |

Ejecutado el 2026-12-13 sobre `develop` (`7e05888`, la base del equipo para E3 desde el commit `19d098d`), sin cambios de código productivo en ese momento: `uv run pytest tests/security/test_don_iam.py -v` → **4 passed**. `uv run ruff check`/`ruff format --check` sobre el archivo: limpio.

Los 4 controles ya estaban vigentes en `19d098d` (commit base del equipo al iniciar E3): esta tabla no escenifica una falla que no existe, confirma con pruebas automatizadas con agentes de IA — como exige el enunciado — que el diseño (filtrar por actor autenticado, nunca por parámetro; validar el esquema antes de construir la consulta) sostiene las invariantes de DON bajo entradas adversarias. Si alguna prueba fallara contra `develop`, se documentaría aquí como hallazgo real con su remediación, siguiendo el mismo formato antes/después de `vector-res.md`.

## Análisis estático complementario

```text
uv run ruff check --select S src/rescate/donations_inventory
uv run --with pip-audit pip-audit
```

- `pip-audit`: sin vulnerabilidades conocidas en las dependencias (el único paquete no auditado es `rescate-alimentos` mismo, el propio proyecto, que no está en PyPI).
- `ruff --select S`: encontró inicialmente **9 hallazgos `S608`** en `src/rescate/donations_inventory/adapters/persistence/sql.py` (construcción de consultas por concatenación de cadenas). Verificados a mano uno por uno: ninguno concatenaba datos de entrada — todas las consultas ya usaban parámetros con *bind* (`:municipio`, `:donante`, etc.); lo que disparaba la regla era reutilizar listas de columnas compartidas (`_COLUMNAS_LOTE`, `_CONDICION_CATALOGO`, `_COLUMNAS_ASIGNACION`, `_FILTRO_AVISOS`) con `+` en tiempo de importación. **Falso positivo de la heurística de Ruff/Bandit, no una inyección SQL real.** Se corrigió igual, en línea con el enunciado ("consultas SQL estáticas parametrizadas"): cada consulta pasó a ser un único literal estático, sin concatenación, duplicando el texto de columnas entre consultas en vez de compartirlo por referencia. Mismo SQL resultante, mismo comportamiento; verificado con la suite completa de DON (199 pruebas sin PostgreSQL) y con las 15 pruebas de integración de DON más las de RES y seguridad (240 pruebas) contra PostgreSQL real levantado con `docker compose up -d db`. `ruff check --select S src/rescate/donations_inventory` → **All checks passed!**. Entrada registrada en `skills/revision-humana.md` (`RH-DON-06`).
