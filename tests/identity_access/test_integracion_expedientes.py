from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text

from rescate.identity_access.adapters.persistence.identidad import RepositorioIdentidadSql
from rescate.identity_access.adapters.persistence.organizaciones import RepositorioOrganizacionesSql
from rescate.identity_access.adapters.security.credenciales import SeguridadIdentidad
from rescate.identity_access.application.actor import ResolverActor
from rescate.identity_access.application.autorizacion import ServicioAutorizacion
from rescate.identity_access.application.identidad import ServicioIdentidad
from rescate.identity_access.application.organizaciones import ServicioOrganizaciones
from rescate.identity_access.domain.organizaciones import (
    Criterio,
    DatosOrganizacion,
    Evidencia,
    PerfilOrganizacion,
)
from rescate.shared.contratos.autorizacion import Accion, Actor, Motivo, Perfil, Resultado
from rescate.shared.errores import Conflicto, NoAutorizado, NoEncontrado
from rescate.shared.migraciones import aplicar
from rescate.shared.uow import UnidadDeTrabajoSql

pytestmark = pytest.mark.integracion


def test_rf_iam_04_esc_iam_52_seguimiento_sql_del_autor_sin_membresia(expediente_sql):
    servicio, motor, admin, persona, org = expediente_sql
    with motor.begin() as conexion:
        conexion.execute(
            text("DELETE FROM iam.membresias WHERE organizacion_id=:id"), {"id": org.id}
        )
    assert [s.id for s in servicio.listar_solicitudes_propias(persona)] == [org.id]
    assert servicio.listar_solicitudes_propias(admin) == []
    assert servicio.listar_propias(persona) == []
    with pytest.raises(NoEncontrado):
        servicio.consultar(persona, org.id)
    assert servicio.consultar_solicitud_propia(persona, org.id)[1] is None
    servicio.decidir(admin, org.id, org.version, False, "Completa el contacto", ())
    actual, motivo = servicio.consultar_solicitud_propia(persona, org.id)
    assert actual.estado == "Rechazada"
    assert motivo == "Completa el contacto"
    with pytest.raises(NoEncontrado):
        servicio.consultar_solicitud_propia(admin, org.id)


def test_rf_iam_03_esc_iam_50_listado_sql_no_amplia_ni_conserva_membresia_inactiva(expediente_sql):
    servicio, motor, admin, persona, org = expediente_sql
    assert [o.id for o in servicio.listar_propias(persona)] == [org.id]
    assert servicio.listar_propias(admin) == []
    with motor.begin() as conexion:
        conexion.execute(
            text("UPDATE iam.membresias SET rol='DONANTE' WHERE organizacion_id=:id"),
            {"id": org.id},
        )
    assert servicio.listar_propias(persona) == []
    with motor.begin() as conexion:
        conexion.execute(
            text("UPDATE iam.membresias SET rol=:rol, activa=false WHERE organizacion_id=:id"),
            {"id": org.id, "rol": org.perfil.value},
        )
    assert servicio.listar_propias(persona) == []


@pytest.fixture
def expediente_sql(url_bd, request):
    motor = create_engine(url_bd)
    aplicar(motor)
    fabrica = lambda: UnidadDeTrabajoSql(motor)  # noqa: E731
    identidades = RepositorioIdentidadSql()
    reloj = lambda: datetime.now(UTC)  # noqa: E731
    acceso = ServicioIdentidad(
        fabrica,
        identidades,
        SeguridadIdentidad("clave-sintetica-integracion-12345678901234567890"),
        reloj,
    )
    admin = acceso.registrar(f"admin-{uuid4()}@example.org", "Admin sintética", "secreto-sintetico")
    persona = acceso.registrar(
        f"persona-{uuid4()}@example.org", "Persona sintética", "secreto-sintetico"
    )
    with motor.begin() as c:
        c.execute(
            text("UPDATE iam.usuarios SET administrador_global=true WHERE id=:id"), {"id": admin.id}
        )
    servicio = ServicioOrganizaciones(fabrica, identidades, RepositorioOrganizacionesSql(), reloj)
    perfil = getattr(request, "param", PerfilOrganizacion.RECEPTORA)
    org = servicio.solicitar(
        persona.id,
        "Organización sintética",
        perfil,
        DatosOrganizacion("SINTETICA", str(uuid4()), "Funza", "Contacto sintético"),
    )
    # Aprovisionamiento solo de fixture: no implementa una política administrativa pendiente.
    with motor.begin() as c:
        c.execute(
            text(
                "INSERT INTO iam.membresias (usuario_id,organizacion_id,rol,activa) "
                "VALUES (:u,:o,:r,true)"
            ),
            {"u": persona.id, "o": org.id, "r": perfil.value},
        )
    yield servicio, motor, admin.id, persona.id, org
    with motor.begin() as c:
        c.execute(
            text("DELETE FROM shared.outbox WHERE contexto='IAM' AND agregado_id=:id"),
            {"id": org.id},
        )
        c.execute(
            text(
                "DELETE FROM iam.decisiones_evidencias WHERE decision_id IN "
                "(SELECT id FROM iam.decisiones WHERE organizacion_id=:id)"
            ),
            {"id": org.id},
        )
        for consulta in (
            "DELETE FROM iam.altas_representantes WHERE organizacion_id=:id",
            "DELETE FROM iam.decisiones WHERE organizacion_id=:id",
            "DELETE FROM iam.movimientos_organizacion WHERE organizacion_id=:id",
            "DELETE FROM iam.evidencias WHERE organizacion_id=:id",
            "DELETE FROM iam.membresias WHERE organizacion_id=:id",
            "DELETE FROM iam.organizaciones WHERE id=:id",
        ):
            c.execute(text(consulta), {"id": org.id})
        for usuario_id in (admin.id, persona.id):
            c.execute(text("DELETE FROM iam.sesiones WHERE usuario_id=:id"), {"id": usuario_id})
            c.execute(text("DELETE FROM iam.usuarios WHERE id=:id"), {"id": usuario_id})
    motor.dispose()


