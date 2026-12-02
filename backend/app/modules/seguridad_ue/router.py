"""Módulo Seguridad UE. Rutas montadas bajo /api/seguridad_ue.

El router no sabe de dónde vienen los datos: solo habla con `fuente`. Hoy es el mock;
cuando exista la fuente real (tráfico por UE del gNB + registros de ue.log) se cambia esa
línea y las rutas no se tocan. El juicio (riesgo, estado, recomendación) lo hace reglas.py.
"""

import threading
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from . import reglas
from .collectors import mock as fuente
from .schemas import UE, EstadoModo, Modo, Panorama, Regla

router = APIRouter()

DESCRIPCION_MODO = {
    Modo.avisar: "Solo avisar: se señalan los UEs sospechosos, sin proponer acciones con efecto.",
    Modo.semiautomatico: "Semiautomático: las acciones de mitigación quedan en espera de la aprobación del operador.",
    Modo.automatico: "Automático: las acciones se aplicarían solas, visibles en el registro y reversibles.",
}

# Modo elegido por el operador. Vive en memoria: al reiniciar el servidor vuelve a semiautomático.
_modo = {"actual": Modo.semiautomatico}
_cerrojo = threading.Lock()


def modo_actual() -> Modo:
    with _cerrojo:
        return _modo["actual"]


def _estado_modo(modo: Modo) -> EstadoModo:
    return EstadoModo(modo=modo, descripcion=DESCRIPCION_MODO[modo])


@router.get("/panorama", response_model=Panorama)
def panorama() -> Panorama:
    """Todos los UEs evaluados, el resumen por clasificación y el modo de mitigación."""
    ahora = datetime.now(timezone.utc)
    return reglas.panorama(fuente.observaciones(ahora), modo_actual(), fuente.SOURCE, ahora)


@router.get("/ues/{ue_id}", response_model=UE)
def ue(ue_id: str) -> UE:
    """Un UE evaluado. Si no existe, responde 404 con un mensaje claro."""
    for obs in fuente.observaciones():
        if obs.id == ue_id:
            return reglas.evaluar(obs, modo_actual(), fuente.SOURCE)
    raise HTTPException(status_code=404, detail=f"UE '{ue_id}' no encontrado")


@router.get("/reglas", response_model=list[Regla])
def lista_reglas() -> list[Regla]:
    """Las reglas de detección y sus umbrales."""
    return reglas.REGLAS


@router.get("/modo", response_model=EstadoModo)
def ver_modo() -> EstadoModo:
    return _estado_modo(modo_actual())


@router.post("/modo", response_model=EstadoModo)
def cambiar_modo(modo: Modo) -> EstadoModo:
    """Cambia la política de mitigación: /modo?modo=avisar|semiautomatico|automatico.

    Solo cambia cómo se tramitan las recomendaciones; no ejecuta ninguna acción.
    """
    with _cerrojo:
        _modo["actual"] = modo
    return _estado_modo(modo)
