"""Rutas del módulo. main.py las monta bajo /api/<nombre-de-la-carpeta>.

El router no sabe de dónde vienen los datos: solo habla con `fuente`. Hoy es el mock;
cuando existan los recolectores reales se cambia esa línea y las rutas no se tocan.
"""

from fastapi import APIRouter, HTTPException

from .collectors import mock as fuente
from .schemas import Elemento, Listado

router = APIRouter()


@router.get("/listado", response_model=Listado)
def listado() -> Listado:
    """Todos los elementos con su estado."""
    return fuente.listado()


@router.get("/elementos/{elemento_id}", response_model=Elemento)
def elemento(elemento_id: str) -> Elemento:
    """Un elemento. Si no existe, responde 404 con un mensaje claro."""
    try:
        return fuente.elemento(elemento_id)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Elemento '{elemento_id}' no encontrado")
