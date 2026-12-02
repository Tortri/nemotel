"""Módulo Salud. Rutas montadas bajo /api/salud.

De momento los datos salen de la fuente de ejemplo (`collectors.mock`). En la Fase 4
se sustituirá por los recolectores reales, que devolverán los mismos modelos.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ...core.config import get_settings
from .collectors import mock as fuente
from .schemas import Overview, Proceso, TablaComprobaciones, TablaUEs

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


@router.get("/overview", response_model=Overview)
def overview() -> Overview:
    """Aviso global y las cuatro tarjetas (gNB, Core, UEs y Host)."""
    return fuente.overview()


@router.get("/process/{nombre}", response_model=Proceso)
def process(nombre: str) -> Proceso:
    """Inspección de un proceso. Si no se conoce, responde 404."""
    try:
        return fuente.proceso(nombre)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Proceso '{nombre}' no encontrado")


@router.get("/ues", response_model=TablaUEs)
def ues() -> TablaUEs:
    """Tabla de UEs conectados con sus métricas de radio."""
    return fuente.ues()


@router.get("/comprobaciones", response_model=TablaComprobaciones)
def comprobaciones() -> TablaComprobaciones:
    """Tabla de comprobaciones de salud (sondas)."""
    return fuente.comprobaciones()
