"""Pruebas de la pestaña Logs (T25): lectura del final de un log que crece, niveles, log del portal
en memoria, sesiones guardadas, rutas de dónde salen los logs y rutas de la API."""

import gzip
import logging
from datetime import datetime, timezone
from pathlib import Path

import pytest

from app.modules.logs import ajustes, lector, portal
from app.modules.logs.sesiones import Sesiones

RAIZ = Path(__file__).resolve().parents[2]


# --- Lectura del final de un log ------------------------------------------------------------------


def escribir(ruta: Path, texto: str, modo: str = "a") -> None:
    with open(ruta, modo, encoding="utf-8") as f:
        f.write(texto)


def test_la_primera_lectura_da_las_ultimas_lineas_y_luego_solo_lo_nuevo(tmp_path):
    log = tmp_path / "gnb.log"
    escribir(log, "".join(f"linea {i}\n" for i in range(10)), "w")
    primera = lector.leer(log, None, limite=3)
    assert primera.lineas == ["linea 7", "linea 8", "linea 9"] and primera.reiniciado
    escribir(log, "linea 10\nlinea 11\n")
    segunda = lector.leer(log, primera.cursor)
    assert segunda.lineas == ["linea 10", "linea 11"] and not segunda.reiniciado
    assert lector.leer(log, segunda.cursor).lineas == []


def test_una_linea_a_medio_escribir_espera_a_la_siguiente_lectura(tmp_path):
    log = tmp_path / "ue.log"
    escribir(log, "completa\nmedia lin", "w")
    a = lector.leer(log, None)
    assert a.lineas == ["completa"]
    escribir(log, "ea\n")
    assert lector.leer(log, a.cursor).lineas == ["media linea"]


def test_si_el_log_encoge_se_empieza_otra_vez(tmp_path):
    log = tmp_path / "ue.log"
    escribir(log, "vieja 1\nvieja 2\nvieja 3\n", "w")
    cursor = lector.leer(log, None).cursor
    escribir(log, "nueva\n", "w")  # srsue sobrescribe su log al arrancar
    r = lector.leer(log, cursor)
    assert r.reiniciado and r.lineas == ["nueva"]


def test_un_log_enorme_no_se_lee_entero(tmp_path, monkeypatch):
    monkeypatch.setattr(lector, "COLA_BYTES", 100)
    monkeypatch.setattr(lector, "MAX_BYTES", 200)
    log = tmp_path / "gnb.log"
    escribir(log, "".join(f"{i:09d}\n" for i in range(1000)), "w")  # 10 000 bytes
    r = lector.leer(log, None, limite=1000)
    assert len(r.lineas) <= 10 and r.lineas[-1] == "000000999"
    escribir(log, "".join(f"{i:09d}\n" for i in range(1000, 1100)))
    r2 = lector.leer(log, r.cursor)
    assert r2.saltado and r2.lineas[-1] == "000001099" and len(r2.lineas) <= 20


def test_el_nivel_sale_de_la_marca_de_srsran_o_de_palabras_de_fallo():
    assert lector.nivel("2026-12-09T10:00:00.1 [NGAP   ] [E] Registration Reject") == "error"
    assert lector.nivel("2026-12-09T10:00:00.1 [MAC    ] [W] CRC KO") == "aviso"
    assert lector.nivel("2026-12-09T10:00:00.1 [RRC    ] [I] RRC Connected") == "info"
    assert lector.nivel("Error: could not open device") == "aviso"
    assert lector.nivel("Cell pci=1, bw=10 MHz") is None


# --- Log del portal ---------------------------------------------------------------------------------


def registro(nombre, nivel, mensaje, args=None):
    return logging.LogRecord(nombre, nivel, __file__, 1, mensaje, args, None)


