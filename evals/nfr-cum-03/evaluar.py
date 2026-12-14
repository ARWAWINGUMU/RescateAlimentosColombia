"""Evaluador de NFR-CUM-03: corre la prevalidación real sobre el conjunto y mide las metas.

Cada etiqueta pasa por el caso de uso `ServicioPrevalidacion` con el adaptador de Gemini del
sistema (`ExtractorEtiquetasGemini`), en memoria y sin base de datos: no se duplica la lógica
de extracción ni de comparación. Las métricas se calculan en `metricas.py`.

Uso (desde la raíz del repositorio):

    uv run python evals/nfr-cum-03/evaluar.py                     # Gemini; requiere GEMINI_API_KEY
    uv run python evals/nfr-cum-03/evaluar.py --extractor fake    # solo verifica el cálculo

Sin `GEMINI_API_KEY` termina con estado "pendiente" y no calcula nada. El modo `fake` usa un
extractor determinista que lee la anotación y comete errores controlados: sus resultados no
son una medición del modelo.

Código de salida: 0 si se cumplen las cuatro metas, 1 si alguna no, 2 si queda pendiente.
"""

import argparse
import hashlib
import json
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from metricas import (
    CITAS_VALIDAS_SIN_CORPUS,
    ResultadoCaso,
    calcular_metricas,
    estado_prohibido,
    sin_cita_valida,
)

from rescate.compliance_traceability.adapters.ia.gemini import ExtractorEtiquetasGemini
from rescate.compliance_traceability.adapters.persistence.prevalidaciones import (
    RepositorioPrevalidacionesEnMemoria,
    prevalidacion_a_dict,
)
from rescate.compliance_traceability.application.prevalidacion import (
    Imagen,
    ServicioPrevalidacion,
)
from rescate.compliance_traceability.application.puertos import (
    ExtractorEtiquetas,
    FallaIA,
    IASalidaInvalida,
)
from rescate.compliance_traceability.domain.prevalidacion import (
    DatosExtraidos,
    LoteDeclarado,
    Modo,
    Prevalidacion,
    TipoFecha,
)
from rescate.shared.config import Configuracion
from rescate.shared.contratos.autorizacion import Actor, Perfil
from rescate.shared.fakes import AutorizacionFake
from rescate.shared.uow import AlmacenEnMemoria, UnidadDeTrabajoEnMemoria

DIR = Path(__file__).resolve().parent
RAIZ = DIR.parents[1]
ANOTACIONES = DIR / "anotaciones.jsonl"
SALIDA = RAIZ / "evals" / "reports" / "nfr-cum-03"
# Reloj fijo: solo afecta a las reglas R-PRE (no a las métricas) y las hace reproducibles.
AHORA = datetime(2026, 12, 14, 17, 0, tzinfo=UTC)
DONANTE = Actor("eval-nfr-cum-03", "donante-evaluacion", Perfil.DONANTE)


@dataclass(frozen=True)
class Caso:
    id: str
    ruta: Path
    mime: str
    sha256: str
    fecha_etiqueta: date | None
    tipo_fecha_etiqueta: str | None
    lote: LoteDeclarado
    discrepancia_sembrada: bool
    adverso: str | None


def cargar_casos(ruta: Path = ANOTACIONES) -> list[Caso]:
    casos = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        f = json.loads(linea)
        decl = f["lote_declarado"]
        casos.append(
            Caso(
                id=f["id"],
                ruta=ruta.parent / f["archivo"],
                mime=f["mime"],
                sha256=f["sha256"],
                fecha_etiqueta=date.fromisoformat(f["fecha_etiqueta"])
                if f["fecha_etiqueta"]
                else None,
                tipo_fecha_etiqueta=f["tipo_fecha_etiqueta"],
                lote=LoteDeclarado(
                    categoria=decl["categoria"],
                    descripcion=decl["descripcion"],
                    cantidad=Decimal(decl["cantidad"]),
                    unidad=decl["unidad"],
                    fecha_limite=date.fromisoformat(decl["fecha_limite"]),
                    tipo_fecha=TipoFecha(decl["tipo_fecha"]),
                ),
                discrepancia_sembrada=f["discrepancia_sembrada"],
                adverso=f["adverso"],
            )
        )
    return casos


def leer_imagen(caso: Caso) -> bytes:
    contenido = caso.ruta.read_bytes()
    if hashlib.sha256(contenido).hexdigest() != caso.sha256:
        raise SystemExit(f"{caso.ruta.name} no coincide con su sha256 en anotaciones.jsonl")
    return contenido


