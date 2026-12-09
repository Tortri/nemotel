"""Sesiones guardadas al detener el laboratorio (lab.sh stop o «Detener todo» en Seguridad UE).
Solo lectura. Viene de la pestaña Seguridad UE, que sigue pasando sus registros al historial.

    <Logs>/old/2026-12-03_203612/      fecha y hora local en que terminó la sesión
        ue.log.gz  gnb.log.gz  ue_consola.log.gz  gnb_consola.log.gz  ue_zmq.conf  gnb_zmq.yaml
"""

import gzip
import re
from datetime import datetime
from pathlib import Path

from .lector import PROBLEMA, nivel

SESION = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{6}$")
NOMBRE = re.compile(r"^[A-Za-z0-9_.-]+$")
MAX_BYTES = 50_000_000  # como mucho se leen 50 MB (ya descomprimidos) de cada fichero


def leer(ruta: Path) -> list[str]:
    """Líneas de un fichero, comprimido (.gz) o no."""
    try:
        abrir = gzip.open if ruta.suffix == ".gz" else open
        with abrir(ruta, "rb") as f:
            return f.read(MAX_BYTES).decode("utf-8", "replace").splitlines()
    except (OSError, EOFError):
        return []


def es_problema(linea: str) -> bool:
    return nivel(linea) in ("error", "aviso") or bool(PROBLEMA.search(linea))


def fin_de_sesion(nombre: str) -> datetime:
    """«2026-12-03_203612» (hora local del equipo) → fecha con zona."""
    return datetime.strptime(nombre, "%Y-%m-%d_%H%M%S").astimezone()


class Sesiones:
    def __init__(self, carpeta: Path):
        self.carpeta = Path(carpeta)
        self._cache: dict[tuple, int] = {}

    def _sesion(self, sesion: str) -> Path | None:
        if not SESION.match(sesion):
            return None
        ruta = self.carpeta / sesion
        return ruta if ruta.is_dir() else None

    def ids(self) -> list[str]:
        """Las sesiones guardadas, de la más reciente a la más antigua."""
        try:
            return sorted((d.name for d in self.carpeta.iterdir() if d.is_dir() and SESION.match(d.name)), reverse=True)
        except OSError:
            return []

    def ficheros(self, sesion: str) -> list[tuple[str, int]]:
        carpeta = self._sesion(sesion)
        if carpeta is None:
            return []
        return sorted((f.name, f.stat().st_size) for f in carpeta.iterdir() if f.is_file() and NOMBRE.match(f.name))

    def problemas(self, sesion: str) -> int:
        """Líneas con errores o avisos en los logs de la sesión (se recuerda mientras no cambien)."""
        total = 0
        for nombre, tam in self.ficheros(sesion):
            if ".log" not in nombre:
                continue
            clave = (sesion, nombre, tam)
            if clave not in self._cache:
                self._cache[clave] = sum(1 for l in leer(self.carpeta / sesion / nombre) if es_problema(l))
            total += self._cache[clave]
        return total

    def lineas(
        self, sesion: str, nombre: str, buscar: str = "", solo_problemas: bool = False, limite: int = 500
    ) -> tuple[list[str], int] | None:
        """Las últimas `limite` líneas del fichero que cumplen el filtro, y cuántas lo cumplen.
        None si la sesión o el fichero no existen (o el nombre no es válido)."""
        carpeta = self._sesion(sesion)
        if carpeta is None or not NOMBRE.match(nombre):
            return None
        ruta = carpeta / nombre
        if not ruta.is_file() or ruta.resolve().parent != carpeta.resolve():
            return None
        buscar = buscar.strip().lower()
        coinciden = [
            linea
            for linea in leer(ruta)
            if (not solo_problemas or es_problema(linea)) and (not buscar or buscar in linea.lower())
        ]
        return coinciden[-limite:], len(coinciden)
