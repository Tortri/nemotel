"""Sesiones guardadas por lab.sh, para analizarlas desde la pantalla. Solo lectura.

Al parar el laboratorio, `lab.sh stop` guarda cada sesión en una carpeta con la fecha y hora en
que terminó (hora local del equipo):

    ~/ARM/Logs/old/2026-12-03_203612/
        ue.log.gz            log de srsue (de aquí salen los intentos de registro)
        gnb.log.gz           log del gNB, si su configuración lo escribe en un fichero
        ue_consola.log.gz    lo que srsue y el gNB sacaron por pantalla
        gnb_consola.log.gz
        ue_zmq.conf          copia de la configuración usada en la sesión
        gnb_zmq.yaml

Así el historial no pierde registros aunque NEMOTEL no estuviera abierto durante la sesión:
los intentos de cada ue.log guardado se pasan al historial (sin duplicar los que ya estaban).
"""

import gzip
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .collectors import registros_ue

SESION = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{6}$")
NOMBRE = re.compile(r"^[A-Za-z0-9_.-]+$")
# Líneas que merece la pena mirar primero: errores y avisos de srsRAN ([E], [W]) y fallos típicos
PROBLEMA = re.compile(r"\[[EW]\]|error|fail|reject|could not|timeout|unable", re.IGNORECASE)
MAX_BYTES = 50_000_000  # como mucho se leen 50 MB (ya descomprimidos) de cada fichero


def leer(ruta: Path) -> list[str]:
    """Líneas de un fichero, comprimido (.gz) o no."""
    try:
        abrir = gzip.open if ruta.suffix == ".gz" else open
        with abrir(ruta, "rb") as f:
            return f.read(MAX_BYTES).decode("utf-8", "replace").splitlines()
    except (OSError, EOFError):
        return []


def fin_de_sesion(nombre: str) -> datetime:
    """«2026-12-03_203612» (hora local del equipo) → fecha con zona."""
    return datetime.strptime(nombre, "%Y-%m-%d_%H%M%S").astimezone()


@dataclass
class Resumen:
    intentos: list
    problemas: int


class Archivo:
    def __init__(self, carpeta: Path):
        self.carpeta = Path(carpeta)
        self._cache: dict[str, tuple[tuple, Resumen]] = {}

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
        return sorted(
            (f.name, f.stat().st_size) for f in carpeta.iterdir() if f.is_file() and NOMBRE.match(f.name)
        )

    def _log_ue(self, sesion: str) -> Path | None:
        carpeta = self._sesion(sesion)
        if carpeta is None:
            return None
        for nombre in ("ue.log.gz", "ue.log"):
            if (carpeta / nombre).is_file():
                return carpeta / nombre
        return None

    def resumen(self, sesion: str) -> Resumen:
        """Intentos de registro y número de líneas problemáticas del ue.log de la sesión
        (se guarda en memoria mientras el fichero no cambie)."""
        ruta = self._log_ue(sesion)
        if ruta is None:
            return Resumen(intentos=[], problemas=0)
        estado = ruta.stat()
        clave = (estado.st_mtime, estado.st_size)
        guardado = self._cache.get(sesion)
        if guardado and guardado[0] == clave:
            return guardado[1]
        lineas = leer(ruta)
        # El final de la sesión es la última marca de tiempo del log: un intento abierto más de
        # 2 minutos antes de esa marca cuenta como «sin respuesta», como en directo
        marcas = [marca for marca, _mensaje in registros_ue._mensajes(lineas)]
        intentos = registros_ue.intentos(lineas, marcas[-1]) if marcas else []
        resumen = Resumen(intentos=intentos, problemas=sum(1 for l in lineas if PROBLEMA.search(l)))
        self._cache[sesion] = (clave, resumen)
        return resumen

    def imsi(self, sesion: str) -> str | None:
        carpeta = self._sesion(sesion)
        return registros_ue.imsi_de_config(carpeta / "ue_zmq.conf") if carpeta else None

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
            if (not solo_problemas or PROBLEMA.search(linea)) and (not buscar or buscar in linea.lower())
        ]
        return coinciden[-limite:], len(coinciden)