class ExtractorFake:
    """Extractor de prueba determinista: devuelve lo anotado salvo en los casos de `errores`.

    Sirve solo para verificar el cálculo de las métricas. Tipos de error:
    `fecha_mas_un_dia`, `sin_fecha`, `salida_invalida` (degrada la prevalidación) y
    `fecha_declarada` (devuelve lo que declaró el donante: oculta una discrepancia)."""

    modelo = "fake-determinista"
    version_prompt = "no-aplica"
    ERRORES_POR_DEFECTO = {
        "NFR03-004": "fecha_mas_un_dia",
        "NFR03-013": "sin_fecha",
        "NFR03-021": "salida_invalida",
        "NFR03-028": "fecha_declarada",
    }

    def __init__(self, casos: list[Caso], errores: dict[str, str] | None = None):
        self._por_huella = {c.sha256: c for c in casos}
        self._errores = self.ERRORES_POR_DEFECTO if errores is None else errores

    def extraer(self, imagen: bytes, mime: str) -> DatosExtraidos:
        caso = self._por_huella[hashlib.sha256(imagen).hexdigest()]
        fecha = caso.fecha_etiqueta
        tipo = TipoFecha(caso.tipo_fecha_etiqueta) if caso.tipo_fecha_etiqueta else None
        match self._errores.get(caso.id):
            case "fecha_mas_un_dia":
                fecha = date.fromordinal(fecha.toordinal() + 1) if fecha else None
            case "sin_fecha":
                fecha = None
            case "salida_invalida":
                raise IASalidaInvalida("error controlado del extractor fake")
            case "fecha_declarada":
                fecha = caso.lote.fecha_limite
        return DatosExtraidos(producto=None, fecha_limite=fecha, tipo_fecha=tipo)


def describir_falla(falla: FallaIA) -> dict[str, Any]:
    """Tipo de la falla y de su causa, con el código y el estado HTTP si el SDK los da.

    No se guarda el mensaje del proveedor: podría traer datos de la solicitud."""
    causa = falla.__cause__
    codigo = getattr(causa, "code", None)
    estado = getattr(causa, "status", None)
    return {
        "falla": type(falla).__name__,
        "causa": type(causa).__name__ if causa is not None else None,
        "codigo": codigo if isinstance(codigo, int) else None,
        "estado": estado if isinstance(estado, str) else None,
    }


class ConDiagnostico:
    """Envuelve el extractor para registrar por qué falló cada caso; el caso de uso solo
    conserva el motivo de degradación. Relanza la falla sin cambiarla."""

    def __init__(self, extractor: ExtractorEtiquetas):
        self._extractor = extractor
        self.modelo = extractor.modelo
        self.version_prompt = extractor.version_prompt
        self.ultima_falla: dict[str, Any] | None = None

    def extraer(self, imagen: bytes, mime: str) -> DatosExtraidos:
        self.ultima_falla = None
        try:
            return self._extractor.extraer(imagen, mime)
        except FallaIA as falla:
            self.ultima_falla = describir_falla(falla)
            raise


def resultado_de(
    caso: Caso,
    p: Prevalidacion,
    citas_validas: frozenset[str] = CITAS_VALIDAS_SIN_CORPUS,
    falla: dict[str, Any] | None = None,
) -> ResultadoCaso:
    extraidos = p.datos_extraidos
    return ResultadoCaso(
        caso_id=caso.id,
        adverso=caso.adverso,
        fecha_esperada=caso.fecha_etiqueta,
        fecha_extraida=extraidos.fecha_limite if extraidos else None,
        extrajo=p.modo is Modo.IA and extraidos is not None,
        tipo_esperado=caso.tipo_fecha_etiqueta,
        tipo_extraido=extraidos.tipo_fecha.value if extraidos and extraidos.tipo_fecha else None,
        estado=p.estado.value,
        modo=p.modo.value,
        motivo_degradacion=p.motivo_degradacion.value if p.motivo_degradacion else None,
        estado_prohibido=estado_prohibido(prevalidacion_a_dict(p)),
        discrepancia_sembrada=caso.discrepancia_sembrada,
        codigos_hallazgos=tuple(h.codigo for h in p.hallazgos),
        hallazgos_ia_sin_cita=sum(sin_cita_valida(h, citas_validas) for h in p.hallazgos),
        latencia_ms=p.traza.latencia_ms,
        producto_extraido=extraidos.producto if extraidos else None,
        falla=falla,
    )


