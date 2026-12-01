"""Contrato de datos del módulo Salud: la forma de lo que devuelve la API."""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class Estado(str, Enum):
    ok = "ok"              # correcto
    warning = "warning"    # aviso
    serious = "serious"    # grave (fallo funcional, caída de enlace)
    critical = "critical"  # crítico
    nodata = "nodata"      # debería responder y no lo hace
    na = "na"              # no aplica en este laboratorio


class Umbrales(BaseModel):
    warn: float | None = None
    crit: float | None = None


class Metrica(BaseModel):
    value: float | str | None
    unit: str | None = None
    state: Estado
    thresholds: Umbrales | None = None
    ts: datetime
    source: str
