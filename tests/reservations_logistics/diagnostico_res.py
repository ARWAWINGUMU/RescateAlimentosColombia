"""Diagnóstico local de RES. Reutiliza el recorrido PostgreSQL de IAM sin editarlo."""

import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from math import ceil
from pathlib import Path
from threading import Event
from time import perf_counter
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from rescate.compliance_traceability.application.auditoria import ServicioAuditoria
from rescate.identity_access.application.autorizacion import ServicioAutorizacion
from rescate.identity_access.domain.organizaciones import (
    DatosOrganizacion,
    Organizacion,
    PerfilOrganizacion,
)
from rescate.main import create_app
from rescate.reservations_logistics.adapters.persistence.reservas import TransaccionReservas
from rescate.reservations_logistics.application.service import ServicioReservas
from rescate.shared.dependencias import construir
from rescate.shared.migraciones import aplicar


def medir(cliente, publicar, headers, donante, receptora, persona, deps, monkeypatch, eventos):
    datos = {}

    def serie(nombre, funcion, n=30):
        tiempos = []
        codigos = Counter()
        inicio = perf_counter()
        for i in range(n):
            t = perf_counter()
            r = funcion(i)
            tiempos.append((perf_counter() - t) * 1000)
            if nombre == "reglas":
                assert r.json()["modo"] == "Reglas"
            codigos[r.status_code] += 1
        guardar(nombre, tiempos, perf_counter() - inicio, codigos)

    def guardar(nombre, ts, duracion, codigos):
        ts.sort()
        datos[nombre] = dict(
            n=len(ts),
            segundos=round(duracion, 4),
            rps=round(len(ts) / duracion, 2),
            p95=round(ts[ceil(0.95 * len(ts)) - 1], 2),
            p99=round(ts[ceil(0.99 * len(ts)) - 1], 2),
            resultados=dict(codigos),
        )

    lotes = [publicar(cliente, "40", cabeceras=headers(donante))[0] for _ in range(25)]
    serie(
        "catalogo",
        lambda i: cliente.get(
            "/lotes?municipio=Funza&categoria=CAT-01&tamanoPagina=20", headers=headers(receptora)
        ),
    )
    serie(
        "reglas",
        lambda i: cliente.post(
            "/prevalidaciones",
            headers=headers(donante),
            json=dict(
                loteId="borrador-" + str(i),
                categoria="CAT-01",
                descripcion="Pan tajado",
                cantidad="20",
                unidad="paquete",
                fechaLimite="2020-01-01",
                tipoFecha="duracionMinima",
            ),
        ),
    )

    def tramo(clase, metodo):
        original = getattr(clase, metodo)
        tiempos = []

        def medir_tramo(*args, **kwargs):
            t = perf_counter()
            resultado = original(*args, **kwargs)
            tiempos.append((perf_counter() - t) * 1000)
            return resultado

        monkeypatch.setattr(clase, metodo, medir_tramo)
        return tiempos

    don = tramo(TransaccionReservas, "comprometer")
    iam = tramo(ServicioAutorizacion, "autorizar")
    t = perf_counter()
    serie(
        "reserva",
        lambda i: cliente.post(
            "/reservas",
            headers=headers(receptora),
            json=dict(loteId=lotes[min(i, 24)], cantidad="1"),
        ),
    )
    duracion = perf_counter() - t
    for nombre, ts in [("compromiso", don), ("autorizacion", iam)]:
        if ts:
            guardar(nombre, ts, duracion, {"retornos": len(ts)})
    eventos.clear()
    t = perf_counter()
    deps.publicador.publicar_pendientes()
    if eventos:
        guardar("eventos", eventos, perf_counter() - t, {"retornos": len(eventos)})
    serie(
        "historial",
        lambda i: cliente.get(
            f"/auditoria/expedientes/{lotes[0]}", headers=headers(administrador=True)
        ),
    )
    serie(
        "sesion",
        lambda i: cliente.post(
            "/iam/sesiones", json=dict(correo=persona.correo, contrasena="sintetica")
        ),
    )
    Path("evals/reports/res-local.json").write_text(
        json.dumps(datos, indent=2) + "\n", encoding="utf8"
    )


pytestmark = pytest.mark.integracion


