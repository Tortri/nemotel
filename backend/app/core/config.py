"""Configuración común. Cada valor se puede cambiar con una variable de entorno NEMOTEL_*."""

import os
from dataclasses import dataclass, field

APP_VERSION = "0.1.0"


def _lista(valor: str) -> list[str]:
    return [x.strip() for x in valor.split(",") if x.strip()]


@dataclass(frozen=True)
class Settings:
    lab_name: str = field(default_factory=lambda: os.getenv("NEMOTEL_LAB_NAME", "ARM-LAB"))
    node_name: str = field(default_factory=lambda: os.getenv("NEMOTEL_NODE_NAME", "lab-arm-edge01"))
    plmn: str = field(default_factory=lambda: os.getenv("NEMOTEL_PLMN", "00101"))
    gnbs: list[str] = field(default_factory=lambda: _lista(os.getenv("NEMOTEL_GNBS", "gnb0")))
    telemetry_interval_ms: int = field(
        default_factory=lambda: int(os.getenv("NEMOTEL_TELEMETRY_INTERVAL_MS", "1000"))
    )
    version: str = APP_VERSION

    # --- Origen de los datos del módulo Salud ---
    # «mock»: datos de ejemplo (no necesita laboratorio). «real»: Prometheus, WebSocket del gNB y core.
    source: str = field(default_factory=lambda: os.getenv("NEMOTEL_SOURCE", "mock"))
    prometheus_url: str = field(
        default_factory=lambda: os.getenv("NEMOTEL_PROMETHEUS_URL", "http://127.0.0.1:9091")
    )
    gnb_ws_url: str = field(default_factory=lambda: os.getenv("NEMOTEL_GNB_WS_URL", "ws://172.19.1.1:8001"))
    gnb_process: str = field(default_factory=lambda: os.getenv("NEMOTEL_GNB_PROCESS", "gnb"))
    # Segundos sin mensajes del gNB a partir de los cuales sus datos se consideran «sin datos»
    gnb_stale_s: float = field(default_factory=lambda: float(os.getenv("NEMOTEL_GNB_STALE_S", "5")))
    core_container: str = field(default_factory=lambda: os.getenv("NEMOTEL_CORE_CONTAINER", "open5gs_5gc"))
    core_version: str = field(default_factory=lambda: os.getenv("NEMOTEL_CORE_VERSION", "v2.7.6"))
    band: str = field(default_factory=lambda: os.getenv("NEMOTEL_BAND", "n3"))

    def __post_init__(self) -> None:
        if self.source not in ("mock", "real"):
            raise ValueError(f"NEMOTEL_SOURCE debe ser «mock» o «real», no {self.source!r}")


def get_settings() -> Settings:
    return Settings()
