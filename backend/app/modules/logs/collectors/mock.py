"""Logs de ejemplo (NEMOTEL_SOURCE=mock): líneas con el formato real del gNB y de srsue, que van
apareciendo con el tiempo para que la pantalla se vea «en vivo» sin laboratorio. El log del portal
es siempre el de verdad."""

import time
from datetime import datetime, timedelta, timezone

SOURCE = "mock"
INICIO = time.time()

GNB = [
    ("GNB    ", "I", "Cell pci=1, bw=10 MHz, 1T1R, dl_arfcn=368500 (n3), dl_freq=1842.5 MHz, dl_ssb_arfcn=368410"),
    ("CU-CP  ", "I", "Connected to AMF. Supported PLMNs: 00101"),
    ("GNB    ", "I", "==== gNB started ==="),
    ("MAC    ", "I", "ue=0 rnti=0x4601: RACH detected, ta=0"),
    ("RRC    ", "I", "ue=0 c-rnti=0x4601: RRC Setup Complete"),
    ("NGAP   ", "I", "ue=0: InitialUEMessage sent"),
    ("SCHED  ", "D", "ue=0 rnti=0x4601: dl_mcs=27 ul_mcs=28 bsr=1250"),
    ("NGAP   ", "I", "ue=0: PDU Session Resource Setup Request received"),
    ("METRICS", "I", "ue=0 rnti=0x4601 dl_brate=1.2Mbps ul_brate=0.3Mbps"),
    ("MAC    ", "W", "ue=1 rnti=0x4603: Discarding PUSCH: CRC KO"),
    ("NGAP   ", "E", "ue=1: Registration Reject received from AMF (cause=illegal-UE)"),
]
UE = [
    ("RRC-NR ", "I", "Cell Selection - Completed"),
    ("NAS5G  ", "I", "Sending Registration Request"),
    ("RRC-NR ", "I", "Random Access Complete.     c-rnti=0x4601, ta=0"),
    ("RRC-NR ", "I", "RRC Connected"),
    ("NAS5G  ", "I", "Registration Accept received"),
    ("NAS5G  ", "I", "PDU Session Establishment successful. IP: 10.45.1.2"),
    ("PHY-NR ", "D", "PDSCH: rnti=0x4601, mcs=27, crc=OK, snr=31.8 dB"),
    ("MAC-NR ", "W", "BSR: buffer state report pending for 200 ms"),
]


def lineas(fuente: str, ahora: float | None = None) -> list[str]:
    """Las líneas «escritas» hasta ahora: una cada 2 s, en bucle, con la hora real (UTC)."""
    plantilla = GNB if fuente in ("gnb", "gnb_consola") else UE
    ahora = ahora or time.time()
    n = 40 + int((ahora - INICIO) / 2)
    base = datetime.now(timezone.utc) - timedelta(seconds=2 * n)
    salida = []
    for i in range(n):
        capa, nivel, texto = plantilla[i % len(plantilla)]
        ts = (base + timedelta(seconds=2 * i)).strftime("%Y-%m-%dT%H:%M:%S.%f")
        salida.append(f"{ts} [{capa}] [{nivel}] {texto}" if not fuente.endswith("_consola") else texto)
    return salida
