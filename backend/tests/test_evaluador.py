import textwrap

import pytest

from app.core.estado import Estado
from app.modules.salud.evaluador import ORDEN, evaluar, peor, recuento
from app.modules.salud.umbrales import (
    ErrorUmbrales,
    Limites,
    cargar_umbrales,
    umbrales_por_defecto,
)

ALTO = Limites(warn=80, crit=90)
BAJO = Limites(warn=15, crit=8, sentido="bajo")


# --- evaluar: sentido «alto» (peor cuanto mayor) ---

@pytest.mark.parametrize(
    "valor, esperado",
    [
        (0, Estado.ok),
        (79.9, Estado.ok),
        (80, Estado.warning),   # el límite cuenta: >=
        (87, Estado.warning),
        (89.9, Estado.warning),
        (90, Estado.critical),  # el límite cuenta: >=
        (100, Estado.critical),
        (150, Estado.critical),
    ],
)
def test_sentido_alto(valor, esperado):
    assert evaluar(valor, ALTO) is esperado


# --- evaluar: sentido «bajo» (peor cuanto menor) ---

@pytest.mark.parametrize(
    "valor, esperado",
    [
        (40, Estado.ok),
        (15.1, Estado.ok),
        (15, Estado.warning),   # el límite cuenta: <=
        (10, Estado.warning),
        (8.1, Estado.warning),
        (8, Estado.critical),   # el límite cuenta: <=
        (0, Estado.critical),
        (-5, Estado.critical),
    ],
)
def test_sentido_bajo(valor, esperado):
    assert evaluar(valor, BAJO) is esperado


# --- evaluar: casos límite ---

def test_sin_valor_es_sin_datos_nunca_correcto():
    assert evaluar(None, ALTO) is Estado.nodata
    assert evaluar(None, None) is Estado.nodata


def test_sin_limites_y_con_valor_es_correcto():
    assert evaluar(123, None) is Estado.ok


def test_solo_aviso_sin_critico():
    assert evaluar(95, Limites(warn=80)) is Estado.warning
    assert evaluar(50, Limites(warn=80)) is Estado.ok


def test_solo_critico_sin_aviso():
    assert evaluar(95, Limites(crit=90)) is Estado.critical
    assert evaluar(85, Limites(crit=90)) is Estado.ok


def test_el_valor_cero_cuenta_como_dato():
    # 0 no es «sin datos»: un valor 0 con sentido bajo es crítico
    assert evaluar(0, BAJO) is Estado.critical


# --- peor y recuento ---

def test_el_orden_de_gravedad_coloca_sin_datos_por_encima_de_correcto():
    assert ORDEN[Estado.na] < ORDEN[Estado.ok] < ORDEN[Estado.nodata] < ORDEN[Estado.warning]
    assert ORDEN[Estado.warning] < ORDEN[Estado.serious] < ORDEN[Estado.critical]


def test_peor_devuelve_el_mas_grave():
    assert peor([Estado.ok, Estado.warning, Estado.ok]) is Estado.warning
    assert peor([Estado.ok, Estado.critical, Estado.warning]) is Estado.critical
    assert peor([Estado.warning, Estado.serious]) is Estado.serious


def test_un_sistema_sin_datos_no_se_presenta_como_correcto():
    assert peor([Estado.ok, Estado.nodata, Estado.ok]) is Estado.nodata


def test_un_aviso_pesa_mas_que_la_falta_de_datos():
    assert peor([Estado.nodata, Estado.warning]) is Estado.warning


def test_no_aplica_no_cuenta_para_el_peor():
    assert peor([Estado.na, Estado.ok]) is Estado.ok
    assert peor([Estado.na, Estado.na]) is Estado.na


def test_peor_de_un_conjunto_vacio_es_sin_datos():
    assert peor([]) is Estado.nodata


def test_recuento_ignora_no_aplica_y_los_ceros():
    estados = [Estado.ok, Estado.ok, Estado.warning, Estado.na, Estado.nodata, Estado.na]
    assert recuento(estados) == {Estado.ok: 2, Estado.nodata: 1, Estado.warning: 1}


