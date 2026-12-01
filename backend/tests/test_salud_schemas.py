from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.modules.salud.schemas import Estado, Metrica, Umbrales

AHORA = datetime(2026, 12, 2, 10, 0, 0, tzinfo=timezone.utc)


def test_estados_son_exactamente_los_seis_del_diseno():
    assert {e.value for e in Estado} == {
        "ok", "warning", "serious", "critical", "nodata", "na"
    }


def test_metrica_valida_se_serializa_a_json():
    m = Metrica(
        value=91,
        unit="%",
        state=Estado.warning,
        thresholds=Umbrales(warn=80, crit=90),
        ts=AHORA,
        source="demo",
    )
    datos = m.model_dump(mode="json")
    assert datos["state"] == "warning"
    assert datos["value"] == 91
    assert datos["thresholds"] == {"warn": 80, "crit": 90}
    assert datos["ts"].startswith("2026-12-02T10:00:00")


def test_estado_inventado_se_rechaza():
    with pytest.raises(ValidationError) as error:
        Metrica(value=1, state="raro", ts=AHORA, source="x")
    assert "state" in str(error.value)


def test_el_estado_se_acepta_como_texto_valido():
    m = Metrica(value=1, state="critical", ts=AHORA, source="x")
    assert m.state is Estado.critical


@pytest.mark.parametrize("valor", [26.4, "Señal fijada (Lock)", None])
def test_el_valor_admite_numero_texto_o_nada(valor):
    m = Metrica(value=valor, state=Estado.ok, ts=AHORA, source="x")
    assert m.value == valor


def test_umbrales_son_opcionales():
    m = Metrica(value=1, state=Estado.ok, ts=AHORA, source="x")
    assert m.thresholds is None
    assert m.unit is None