def test_el_log_del_portal_guarda_los_mensajes_y_da_solo_los_nuevos():
    memoria = portal.MemoriaLog(capacidad=5)
    memoria.emit(registro("nemotel.seguridad_ue", logging.INFO, "Secuencia «iniciar_ue»: inicio"))
    memoria.emit(registro("uvicorn.error", logging.ERROR, "Fallo %s", ("grave",)))
    lineas, cursor, reiniciado = memoria.desde(None)
    assert reiniciado and [l["mensaje"] for l in lineas] == ["Secuencia «iniciar_ue»: inicio", "Fallo grave"]
    assert [l["nivel"] for l in lineas] == ["info", "error"]
    memoria.emit(registro("nemotel", logging.WARNING, "nuevo"))
    nuevas, cursor2, reiniciado2 = memoria.desde(cursor)
    assert not reiniciado2 and [l["mensaje"] for l in nuevas] == ["nuevo"] and cursor2 == cursor + 1


def test_el_sondeo_de_las_pantallas_no_llena_el_log_del_portal():
    memoria = portal.MemoriaLog()
    acceso = '%s - "%s %s HTTP/%s" %d'
    memoria.emit(registro("uvicorn.access", logging.INFO, acceso, ("127.0.0.1:5", "GET", "/api/salud/snapshot", "1.1", 200)))
    memoria.emit(registro("uvicorn.access", logging.INFO, acceso, ("127.0.0.1:5", "POST", "/api/seguridad_ue/control/iniciar_ue", "1.1", 200)))
    memoria.emit(registro("uvicorn.access", logging.INFO, acceso, ("127.0.0.1:5", "GET", "/api/x", "1.1", 404)))
    sin, _c, _r = memoria.desde(None)
    assert [l["mensaje"].split('"')[1] for l in sin] == ["POST /api/seguridad_ue/control/iniciar_ue HTTP/1.1", "GET /api/x HTTP/1.1"]
    con, _c, _r = memoria.desde(None, peticiones=True)
    assert len(con) == 3


def test_si_el_cursor_ya_no_esta_en_memoria_se_empieza_de_nuevo():
    memoria = portal.MemoriaLog(capacidad=3)
    for i in range(10):
        memoria.emit(registro("nemotel", logging.INFO, f"m{i}"))
    lineas, cursor, reiniciado = memoria.desde(2)
    assert reiniciado and [l["mensaje"] for l in lineas] == ["m7", "m8", "m9"] and cursor == 10


def test_el_manejador_se_instala_una_sola_vez():
    a = portal.instalar()
    b = portal.instalar()
    assert a is b
    logging.getLogger("nemotel.prueba").info("hola desde la prueba")
    assert any(l["mensaje"] == "hola desde la prueba" for l in a.desde(None)[0])


# --- Sesiones guardadas (antes en Seguridad UE) -------------------------------------------------------

UE_LOG = [
    "2026-12-03T20:30:00.000000 [NAS5G  ] [I] Sending Registration Request",
    "2026-12-03T20:30:01.000000 [RRC-NR ] [I] RRC Connected",
    "2026-12-03T20:30:02.000000 [NAS5G  ] [I] PDU Session Establishment successful. IP: 10.45.1.2",
    "2026-12-03T20:31:00.000000 [NAS5G  ] [E] Received Registration Reject",
]


def sesion(carpeta: Path, nombre: str) -> Path:
    s = carpeta / nombre
    s.mkdir(parents=True)
    (s / "ue.log.gz").write_bytes(gzip.compress(("\n".join(UE_LOG) + "\n").encode()))
    (s / "gnb_consola.log.gz").write_bytes(gzip.compress(b"gNB started\nConnected to AMF\n"))
    (s / "ue_zmq.conf").write_text("[usim]\nimsi = 001010123456780\n", encoding="utf-8")
    return s


def test_las_sesiones_se_listan_con_sus_ficheros_y_problemas(tmp_path):
    sesion(tmp_path, "2026-12-02_180000")
    sesion(tmp_path, "2026-12-03_203612")
    (tmp_path / "no-es-una-sesion").mkdir()
    s = Sesiones(tmp_path)
    assert s.ids() == ["2026-12-03_203612", "2026-12-02_180000"]
    assert [n for n, _b in s.ficheros("2026-12-03_203612")] == ["gnb_consola.log.gz", "ue.log.gz", "ue_zmq.conf"]
    assert s.problemas("2026-12-03_203612") == 1
    assert Sesiones(tmp_path / "no-existe").ids() == []


