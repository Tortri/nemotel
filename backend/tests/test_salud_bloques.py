from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.modules.salud.schemas import (
    Comprobacion,
    Estado,
    Indicador,
    Overview,
    Proceso,
    Punto,
    ResumenGlobal,
    Serie,
    TablaComprobaciones,
    TablaUEs,
    Tarjeta,
    UEConectado,
)

AHORA = datetime(2026, 12, 2, 10, 0, 0, tzinfo=timezone.utc)


def ind(id, label, value, unit=None, state=Estado.ok):
    return Indicador(
        id=id, label=label, value=value, unit=unit, state=state, ts=AHORA, source="demo"
    )


def overview_de_ejemplo() -> Overview:
    puntos = [Punto(ts=AHORA, value=v) for v in (70.0, 80.0, 91.0)]
    return Overview(
        ts=AHORA,
        global_status=ResumenGlobal(
            state=Estado.warning,
            headline="RAM del gNB al 91 %",
            detail="Umbral de protección rebasado en gnb0",
            evaluated=14,
            total=14,
            counts={Estado.ok: 12, Estado.warning: 1, Estado.nodata: 1},
        ),
        cards=[
            Tarjeta(
                id="gnb",
                title="gNB (gnb0)",
                subtitle="OCUDU",
                state=Estado.warning,
                indicators=[
                    ind("ram", "RAM residente", 91, "%", Estado.warning),
                    ind("cpu", "CPU carga", 64, "%"),
                    ind("disk", "Disco /var", 42, "%"),
                ],
                trend=Serie(title="Tendencia RAM (15 min)", summary="+14 grad.", points=puntos),
            ),
            Tarjeta(id="core", title="Core Open5GS", state=Estado.ok, indicators=[]),
            Tarjeta(id="ues", title="Dispositivos UE", state=Estado.ok, indicators=[]),
            Tarjeta(id="host", title="Servidor host", state=Estado.ok, indicators=[]),
        ],
    )


def test_overview_se_serializa_con_cuatro_tarjetas():
    datos = overview_de_ejemplo().model_dump(mode="json")
    assert [c["id"] for c in datos["cards"]] == ["gnb", "core", "ues", "host"]
    assert datos["cards"][0]["indicators"][0]["state"] == "warning"
    assert len(datos["cards"][0]["trend"]["points"]) == 3


def test_el_recuento_global_usa_los_estados_como_texto():
    datos = overview_de_ejemplo().model_dump(mode="json")
    assert datos["global_status"]["counts"] == {"ok": 12, "warning": 1, "nodata": 1}


def test_tarjeta_con_id_desconocido_se_rechaza():
    with pytest.raises(ValidationError):
        Tarjeta(id="router", title="x", state=Estado.ok, indicators=[])


def test_indicador_exige_etiqueta():
    with pytest.raises(ValidationError) as error:
        Indicador(id="ram", value=1, state=Estado.ok, ts=AHORA, source="x")
    assert "label" in str(error.value)


def test_punto_sin_valor_se_rechaza():
    with pytest.raises(ValidationError):
        Serie(title="x", points=[{"ts": AHORA}])


def test_proceso_admite_datos_que_no_se_pueden_leer():
    p = Proceso(name="gnb", indicators=[ind("mem", "Memoria residente", 7.24, "GB")])
    assert p.pid is None and p.threads is None and p.policy is None


def test_comprobaciones_con_sonda_no_aplicable_y_sin_datos():
    tabla = TablaComprobaciones(
        probes=2,
        rows=[
            Comprobacion(
                id="gps", label="Sincronización GPS/1PPS", value="No aplica",
                state=Estado.na, ts=AHORA, source="config",
            ),
            Comprobacion(
                id="rru", label="Métrica externa RRU", value=None, state=Estado.nodata,
                ts=AHORA, source="rru", detail="Timeout 15 s",
            ),
        ],
        note="La sonda RRU ha agotado el tiempo de espera.",
    )
    datos = tabla.model_dump(mode="json")
    assert [f["state"] for f in datos["rows"]] == ["na", "nodata"]
    assert datos["rows"][1]["detail"] == "Timeout 15 s"


def test_tabla_de_ues_admite_un_ue_sin_imsi():
    ue = UEConectado(
        ue_id=1, rnti="0x4601", snr_db=26.4, bler_pct=0.0, mcs=26,
        dl_mbps=28.9, ul_mbps=4.2, state=Estado.ok,
    )
    tabla = TablaUEs(band="n78", ues=[ue], total_dl_mbps=28.9, total_ul_mbps=4.2)
    assert tabla.ues[0].imsi is None
    assert tabla.model_dump(mode="json")["ues"][0]["rnti"] == "0x4601"


def test_ue_con_snr_bajo_lleva_su_motivo():
    ue = UEConectado(
        ue_id=3, rnti="0x4603", imsi="001010000000003", snr_db=12.0, bler_pct=1.8,
        mcs=11, dl_mbps=4.2, ul_mbps=0.8, state=Estado.warning, reason="SNR bajo",
    )
    assert ue.state is Estado.warning
    assert ue.reason == "SNR bajo"


def test_el_indicador_admite_una_nota_opcional():
    sin_nota = ind("cpu", "CPU", 10, "%")
    con_nota = Indicador(
        id="io", label="E/S", value=1, state=Estado.ok, ts=AHORA, source="x", note="Sin pérdida IQ"
    )
    assert sin_nota.note is None
    assert con_nota.model_dump(mode="json")["note"] == "Sin pérdida IQ"
