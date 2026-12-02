"""Contrato de datos del módulo: la forma de lo que devuelve la API.

Se escribe PRIMERO, antes de conectar nada real. Con el contrato fijado, el frontend
y el backend avanzan a la vez y el frontend puede usar datos de ejemplo.
"""

from datetime import datetime

from pydantic import BaseModel

from ...core.estado import Estado  # los seis estados comunes (ok, warning, serious, critical, nodata, na)


class Elemento(BaseModel):
    id: str
    nombre: str
    estado: Estado
    detalle: str | None = None  # opcional: puede no existir sin romper la respuesta


class Listado(BaseModel):
    ts: datetime
    elementos: list[Elemento]
