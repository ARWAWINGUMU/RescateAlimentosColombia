"""V3. Contratos defensivos de inventario e idempotencia en memoria."""

from copy import deepcopy
from uuid import uuid4

from fastapi.testclient import TestClient

from rescate.main import create_app
from rescate.shared.dependencias import construir


def test_integridad_reintentos_res(cfg, publicar_lote, lote_del_donante):
    deps = construir(cfg)
    eventos = []
    deps.bus.suscribir("*", eventos.append)
    with TestClient(create_app(cfg, deps)) as cliente:
        lote, _ = publicar_lote(cliente, "10", donante="panaderia")

        def solicitar(ruta, clave, cuerpo, donante=False):
            return cliente.post(
                ruta,
                headers={
                    "X-Actor-Usuario": "usuario",
                    "X-Actor-Organizacion": "panaderia" if donante else "fundacion",
                    "X-Actor-Perfil": "DONANTE" if donante else "RECEPTORA",
                    "Idempotency-Key": clave,
                },
                json=cuerpo,
            )

        def estado():
            deps.publicador.publicar_pendientes()
            saldo = lote_del_donante(cliente, lote)
            return tuple(saldo[k] for k in ("disponible", "comprometida", "entregada")), deepcopy(
                eventos
            )

        datos = {"loteId": lote, "cantidad": "2"}
        clave = str(uuid4())
        creada = solicitar("/reservas", clave, datos)
        assert creada.status_code == 201
        inicial = estado()
        assert inicial[0] == ("8", "2", "0")
        segunda = solicitar("/reservas", clave, datos)
        assert segunda.status_code == 200 and "codigo" not in segunda.json()
        assert segunda.headers["cache-control"] == "no-store"
        assert estado() == inicial
        ruta = "/reservas/" + creada.json()["reservaId"] + "/recogidas"
        cuerpo = {
            "codigo": creada.json()["codigo"],
            "cantidadEntregada": "2",
            "condicionesConfirmadas": True,
        }
        entrega = str(uuid4())
        primera = solicitar(ruta, entrega, cuerpo, True)
        assert primera.status_code == 200
        final = estado()
        assert final[0] == ("8", "0", "2")
        assert sum(e.tipo == "RecogidaRegistrada" for e in eventos) == 1
        repetida = solicitar(ruta, entrega, cuerpo, True)
        assert repetida.status_code == 200 and repetida.json() == primera.json()
        assert estado() == final
        assert "codigo" not in repetida.json()
        assert all("codigo" not in e.datos for e in eventos)
