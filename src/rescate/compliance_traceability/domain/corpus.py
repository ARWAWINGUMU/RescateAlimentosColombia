"""Corpus normativo del RAG y control de citas de los hallazgos de la IA (domain.md §3.4).

I-PRE-3: todo hallazgo normativo que redacte la IA cita al menos un fragmento del corpus
recuperado para esa prevalidación; si no, se descarta y se cuenta en la traza (RN-12,
NFR-CUM-03). Aquí no hay frameworks: el troceo, los embeddings y la búsqueda vectorial son
de los adaptadores.
"""

import hashlib
from collections.abc import Iterable
from dataclasses import dataclass

from rescate.compliance_traceability.domain.prevalidacion import (
    CitaNormativa,
    Hallazgo,
    Origen,
    Severidad,
)

# La IA solo informa o advierte: `IncumpleRegla` es de las reglas deterministas (I-PRE-2).
SEVERIDADES_IA = frozenset({Severidad.ADVERTENCIA, Severidad.INFORMATIVO})
CODIGO_HALLAZGO_NORMATIVO = "IA-NORMA"


@dataclass(frozen=True)
class FragmentoNormativo:
    """Un artículo o numeral de una norma, con identificador estable de cita.

    `id` = `<documento>/<norma>/<seccion>` en minúsculas y sin tildes, p. ej.
    `normativa/ley-1990-2019/art-8-num-2`: no cambia si se reordena el documento.
    """

    id: str
    documento: str
    norma: str
    seccion: str
    texto: str
    url: str

    def cita(self) -> CitaNormativa:
        return CitaNormativa(self.id, self.norma, self.seccion, self.url)

    def huella(self) -> str:
        """Cambia si cambia lo que se embebe o lo que se cita: obliga a reindexar."""
        contenido = "\x1f".join((self.id, self.norma, self.seccion, self.url, self.texto))
        return hashlib.sha256(contenido.encode("utf-8")).hexdigest()


def version_corpus(huellas: Iterable[tuple[str, str]]) -> str:
    """Versión del corpus a partir de pares (id, huella), sin importar el orden."""
    resumen = hashlib.sha256()
    for fragmento_id, huella in sorted(huellas):
        resumen.update(f"{fragmento_id}:{huella}\n".encode())
    return resumen.hexdigest()[:12]


@dataclass(frozen=True)
class HallazgoPropuesto:
    """Lo que propone la IA, sin validar: severidad y citas son texto libre del modelo."""

    severidad: str
    mensaje: str
    citas: tuple[str, ...]


def validar_citas(
    propuestos: Iterable[HallazgoPropuesto], recuperados: Iterable[FragmentoNormativo]
) -> tuple[list[Hallazgo], int]:
    """Devuelve los hallazgos publicables y cuántos se descartaron (I-PRE-3).

    Se descarta un hallazgo si no cita nada, si alguna cita no es un fragmento recuperado
    en esta prevalidación (una cita inventada invalida el hallazgo completo), si su
    severidad no es de las que puede dar la IA o si no tiene mensaje.
    """
    por_id = {f.id: f for f in recuperados}
    validos: list[Hallazgo] = []
    descartados = 0
    for propuesto in propuestos:
        citas = tuple(dict.fromkeys(propuesto.citas))  # sin repetidas, en orden
        severidad = next((s for s in SEVERIDADES_IA if s.value == propuesto.severidad), None)
        mensaje = propuesto.mensaje.strip()
        if not citas or severidad is None or not mensaje or any(c not in por_id for c in citas):
            descartados += 1
            continue
        validos.append(
            Hallazgo(
                CODIGO_HALLAZGO_NORMATIVO,
                Origen.IA,
                severidad,
                mensaje,
                citas=tuple(por_id[c].cita() for c in citas),
            )
        )
    return validos, descartados
