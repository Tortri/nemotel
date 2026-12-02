"""Fuente de datos de ejemplo.

Sirve para desarrollar el frontend sin el laboratorio. Más adelante, junto a este fichero
irán los recolectores reales, que devolverán los mismos modelos de schemas.py.

Todas las funciones aceptan `ahora` para poder fijar la fecha en las pruebas.
"""

from datetime import datetime, timezone

from ....core.estado import Estado
from ..schemas import Elemento, Listado

_ELEMENTOS = [
    Elemento(id="a", nombre="Elemento A", estado=Estado.ok),
    Elemento(id="b", nombre="Elemento B", estado=Estado.warning, detalle="Un motivo de ejemplo"),
    Elemento(id="c", nombre="Elemento C", estado=Estado.nodata),
]


def listado(ahora: datetime | None = None) -> Listado:
    return Listado(ts=ahora or datetime.now(timezone.utc), elementos=list(_ELEMENTOS))


def elemento(elemento_id: str) -> Elemento:
    for e in _ELEMENTOS:
        if e.id == elemento_id:
            return e
    raise KeyError(elemento_id)
