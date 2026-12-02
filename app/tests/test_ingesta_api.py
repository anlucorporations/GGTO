"""Pruebas de integración del Ciclo 3: ingesta del CSV y gestión automatizada."""

from __future__ import annotations

import pathlib

from sqlalchemy import func, select

from app.models import IngestaLote, Sector, SectorDireccion
from app.models.caso_entities import Caso

RUTA_MUESTRA = (
    pathlib.Path(__file__).resolve().parents[2]
    / "RepoTecnico"
    / "muestras"
    / "detalle_averias_gpon_EJEMPLO.csv"
)
TOTAL_FILAS_MUESTRA = 56
FILAS_CENTRAL = 51       # la muestra trae 3 centrales (2324X, 2319X, 2318X)
FILAS_DESCARTADAS = 5


def _subir(client, headers, endpoint="/api/v1/ingesta"):
    with RUTA_MUESTRA.open("rb") as fh:
        return client.post(
            endpoint,
            files={"archivo": ("detalle_averias_gpon.csv", fh, "text/csv")},
            headers=headers,
        )


def test_ingesta_sin_token(client):
    with RUTA_MUESTRA.open("rb") as fh:
        r = client.post("/api/v1/ingesta", files={"archivo": ("x.csv", fh, "text/csv")})
    assert r.status_code == 401


def test_ingesta_tecnico_no_puede(client, admin_token):
    r = _subir(client, admin_token["tecnico"])
    assert r.status_code == 403


def test_preview_no_guarda(client, admin_token, db_session):
    r = _subir(client, admin_token["admin"], "/api/v1/ingesta/preview")
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    assert cuerpo["filas_leidas"] == TOTAL_FILAS_MUESTRA
    assert cuerpo["filas_central"] == FILAS_CENTRAL
    assert cuerpo["casos_nuevos"] == FILAS_CENTRAL
    assert cuerpo["casos_descartados"] == FILAS_DESCARTADAS
    assert cuerpo["id_lote"] is None
    assert len(cuerpo["ejemplos"]) == 10

    assert db_session.scalar(select(func.count()).select_from(Caso)) == 0


def test_ingesta_inserta_y_deduplica(client, admin_token, db_session):
    r = _subir(client, admin_token["admin"])
    assert r.status_code == 201, r.text
    cuerpo = r.json()
    assert cuerpo["casos_nuevos"] == FILAS_CENTRAL
    assert cuerpo["casos_duplicados"] == 0
    assert cuerpo["casos_descartados"] == FILAS_DESCARTADAS
    assert cuerpo["id_lote"] is not None

    assert db_session.scalar(select(func.count()).select_from(Caso)) == FILAS_CENTRAL

    # Segunda carga del mismo archivo → todo duplicado (RF-22)
    segunda = _subir(client, admin_token["admin"])
    assert segunda.status_code == 201, segunda.text
    assert segunda.json()["casos_nuevos"] == 0
    assert segunda.json()["casos_duplicados"] == FILAS_CENTRAL
    assert db_session.scalar(select(func.count()).select_from(Caso)) == FILAS_CENTRAL


