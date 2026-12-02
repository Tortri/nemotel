"""Recuento de intentos de registro de un UE a partir de su log (ue.log de srsue).

Es la pieza de la futura fuente real que alimenta las reglas «tormenta de señalización» y
«fallos de registro». Los patrones vienen del portal de monitorización de Edison, que los
usaba con el ue.log del laboratorio. Aún no está conectado al router: la fuente real
necesitará además el tráfico por UE del gNB (ver el pull request del módulo).

Formato de una línea de ue.log (marca de tiempo en UTC, sin zona):
    2026-11-18T16:44:40.491975 [NAS5G  ] [I] Sending Registration Request
"""

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

LINEA = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?)\s+\[[^\]]*\]\s*(?:\[[A-Z]\]\s*)?(.*)$")

INICIO = "Sending Registration Request"
EXITO = "PDU Session Establishment successful"
FALLOS = ("Completed with failure", "Could not finish setup request")


@dataclass(frozen=True)
class Recuento:
    intentos: int  # registros iniciados dentro de la ventana
    exitos: int    # sesiones PDU establecidas dentro de la ventana
    fallos: int    # intentos que terminaron en fallo dentro de la ventana


def contar(lineas: list[str], ahora: datetime, ventana: timedelta = timedelta(minutes=1)) -> Recuento:
    """Cuenta intentos, éxitos y fallos de registro ocurridos en la ventana que termina en `ahora`.

    Las líneas que no tienen el formato de ue.log se ignoran. `ahora` puede llevar zona horaria:
    las marcas del log son UTC.
    """
    if ahora.tzinfo is not None:
        ahora = ahora.astimezone(timezone.utc).replace(tzinfo=None)
    desde = ahora - ventana
    intentos = exitos = fallos = 0
    for linea in lineas:
        m = LINEA.match(linea)
        if not m:
            continue
        try:
            ts = datetime.fromisoformat(m.group(1))
        except ValueError:
            continue
        if not desde < ts <= ahora:
            continue
        mensaje = m.group(2)
        if INICIO in mensaje:
            intentos += 1
        elif EXITO in mensaje:
            exitos += 1
        elif any(f in mensaje for f in FALLOS):
            fallos += 1
    return Recuento(intentos=intentos, exitos=exitos, fallos=fallos)