def test_recuento_de_un_generador():
    assert recuento(e for e in [Estado.critical, Estado.critical]) == {Estado.critical: 2}


# --- carga del fichero de umbrales ---

def _yaml(tmp_path, texto):
    ruta = tmp_path / "umbrales.yaml"
    ruta.write_text(textwrap.dedent(texto), encoding="utf-8")
    return ruta


def test_el_fichero_por_defecto_es_valido_y_trae_lo_que_usa_la_pantalla():
    cfg = umbrales_por_defecto()
    for clave in ("gnb.ram_pct", "gnb.cpu_pct", "core.ram_pct", "host.cpu_pct", "host.ram_pct",
                  "host.disco_pct", "ue.snr_db", "ue.bler_pct"):
        assert cfg.limite(clave) is not None, clave
    assert cfg.limite("gnb.ram_pct") == Limites(warn=80, crit=90, sentido="alto")
    assert cfg.limite("ue.snr_db").sentido == "bajo"


def test_las_sondas_que_no_existen_en_el_laboratorio_estan_marcadas():
    cfg = umbrales_por_defecto()
    for nombre in ("gps_1pps", "rru", "n3_upf"):
        assert cfg.sonda(nombre).aplica is False
        assert cfg.sonda(nombre).motivo
    assert cfg.sonda("una_sonda_nueva").aplica is True  # lo que no se menciona aplica


def test_los_umbrales_del_fichero_son_coherentes_con_su_sentido():
    for clave, lim in umbrales_por_defecto().limites.items():
        if lim.warn is not None and lim.crit is not None:
            if lim.sentido == "alto":
                assert lim.warn <= lim.crit, clave
            else:
                assert lim.warn >= lim.crit, clave


def test_un_limite_con_el_aviso_por_encima_del_critico_se_rechaza(tmp_path):
    ruta = _yaml(tmp_path, """
        gnb:
          ram_pct: {warn: 95, crit: 90}
    """)
    with pytest.raises(ErrorUmbrales) as error:
        cargar_umbrales(ruta)
    assert "gnb.ram_pct" in str(error.value)


def test_un_limite_bajo_con_el_aviso_por_debajo_del_critico_se_rechaza(tmp_path):
    ruta = _yaml(tmp_path, """
        ue:
          snr_db: {warn: 5, crit: 8, sentido: bajo}
    """)
    with pytest.raises(ErrorUmbrales):
        cargar_umbrales(ruta)


def test_un_valor_que_no_es_numero_se_rechaza_con_su_clave(tmp_path):
    ruta = _yaml(tmp_path, """
        host:
          cpu_pct: {warn: "alto", crit: 95}
    """)
    with pytest.raises(ErrorUmbrales) as error:
        cargar_umbrales(ruta)
    assert "host.cpu_pct.warn" in str(error.value)


def test_un_sentido_desconocido_se_rechaza(tmp_path):
    ruta = _yaml(tmp_path, """
        host:
          cpu_pct: {warn: 80, sentido: arriba}
    """)
    with pytest.raises(ErrorUmbrales):
        cargar_umbrales(ruta)


def test_un_limite_sin_aviso_ni_critico_se_rechaza(tmp_path):
    ruta = _yaml(tmp_path, """
        host:
          cpu_pct: {sentido: alto}
    """)
    with pytest.raises(ErrorUmbrales):
        cargar_umbrales(ruta)


def test_un_yaml_roto_da_un_error_claro(tmp_path):
    ruta = _yaml(tmp_path, "gnb: [esto no cierra")
    with pytest.raises(ErrorUmbrales) as error:
        cargar_umbrales(ruta)
    assert "YAML" in str(error.value)


def test_se_puede_dejar_solo_el_critico(tmp_path):
    ruta = _yaml(tmp_path, """
        host:
          temp_c: {crit: 85}
    """)
    lim = cargar_umbrales(ruta).limite("host.temp_c")
    assert lim.warn is None and lim.crit == 85
    assert evaluar(90, lim) is Estado.critical


def test_los_limites_se_convierten_al_formato_de_la_api():
    schema = Limites(warn=80, crit=90).a_schema()
    assert (schema.warn, schema.crit) == (80.0, 90.0)