def test_los_ficheros_de_una_sesion_se_leen_filtrados(tmp_path):
    sesion(tmp_path, "2026-12-03_203612")
    s = Sesiones(tmp_path)
    todas, total = s.lineas("2026-12-03_203612", "ue.log.gz")
    assert total == 4 and todas[0] == UE_LOG[0]
    assert s.lineas("2026-12-03_203612", "ue.log.gz", solo_problemas=True) == ([UE_LOG[3]], 1)
    assert s.lineas("2026-12-03_203612", "ue.log.gz", buscar="ip: 10.45")[1] == 1
    assert s.lineas("2026-12-03_203612", "ue.log.gz", limite=2) == (UE_LOG[2:], 4)
    assert s.lineas("2026-12-03_203612", "ue_zmq.conf")[0][1] == "imsi = 001010123456780"


@pytest.mark.parametrize(
    "nombre, fichero",
    [("2026-12-03_203612", "../../secreto"), ("..", "ue.log.gz"), ("2026-12-03_203612", "no-existe.log"), ("x", "y")],
)
def test_no_se_puede_leer_fuera_de_las_sesiones(tmp_path, nombre, fichero):
    sesion(tmp_path / "old", "2026-12-03_203612")
    (tmp_path / "secreto").write_text("no", encoding="utf-8")
    assert Sesiones(tmp_path / "old").lineas(nombre, fichero) is None


# --- De dónde salen los logs (mismas variables que Seguridad UE) -------------------------------------


