"""Métricas propias del core de Open5GS (SMF), leídas desde dentro de su contenedor.

El SMF y el PCF publican `/metrics`, pero en direcciones de loopback del contenedor (127.0.0.4 y
127.0.0.13), que no se ven desde el equipo. Para no tocar la configuración del laboratorio se leen con
`docker exec`. Es la opción menos invasiva, a costa de lanzar un proceso por lectura, por eso el
resultado se guarda unos segundos (TTL).
"""

import subprocess
import threading
import time

# Se ejecuta dentro del contenedor: descarga las métricas del SMF y del PCF y las imprime
SCRIPT = """
import urllib.request
for a in ('127.0.0.4', '127.0.0.13'):
    try:
        print(urllib.request.urlopen('http://%s:9090/metrics' % a, timeout=3).read().decode())
    except Exception:
        pass
"""


def parsear(texto: str) -> dict | None:
    """Extrae los UEs activos y las sesiones PDU del texto de métricas; None si no aparece ninguno."""
    ues_activos = None
    sesiones = None
    for linea in texto.splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        try:
            nombre_y_etiquetas, valor = linea.rsplit(" ", 1)
            numero = float(valor)
        except ValueError:
            continue
        nombre = nombre_y_etiquetas.split("{", 1)[0]
        if nombre == "ues_active":
            ues_activos = numero
        elif nombre == "fivegs_smffunction_sm_sessionnbr":
            sesiones = (sesiones or 0.0) + numero  # una serie por red y porción: se suman
    if ues_activos is None and sesiones is None:
        return None
    # Sin ninguna sesión el SMF no publica la serie de sesiones: es un 0, no un dato que falta
    return {"ues_activos": ues_activos, "sesiones_pdu": 0.0 if sesiones is None else sesiones}


class MetricasCore:
    def __init__(self, contenedor: str, ejecutar=subprocess.run, ttl: float = 5.0, reloj=time.monotonic):
        self._contenedor = contenedor
        self._ejecutar = ejecutar
        self._ttl = ttl
        self._reloj = reloj
        self._cerrojo = threading.Lock()
        self._valor: dict | None = None
        self._marca: float | None = None

    def leer(self, forzar: bool = False) -> dict | None:
        """{"ues_activos": n, "sesiones_pdu": n} o None si el contenedor no responde."""
        with self._cerrojo:
            ahora = self._reloj()
            if not forzar and self._marca is not None and ahora - self._marca < self._ttl:
                return self._valor
            try:
                resultado = self._ejecutar(
                    ["docker", "exec", self._contenedor, "python3", "-c", SCRIPT],
                    capture_output=True,
                    text=True,
                    timeout=8,
                )
                valor = parsear(resultado.stdout) if resultado.returncode == 0 else None
            except (OSError, subprocess.TimeoutExpired):
                valor = None
            self._valor, self._marca = valor, ahora  # también se guarda el fallo, para no insistir cada segundo
            return valor
