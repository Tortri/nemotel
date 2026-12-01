"""Configuración común. Cada valor se puede cambiar con una variable de entorno NEMOTEL_*."""

import os
from dataclasses import dataclass, field


def _lista(valor: str) -> list[str]:
    return [x.strip() for x in valor.split(",") if x.strip()]


@dataclass(frozen=True)
class Settings:
    node_name: str = field(default_factory=lambda: os.getenv("NEMOTEL_NODE_NAME", "lab-arm-edge01"))
    plmn: str = field(default_factory=lambda: os.getenv("NEMOTEL_PLMN", "00101"))
    gnbs: list[str] = field(default_factory=lambda: _lista(os.getenv("NEMOTEL_GNBS", "gnb0")))
    telemetry_interval_ms: int = field(
        default_factory=lambda: int(os.getenv("NEMOTEL_TELEMETRY_INTERVAL_MS", "1000"))
    )


def get_settings() -> Settings:
    return Settings()
