"""Repositorios del corpus normativo: PostgreSQL con pgvector y memoria."""

import math

from sqlalchemy import text

from rescate.compliance_traceability.application.puertos import FragmentoIndexado
from rescate.compliance_traceability.domain.corpus import FragmentoNormativo
from rescate.shared.contratos.unidad_de_trabajo import UnidadDeTrabajo

DIMENSION = 768  # la de la columna `embedding` (migración 002)


def _literal_vector(vector: list[float]) -> str:
    if len(vector) != DIMENSION:
        raise ValueError(f"El vector tiene {len(vector)} componentes y se esperaban {DIMENSION}")
    return "[" + ",".join(repr(float(x)) for x in vector) + "]"


def _fragmento(fila) -> FragmentoNormativo:
    return FragmentoNormativo(
        fila.id, fila.documento, fila.norma, fila.seccion, fila.texto, fila.url
    )


class RepositorioCorpusSql:
    def indexados(self, uow: UnidadDeTrabajo) -> list[FragmentoIndexado]:
        filas = uow.conexion.execute(
            text(
                "SELECT id, documento, norma, seccion, texto, url, huella, modelo_embedding "
                "FROM cum.fragmento_normativo ORDER BY id"
            )
        )
        return [FragmentoIndexado(_fragmento(f), f.huella, f.modelo_embedding) for f in filas]

    def guardar(
        self,
        uow: UnidadDeTrabajo,
        fragmento: FragmentoNormativo,
        modelo_embedding: str,
        vector: list[float],
    ) -> None:
        uow.conexion.execute(
            text(
                """
                INSERT INTO cum.fragmento_normativo
                    (id, documento, norma, seccion, texto, url, huella, modelo_embedding,
                     embedding)
                VALUES (:id, :documento, :norma, :seccion, :texto, :url, :huella, :modelo,
                        CAST(:vector AS vector))
                ON CONFLICT (id) DO UPDATE SET
                    documento = EXCLUDED.documento, norma = EXCLUDED.norma,
                    seccion = EXCLUDED.seccion, texto = EXCLUDED.texto, url = EXCLUDED.url,
                    huella = EXCLUDED.huella, modelo_embedding = EXCLUDED.modelo_embedding,
                    embedding = EXCLUDED.embedding, indexado_en = now()
                """
            ),
            {
                "id": fragmento.id,
                "documento": fragmento.documento,
                "norma": fragmento.norma,
                "seccion": fragmento.seccion,
                "texto": fragmento.texto,
                "url": fragmento.url,
                "huella": fragmento.huella(),
                "modelo": modelo_embedding,
                "vector": _literal_vector(vector),
            },
        )

    def eliminar(self, uow: UnidadDeTrabajo, ids: list[str]) -> None:
        uow.conexion.execute(
            text("DELETE FROM cum.fragmento_normativo WHERE id = ANY(:ids)"), {"ids": ids}
        )

    def buscar(
        self, uow: UnidadDeTrabajo, vector: list[float], modelo_embedding: str, k: int
    ) -> list[FragmentoNormativo]:
        # <=> es la distancia coseno de pgvector.
        filas = uow.conexion.execute(
            text(
                """
                SELECT id, documento, norma, seccion, texto, url
                FROM cum.fragmento_normativo
                WHERE modelo_embedding = :modelo
                ORDER BY embedding <=> CAST(:vector AS vector), id
                LIMIT :k
                """
            ),
            {"modelo": modelo_embedding, "vector": _literal_vector(vector), "k": k},
        )
        return [_fragmento(f) for f in filas]


def _coseno(a: list[float], b: list[float]) -> float:
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b, strict=True)) / (na * nb) if na and nb else 0.0


class RepositorioCorpusEnMemoria:
    def __init__(self) -> None:
        self.filas: dict[str, tuple[FragmentoNormativo, str, list[float]]] = {}

    def indexados(self, uow: UnidadDeTrabajo) -> list[FragmentoIndexado]:
        return [
            FragmentoIndexado(f, f.huella(), modelo)
            for f, modelo, _ in (self.filas[i] for i in sorted(self.filas))
        ]

    def guardar(
        self,
        uow: UnidadDeTrabajo,
        fragmento: FragmentoNormativo,
        modelo_embedding: str,
        vector: list[float],
    ) -> None:
        _literal_vector(vector)  # misma validación de dimensión que en PostgreSQL
        previo = self.filas.get(fragmento.id)
        self.filas[fragmento.id] = (fragmento, modelo_embedding, list(vector))
        uow.al_revertir(
            lambda: (
                self.filas.__setitem__(fragmento.id, previo)
                if previo
                else self.filas.pop(fragmento.id, None)
            )
        )

    def eliminar(self, uow: UnidadDeTrabajo, ids: list[str]) -> None:
        for i in ids:
            self.filas.pop(i, None)

    def buscar(
        self, uow: UnidadDeTrabajo, vector: list[float], modelo_embedding: str, k: int
    ) -> list[FragmentoNormativo]:
        candidatos = [
            (-_coseno(vector, v), f.id, f)
            for f, modelo, v in self.filas.values()
            if modelo == modelo_embedding
        ]
        return [f for _, _, f in sorted(candidatos)[:k]]