def preparar(servicio, admin, org, persona, donante=False):
    ids = []
    criterios = (
        (Criterio.IDENTIDAD, Criterio.REPRESENTACION)
        if donante
        else (Criterio.ESAL, Criterio.OBJETO_SOCIAL, Criterio.LOGISTICA)
    )
    for criterio in criterios:
        e = Evidencia(
            str(uuid4()),
            criterio,
            "ref-sintetica",
            "tipo-sintetico",
            "emisor-sintetico",
            date(2026, 12, 1),
            "Aceptada",
            persona if criterio is Criterio.REPRESENTACION else None,
        )
        org = servicio.agregar_evidencia(admin, org.id, org.version, e)
        ids.append(e.id)
    return org, tuple(ids)


def test_rf_iam_03_05_esc_iam_13_20_autorizacion_sql_vigente(expediente_sql):
    servicio, motor, admin, persona, org = expediente_sql
    org, ids = preparar(servicio, admin, org, persona)
    org, _ = servicio.decidir(admin, org.id, org.version, True, "Revisión sintética", ids)
    autorizacion = ServicioAutorizacion(
        servicio.fabrica, RepositorioIdentidadSql(), RepositorioOrganizacionesSql(), servicio.reloj
    )
    actor = Actor(persona, org.id, Perfil.RECEPTORA)
    assert autorizacion.autorizar(actor, Accion.RESERVAR).resultado is Resultado.PERMITIDO
    suspendida, _ = servicio.suspender(admin, org.id, org.version, "Suspensión sintética")
    decision = autorizacion.autorizar(actor, Accion.RESERVAR)
    assert decision.resultado is Resultado.DENEGADO
    assert decision.motivo is Motivo.ORGANIZACION_NO_VERIFICADA
    assert decision.version_autorizacion == suspendida.version
    with motor.connect() as c:
        assert (
            c.execute(
                text("SELECT count(*) FROM shared.outbox WHERE agregado_id=:id"), {"id": org.id}
            ).scalar_one()
            == 2
        )


@pytest.mark.parametrize("expediente_sql", [PerfilOrganizacion.DONANTE], indirect=True)
def test_rf_iam_01_esc_iam_40_alta_representante_sql_atomica(expediente_sql, monkeypatch):
    servicio, motor, admin, persona, org = expediente_sql
    with motor.begin() as c:
        c.execute(text("DELETE FROM iam.membresias WHERE organizacion_id=:id"), {"id": org.id})
    org, ids = preparar(servicio, admin, org, persona, donante=True)
    original = servicio.repositorio.registrar_alta

    def fallar(uow, datos):
        original(uow, datos)
        raise RuntimeError("auditoria-alta-inyectada")

    monkeypatch.setattr(servicio.repositorio, "registrar_alta", fallar)
    with pytest.raises(RuntimeError, match="auditoria-alta-inyectada"):
        servicio.asignar_representante(admin, org.id, org.version, persona, "Revisión", ids)
    with motor.connect() as c:
        assert (
            c.execute(
                text("SELECT count(*) FROM iam.membresias WHERE organizacion_id=:id"),
                {"id": org.id},
            ).scalar_one()
            == 0
        )
        assert (
            c.execute(
                text("SELECT count(*) FROM iam.altas_representantes WHERE organizacion_id=:id"),
                {"id": org.id},
            ).scalar_one()
            == 0
        )
        assert (
            c.execute(
                text("SELECT version FROM iam.organizaciones WHERE id=:id"), {"id": org.id}
            ).scalar_one()
            == org.version
        )
    monkeypatch.setattr(servicio.repositorio, "registrar_alta", original)
    nueva = servicio.asignar_representante(admin, org.id, org.version, persona, "Revisión", ids)
    assert nueva.estado == "Pendiente"
    assert nueva.membresias[0].rol == "DONANTE"
    with motor.connect() as c:
        fila = (
            c.execute(
                text("SELECT * FROM iam.altas_representantes WHERE organizacion_id=:id"),
                {"id": org.id},
            )
            .mappings()
            .one()
        )
        assert str(fila["administrador_id"]) == admin and str(fila["usuario_id"]) == persona
        assert fila["version"] == nueva.version
        assert {
            str(fila["evidencia_identidad_id"]),
            str(fila["evidencia_representacion_id"]),
        } == set(ids)


