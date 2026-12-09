"""Lectura del final de un log que crece (el del gNB crece 15-20 MB por minuto): nunca se lee entero.

La primera vez se leen las últimas líneas; después, solo lo que se ha añadido desde la última
posición (el cursor, en bytes). Si el fichero encoge (srsue lo sobrescribe al arrancar o lab.sh
vacía la consola), se vuelve a empezar por el final. Una línea a medio escribir se deja para la
siguiente lectura.
"""

import re
from dataclasses import dataclass
from pathlib import Path

COLA_BYTES = 512 * 1024      # la primera lectura: como mucho los últimos 512 kB
MAX_BYTES = 1024 * 1024      # cada lectura posterior: como mucho 1 MB (si hay más, se salta al final)

# srsRAN y OCUDU marcan el nivel así: «[E]», «[W]», «[I]», «[D]»
NIVEL = re.compile(r"\[([EWID])\]")
NIVELES = {"E": "error", "W": "aviso", "I": "info", "D": "debug"}
# Sin marca de nivel (las consolas), estas palabras delatan un problema
PROBLEMA = re.compile(r"\berror\b|\bfail|reject|could not|unable|timeout|\bkilled\b", re.IGNORECASE)


def nivel(linea: str) -> str | None:
    m = NIVEL.search(linea)
    if m:
        return NIVELES[m.group(1)]
    return "aviso" if PROBLEMA.search(linea) else None


@dataclass
class Lectura:
    lineas: list[str]
    cursor: int          # dónde seguir la próxima vez
    reiniciado: bool     # el fichero encogió o es la primera lectura: el cliente debe vaciar lo que tenía
    saltado: bool        # había más de MAX_BYTES nuevos: se ha saltado al final


def leer(ruta: Path, desde: int | None = None, limite: int = 500) -> Lectura:
    """Las líneas nuevas desde `desde` (o las últimas `limite` si `desde` es None). Lanza OSError
    si el fichero no existe o no se puede leer."""
    tam = ruta.stat().st_size
    reiniciado = desde is None or desde > tam
    if reiniciado:
        inicio = max(0, tam - COLA_BYTES)
    else:
        inicio = desde
    saltado = tam - inicio > MAX_BYTES
    if saltado:
        inicio = tam - MAX_BYTES
    with open(ruta, "rb") as f:
        f.seek(inicio)
        datos = f.read(tam - inicio)
    # Si se empezó a mitad de una línea, se descarta ese trozo
    if inicio > 0 and (reiniciado or saltado):
        corte = datos.find(b"\n")
        datos = datos[corte + 1 :] if corte >= 0 else b""
        inicio = tam - len(datos)
    # Una última línea sin «\n» aún se está escribiendo: se deja para la próxima vez
    fin_completo = datos.rfind(b"\n") + 1
    cursor = inicio + fin_completo
    lineas = datos[:fin_completo].decode("utf-8", "replace").splitlines()
    if reiniciado or saltado:
        lineas = lineas[-limite:]
    return Lectura(lineas=lineas, cursor=cursor, reiniciado=reiniciado, saltado=saltado)
