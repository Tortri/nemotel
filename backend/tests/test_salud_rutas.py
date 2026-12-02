from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_overview_devuelve_el_aviso_global_y_las_cuatro_tarjetas():
    r = client.get("/api/salud/overview")
    assert r.status_code == 200
    datos = r.json()
    assert [c["id"] for c in datos["cards"]] == ["gnb", "core", "ues", "host"]
    assert datos["global_status"]["state"] == "warning"
    assert datos["global_status"]["counts"] == {"ok": 11, "warning": 2, "nodata": 1}
    assert datos["global_status"]["headline"] == "RAM del gNB al 87 %"


def test_overview_incluye_indicadores_con_estado_y_umbrales():
    datos = client.get("/api/salud/overview").json()
    ram = next(i for i in datos["cards"][0]["indicators"] if i["id"] == "ram")
    assert ram["value"] == 87 and ram["state"] == "warning"
    assert ram["thresholds"] == {"warn": 80.0, "crit": 90.0}
    assert ram["source"] == "mock"


def test_process_gnb_devuelve_la_inspeccion():
    r = client.get("/api/salud/process/gnb")
    assert r.status_code == 200
    datos = r.json()
    assert datos["pid"] == 1849 and datos["threads"] == 24
    assert datos["policy"] == "SCHED_FIFO (prioridad 98)"


def test_process_desconocido_responde_404_con_mensaje():
    r = client.get("/api/salud/process/no-existe")
    assert r.status_code == 404
    assert r.json() == {"detail": "Proceso 'no-existe' no encontrado"}


def test_ues_devuelve_la_tabla_con_totales():
    r = client.get("/api/salud/ues")
    assert r.status_code == 200
    datos = r.json()
    assert len(datos["ues"]) == 3
    assert datos["total_dl_mbps"] == 47.2 and datos["total_ul_mbps"] == 7.1


def test_comprobaciones_devuelve_seis_sondas_con_una_sin_datos():
    r = client.get("/api/salud/comprobaciones")
    assert r.status_code == 200
    datos = r.json()
    assert datos["probes"] == len(datos["rows"]) == 6
    assert [f["state"] for f in datos["rows"]].count("nodata") == 1


def test_las_cifras_cuadran_entre_rutas():
    overview = client.get("/api/salud/overview").json()
    ues = client.get("/api/salud/ues").json()
    tarjeta_ues = next(c for c in overview["cards"] if c["id"] == "ues")
    bitrate = next(i for i in tarjeta_ues["indicators"] if i["id"] == "bitrate_bajada")
    assert bitrate["value"] == ues["total_dl_mbps"]


def test_las_rutas_aparecen_en_la_documentacion_automatica():
    rutas = client.get("/openapi.json").json()["paths"]
    for esperada in (
        "/api/salud/meta",
        "/api/salud/overview",
        "/api/salud/process/{nombre}",
        "/api/salud/ues",
        "/api/salud/comprobaciones",
    ):
        assert esperada in rutas
