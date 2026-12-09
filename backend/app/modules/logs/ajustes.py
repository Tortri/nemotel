"""Dónde están los logs que enseña la pestaña Logs. Mismas variables NEMOTEL_* que Seguridad UE y
lab.sh (ver nemotel.env.example), con las mismas búsquedas en los sitios habituales.

Los módulos no se importan entre sí (docs/MODULOS.md), así que esta búsqueda es una copia reducida
de la de seguridad_ue/ajustes.py: si cambia una, hay que cambiar la otra (o llevar las dos a core/).

    log del gNB          NEMOTEL_GNB_LOG      `filename` de `log:` en gnb_zmq.yaml, o /tmp/gnb.log
    log de srsue         NEMOTEL_UE_LOG       `filename` de [log] en ue_zmq.conf, /tmp/ue.log si no fija ninguno
    consolas             NEMOTEL_LAB_LOGS     <laboratorio>/Logs/gnb_consola.log y ue_consola.log
    sesiones guardadas   NEMOTEL_LAB_ARCHIVO  <Logs>/old
"""

import os
import pwd
import re
from dataclasses import dataclass
from pathlib import Path

import yaml


def carpeta_personal() -> Path:
    nombre = os.environ.get("NEMOTEL_USER") or os.environ.get("SUDO_USER")
    if nombre:
        try:
            return Path(pwd.getpwnam(nombre).pw_dir)
        except KeyError:
            pass
    return Path.home()


def _expandir(valor: str) -> Path:
    if valor == "~" or valor.startswith("~/"):
        return carpeta_personal() / valor[2:]
    return Path(valor).expanduser()


def _lab_dir() -> Path:
    if os.getenv("NEMOTEL_LAB_DIR"):
        return _expandir(os.environ["NEMOTEL_LAB_DIR"])
    casa = carpeta_personal()
    for carpeta in (casa / "ARM", casa):
        if (carpeta / "Config" / "gnb_zmq.yaml").exists() or (carpeta / "gnb_zmq.yaml").exists():
            return carpeta
    return casa / "ARM" if (casa / "ARM").exists() else casa


def _config(variable: str, nombre: str) -> Path:
    if os.getenv(variable):
        return _expandir(os.environ[variable])
    lab = _lab_dir()
    candidatas = [lab / "Config" / nombre, lab / nombre]
    return next((c for c in candidatas if c.exists()), candidatas[0])


@dataclass(frozen=True)
class AjustesLogs:
    gnb_log: Path
    ue_log: Path
    consolas: Path
    archivo: Path


def _ue_log(ue_config: Path, logs: Path) -> Path:
    if os.getenv("NEMOTEL_UE_LOG"):
        return _expandir(os.environ["NEMOTEL_UE_LOG"])
    try:
        texto = ue_config.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return logs / "ue.log"
    seccion = None
    for linea in texto.splitlines():
        linea = linea.split("#", 1)[0].strip()
        if linea.startswith("[") and linea.endswith("]"):
            seccion = linea[1:-1].strip().lower()
            continue
        m = re.match(r"filename\s*=\s*(\S+)$", linea)
        if m and seccion in (None, "log"):
            return Path(m.group(1)) if m.group(1).startswith("/") else logs / "ue.log"
    return Path("/tmp/ue.log")


def _gnb_log(gnb_config: Path) -> Path:
    if os.getenv("NEMOTEL_GNB_LOG"):
        return _expandir(os.environ["NEMOTEL_GNB_LOG"])
    try:
        datos = yaml.safe_load(gnb_config.read_text(encoding="utf-8", errors="replace"))
    except (OSError, yaml.YAMLError):
        datos = None
    log = datos.get("log") if isinstance(datos, dict) else None
    nombre = str(log.get("filename") or "") if isinstance(log, dict) else ""
    return Path(nombre) if nombre.startswith("/") else Path("/tmp/gnb.log")


def get_ajustes() -> AjustesLogs:
    logs = _expandir(os.environ["NEMOTEL_LAB_LOGS"]) if os.getenv("NEMOTEL_LAB_LOGS") else _lab_dir() / "Logs"
    archivo = _expandir(os.environ["NEMOTEL_LAB_ARCHIVO"]) if os.getenv("NEMOTEL_LAB_ARCHIVO") else logs / "old"
    return AjustesLogs(
        gnb_log=_gnb_log(_config("NEMOTEL_GNB_CONFIG", "gnb_zmq.yaml")),
        ue_log=_ue_log(_config("NEMOTEL_UE_CONFIG", "ue_zmq.conf"), logs),
        consolas=logs,
        archivo=archivo,
    )
