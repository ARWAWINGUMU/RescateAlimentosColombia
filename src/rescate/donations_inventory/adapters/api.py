"""Router HTTP de DON (contracts/api.md; OpenAPI en
docs/architecture/openapi/donations-inventory.json).

Valida la forma (422 para toda la donación: esquema, lotes vacíos, municipio fuera del
piloto, fechas mal formadas); las invariantes de cada lote las decide el dominio y no son
errores HTTP (research R3). Las cantidades viajan como Decimal en texto y las fechas-hora
en ISO 8601 UTC.
"""

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Header, Query
from fastapi.responses import JSONResponse
from pydantic import AwareDatetime, BaseModel, Field

from rescate.donations_inventory.application.consultas import (
    ServicioAvisos,
    ServicioCatalogo,
    ServicioLotesDonante,
)
from rescate.donations_inventory.application.publicacion import (
    ResultadoPublicacion,
    ServicioPublicacion,
    SolicitudDonacion,
)
from rescate.donations_inventory.application.puertos import FiltroCatalogo, LoteEnCatalogo
from rescate.donations_inventory.domain.aviso import Aviso
from rescate.donations_inventory.domain.donacion import MUNICIPIOS
from rescate.donations_inventory.domain.lote import DatosLote, Lote, VentanaRecogida
from rescate.shared.contratos.autorizacion import Actor
from rescate.shared.textos import PATRON_LINEA, TextoLinea

Municipio = Literal[MUNICIPIOS]  # type: ignore[valid-type]


class ErrorDonacion(BaseModel):
    codigo: str
    mensaje: str
    requestId: str
    detalles: dict | list | None = None


class VentanaEntrada(BaseModel):
    inicio: AwareDatetime
    fin: AwareDatetime


class LoteEntrada(BaseModel):
    alimento: TextoLinea
    categoria: TextoLinea
    cantidad: Decimal
    unidad: TextoLinea
    pesoUnitarioKg: Decimal
    fechaLimite: date
    tipoFecha: Literal["vencimiento", "duracionMinima", "estimada"]
    plazoAprovechamiento: AwareDatetime
    ventanaRecogida: VentanaEntrada
    conservacion: TextoLinea
    declaracionAptitud: bool = False

    def a_dominio(self) -> DatosLote:
        return DatosLote(
            alimento=self.alimento,
            categoria=self.categoria,
            cantidad=self.cantidad,
            unidad=self.unidad,
            peso_unitario_kg=self.pesoUnitarioKg,
            fecha_limite=self.fechaLimite,
            tipo_fecha=self.tipoFecha,
            plazo_aprovechamiento=self.plazoAprovechamiento,
            ventana=VentanaRecogida(self.ventanaRecogida.inicio, self.ventanaRecogida.fin),
            conservacion=self.conservacion,
            declaracion_aptitud=self.declaracionAptitud,
        )


class PuntoRecogidaEntrada(BaseModel):
    direccion: TextoLinea
    municipio: Municipio


class DonacionEntrada(BaseModel):
    puntoRecogida: PuntoRecogidaEntrada
    lotes: list[LoteEntrada] = Field(min_length=1)  # I-DON-1


def _texto(valor: Decimal) -> str:
    return str(valor)


def _instante(valor: datetime | None) -> str | None:
    if valor is None:
        return None
    return valor.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _publicacion(resultado: ResultadoPublicacion) -> dict:
    return {
        "donacionId": resultado.donacion_id,
        "publicadaEn": _instante(resultado.publicada_en),
        "lotes": [
            {
                "loteId": lote.lote_id,
                "estado": lote.estado.value,
                "motivos": list(lote.motivos),
                "alertaVencimiento": lote.alerta_vencimiento,
            }
            for lote in resultado.lotes
        ],
    }


def _lote_propio(lote: Lote, ahora: datetime) -> dict:
    return {
        "loteId": lote.id,
        "donacionId": lote.donacion_id,
        "alimento": lote.alimento,
        "categoria": lote.categoria,
        "estado": lote.estado.value,
        "motivos": list(lote.motivos),
        "unidad": lote.unidad,
        "cantidadTotal": _texto(lote.cantidad_total),
        "disponible": _texto(lote.disponible),
        "comprometida": _texto(lote.comprometida),
        "entregada": _texto(lote.consumida),
        "faltante": _texto(lote.faltante),
        "noAprovechada": _texto(lote.no_aprovechada),
        "fechaLimite": lote.fecha_limite.isoformat(),
        "tipoFecha": lote.tipo_fecha,
        "plazoAprovechamiento": _instante(lote.plazo_aprovechamiento),
        "vigente": lote.vigente(ahora),
    }