def test_rf_iam_04_estado_decision_evidencias_y_evento_sql(expediente_sql):
    servicio, motor, admin, persona, org = expediente_sql
    org, ids = preparar(servicio, admin, org, persona)
    nueva, decision = servicio.decidir(admin, org.id, org.version, True, "Revisión sintética", ids)
    recargada = servicio.consultar(persona, org.id)
    assert recargada.estado == "Verificada" and recargada.version == nueva.version
    assert {e.revisada_por for e in recargada.evidencias} == {admin}
    with motor.connect() as c:
        assert (
            c.execute(
                text("SELECT count(*) FROM iam.decisiones_evidencias WHERE decision_id=:id"),
                {"id": decision.id},
            ).scalar_one()
            == 3
        )
        assert (
            c.execute(
                text("SELECT count(*) FROM shared.outbox WHERE id_evento=:id"), {"id": decision.id}
            ).scalar_one()
            == 1
        )


def test_rf_iam_05_esc_iam_22_rollback_sql(expediente_sql, monkeypatch):
    servicio, motor, admin, persona, org = expediente_sql
    org, ids = preparar(servicio, admin, org, persona)

    def fallar(*_):
        raise RuntimeError("outbox-sql-inyectado")

    monkeypatch.setattr(UnidadDeTrabajoSql, "registrar_evento", fallar)
    with pytest.raises(RuntimeError, match="outbox-sql-inyectado"):
        servicio.decidir(admin, org.id, org.version, True, "Revisión", ids)
    assert servicio.consultar(persona, org.id).estado == "Pendiente"
    with motor.connect() as c:
        assert (
            c.execute(
                text("SELECT count(*) FROM iam.decisiones WHERE organizacion_id=:id"),
                {"id": org.id},
            ).scalar_one()
            == 0
        )
        assert (
            c.execute(
                text("SELECT count(*) FROM shared.outbox WHERE agregado_id=:id"), {"id": org.id}
            ).scalar_one()
            == 0
        )


def test_decisiones_concurrentes_no_emiten_dos_eventos(expediente_sql):
    servicio, motor, admin, persona, org = expediente_sql
    org, ids = preparar(servicio, admin, org, persona)

    def decidir(_):
        try:
            servicio.decidir(admin, org.id, org.version, True, "Revisión", ids)
            return "confirmada"
        except Conflicto:
            return "conflicto"

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(decidir, range(2))) == ["confirmada", "conflicto"]
    with motor.connect() as c:
        assert (
            c.execute(
                text("SELECT count(*) FROM iam.decisiones WHERE organizacion_id=:id"),
                {"id": org.id},
            ).scalar_one()
            == 1
        )


@pytest.mark.parametrize("expediente_sql", [PerfilOrganizacion.DONANTE], indirect=True)
def test_rf_iam_04_esc_iam_33_representacion_persistida(expediente_sql):
    servicio, _, admin, persona, org = expediente_sql
    org, ids = preparar(servicio, admin, org, persona, donante=True)
    nueva, _ = servicio.decidir(admin, org.id, org.version, True, "Revisión", ids)
    assert nueva.estado == "Verificada"
    recargada = servicio.consultar(persona, org.id)
    assert any(e.usuario_representado_id == persona for e in recargada.evidencias)


