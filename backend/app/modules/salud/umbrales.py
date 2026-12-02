"""Carga y validación de los umbrales de salud (umbrales.yaml).

Un fichero mal escrito debe fallar al cargarse, con un mensaje que diga qué clave está mal,
y no dar estados equivocados en silencio.
"""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

from .schemas import Umbrales as UmbralesSchema

RUTA_POR_DEFECTO = Path(__file__).with_name("umbrales.yaml")


class ErrorUmbrales(ValueError):
    """El fichero de umbrales no es válido."""


@dataclass(frozen=True)
class Limites:
    warn: float | None = None
    crit: float | None = None
    sentido: str = "alto"  # «alto»: peor cuanto mayor; «bajo»: peor cuanto menor

    def a_schema(self) -> UmbralesSchema:
        """Los límites tal como los devuelve la API."""
        return UmbralesSchema(warn=self.warn, crit=self.crit)


@dataclass(frozen=True)
class Sonda:
    aplica: bool = True
    motivo: str | None = None


@dataclass(frozen=True)
class ConfigUmbrales:
    limites: dict[str, Limites]
    sondas: dict[str, Sonda]

    def limite(self, clave: str) -> Limites | None:
        return self.limites.get(clave)

    def sonda(self, clave: str) -> Sonda:
        return self.sondas.get(clave, Sonda())


def _numero(clave: str, nombre: str, valor) -> float | None:
    if valor is None:
        return None
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ErrorUmbrales(f"{clave}.{nombre}: se esperaba un número y hay {valor!r}")
    return float(valor)


def _limites(clave: str, datos) -> Limites:
    if not isinstance(datos, dict):
        raise ErrorUmbrales(f"{clave}: se esperaba un diccionario con warn y/o crit")
    sentido = datos.get("sentido", "alto")
    if sentido not in ("alto", "bajo"):
        raise ErrorUmbrales(f"{clave}.sentido: debe ser «alto» o «bajo», no {sentido!r}")
    warn = _numero(clave, "warn", datos.get("warn"))
    crit = _numero(clave, "crit", datos.get("crit"))
    if warn is None and crit is None:
        raise ErrorUmbrales(f"{clave}: hace falta al menos warn o crit")
    if warn is not None and crit is not None:
        if sentido == "alto" and warn > crit:
            raise ErrorUmbrales(f"{clave}: con sentido «alto», warn ({warn:g}) no puede superar a crit ({crit:g})")
        if sentido == "bajo" and warn < crit:
            raise ErrorUmbrales(f"{clave}: con sentido «bajo», warn ({warn:g}) no puede ser menor que crit ({crit:g})")
    return Limites(warn=warn, crit=crit, sentido=sentido)


def cargar_umbrales(ruta: Path | str | None = None) -> ConfigUmbrales:
    """Lee y valida un fichero de umbrales. Las claves quedan como «grupo.medida» (p. ej. «gnb.ram_pct»)."""
    texto = Path(ruta or RUTA_POR_DEFECTO).read_text(encoding="utf-8")
    try:
        datos = yaml.safe_load(texto) or {}
    except yaml.YAMLError as error:
        raise ErrorUmbrales(f"El fichero de umbrales no es YAML válido: {error}") from error
    if not isinstance(datos, dict):
        raise ErrorUmbrales("El fichero de umbrales debe ser un diccionario de grupos")

    limites: dict[str, Limites] = {}
    for grupo, contenido in datos.items():
        if grupo == "sondas":
            continue
        if not isinstance(contenido, dict):
            raise ErrorUmbrales(f"{grupo}: se esperaba un diccionario de medidas")
        for medida, valores in contenido.items():
            limites[f"{grupo}.{medida}"] = _limites(f"{grupo}.{medida}", valores)

    sondas: dict[str, Sonda] = {}
    for nombre, valores in (datos.get("sondas") or {}).items():
        if not isinstance(valores, dict):
            raise ErrorUmbrales(f"sondas.{nombre}: se esperaba un diccionario con aplica y motivo")
        sondas[nombre] = Sonda(aplica=bool(valores.get("aplica", True)), motivo=valores.get("motivo"))

    return ConfigUmbrales(limites=limites, sondas=sondas)


@lru_cache(maxsize=1)
def umbrales_por_defecto() -> ConfigUmbrales:
    return cargar_umbrales()
