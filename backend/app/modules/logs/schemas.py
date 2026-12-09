"""Contrato de la pestaña Logs (T25): logs en vivo del gNB, del UE y del portal, y sesiones guardadas."""

from datetime import datetime

from pydantic import BaseModel, Field

from ...core.estado import Estado


class FuenteLog(BaseModel):
    """Un log que se puede seguir en vivo."""

    id: str                         # gnb, ue, gnb_consola, ue_consola, portal
    nombre: str
    ruta: str | None = None         # None para el log del portal (vive en memoria)
    estado: Estado                  # ok: se puede leer; nodata: aún no existe; critical: sin permiso
    bytes: int | None = None
    modificado: datetime | None = None
    nota: str | None = None


class Fuentes(BaseModel):
    """Respuesta de GET /api/logs/fuentes."""

    source: str                     # mock o real
    fuentes: list[FuenteLog]


class LineaLog(BaseModel):
    texto: str
    nivel: str | None = None        # error, aviso, info, debug o None si la línea no lo dice


class Lineas(BaseModel):
    """Respuesta de GET /api/logs/vivo/{fuente}: las líneas nuevas desde `desde`."""

    fuente: str
    lineas: list[LineaLog]
    cursor: int                     # lo que hay que pasar como `desde` la próxima vez
    reiniciado: bool                # el cliente debe vaciar lo que tenía (primera lectura o el log se vació)
    aviso: str | None = None        # p. ej. «se han saltado líneas: el log crece muy deprisa»


class FicheroSesion(BaseModel):
    nombre: str
    bytes: int


class SesionGuardada(BaseModel):
    id: str                         # «2026-12-03_203612»: fecha y hora local en que terminó
    fin: datetime
    ficheros: list[FicheroSesion]
    problemas: int                  # líneas con errores o avisos en sus logs


class SesionesGuardadas(BaseModel):
    """Respuesta de GET /api/logs/sesiones."""

    carpeta: str
    existe: bool
    sesiones: list[SesionGuardada] = Field(default_factory=list)


class LineasFichero(BaseModel):
    """Respuesta de GET /api/logs/sesiones/{sesion}/{fichero}."""

    sesion: str
    fichero: str
    total: int                      # líneas que cumplen el filtro (se devuelven las últimas)
    lineas: list[str]
