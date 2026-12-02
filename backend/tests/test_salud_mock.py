from datetime import datetime, timezone

import pytest

from app.modules.salud.collectors import mock
from app.modules.salud.schemas import Estado, Indicador, Overview

AHORA = datetime(2026, 12, 2, 10, 0, 0, tzinfo=timezone.utc)


def todos_los_indicadores():
    """Indicadores de las tarjetas, del proceso y de la tabla de comprobaciones."""
    o = mock.overview(AHORA)
    for tarjeta in o.cards:
        yield from tarjeta.indicators
    yield from mock.proceso("gnb", AHORA).indicators
    yield from mock.comprobaciones(AHORA).rows


def test_overview_tiene_las_cuatro_tarjetas_en_orden():
    o = mock.overview(AHORA)
    assert [c.id for c in o.cards] == ["gnb", "core", "ues", "host"]


def test_el_recuento_global_cuadra_con_los_subsistemas_evaluados():
    g = mock.overview(AHORA).global_status
    assert sum(g.counts.values()) == g.evaluated == g.total == 14
    assert g.counts == {Estado.ok: 11, Estado.warning: 2, Estado.nodata: 1}


def test_la_ram_del_gnb_es_87_y_coincide_en_todas_las_pantallas():
    o = mock.overview(AHORA)
    ram_tarjeta = next(i for i in o.cards[0].indicators if i.id == "ram")
    ram_tabla = next(f for f in mock.comprobaciones(AHORA).rows if f.id == "ram_gnb")
    assert ram_tarjeta.value == ram_tabla.value == 87
    assert ram_tarjeta.state == ram_tabla.state == Estado.warning
    assert (ram_tarjeta.thresholds.warn, ram_tarjeta.thresholds.crit) == (80, 90)
    assert o.global_status.headline == "RAM del gNB al 87 %"


def test_los_estados_con_umbrales_siguen_la_regla_provisional():
    """Regla provisional (se fijará en la Fase 3): >= crit crítico, >= warn aviso, si no ok."""
    comprobados = 0
    for i in todos_los_indicadores():
        if i.thresholds is None or not isinstance(i.value, (int, float)):
            continue
        if i.thresholds.crit is not None and i.value >= i.thresholds.crit:
            esperado = Estado.critical
        elif i.thresholds.warn is not None and i.value >= i.thresholds.warn:
            esperado = Estado.warning
        else:
            esperado = Estado.ok
        assert i.state == esperado, f"{i.id}: {i.value} con umbrales {i.thresholds}"
        comprobados += 1
    assert comprobados >= 4


def test_los_totales_de_la_tarjeta_salen_de_la_tabla_de_ues():
    o = mock.overview(AHORA)
    tabla = mock.ues(AHORA)
    tarjeta = next(c for c in o.cards if c.id == "ues")
    bitrate = next(i for i in tarjeta.indicators if i.id == "bitrate_bajada")
    bler = next(i for i in tarjeta.indicators if i.id == "bler_medio")
    en_celda = next(i for i in tarjeta.indicators if i.id == "ues_en_celda")
    assert bitrate.value == tabla.total_dl_mbps == 47.2
    assert tabla.total_ul_mbps == 7.1
    assert bler.value == round(sum(u.bler_pct for u in tabla.ues) / len(tabla.ues), 2)
    assert en_celda.value == len(tabla.ues) == 3


def test_el_ue_4603_esta_en_aviso_con_su_motivo():
    ue = next(u for u in mock.ues(AHORA).ues if u.rnti == "0x4603")
    assert ue.state == Estado.warning
    assert ue.reason == "SNR bajo"


def test_comprobaciones_incluyen_una_sonda_sin_datos():
    tabla = mock.comprobaciones(AHORA)
    assert tabla.probes == len(tabla.rows) == 6
    rru = next(f for f in tabla.rows if f.id == "rru")
    assert rru.state == Estado.nodata and rru.value is None


def test_proceso_gnb_tiene_los_datos_de_inspeccion():
    p = mock.proceso("gnb", AHORA)
    assert (p.pid, p.threads) == (1849, 24)
    assert p.policy == "SCHED_FIFO (prioridad 98)"
    assert {i.id for i in p.indicators} == {
        "mem_residente", "io_lectura", "io_escritura", "uptime", "reinicios"
    }


def test_los_indicadores_del_proceso_llevan_nota():
    notas = {i.id: i.note for i in mock.proceso("gnb", AHORA).indicators}
    assert notas["mem_residente"] == "87 % del heap asignado"
    assert notas["uptime"] == "0 reinicios fortuitos"
    assert notas["reinicios"] is None


def test_un_proceso_desconocido_lanza_keyerror():
    with pytest.raises(KeyError):
        mock.proceso("no-existe", AHORA)


def test_las_series_acaban_en_la_fecha_indicada():
    for tarjeta in mock.overview(AHORA).cards:
        assert tarjeta.trend is not None
        assert tarjeta.trend.points[-1].ts == AHORA
        marcas = [p.ts for p in tarjeta.trend.points]
        assert marcas == sorted(marcas)


def test_la_tendencia_de_ram_sube_14_puntos():
    tendencia = mock.overview(AHORA).cards[0].trend
    valores = [p.value for p in tendencia.points]
    assert valores[0] == 73 and valores[-1] == 87
    assert tendencia.summary == "+14 pp"


def test_todo_el_mock_viene_marcado_como_mock():
    assert all(i.source == "mock" for i in todos_los_indicadores())


def test_el_overview_sobrevive_a_ida_y_vuelta_por_json():
    o = mock.overview(AHORA)
    de_vuelta = Overview.model_validate(o.model_dump(mode="json"))
    assert de_vuelta == o
    assert all(isinstance(i, Indicador) for c in de_vuelta.cards for i in c.indicators)
