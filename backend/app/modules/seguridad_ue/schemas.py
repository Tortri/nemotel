"""Contrato de datos del módulo Seguridad UE: la forma de lo que devuelve la API.

Hay dos niveles:
  - `Observacion`: lo que una fuente (mock hoy, laboratorio después) sabe de un UE, sin juicio.
  - `UE`: la misma información ya evaluada por las reglas (reglas.py): factores, riesgo,
    estado y recomendación. El juicio lo hace siempre el backend; el frontend solo pinta.
"""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from ...core.estado import Estado  # los seis estados comunes (ok, warning, serious, critical, nodata, na)


class Modo(str, Enum):
    """Política de mitigación elegida por el operador."""

    avisar = "avisar"                  # solo se avisa; no se proponen acciones con efecto
    semiautomatico = "semiautomatico"  # las acciones se proponen y el operador debe aprobarlas
    automatico = "automatico"          # las acciones se aplicarían solas (visibles y reversibles)


class EstadoSeguridad(str, Enum):
    normal = "normal"
    observacion = "observacion"  # algún factor de riesgo, sin llegar a sospechoso
    sospechoso = "sospechoso"
    bloqueado = "bloqueado"
    sin_datos = "sin_datos"      # la fuente no tiene ninguna medida del UE


class Accion(str, Enum):
    vigilar = "vigilar"
    limitar = "limitar"
    bloquear = "bloquear"
    liberar = "liberar"


class Tramite(str, Enum):
    """Qué pasaría con la acción recomendada según el modo elegido."""

    solo_aviso = "solo_aviso"
    requiere_aprobacion = "requiere_aprobacion"
    automatica = "automatica"


class Punto(BaseModel):
    ts: datetime
    value: float


class Observacion(BaseModel):
    """Datos de un UE tal como llegan de la fuente. Lo que puede no existir es opcional."""

    id: str                                   # identificador estable del UE en esta pantalla
    rnti: str | None = None
    imsi: str | None = None
    ip: str | None = None
    dnn: str | None = None
    ul_mbps: float | None = None              # tráfico de subida actual
    dl_mbps: float | None = None              # tráfico de bajada actual
    serie_ul: list[Punto] = Field(default_factory=list)  # subida de los últimos minutos, de antigua a reciente
    registros_ultimo_min: int | None = None   # intentos de registro en el último minuto
    fallos_registro_ultimo_min: int | None = None  # intentos fallidos en el último minuto
    bloqueado: bool = False                   # ya bloqueado (por el servicio de acciones, cuando exista)


class Factor(BaseModel):
    """Un motivo de riesgo detectado por una regla, explicado para el operador."""

    id: str           # id de la regla que lo detectó (ver GET /reglas)
    titulo: str
    detalle: str
    puntos: int       # lo que suma a la puntuación de riesgo
    estado: Estado    # gravedad de este factor por sí solo


class Recomendacion(BaseModel):
    accion: Accion
    motivo: str
    tramite: Tramite
    # Aún no hay servicio compartido de acciones (docs/MODULOS.md §10): nada se ejecuta todavía.
    ejecutable: bool = False
    nota: str | None = None


class UE(BaseModel):
    """Un UE evaluado. Respuesta de GET /api/seguridad_ue/ues/{id} y fila de la tabla."""

    id: str
    rnti: str | None = None
    imsi: str | None = None
    ip: str | None = None
    dnn: str | None = None
    ul_mbps: float | None = None
    dl_mbps: float | None = None
    linea_base_ul_mbps: float | None = None   # subida habitual del UE (percentil 95); None si no hay historial
    ratio_ul: float | None = None             # subida actual / línea base; None si no se puede calcular
    serie_ul: list[Punto] = Field(default_factory=list)
    registros_ultimo_min: int | None = None
    fallos_registro_ultimo_min: int | None = None
    riesgo: int | None = None                 # 0 a 100; None si no hay datos para evaluar
    estado: Estado                            # color de la fila: ok, warning, serious, critical o nodata
    seguridad: EstadoSeguridad
    factores: list[Factor] = Field(default_factory=list)
    recomendacion: Recomendacion | None = None
    source: str                               # «mock» o «real»


class Resumen(BaseModel):
    total: int
    normales: int
    observacion: int
    sospechosos: int
    bloqueados: int
    sin_datos: int


class Panorama(BaseModel):
    """Respuesta de GET /api/seguridad_ue/panorama: todo lo que necesita la pantalla."""

    ts: datetime
    source: str
    metodo: str = "reglas"   # «reglas» hoy; «ml» cuando exista el modelo
    modo: Modo
    resumen: Resumen
    ues: list[UE]            # ordenados de mayor a menor riesgo; los que no tienen datos, al final


class Regla(BaseModel):
    """Una regla de detección y sus umbrales, para que el operador sepa qué se vigila."""

    id: str
    titulo: str
    descripcion: str
    umbrales: dict[str, float]  # nombre legible del umbral → valor


class EstadoModo(BaseModel):
    """Respuesta de GET y POST /api/seguridad_ue/modo."""

    modo: Modo
    descripcion: str
