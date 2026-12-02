"""Fuente real del módulo Seguridad UE: el laboratorio en marcha.

Junta tres cosas por UE y devuelve los mismos `Observacion` que el mock:
  - tráfico: el WebSocket de métricas del gNB (gnb_ues.py), para todos los UEs de la celda;
  - registros: ue.log de srsue (registros_ue.py, la lógica del portal de Edison). Un srsue
    escribe un solo log, así que esos datos se asignan al UE del laboratorio: el que tiene el
    mismo C-RNTI que el último acceso aleatorio del log. Su IMSI y su DNN salen de ue_zmq.conf;
  - bloqueos: los UEs bloqueados desde el módulo (historial.py), aunque ya no estén en la celda;
  - límite: si el UE del laboratorio tiene la subida limitada (laboratorio.py, solo con sudo).

Solo el UE del laboratorio (y los bloqueados, para liberarlos) es `controlable`: es el único
srsue que lanza el módulo, así que es el único sobre el que puede actuar.

Además guarda en el historial cada intento de registro terminado.
"""

import re
from datetime import datetime, timezone

from ..ajustes import AjustesSeguridad
from ..historial import Historial
from ..schemas import Observacion, Punto
from . import registros_ue
from .gnb_ues import ColectorUEs

SOURCE = "real"


def dnn_de_config(ruta) -> str | None:
    """El DNN (APN) que pide el UE, de la sección [nas] de ue_zmq.conf (línea `apn = ...`)."""
    try:
        texto = ruta.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    m = re.search(r"^\s*apn\s*=\s*(\S+)\s*$", texto, re.MULTILINE)
    return m.group(1) if m else None


def ultimo_rnti(lineas: list[str]) -> str | None:
    """El C-RNTI del último acceso aleatorio del log: el RNTI actual del UE del laboratorio."""
    for linea in reversed(lineas):
        m = registros_ue.RNTI.search(linea)
        if m:
            return m.group(1).lower()
    return None


class FuenteReal:
    def __init__(
        self,
        ajustes: AjustesSeguridad,
        colector: ColectorUEs,
        historial: Historial,
        leer_log=None,
        limitado=lambda: False,
    ):
        self._ajustes = ajustes
        self._colector = colector
        self._historial = historial
        self._leer_log = leer_log or registros_ue.leer
        self._limitado = limitado  # ¿tiene el UE del laboratorio la subida limitada?
        self.avisos: list[str] = []  # por qué faltan datos, para mostrarlo en la pantalla

    def observaciones(self, ahora: datetime | None = None) -> list[Observacion]:
        ahora = ahora or datetime.now(timezone.utc)
        a = self._ajustes
        avisos = []

        lineas = self._leer_log(a.ue_log)
        if not lineas:
            avisos.append(f"No hay registros del UE: no se puede leer {a.ue_log} (NEMOTEL_LAB_DIR o NEMOTEL_LAB_LOGS).")
        if not self._colector.conectado() and self._colector.edad() is None:
            avisos.append("Sin conexión con el WebSocket de métricas del gNB: no hay datos de tráfico por UE.")

        imsi = registros_ue.imsi_de_config(a.ue_config)
        dnn = dnn_de_config(a.ue_config)
        intentos = registros_ue.intentos(lineas, ahora)
        self._historial.guardar_intentos(intentos, imsi)
        recuento = registros_ue.contar(lineas, ahora)
        rnti_lab = ultimo_rnti(lineas)
        ip_lab = next((i.ip for i in reversed(intentos) if i.ok and i.ip), None)
        lab_bloqueado = self._historial.esta_bloqueado(imsi)
        lab_limitado = False
        id_lab = f"imsi-{imsi}" if imsi else "ue-laboratorio"

        observaciones: list[Observacion] = []
        for t in self._colector.ues():
            es_lab = rnti_lab is not None and t.rnti == rnti_lab
            if es_lab:
                lab_limitado = self._limitado()
            observaciones.append(
                Observacion(
                    id=id_lab if es_lab else f"rnti-{t.rnti}",
                    rnti=t.rnti,
                    imsi=imsi if es_lab else None,
                    ip=ip_lab if es_lab else None,
                    dnn=dnn if es_lab and ip_lab else None,
                    ul_mbps=t.ul_mbps,
                    dl_mbps=t.dl_mbps,
                    serie_ul=[Punto(ts=datetime.fromtimestamp(ts, timezone.utc), value=v) for ts, v in t.serie_ul],
                    registros_ultimo_min=recuento.intentos if es_lab else None,
                    fallos_registro_ultimo_min=recuento.fallos if es_lab else None,
                    bloqueado=lab_bloqueado if es_lab else False,
                    limitado=lab_limitado if es_lab else False,
                    controlable=es_lab and imsi is not None,
                )
            )

        # El UE del laboratorio fuera de la celda: bloqueado, o intentando registrarse sin conseguirlo
        if not any(o.id == id_lab for o in observaciones) and (
            lab_bloqueado or recuento.intentos or recuento.fallos
        ):
            observaciones.append(
                Observacion(
                    id=id_lab,
                    rnti=rnti_lab,
                    imsi=imsi,
                    registros_ultimo_min=recuento.intentos,
                    fallos_registro_ultimo_min=recuento.fallos,
                    bloqueado=lab_bloqueado,
                    controlable=imsi is not None,
                )
            )

        # Otros UEs bloqueados (por IMSI) que ya no están en la celda
        presentes = {o.id for o in observaciones}
        for b in self._historial.bloqueados():
            id_b = f"imsi-{b['imsi']}"
            if id_b not in presentes:
                observaciones.append(
                    Observacion(id=id_b, rnti=b["rnti"], imsi=b["imsi"], bloqueado=True, controlable=True)
                )

        self.avisos = avisos
        return observaciones