@pytest.fixture()
def casa(monkeypatch, tmp_path):
    for v in ("NEMOTEL_LAB_DIR", "NEMOTEL_GNB_CONFIG", "NEMOTEL_UE_CONFIG", "NEMOTEL_LAB_LOGS", "NEMOTEL_UE_LOG",
              "NEMOTEL_GNB_LOG", "NEMOTEL_LAB_ARCHIVO", "NEMOTEL_USER"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setattr(ajustes, "carpeta_personal", lambda: tmp_path)
    (tmp_path / "ARM" / "Config").mkdir(parents=True)
    return tmp_path


def test_los_logs_salen_de_las_configuraciones_del_laboratorio(casa):
    (casa / "ARM" / "Config" / "gnb_zmq.yaml").write_text("log:\n  filename: /var/log/gnb.log\n", encoding="utf-8")
    (casa / "ARM" / "Config" / "ue_zmq.conf").write_text("[log]\nfilename = /var/log/ue.log\n", encoding="utf-8")
    a = ajustes.get_ajustes()
    assert (a.gnb_log, a.ue_log) == (Path("/var/log/gnb.log"), Path("/var/log/ue.log"))
    assert a.consolas == casa / "ARM" / "Logs" and a.archivo == casa / "ARM" / "Logs" / "old"


def test_sin_filename_se_usan_los_logs_por_defecto_de_srsran(casa):
    (casa / "ARM" / "Config" / "gnb_zmq.yaml").write_text("cu_cp: {}\n", encoding="utf-8")
    (casa / "ARM" / "Config" / "ue_zmq.conf").write_text("[rf]\ndevice_name = zmq\n", encoding="utf-8")
    a = ajustes.get_ajustes()
    assert (a.gnb_log, a.ue_log) == (Path("/tmp/gnb.log"), Path("/tmp/ue.log"))


def test_las_variables_de_nemotel_env_mandan(casa, monkeypatch):
    monkeypatch.setenv("NEMOTEL_GNB_LOG", "~/logs/gnb.log")
    monkeypatch.setenv("NEMOTEL_LAB_ARCHIVO", "/srv/sesiones")
    a = ajustes.get_ajustes()
    assert a.gnb_log == casa / "logs" / "gnb.log" and a.archivo == Path("/srv/sesiones")


# --- Rutas de la API (necesitan FastAPI: se saltan sin él) ----------------------------------------------


@pytest.fixture()
def client():
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from app.main import app

    return TestClient(app)


def test_las_fuentes_incluyen_el_portal(client):
    datos = client.get("/api/logs/fuentes").json()
    assert datos["source"] == "mock"
    assert [f["id"] for f in datos["fuentes"]] == ["gnb", "ue", "gnb_consola", "ue_consola", "portal"]


def test_el_log_de_ejemplo_se_lee_en_vivo_con_cursor(client):
    r = client.get("/api/logs/vivo/gnb", params={"limite": 5}).json()
    assert r["reiniciado"] is True and len(r["lineas"]) == 5 and r["cursor"] > 0
    assert {l["nivel"] for l in r["lineas"]} <= {"error", "aviso", "info", "debug", None}
    siguiente = client.get("/api/logs/vivo/gnb", params={"desde": r["cursor"]}).json()
    assert siguiente["reiniciado"] is False


def test_el_log_del_portal_tiene_lo_que_escriben_los_modulos(client):
    logging.getLogger("nemotel.seguridad_ue").warning("aviso de prueba para la pestaña Logs")
    r = client.get("/api/logs/vivo/portal").json()
    linea = next(l for l in r["lineas"] if "aviso de prueba para la pestaña Logs" in l["texto"])
    assert linea["nivel"] == "aviso"


def test_un_log_desconocido_responde_404(client):
    assert client.get("/api/logs/vivo/passwd").status_code == 404
    assert client.get("/api/logs/prueba").json() == {"detail": "Ruta de API no encontrada"}


def test_un_log_real_que_aun_no_existe_responde_404_con_su_ruta(client, monkeypatch, tmp_path):
    monkeypatch.setenv("NEMOTEL_SOURCE", "real")
    monkeypatch.setenv("NEMOTEL_GNB_LOG", str(tmp_path / "gnb.log"))
    fuentes = client.get("/api/logs/fuentes").json()["fuentes"]
    assert next(f for f in fuentes if f["id"] == "gnb")["estado"] == "nodata"
    r = client.get("/api/logs/vivo/gnb")
    assert r.status_code == 404 and "gnb.log" in r.json()["detail"]
    escribir(tmp_path / "gnb.log", "2026-12-09T10:00:00.000000 [GNB    ] [I] ==== gNB started ===\n", "w")
    assert client.get("/api/logs/vivo/gnb").json()["lineas"][0]["nivel"] == "info"


def test_las_sesiones_guardadas_se_listan_y_se_leen(client, monkeypatch, tmp_path):
    monkeypatch.setenv("NEMOTEL_LAB_ARCHIVO", str(tmp_path))
    sesion(tmp_path, "2026-12-03_203612")
    lista = client.get("/api/logs/sesiones").json()
    assert lista["existe"] is True
    [s] = lista["sesiones"]
    assert (s["id"], s["problemas"]) == ("2026-12-03_203612", 1)
    r = client.get("/api/logs/sesiones/2026-12-03_203612/ue.log.gz", params={"problemas": "true"})
    assert r.status_code == 200 and r.json()["lineas"] == [UE_LOG[3]]
    assert client.get("/api/logs/sesiones/2026-12-03_203612/otro.log").status_code == 404


# --- Pantalla ---------------------------------------------------------------------------------------------


def test_la_pantalla_de_logs_declara_su_hoja_de_estilos_y_pide_su_api():
    js = (RAIZ / "frontend" / "js" / "modules" / "logs" / "index.js").read_text(encoding="utf-8")
    assert 'styles: ["css/logs.css"]' in js and 'const API = "/api/logs"' in js
    assert (RAIZ / "frontend" / "css" / "logs.css").is_file()
    assert "pendiente" not in js  # ya no es la vista «en desarrollo»
