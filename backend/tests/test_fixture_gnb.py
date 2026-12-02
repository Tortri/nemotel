"""La muestra real de métricas del gNB (capturada del WebSocket ws://172.19.1.1:8001 el 2026-12-02)
documenta la forma de los datos con los que trabajará el recolector de la Fase 4. Si alguien la
sustituye por otra captura, estas pruebas avisan de lo que ha cambiado."""

import json
from pathlib import Path

MUESTRA = Path(__file__).parent / "fixtures" / "gnb_ws_muestra.json"


def mensajes():
    return json.loads(MUESTRA.read_text(encoding="utf-8"))


def test_la_muestra_trae_los_mensajes_du_y_cells():
    claves = [set(m.keys()) for m in mensajes()]
    assert {"du", "timestamp"} in claves
    assert {"cells", "timestamp"} in claves


def test_los_ue_de_la_muestra_traen_lo_que_necesita_la_tabla_de_ues():
    cells = next(m for m in mensajes() if "cells" in m)["cells"]
    ue = cells[0]["ue_list"][0]
    # Todo lo que pinta la tabla de UEs, salvo el IMSI, sale de aquí
    for campo in ("rnti", "cqi", "dl_brate", "ul_brate", "dl_mcs", "ul_mcs",
                  "dl_nof_ok", "dl_nof_nok", "ul_nof_ok", "ul_nof_nok", "pucch_snr_db"):
        assert campo in ue, campo


def test_el_rnti_viene_en_decimal_y_equivale_al_del_diseno():
    ue = next(m for m in mensajes() if "cells" in m)["cells"][0]["ue_list"][0]
    assert ue["rnti"] == 17921
    assert f"0x{ue['rnti']:x}" == "0x4601"


def test_el_gnb_no_informa_del_imsi():
    ue = next(m for m in mensajes() if "cells" in m)["cells"][0]["ue_list"][0]
    assert not any("imsi" in campo.lower() for campo in ue)


def test_un_ue_sin_medida_de_snr_llega_con_el_valor_centinela():
    # Con el UE en reposo el gNB envía -99.9 en lugar de un SNR real: no es un dato, hay que tratarlo como «sin datos»
    ue = next(m for m in mensajes() if "cells" in m)["cells"][0]["ue_list"][0]
    assert round(ue["pucch_snr_db"], 1) == -99.9
