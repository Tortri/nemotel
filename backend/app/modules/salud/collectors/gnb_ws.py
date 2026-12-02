"""Cliente del WebSocket de métricas del gNB (remote_control de OCUDU), con reconexión.

Al conectar no emite nada por sí solo: hay que enviarle `{"cmd": "metrics_subscribe"}` (orden de solo
lectura). Después envía mensajes periódicos; el que interesa es el que lleva `cells`, con las métricas
de la celda y la lista de UEs (muestra real en tests/fixtures/gnb_ws_muestra.json).

Corre en un hilo propio y guarda la última medición. Quien consulta solo lee ese estado, así que una
caída del gNB no bloquea la API: la medición simplemente envejece y se presenta como «sin datos».
"""

import json
import threading
import time
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Medicion:
    recibido: float  # marca del reloj en que llegó
    ues: list[dict]
    celda: dict


def _conectar_por_defecto(url: str, **opciones):
    from websockets.sync.client import connect

    return connect(url, **opciones)


class ColectorGnb:
    def __init__(
        self,
        url: str,
        conectar=None,
        reloj=time.time,
        historial_s: float = 900.0,
        espera_inicial: float = 1.0,
        espera_maxima: float = 10.0,
    ):
        self._url = url
        self._conectar = conectar or _conectar_por_defecto
        self._reloj = reloj
        self._historial_s = historial_s
        self._espera_inicial = espera_inicial
        self._espera_maxima = espera_maxima
        self._cerrojo = threading.Lock()
        self._ultima: Medicion | None = None
        self._historial: deque[tuple[float, float]] = deque()  # (marca, Mb/s de bajada total)
        self._conectado = False
        self._parar = threading.Event()
        self._hilo: threading.Thread | None = None

    # --- ciclo de vida ---

    def iniciar(self) -> None:
        if self._hilo is not None:
            return
        self._hilo = threading.Thread(target=self._bucle, name="colector-gnb", daemon=True)
        self._hilo.start()

    def detener(self) -> None:
        self._parar.set()

    # --- lectura (segura entre hilos) ---

    def ultima(self) -> Medicion | None:
        with self._cerrojo:
            return self._ultima

    def edad(self) -> float | None:
        """Segundos desde el último mensaje de métricas, o None si no ha llegado ninguno."""
        medicion = self.ultima()
        return None if medicion is None else max(0.0, self._reloj() - medicion.recibido)

    def conectado(self) -> bool:
        return self._conectado

    def historial_dl(self, segundos: float) -> list[tuple[float, float]]:
        """Bajada total (Mb/s) de los últimos `segundos`, desde que arrancó el colector."""
        limite = self._reloj() - segundos
        with self._cerrojo:
            return [(t, v) for t, v in self._historial if t >= limite]

    # --- proceso de mensajes ---

    def procesar(self, mensaje: dict) -> None:
        """Guarda la medición si el mensaje es de los que llevan `cells`; ignora el resto."""
        celdas = mensaje.get("cells")
        if not celdas:
            return
        celda = celdas[0]
        ues = list(celda.get("ue_list", []))
        ahora = self._reloj()
        total_dl = sum(float(u.get("dl_brate", 0) or 0) for u in ues) / 1e6
        with self._cerrojo:
            self._ultima = Medicion(recibido=ahora, ues=ues, celda=dict(celda.get("cell_metrics", {})))
            self._historial.append((ahora, total_dl))
            while self._historial and self._historial[0][0] < ahora - self._historial_s:
                self._historial.popleft()

    def _bucle(self) -> None:
        espera = self._espera_inicial
        while not self._parar.is_set():
            try:
                with self._conectar(self._url, open_timeout=5, close_timeout=2) as ws:
                    self._conectado = True
                    espera = self._espera_inicial
                    ws.send(json.dumps({"cmd": "metrics_subscribe"}))
                    while not self._parar.is_set():
                        try:
                            crudo = ws.recv(timeout=10)
                        except TimeoutError:
                            continue  # el gNB está callado: la medición envejece y se verá como «sin datos»
                        self.procesar(json.loads(crudo))
            except Exception:
                pass  # sin conexión o conexión cerrada: se reintenta con espera creciente
            self._conectado = False
            self._parar.wait(espera)
            espera = min(espera * 2, self._espera_maxima)
