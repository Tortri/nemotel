"""Los seis estados de telemetría, comunes a todos los módulos.

Son los mismos que dibuja la interfaz (frontend/js/core/status.js) y que fija el diseño:
cuatro niveles de alarma más «sin datos» y «no aplica». Los módulos importan este enum
en lugar de definir los suyos, para que el color y el icono signifiquen lo mismo en todas las pestañas.
"""

from enum import Enum


class Estado(str, Enum):
    ok = "ok"              # correcto
    warning = "warning"    # aviso
    serious = "serious"    # grave (fallo funcional, caída de enlace)
    critical = "critical"  # crítico
    nodata = "nodata"      # debería responder y no lo hace
    na = "na"              # no aplica en este laboratorio
