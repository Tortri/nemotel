"""Módulo Salud. Rutas montadas bajo /api/salud.

Los datos salen de una de dos fuentes, según NEMOTEL_SOURCE:
  - «mock» (por defecto): datos de ejemplo, para desarrollar sin laboratorio.
  - «real»: Prometheus, el WebSocket del gNB y el core del laboratorio.
Las dos devuelven los mismos modelos, así que las rutas no cambian.
"""

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException

from ...core.config import get_settings
from .collectors import mock, real
from .schemas import Meta, Overview, Proceso, Snapshot, TablaComprobaciones, TablaUEs

router = APIRouter()

# Ventana de tiempo de las tendencias. «live» enseña los últimos 15 minutos.
Ventana = Literal["live", "15m", "1h", "24h"]


def _fuente():
    return real if get_settings().source == "real" else mock


def _meta() -> Meta:
    s = get_settings()
    return Meta(
        lab_name=s.lab_name,
        node_name=s.node_name,
        plmn=s.plmn,
        gnbs=s.gnbs,
        telemetry_interval_ms=s.telemetry_interval_ms,
        version=s.version,
    )


@router.get("/meta", response_model=Meta)
def meta() -> Meta:
    return _meta()


@router.get("/overview", response_model=Overview)
def overview(ventana: Ventana = "15m") -> Overview:
    """Aviso global y las cuatro tarjetas (gNB, Core, UEs y Host)."""
    return _fuente().overview(ventana=ventana)


@router.get("/process/{nombre}", response_model=Proceso)
def process(nombre: str) -> Proceso:
    """Inspección de un proceso. Si no se conoce, responde 404."""
    try:
        return _fuente().proceso(nombre)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Proceso '{nombre}' no encontrado")


@router.get("/ues", response_model=TablaUEs)
def ues() -> TablaUEs:
    """Tabla de UEs conectados con sus métricas de radio."""
    return _fuente().ues()


@router.get("/comprobaciones", response_model=TablaComprobaciones)
def comprobaciones() -> TablaComprobaciones:
    """Tabla de comprobaciones de salud (sondas)."""
    return _fuente().comprobaciones()


@router.get("/snapshot", response_model=Snapshot)
def snapshot(ventana: Ventana = "15m") -> Snapshot:
    """Todo lo que pinta la pantalla en una sola petición, y desde una sola lectura de las fuentes.

    Si falla un bloque que no es el aviso global, llega vacío y su motivo en `errors`.
    """
    ajustes = get_settings()
    fuente = _fuente()
    errores: dict[str, str] = {}

    def seguro(nombre: str, obtener):
        try:
            return obtener()
        except Exception as error:  # un bloque que falla no tumba la pantalla entera
            errores[nombre] = str(error) or type(error).__name__
            return None

    return Snapshot(
        ts=datetime.now(timezone.utc),
        source=ajustes.source,
        meta=_meta(),
        overview=fuente.overview(ventana=ventana),
        ues=seguro("ues", fuente.ues),
        comprobaciones=seguro("comprobaciones", fuente.comprobaciones),
        proceso=seguro("proceso", lambda: fuente.proceso(ajustes.gnb_process)),
        errors=errores,
    )


@router.post("/sync")
def sync() -> dict:
    """«Forzar sincronización»: descarta lo guardado para que la próxima lectura sea nueva."""
    ajustes = get_settings()
    if ajustes.source == "real":
        real.forzar()
    return {"ok": True, "ts": datetime.now(timezone.utc).isoformat(), "source": ajustes.source}