def test_rf_iam_02_03_actor_sql_refleja_baja_de_membresia(expediente_sql):
    servicio, motor, admin, persona, org = expediente_sql
    identidad = ServicioIdentidad(
        servicio.fabrica,
        RepositorioIdentidadSql(),
        SeguridadIdentidad("clave-sintetica-actor-sql-12345678901234567890"),
        servicio.reloj,
    )
    with servicio.fabrica() as uow:
        usuario = identidad.repositorio.por_id(uow, persona)
        administrador = identidad.repositorio.por_id(uow, admin)
    token, _ = identidad.iniciar(usuario.correo, "secreto-sintetico")
    token_admin, _ = identidad.iniciar(administrador.correo, "secreto-sintetico")
    resolver = ResolverActor(
        identidad, servicio.fabrica, identidad.repositorio, servicio.repositorio
    )
    actor = resolver.resolver(token, org.id)
    assert actor.usuario_id == persona and actor.perfil is Perfil.RECEPTORA
    assert resolver.resolver(token_admin).perfil is Perfil.ADMINISTRADOR
    with motor.begin() as c:
        c.execute(
            text("UPDATE iam.membresias SET activa=false WHERE organizacion_id=:id"), {"id": org.id}
        )
    with pytest.raises(NoAutorizado, match="Representación no habilitada"):
        resolver.resolver(token, org.id)


@pytest.mark.parametrize("accion", [Accion.PUBLICAR, Accion.RESERVAR])
def test_rf_iam_03_admin_global_sin_org_no_consulta_uuid_vacio(expediente_sql, accion):
    servicio, _, admin, _, _ = expediente_sql
    autorizacion = ServicioAutorizacion(
        servicio.fabrica, RepositorioIdentidadSql(), RepositorioOrganizacionesSql(), servicio.reloj
    )
    decision = autorizacion.autorizar(Actor(admin, "", Perfil.ADMINISTRADOR), accion)
    assert decision.resultado is Resultado.DENEGADO
    assert decision.motivo is Motivo.PERFIL_INCOMPATIBLE


def test_rf_iam_04_solicitante_persistido_no_revisa_su_expediente(expediente_sql):
    servicio, motor, _, persona, org = expediente_sql
    with motor.begin() as c:
        c.execute(
            text("UPDATE iam.usuarios SET administrador_global=true WHERE id=:id"), {"id": persona}
        )
    recargada = servicio.consultar(persona, org.id)
    assert recargada.solicitante_id == persona
    prueba = Evidencia(
        str(uuid4()), Criterio.ESAL, "ref", "tipo", "emisor", date(2026, 12, 1), "Aceptada"
    )
    with pytest.raises(NoAutorizado, match="conflicto_interes"):
        servicio.agregar_evidencia(persona, org.id, org.version, prueba)
    with pytest.raises(NoAutorizado, match="conflicto_interes"):
        servicio.decidir(persona, org.id, org.version, False, "Revisión propia", ())


def test_rf_iam_04_esc_iam_54_bandeja_sql_solo_administrador(expediente_sql):
    servicio, _, admin, persona, org = expediente_sql
    lista, total = servicio.listar_revision(admin)
    assert org.id in {solicitud.id for solicitud in lista}
    assert total >= 1
    filtrada, cantidad = servicio.listar_revision(admin, busqueda=org.nombre, estado="Pendiente")
    assert cantidad == 1
    assert filtrada[0].id == org.id
    assert filtrada[0].fecha_solicitud is not None
    assert servicio.listar_revision(admin, busqueda="%' OR true --")[1] == 0
    assert servicio.listar_revision(admin, busqueda=org.nombre, estado="Verificada")[1] == 0
    detalle, conflicto, nombre = servicio.consultar_revision(admin, org.id)
    assert detalle.id == org.id
    assert conflicto is False
    assert nombre is not None
    with pytest.raises(NoAutorizado, match="administrador_requerido"):
        servicio.consultar_revision(persona, org.id)
    with pytest.raises(NoAutorizado, match="administrador_requerido"):
        servicio.listar_revision(persona)


def test_recepcion_sql_permite_solo_cierre_tras_suspension(expediente_sql):
    servicio, motor, admin, persona, org = expediente_sql
    org, ids = preparar(servicio, admin, org, persona)
    org, _ = servicio.decidir(admin, org.id, org.version, True, "Revisión", ids)
    servicio.suspender(admin, org.id, org.version, "Suspensión sintética")
    autorizacion = ServicioAutorizacion(
        servicio.fabrica, RepositorioIdentidadSql(), RepositorioOrganizacionesSql(), servicio.reloj
    )
    actor = Actor(persona, org.id, Perfil.RECEPTORA)
    assert (
        autorizacion.autorizar(actor, Accion.CONFIRMAR_RECEPCION, "reserva-recogida").resultado
        is Resultado.PERMITIDO
    )
    assert autorizacion.autorizar(actor, Accion.RESERVAR).resultado is Resultado.DENEGADO
    with motor.begin() as c:
        c.execute(
            text("UPDATE iam.membresias SET activa=false WHERE organizacion_id=:id"), {"id": org.id}
        )
    assert autorizacion.autorizar(actor, Accion.CONFIRMAR_RECEPCION).motivo is Motivo.SIN_MEMBRESIA
