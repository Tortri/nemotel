"""El log del propio portal: un manejador de `logging` que guarda en memoria los últimos mensajes
de uvicorn y de los módulos (por ejemplo, cada paso de la secuencia de arranque de Seguridad UE).

Se engancha al importar el módulo Logs (al arrancar el backend), sin tocar main.py. Cada mensaje
lleva un número creciente, que hace de cursor para pedir solo los nuevos.
"""

import logging
import threading
from collections import deque
from datetime import datetime, timezone

CAPACIDAD = 2000
# Los registradores que se escuchan: uvicorn (arranque, errores y peticiones) y los de los módulos
REGISTRADORES = ("uvicorn", "uvicorn.error", "uvicorn.access", "nemotel", "app")
NIVELES = {"CRITICAL": "error", "ERROR": "error", "WARNING": "aviso", "INFO": "info", "DEBUG": "debug"}


class MemoriaLog(logging.Handler):
    nombre = "nemotel-logs-memoria"

    def __init__(self, capacidad: int = CAPACIDAD):
        super().__init__(level=logging.DEBUG)
        self.set_name(self.nombre)
        self._lineas: deque = deque(maxlen=capacidad)
        self._n = 0
        self._cerrojo_lineas = threading.Lock()

    def emit(self, record: logging.LogRecord) -> None:
        try:
            mensaje = record.getMessage()
        except Exception:  # un mensaje mal formado no debe tumbar nada
            mensaje = str(record.msg)
        peticion = record.name == "uvicorn.access"
        correcta = False
        if peticion and isinstance(record.args, tuple) and len(record.args) >= 5:
            metodo, estado = record.args[1], record.args[4]
            correcta = metodo == "GET" and isinstance(estado, int) and estado < 400
        with self._cerrojo_lineas:
            self._n += 1
            self._lineas.append(
                {
                    "n": self._n,
                    "ts": datetime.fromtimestamp(record.created, timezone.utc),
                    "nivel": NIVELES.get(record.levelname, "info"),
                    "origen": record.name,
                    "mensaje": mensaje,
                    "peticion_correcta": correcta,  # GET que salió bien: el sondeo de las pantallas
                }
            )

    def desde(self, n: int | None, limite: int = 500, peticiones: bool = False) -> tuple[list[dict], int, bool]:
        """Los mensajes posteriores a `n` (o los últimos `limite`), el nuevo cursor y si hay que
        empezar de cero (primera lectura o el cursor ya no está en memoria)."""
        with self._cerrojo_lineas:
            lineas = list(self._lineas)
            ultimo = self._n
        reiniciado = n is None or n > ultimo or (lineas and n < lineas[0]["n"] - 1)
        nuevas = lineas if reiniciado else [l for l in lineas if l["n"] > n]
        if not peticiones:
            nuevas = [l for l in nuevas if not l["peticion_correcta"]]
        return nuevas[-limite:], ultimo, bool(reiniciado)


def instalar() -> MemoriaLog:
    """Engancha (una sola vez) el manejador a los registradores del portal y lo devuelve."""
    for nombre in REGISTRADORES:
        for h in logging.getLogger(nombre).handlers:
            if h.get_name() == MemoriaLog.nombre:
                return h
    memoria = MemoriaLog()
    for nombre in REGISTRADORES:
        registrador = logging.getLogger(nombre)
        registrador.addHandler(memoria)
        if registrador.level == logging.NOTSET or registrador.level > logging.INFO:
            registrador.setLevel(logging.INFO)
    # «uvicorn.error» pasa también por «uvicorn»; para no duplicarlo, se le quita a la hija
    logging.getLogger("uvicorn.error").removeHandler(memoria)
    return memoria