def _lote_en_catalogo(entrada: LoteEnCatalogo) -> dict:
    lote = entrada.lote
    return {
        "loteId": lote.id,
        "alimento": lote.alimento,
        "categoria": lote.categoria,
        "municipio": lote.municipio,
        "direccion": entrada.direccion,
        "disponible": _texto(lote.disponible),
        "unidad": lote.unidad,
        "pesoUnitarioKg": _texto(lote.peso_unitario_kg),
        "fechaLimite": lote.fecha_limite.isoformat(),
        "tipoFecha": lote.tipo_fecha,
        "plazoAprovechamiento": _instante(lote.plazo_aprovechamiento),
        "ventanaRecogida": {
            "inicio": _instante(lote.ventana.inicio),
            "fin": _instante(lote.ventana.fin),
        },
        "conservacion": lote.conservacion,
        "donanteId": lote.donante_id,
    }


def _aviso(aviso: Aviso) -> dict:
    return {
        "avisoId": aviso.id,
        "tipo": aviso.tipo,
        "loteId": aviso.lote_id,
        "donanteId": aviso.donante_id,
        "fechaLimite": aviso.fecha_limite.isoformat(),
        "tipoFecha": aviso.tipo_fecha,
        "disponible": _texto(aviso.disponible),
        "creadoEn": _instante(aviso.creado_en),
    }


def crear_router(
    publicacion: ServicioPublicacion,
    propios: ServicioLotesDonante,
    catalogo: ServicioCatalogo,
    avisos: ServicioAvisos,
    obtener_actor,
) -> APIRouter:
    errores = {estado: {"model": ErrorDonacion} for estado in (401, 422, 503)}
    router = APIRouter(tags=["Donaciones e inventario"], responses=errores)
    actor_dep = Depends(obtener_actor)
    pagina_dep = Query(default=1, ge=1)
    tamano_dep = Query(default=20, ge=1, le=50)
    municipio_dep = Query(default=None)
    categoria_dep = Query(default=None, pattern=r"^CAT-\d{2}$")
    minimo_dep = Query(default=None, gt=0)

    @router.post(
        "/donaciones",
        status_code=201,
        operation_id="publicarDonacion",
        responses={
            200: {"description": "Reintento con la misma clave y el mismo cuerpo"},
            403: {"model": ErrorDonacion},
            409: {"model": ErrorDonacion},
        },
    )
    def publicar(
        entrada: DonacionEntrada,
        actor: Actor = actor_dep,
        clave: str = Header(
            alias="Idempotency-Key", min_length=1, max_length=255, pattern=PATRON_LINEA
        ),
    ):
        solicitud = SolicitudDonacion(
            entrada.puntoRecogida.direccion,
            entrada.puntoRecogida.municipio,
            tuple(lote.a_dominio() for lote in entrada.lotes),
        )
        resultado = publicacion.publicar(actor, clave, solicitud)
        return JSONResponse(_publicacion(resultado), status_code=201 if resultado.nueva else 200)

    @router.get(
        "/lotes/propios",
        operation_id="consultarLotesPropios",
        responses={403: {"model": ErrorDonacion}},
    )
    def lotes_propios(
        pagina: int = pagina_dep, tamanoPagina: int = tamano_dep, actor: Actor = actor_dep
    ):
        resultado = propios.listar(actor, pagina, tamanoPagina)
        return {
            "pagina": pagina,
            "tamanoPagina": tamanoPagina,
            "total": resultado.total,
            "lotes": [_lote_propio(lote, resultado.ahora) for lote in resultado.lotes],
        }

    @router.get(
        "/avisos",
        operation_id="consultarAvisos",
        responses={403: {"model": ErrorDonacion}},
    )
    def consultar_avisos(
        pagina: int = pagina_dep, tamanoPagina: int = tamano_dep, actor: Actor = actor_dep
    ):
        resultado = avisos.listar(actor, pagina, tamanoPagina)
        return {
            "pagina": pagina,
            "tamanoPagina": tamanoPagina,
            "total": resultado.total,
            "avisos": [_aviso(aviso) for aviso in resultado.avisos],
        }

    @router.get("/lotes", operation_id="consultarCatalogo")
    def consultar_catalogo(
        municipio: Municipio | None = municipio_dep,
        categoria: str | None = categoria_dep,
        disponibleMinimo: Decimal | None = minimo_dep,
        pagina: int = pagina_dep,
        tamanoPagina: int = tamano_dep,
        actor: Actor = actor_dep,  # solo exige que haya actor (401 si falta)
    ):
        filtro = FiltroCatalogo(municipio, categoria, disponibleMinimo)
        resultado = catalogo.consultar(filtro, pagina, tamanoPagina)
        return {
            "pagina": pagina,
            "tamanoPagina": tamanoPagina,
            "total": resultado.total,
            "lotes": [_lote_en_catalogo(entrada) for entrada in resultado.lotes],
        }

    return router
