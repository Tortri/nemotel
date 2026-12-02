"""Rutas del módulo Salud: selección de la fuente, snapshot, ventana y sincronización."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import app
from app.modules.salud.collectors import mock, real
from tests.fakes_salud import CoreFalso, GnbFalso, PrometheusFalso, fuentes, ue_con_trafico

client = TestClient(app)


@pytest.fixture
def fuente_real(monkeypatch):
    """El router usa la fuente real, alimentada por fuentes simuladas."""
    f = fuentes()
    monkeypatch.setenv("NEMOTEL_SOURCE", "real")
    monkeypatch.setattr(real, "obtener_fuentes", lambda: f)
    real._CACHE.clear()
    yield f
    real._CACHE.clear()


# --- configuración ---

def test_por_defecto_la_fuente_es_la_de_ejemplo(monkeypatch):
    monkeypatch.delenv("NEMOTEL_SOURCE", raising=False)
    assert Settings().source == "mock"


def test_una_fuente_desconocida_se_rechaza_con_un_mensaje_claro(monkeypatch):
    monkeypatch.setenv("NEMOTEL_SOURCE", "producion")
    with pytest.raises(ValueError) as error:
        Settings()
    assert "NEMOTEL_SOURCE" in str(error.value) and "producion" in str(error.value)


def test_las_direcciones_de_las_fuentes_se_pueden_cambiar(monkeypatch):
    monkeypatch.setenv("NEMOTEL_PROMETHEUS_URL", "http://otra:9090")
    monkeypatch.setenv("NEMOTEL_GNB_WS_URL", "ws://otra:8001")
    monkeypatch.setenv("NEMOTEL_CORE_CONTAINER", "mi_core")
    monkeypatch.setenv("NEMOTEL_GNB_STALE_S", "12.5")
    s = Settings()
    assert (s.prometheus_url, s.gnb_ws_url, s.core_container, s.gnb_stale_s) == (
        "http://otra:9090", "ws://otra:8001", "mi_core", 12.5)


# --- snapshot con datos de ejemplo ---

def test_el_snapshot_trae_todos_los_bloques_y_el_origen():
    datos = client.get("/api/salud/snapshot").json()
    assert datos["source"] == "mock"
    assert set(datos) >= {"ts", "source", "meta", "overview", "ues", "comprobaciones", "proceso", "errors"}
    assert datos["errors"] == {}
    assert datos["proceso"]["name"] == "gnb"
    assert [c["id"] for c in datos["overview"]["cards"]] == ["gnb", "core", "ues", "host"]


def test_el_snapshot_coincide_con_las_rutas_sueltas():
    snap = client.get("/api/salud/snapshot").json()
    assert snap["ues"]["total_dl_mbps"] == client.get("/api/salud/ues").json()["total_dl_mbps"]
    assert snap["meta"] == client.get("/api/salud/meta").json()


def test_si_falla_un_bloque_el_snapshot_sigue_y_dice_cual(monkeypatch):
    def roto():
        raise RuntimeError("la tabla de comprobaciones no se pudo leer")
    monkeypatch.setattr(mock, "comprobaciones", roto)
    datos = client.get("/api/salud/snapshot").json()
    assert datos["comprobaciones"] is None
    assert datos["errors"] == {"comprobaciones": "la tabla de comprobaciones no se pudo leer"}
    assert datos["overview"]["cards"] and datos["ues"] and datos["proceso"]  # lo demás llega


@pytest.mark.parametrize("ventana", ["live", "15m", "1h", "24h"])
def test_las_ventanas_validas_se_aceptan(ventana):
    assert client.get(f"/api/salud/snapshot?ventana={ventana}").status_code == 200
    assert client.get(f"/api/salud/overview?ventana={ventana}").status_code == 200


def test_una_ventana_que_no_existe_se_rechaza():
    assert client.get("/api/salud/snapshot?ventana=3h").status_code == 422
    assert client.get("/api/salud/overview?ventana=semana").status_code == 422


def test_sync_responde_ok_con_datos_de_ejemplo():
    r = client.post("/api/salud/sync")
    assert r.status_code == 200
    assert r.json()["ok"] is True and r.json()["source"] == "mock"


def test_sync_solo_acepta_post():
    # Un GET no ejecuta la sincronización: la ruta comodín de /api responde 404 en JSON
    r = client.get("/api/salud/sync")
    assert r.status_code in (404, 405)
    assert "ok" not in r.json()


# --- con la fuente real ---

def test_con_la_fuente_real_las_rutas_devuelven_estados_calculados(fuente_real):
    o = client.get("/api/salud/overview").json()
    assert o["global_status"]["state"] == "ok"
    assert o["global_status"]["headline"] == "Sistema nominal"
    gnb = o["cards"][0]
    assert next(i for i in gnb["indicators"] if i["id"] == "ram")["value"] == 17.0


def test_con_la_fuente_real_el_snapshot_dice_que_es_real(fuente_real):
    assert client.get("/api/salud/snapshot").json()["source"] == "real"


def test_con_la_fuente_real_la_tabla_de_ues_sale_del_gnb(fuente_real):
    ues = client.get("/api/salud/ues").json()
    assert ues["ues"][0]["rnti"] == "0x4601" and ues["ues"][0]["imsi"] is None


def test_con_la_fuente_real_el_proceso_del_gnb_se_inspecciona(fuente_real):
    p = client.get("/api/salud/process/gnb").json()
    assert p["pid"] == 1849 and p["threads"] == 24


def test_con_la_fuente_real_otro_proceso_da_404(fuente_real):
    r = client.get("/api/salud/process/mongod")
    assert r.status_code == 404
    assert r.json() == {"detail": "Proceso 'mongod' no encontrado"}


def test_con_la_fuente_real_un_problema_llega_al_estado_global(monkeypatch):
    f = fuentes(prom=PrometheusFalso(Q_HOST_CPU=97.0))
    monkeypatch.setenv("NEMOTEL_SOURCE", "real")
    monkeypatch.setattr(real, "obtener_fuentes", lambda: f)
    real._CACHE.clear()
    estado = client.get("/api/salud/overview").json()["global_status"]
    real._CACHE.clear()
    assert estado["state"] == "critical"


def test_con_la_fuente_real_y_todo_caido_la_api_responde_y_dice_sin_datos(monkeypatch):
    f = fuentes(prom=PrometheusFalso(caido=True), gnb=GnbFalso(edad_s=None), core=CoreFalso(valor=None))
    monkeypatch.setenv("NEMOTEL_SOURCE", "real")
    monkeypatch.setattr(real, "obtener_fuentes", lambda: f)
    real._CACHE.clear()
    r = client.get("/api/salud/snapshot")
    real._CACHE.clear()
    assert r.status_code == 200  # que se caigan las fuentes no tumba la API
    assert r.json()["overview"]["global_status"]["state"] == "nodata"
    assert r.json()["errors"] == {}


def test_dos_peticiones_seguidas_comparten_la_misma_lectura(fuente_real):
    primera = client.get("/api/salud/overview").json()["ts"]
    segunda = client.get("/api/salud/overview").json()["ts"]
    assert primera == segunda


def test_cada_ventana_tiene_su_propia_lectura(fuente_real):
    corta = client.get("/api/salud/overview?ventana=15m").json()["cards"][0]["trend"]["title"]
    larga = client.get("/api/salud/overview?ventana=24h").json()["cards"][0]["trend"]["title"]
    assert "15 min" in corta and "24 h" in larga


def test_sync_con_la_fuente_real_descarta_lo_guardado_y_relee_el_core(fuente_real):
    client.get("/api/salud/overview")
    assert real._CACHE
    r = client.post("/api/salud/sync")
    assert r.json() == {**r.json(), "ok": True, "source": "real"}
    assert fuente_real.core.forzado == 1
    assert not real._CACHE


def test_con_la_fuente_real_sin_ues_la_tabla_esta_vacia_y_la_api_sigue(monkeypatch):
    f = fuentes(gnb=GnbFalso(ues=[]))
    monkeypatch.setenv("NEMOTEL_SOURCE", "real")
    monkeypatch.setattr(real, "obtener_fuentes", lambda: f)
    real._CACHE.clear()
    ues = client.get("/api/salud/ues").json()
    real._CACHE.clear()
    assert ues["ues"] == [] and ues["total_dl_mbps"] == 0
