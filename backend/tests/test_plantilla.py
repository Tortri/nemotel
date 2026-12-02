"""Pruebas de la plantilla de módulo. Sirven de modelo: copiad este fichero para vuestro módulo.

La plantilla no está montada en la aplicación real (su carpeta empieza por «_»), así que aquí
se monta a mano en una aplicación de pruebas bajo /api/plantilla.
"""

from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.estado import Estado
from app.main import app as app_real
from app.modules._plantilla.collectors import mock
from app.modules._plantilla.router import router

AHORA = datetime(2026, 12, 2, 10, 0, 0, tzinfo=timezone.utc)

app_pruebas = FastAPI()
app_pruebas.include_router(router, prefix="/api/plantilla")
client = TestClient(app_pruebas)


def test_el_listado_devuelve_los_elementos_con_su_estado():
    r = client.get("/api/plantilla/listado")
    assert r.status_code == 200
    datos = r.json()
    assert [e["id"] for e in datos["elementos"]] == ["a", "b", "c"]
    assert [e["estado"] for e in datos["elementos"]] == ["ok", "warning", "nodata"]


def test_un_elemento_que_no_existe_responde_404_con_mensaje():
    r = client.get("/api/plantilla/elementos/zzz")
    assert r.status_code == 404
    assert r.json() == {"detail": "Elemento 'zzz' no encontrado"}


def test_el_detalle_es_opcional():
    datos = client.get("/api/plantilla/listado").json()["elementos"]
    assert datos[0]["detalle"] is None
    assert datos[1]["detalle"] == "Un motivo de ejemplo"


def test_el_mock_acepta_una_fecha_fija():
    assert mock.listado(AHORA).ts == AHORA


def test_los_estados_vienen_del_nucleo_comun():
    assert mock.elemento("b").estado is Estado.warning


def test_la_plantilla_no_se_monta_en_la_aplicacion_real():
    # Las carpetas que empiezan por «_» no son módulos
    r = TestClient(app_real).get("/api/plantilla/listado")
    assert r.status_code == 404
    assert r.json() == {"detail": "Ruta de API no encontrada"}