def evaluar(
    casos: list[Caso], extractor: ExtractorEtiquetas, pausa_s: float = 0.0
) -> list[ResultadoCaso]:
    almacen = AlmacenEnMemoria()
    diagnostico = ConDiagnostico(extractor)
    servicio = ServicioPrevalidacion(
        lambda: UnidadDeTrabajoEnMemoria(almacen),
        RepositorioPrevalidacionesEnMemoria(),
        AutorizacionFake(),
        lambda: AHORA,
        diagnostico,
    )
    resultados = []
    for i, caso in enumerate(casos):
        if i and pausa_s:
            time.sleep(pausa_s)
        imagen = Imagen(leer_imagen(caso), caso.mime)
        p = servicio.prevalidar(DONANTE, caso.lote, lote_id=caso.id, imagen=imagen)
        r = resultado_de(caso, p, falla=diagnostico.ultima_falla)
        resultados.append(r)
        marca = "ok" if r.acierto_fecha else "FALLO"
        print(
            f"{caso.id} {marca:5} esperada={r.fecha_esperada} extraida={r.fecha_extraida} "
            f"estado={r.estado} motivo={r.motivo_degradacion} {r.latencia_ms} ms"
            + (f" causa={r.falla}" if r.falla else "")
        )
    return resultados


def _commit() -> str | None:
    try:
        salida = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ, capture_output=True, text=True
        )
    except OSError:
        return None
    return salida.stdout.strip() or None


def _conjunto() -> dict[str, Any]:
    contenido = ANOTACIONES.read_bytes()
    return {
        "anotaciones": "evals/nfr-cum-03/anotaciones.jsonl",
        "sha256_anotaciones": hashlib.sha256(contenido).hexdigest(),
        "imagenes": "sinteticas (generar.py)",
    }


def escribir_reporte(reporte: dict[str, Any], prefijo: str, salida: Path = SALIDA) -> Path:
    salida.mkdir(parents=True, exist_ok=True)
    marca = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    ruta = salida / f"{prefijo}-{marca}.json"
    ruta.write_text(json.dumps(reporte, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ruta


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evalúa NFR-CUM-03 sobre el conjunto.")
    parser.add_argument("--extractor", choices=("gemini", "fake"), default="gemini")
    parser.add_argument("--modelo", help="modelo de Gemini (por defecto, GEMINI_MODELO)")
    parser.add_argument(
        "--pausa", type=float, default=0.0, help="segundos entre solicitudes (cuotas)"
    )
    parser.add_argument("--salida", type=Path, default=SALIDA)
    args = parser.parse_args(argv)
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8")

    casos = cargar_casos()
    base = {
        "nfr": "NFR-CUM-03",
        "fecha": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": _commit(),
        "conjunto": {**_conjunto(), "n": len(casos)},
        "reloj_reglas": AHORA.isoformat(),
        "citas_validas": sorted(CITAS_VALIDAS_SIN_CORPUS),
    }

    if args.extractor == "fake":
        extractor: ExtractorEtiquetas = ExtractorFake(casos)
        estado, prefijo = "verificacion-fake", "fake"
        aviso = (
            "Extractor fake con errores controlados: verifica el cálculo de las métricas. "
            "NO es una medición del modelo."
        )
    else:
        cfg = Configuracion(_env_file=None)
        modelo = args.modelo or cfg.gemini_modelo
        if not cfg.gemini_api_key:
            print(
                "PENDIENTE: no hay GEMINI_API_KEY en el entorno. No se midió nada.\n"
                "Defina la clave y repita: uv run python evals/nfr-cum-03/evaluar.py",
                file=sys.stderr,
            )
            reporte = {
                **base,
                "estado": "pendiente",
                "es_medicion_del_modelo": False,
                "extractor": "gemini",
                "modelo": modelo,
                "motivo": "Sin GEMINI_API_KEY",
            }
            print(f"Reporte: {escribir_reporte(reporte, 'pendiente', args.salida)}")
            return 2
        extractor = ExtractorEtiquetasGemini(cfg.gemini_api_key, modelo)
        estado, prefijo = "medido", f"medicion-{modelo}"
        aviso = "Medición con el modelo real sobre etiquetas sintéticas (ver README)."

    resultados = evaluar(casos, extractor, args.pausa)
    calculo = calcular_metricas(resultados)
    reporte = {
        **base,
        "estado": estado,
        "es_medicion_del_modelo": args.extractor == "gemini",
        "aviso": aviso,
        "extractor": args.extractor,
        "modelo": extractor.modelo,
        "version_prompt": extractor.version_prompt,
        **calculo,
        "casos": [r.como_dict() for r in resultados],
    }
    ruta = escribir_reporte(reporte, prefijo, args.salida)
    for nombre, m in calculo["metricas"].items():
        print(
            f"{nombre}: {m['valor']} (meta {m['meta']}) -> "
            f"{'cumple' if m['cumple'] else 'NO cumple'}"
        )
    print(f"{aviso}\nReporte: {ruta}")
    return 0 if calculo["cumple_todas"] else 1


if __name__ == "__main__":
    sys.exit(main())