def test_solape(cfg, url_bd, publicar_lote, lote_del_donante, monkeypatch):
    """RF-IAM-03/05: cierre permitido, nuevas reservas/recogida bloqueadas."""
    nombre = "iam_recorrido_" + uuid4().hex
    gestor = create_engine(url_bd, isolation_level="AUTOCOMMIT")
    motor = None
    try:
        with gestor.connect() as conexion:
            conexion.execute(text(f'CREATE DATABASE "{nombre}"'))
        url = make_url(url_bd).set(database=nombre)
        motor = create_engine(url)
        aplicar(motor)
        cfg.gemini_api_key = None
        cfg.autenticacion = "iam"
        cfg.database_url = url.render_as_string(hide_password=False)
        eventos = []
        asentar = ServicioAuditoria.asentar_evento

        def registrar(self, evento):
            inicio = perf_counter()
            registro = asentar(self, evento)
            if registro is not None:
                eventos.append((perf_counter() - inicio) * 1000)
            return registro

        monkeypatch.setattr(ServicioAuditoria, "asentar_evento", registrar)
        deps = construir(cfg, motor)
        deps.reloj = lambda: datetime.now(UTC)
        with TestClient(create_app(cfg, deps)) as cliente:
            identidad = deps.extras["iam_identidad"]
            servicio = deps.extras["iam_organizaciones"]
            persona = identidad.registrar("miembro@example.org", "Fixture", "sintetica")
            admin = identidad.registrar("admin@example.org", "Fixture admin", "sintetica")
            # Aprovisionamiento sintético solo en esquema IAM; no es una ruta pública.
            with motor.begin() as conexion:
                conexion.execute(
                    text("UPDATE iam.usuarios SET administrador_global=true WHERE id=:id"),
                    {"id": admin.id},
                )
            organizaciones = {}
            for perfil in PerfilOrganizacion:
                org = Organizacion(
                    str(uuid4()),
                    "Fixture verificada",
                    perfil,
                    "Verificada",
                    datos=DatosOrganizacion("SINTETICA", str(uuid4()), "Funza", "Fixture"),
                )
                with deps.unidad_de_trabajo() as uow:
                    servicio.repositorio.crear(uow, org)
                with motor.begin() as conexion:
                    conexion.execute(
                        text(
                            "INSERT INTO iam.membresias "
                            "(usuario_id,organizacion_id,rol,activa) VALUES (:u,:o,:r,true)"
                        ),
                        {"u": persona.id, "o": org.id, "r": perfil.value},
                    )
                organizaciones[perfil.value] = org
            token, _ = identidad.iniciar(persona.correo, "sintetica")
            token_admin, _ = identidad.iniciar(admin.correo, "sintetica")

            def headers(org=None, administrador=False):
                resultado = {
                    "Authorization": "Bearer " + (token_admin if administrador else token),
                    "Idempotency-Key": str(uuid4()),
                }
                if org:
                    resultado["X-Organizacion-Id"] = org.id
                return resultado

            donante = organizaciones["DONANTE"]
            receptora = organizaciones["RECEPTORA"]
            medir(
                cliente,
                publicar_lote,
                headers,
                donante,
                receptora,
                persona,
                deps,
                monkeypatch,
                eventos,
            )
            lote_id, _ = publicar_lote(cliente, "10", cabeceras=headers(donante))
            reservas = []
            for _ in range(2):
                respuesta = cliente.post(
                    "/reservas",
                    headers=headers(receptora),
                    json={"loteId": lote_id, "cantidad": "2"},
                )
                assert respuesta.status_code == 201, respuesta.text
                reservas.append(respuesta.json())

            def recoger(reserva):
                return cliente.post(
                    f"/reservas/{reserva['reservaId']}/recogidas",
                    headers=headers(donante),
                    json={
                        "codigo": reserva["codigo"],
                        "cantidadEntregada": "2",
                        "condicionesConfirmadas": True,
                    },
                )

            autorizada, continuar = Event(), Event()
            original = ServicioReservas._exigir_autorizacion

            def pausa(self, actor, operacion, *args, **kwargs):
                original(self, actor, operacion, *args, **kwargs)
                if operacion == "recoger":
                    autorizada.set()
                    assert continuar.wait(15)

            monkeypatch.setattr(ServicioReservas, "_exigir_autorizacion", pausa)
            with ThreadPoolExecutor(1) as pool:
                pendiente = pool.submit(recoger, reservas[0])
                try:
                    assert autorizada.wait(15)
                    suspendida = cliente.post(
                        f"/iam/organizaciones/{receptora.id}/suspensiones",
                        headers=headers(administrador=True),
                        json={"versionEsperada": 1, "motivo": "Fixture suspensión"},
                    )
                    assert suspendida.status_code == 201
                finally:
                    continuar.set()
                assert pendiente.result().status_code == 200

            denegada = recoger(reservas[1])
            assert denegada.status_code == 403, denegada.text
            assert denegada.json()["codigo"] == "organizacion_no_verificada"
            nueva = cliente.post(
                "/reservas",
                headers=headers(receptora),
                json={"loteId": lote_id, "cantidad": "1"},
            )
            assert nueva.status_code == 403, nueva.text
            recibida = cliente.post(
                f"/reservas/{reservas[0]['reservaId']}/confirmaciones",
                headers=headers(receptora),
                json={
                    "cantidadRecibida": "2",
                    "costoTransporte": "0",
                    "versionAvisoAceptada": "v1",
                },
            )
            assert recibida.status_code == 200, recibida.text
            assert recibida.json()["estado"] == "cerrada"
            saldo = lote_del_donante(cliente, lote_id, cabeceras=headers(donante))
            assert (saldo["disponible"], saldo["comprometida"], saldo["entregada"]) == (
                "6",
                "2",
                "2",
            )
            deps.publicador.publicar_pendientes()
            expediente = cliente.get(
                f"/auditoria/expedientes/{lote_id}", headers=headers(administrador=True)
            )
            assert expediente.status_code == 200, expediente.text
            registros = expediente.json()["registros"]
            assert any(r["tipo"] == "RecogidaRegistrada" for r in registros)
            assert any(r["tipo"] == "RecepcionConfirmada" for r in registros)
            assert expediente.json()["integridad"]["integra"] is True
    finally:
        if motor is not None:
            motor.dispose()
        with gestor.connect() as conexion:
            conexion.execute(text(f'DROP DATABASE IF EXISTS "{nombre}" WITH (FORCE)'))
        gestor.dispose()
