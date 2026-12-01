"""Módulo Salud. De momento solo expone /meta; el resto llega por fases."""

from fastapi import APIRouter
from pydantic import BaseModel

from ...core.config import get_settings

router = APIRouter()


class Meta(BaseModel):
    node_name: str
    plmn: str
    gnbs: list[str]
    telemetry_interval_ms: int


@router.get("/meta", response_model=Meta)
def meta() -> Meta:
    s = get_settings()
    return Meta(
        node_name=s.node_name,
        plmn=s.plmn,
        gnbs=s.gnbs,
        telemetry_interval_ms=s.telemetry_interval_ms,
    )