def test_ingesta_devuelve_a_pendiente_los_casos_cerrados_por_sacas(
    client, admin_token, db_session
):
    """Un id_averia cerrado que reaparece en el archivo vuelve a PENDIENTE.

    La reactivación va por `resolucion.registrar_estado` (D-120), así que deja su
    renglón en `caso_estado_hist` con el motivo «devuelto por SACAS». El preview
    solo la cuenta: no escribe.
    """
    from app.models import CasoEstadoHist

    assert _subir(client, admin_token["admin"]).status_code == 201
    caso = db_session.scalar(select(Caso).order_by(Caso.id_caso).limit(1))
    assert caso is not None

    cerrado = client.post(
        f"/api/v1/casos/{caso.id_caso}/cierre",
        json={
            "modo": "IVR",
            "descripcion": "reparado en el fat",
            "evidencias": [],
        },
        headers=admin_token["admin"],
    )
    assert cerrado.status_code == 200, cerrado.text

    # El preview anuncia la reactivación pero no toca la BD.
    previo = _subir(client, admin_token["admin"], "/api/v1/ingesta/preview")
    assert previo.status_code == 200, previo.text
    assert previo.json()["casos_reactivados"] == 1
    db_session.expire_all()
    assert db_session.get(Caso, caso.id_caso).estado_actual == "CERRADO"

    # La carga sí reactiva (sin insertar un duplicado).
    segunda = _subir(client, admin_token["admin"])
    assert segunda.status_code == 201, segunda.text
    cuerpo = segunda.json()
    assert cuerpo["casos_nuevos"] == 0
    assert cuerpo["casos_duplicados"] == FILAS_CENTRAL
    assert cuerpo["casos_reactivados"] == 1

    db_session.expire_all()
    assert db_session.get(Caso, caso.id_caso).estado_actual == "PENDIENTE"
    historial = db_session.scalars(
        select(CasoEstadoHist)
        .where(CasoEstadoHist.id_caso == caso.id_caso)
        .order_by(CasoEstadoHist.id_hist)
    ).all()
    assert any(
        h.estado_anterior == "CERRADO"
        and h.estado_nuevo == "PENDIENTE"
        and h.motivo == "devuelto por SACAS"
        for h in historial
    )


def test_ingesta_registra_el_lote(client, admin_token, db_session):
    r = _subir(client, admin_token["admin"])
    id_lote = r.json()["id_lote"]

    lotes = client.get("/api/v1/ingesta/lotes", headers=admin_token["admin"])
    assert lotes.status_code == 200
    assert any(lote["id_lote"] == id_lote for lote in lotes.json())

    detalle = client.get(f"/api/v1/ingesta/lotes/{id_lote}", headers=admin_token["admin"])
    assert detalle.status_code == 200
    assert detalle.json()["estado"] == "OK"
    assert detalle.json()["casos_nuevos"] == FILAS_CENTRAL

    assert db_session.scalar(select(func.count()).select_from(IngestaLote)) >= 1


def test_sectorizacion_y_cuadrilla0(client, admin_token, db_session):
    # Dos sectores que cubren direcciones presentes en la muestra
    for nombre, codigo, patrones in (
        ("Norte Test", "TS1", ["CUMBRES DE CURUMO"]),
        ("Sur Test", "TS2", ["SECTOR SANTA CRUZ"]),
    ):
        r = client.post(
            "/api/v1/sectores",
            json={
                "id_central": admin_token["id_central"],
                "nombre": nombre,
                "codigo": codigo,
                "direcciones": [{"patron": p} for p in patrones],
            },
            headers=admin_token["admin"],
        )
        assert r.status_code == 201, r.text

    r = _subir(client, admin_token["admin"])
    assert r.status_code == 201, r.text
    resumen = r.json()

    assert resumen["sectorizados"] > 0
    assert resumen["sectorizados"] + resumen["sin_sector"] == resumen["casos_nuevos"]
    assert resumen["cuadrilla0"] >= 0

    # Todos los casos sectorizados apuntan a un sector existente
    con_sector = db_session.scalar(
        select(func.count()).select_from(Caso).where(Caso.id_sector.is_not(None))
    )
    assert con_sector == resumen["sectorizados"]

    # La marca de cuadrilla 0 quedó persistida
    en_gestion = db_session.scalar(
        select(func.count()).select_from(Caso).where(Caso.en_gestion_supervisor.is_(True))
    )
    assert en_gestion == resumen["cuadrilla0"]

    # El patrón quedó registrado (RNF-10: configurables)
    assert db_session.scalar(select(func.count()).select_from(SectorDireccion)) == 2
    assert db_session.scalar(select(func.count()).select_from(Sector)) == 2


