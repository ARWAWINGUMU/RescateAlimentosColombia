"""Troceo del corpus normativo versionado en `docs/research/` (RAG de CUM, E3).

Un fragmento por viñeta de primer nivel que empieza con `**Art. …**` dentro de una norma
con URL oficial (línea `Texto: [..](url)`). El texto del fragmento es el de la viñeta con
sus subviñetas: citas textuales entre comillas y resumen del equipo, tal como están en el
documento de investigación. Lo que no es un artículo (notas, `[POR VERIFICAR]`, tablas de
reglas candidatas) no entra al corpus, porque no se puede citar como norma.
"""

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from rescate.compliance_traceability.domain.corpus import FragmentoNormativo

RAIZ_REPO = Path(__file__).resolve().parents[5]


@dataclass(frozen=True)
class Fuente:
    ruta: str  # relativa a la raíz del repositorio
    seccion: str  # prefijo del encabezado `## …` que contiene las normas


FUENTES = (
    Fuente("docs/research/normativa.md", "## 1. Normas"),
    Fuente("docs/research/fechas-consumo.md", "## 3. Rotulado colombiano"),
)

_NORMA = re.compile(r"(Ley|Resolución) (\d+) de (\d{4})")
_URL = re.compile(r"^Texto: .*?\]\((https?://[^)\s]+)\)")
_ARTICULO = re.compile(r"^- \*\*(Art\.[^*]+?):?\*\*:?\s*(.*)$")


def _slug(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", sin_tildes.lower()).strip("-")


def _id_norma(norma: str) -> str:
    tipo, numero, anio = _NORMA.fullmatch(norma).groups()  # type: ignore[union-attr]
    return f"{_slug(tipo)}-{numero}-{anio}"


def _limpiar(lineas: list[str]) -> str:
    texto = " ".join(linea.strip().removeprefix("- ") for linea in lineas if linea.strip())
    return re.sub(r"\s+", " ", texto.replace("**", "").replace("`", "")).strip()


def trocear(markdown: str, documento: str, seccion: str) -> list[FragmentoNormativo]:
    fragmentos: list[FragmentoNormativo] = []
    dentro = False
    norma: str | None = None
    url: str | None = None
    actual: tuple[str, list[str]] | None = None  # (sección del artículo, líneas)

    def cerrar() -> None:
        nonlocal actual
        if actual and norma and url:
            etiqueta, lineas = actual
            seccion_art = re.sub(r"\s*\(.*\)$", "", etiqueta).strip()
            fragmentos.append(
                FragmentoNormativo(
                    id=f"{documento}/{_id_norma(norma)}/{_slug(seccion_art)}",
                    documento=documento,
                    norma=norma,
                    seccion=seccion_art,
                    texto=_limpiar(lineas),
                    url=url,
                )
            )
        actual = None

    for linea in markdown.splitlines():
        if linea.startswith("## "):
            cerrar()
            dentro = linea.startswith(seccion)
            norma, url = None, None
            if dentro and (encontrada := _NORMA.search(linea)):
                norma = encontrada.group(0)
            continue
        if not dentro:
            continue
        if linea.startswith("### "):
            cerrar()
            encontrada = _NORMA.search(linea)
            norma, url = (encontrada.group(0) if encontrada else None), None
        elif encontrada_url := _URL.match(linea):
            url = encontrada_url.group(1)
        elif articulo := _ARTICULO.match(linea):
            cerrar()
            actual = (articulo.group(1), [f"{articulo.group(1)}: {articulo.group(2)}"])
        elif linea.startswith("- ") or (linea.strip() and not linea.startswith(" ")):
            cerrar()  # viñeta que no es un artículo, o párrafo sin sangría
        elif actual is not None:
            actual[1].append(linea)
    cerrar()
    return fragmentos


def cargar_corpus(raiz: Path = RAIZ_REPO) -> list[FragmentoNormativo]:
    fragmentos: list[FragmentoNormativo] = []
    for fuente in FUENTES:
        ruta = raiz / fuente.ruta
        fragmentos += trocear(ruta.read_text(encoding="utf-8"), ruta.stem, fuente.seccion)
    return fragmentos