def test_direcciones_sin_sector_se_reportan_y_se_gestionan(client, admin_token, db_session):
    """Sin sectores, la ingesta avisa de las direcciones nuevas y permite gestionarlas (D-66)."""
    r = _subir(client, admin_token["admin"], "/api/v1/ingesta/preview")
    assert r.status_code == 200, r.text
    resumen = r.json()
    assert resumen["sectorizados"] == 0
    assert resumen["sin_sector"] == resumen["casos_nuevos"]
    pendientes = resumen["direcciones_sin_sector"]
    assert pendientes, "debe reportar las direcciones sin sector"
    con_direccion = sum(p["total"] for p in pendientes)
    # Solo se pueden gestionar los casos con dirección (algunos vienen sin ella)
    assert 0 < con_direccion <= resumen["sin_sector"]
    primera = pendientes[0]
    assert primera["direccion"]
    assert primera["ejemplo_id_averia"]

    # Carga real: los casos quedan sin sector
    r = _subir(client, admin_token["admin"])
    assert r.status_code == 201, r.text
    assert r.json()["sin_sector"] == FILAS_CENTRAL

    # El supervisor agrega la dirección a un sector nuevo y re-sectoriza
    r = client.post(
        "/api/v1/sectores",
        json={
            "id_central": admin_token["id_central"],
            "nombre": "Sector Nuevo",
            "codigo": "TSTN1",
            "direcciones": [{"patron": primera["direccion"]}],
        },
        headers=admin_token["admin"],
    )
    assert r.status_code == 201, r.text

    r = client.post("/api/v1/ingesta/sectorizar-pendientes", headers=admin_token["admin"])
    assert r.status_code == 200, r.text
    resultado = r.json()
    assert resultado["revisados"] == con_direccion
    assert resultado["asignados"] >= primera["total"]
    assert resultado["asignados"] + resultado["sin_sector"] == resultado["revisados"]

    con_sector = db_session.scalar(
        select(func.count()).select_from(Caso).where(Caso.id_sector.is_not(None))
    )
    assert con_sector == resultado["asignados"]


def test_sectorizar_pendientes_requiere_escritura(client, admin_token):
    r = client.post("/api/v1/ingesta/sectorizar-pendientes", headers=admin_token["tecnico"])
    assert r.status_code == 403

# --------------------------------------------------------------------------- #
# Direcciones sin sector del sistema (D-106)
# --------------------------------------------------------------------------- #
def test_direcciones_sin_sector_se_consultan_en_cualquier_momento(client, admin_token):
    """La vista permanente lista las direcciones sin sector de los casos vigentes.

    Antes solo se podían gestionar desde el resumen de la ingesta; si el usuario
    cerraba el cuadro no había forma de volver a ellas (D-106).
    """
    assert _subir(client, admin_token["admin"]).status_code == 201

    r = client.get("/api/v1/ingesta/direcciones-sin-sector", headers=admin_token["admin"])
    assert r.status_code == 200, r.text
    cuerpo = r.json()
    assert cuerpo["total_direcciones"] >= 1
    assert cuerpo["total_casos"] >= 1
    assert sum(d["total"] for d in cuerpo["direcciones"]) == cuerpo["total_casos"]
    primera = cuerpo["direcciones"][0]
    assert primera["direccion"]
    assert primera["ejemplo_id_averia"]

    # El TECNICO no puede consultarlas (requiere escritura).
    assert client.get("/api/v1/ingesta/direcciones-sin-sector",
                      headers=admin_token["tecnico"]).status_code == 403


def test_direcciones_sin_sector_baja_cuando_se_asigna_el_sector(client, admin_token):
    """Al asignar el sector a la dirección, la lista se queda sin pendientes."""
    assert _subir(client, admin_token["admin"]).status_code == 201
    antes = client.get("/api/v1/ingesta/direcciones-sin-sector",
                       headers=admin_token["admin"]).json()
    assert antes["total_direcciones"] >= 1
    direccion = antes["direcciones"][0]["direccion"]

    r = client.post(
        "/api/v1/sectores",
        json={
            "id_central": admin_token["id_central"],
            "nombre": "Sector D106",
            "codigo": "TSTD6",
            "direcciones": [{"patron": direccion}],
        },
        headers=admin_token["admin"],
    )
    assert r.status_code == 201, r.text
    assert client.post("/api/v1/ingesta/sectorizar-pendientes",
                       headers=admin_token["admin"]).status_code == 200

    despues = client.get("/api/v1/ingesta/direcciones-sin-sector",
                         headers=admin_token["admin"]).json()
    assert despues["total_casos"] < antes["total_casos"]
