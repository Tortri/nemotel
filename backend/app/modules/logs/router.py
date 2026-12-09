"""Pestaña Logs (T25). Rutas montadas bajo /api/logs.

  - GET /fuentes: los logs que se pueden seguir (gNB, UE, sus consolas y el portal) y si existen.
  - GET /vivo/{fuente}?desde=: las líneas nuevas desde el cursor (la pantalla pregunta cada 2 s).
  - GET /sesiones y GET /sesiones/{sesion}/{fichero}: las sesiones guardadas al detener el laboratorio.

Solo lectura: nada de aquí cambia el laboratorio. Con NEMOTEL_SOURCE=mock los logs del gNB y del UE
son de ejemplo; el del portal es siempre el de verdad.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from ...core.config import get_settings
from ...core.estado import Estado
from . import lector, portal
from .ajustes import get_ajustes
from .collectors import mock
from .schemas import FuenteLog, Fuentes, LineaLog, Lineas, LineasFichero, SesionGuardada, SesionesGuardadas
from .sesiones import Sesiones, fin_de_sesion

router = APIRouter()
memoria = portal.instalar()  # el log del portal empieza a guardarse en cuanto arranca el backend

NOMBRES = {
    "gnb": "gNB",
    "ue": "UE (srsue)",
    "gnb_consola": "Consola del gNB",
    "ue_consola": "Consola del UE",
    "portal": "Portal (NEMOTEL)",
}


def _real() -> bool:
    return get_settings().source == "real"


def _rutas():
    a = get_ajustes()
    return {
        "gnb": a.gnb_log,
        "ue": a.ue_log,
        "gnb_consola": a.consolas / "gnb_consola.log",
        "ue_consola": a.consolas / "ue_consola.log",
    }


def _fuente(id_: str, ruta) -> FuenteLog:
    nombre = NOMBRES[id_]
    try:
        info = ruta.stat()
    except FileNotFoundError:
        return FuenteLog(id=id_, nombre=nombre, ruta=str(ruta), estado=Estado.nodata,
                         nota="Aún no existe: aparece cuando arranca el proceso. Su ruta sale de nemotel.env o de su configuración.")
    except OSError as error:
        return FuenteLog(id=id_, nombre=nombre, ruta=str(ruta), estado=Estado.critical, nota=f"No se puede leer: {error}")
    modificado = datetime.fromtimestamp(info.st_mtime, timezone.utc)
    try:
        with open(ruta, "rb"):
            pass
    except PermissionError:
        return FuenteLog(id=id_, nombre=nombre, ruta=str(ruta), estado=Estado.critical, bytes=info.st_size,
                         modificado=modificado, nota="Sin permiso de lectura: lo escribe root; arranca el portal con sudo.")
    return FuenteLog(id=id_, nombre=nombre, ruta=str(ruta), estado=Estado.ok, bytes=info.st_size, modificado=modificado)


@router.get("/fuentes", response_model=Fuentes)
def fuentes() -> Fuentes:
    """Los logs que se pueden seguir en vivo y si existen y se pueden leer."""
    lista = []
    if _real():
        lista = [_fuente(id_, ruta) for id_, ruta in _rutas().items()]
    else:
        for id_ in ("gnb", "ue", "gnb_consola", "ue_consola"):
            lista.append(FuenteLog(id=id_, nombre=NOMBRES[id_], ruta=f"(ejemplo) {id_}.log", estado=Estado.ok,
                                   nota="Datos de ejemplo"))
    lista.append(FuenteLog(id="portal", nombre=NOMBRES["portal"], estado=Estado.ok,
                           nota="En memoria: los últimos 2000 mensajes del backend"))
    return Fuentes(source="real" if _real() else mock.SOURCE, fuentes=lista)


@router.get("/vivo/{fuente}", response_model=Lineas)
def vivo(fuente: str, desde: int | None = None, limite: int = 500, peticiones: bool = False) -> Lineas:
    """Las líneas nuevas de un log desde `desde` (el `cursor` de la respuesta anterior). Sin `desde`,
    las últimas `limite`. En el log del portal, `peticiones=true` incluye también las peticiones
    GET correctas (el sondeo de las pantallas, que si no lo llena todo)."""
    if fuente not in NOMBRES:
        raise HTTPException(status_code=404, detail=f"Log '{fuente}' no encontrado")
    limite = max(1, min(limite, 2000))
    if fuente == "portal":
        registros, cursor, reiniciado = memoria.desde(desde, limite, peticiones)
        lineas = [
            LineaLog(texto=f"{r['ts'].strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]} [{r['nivel'].upper():5}] {r['origen']}: {r['mensaje']}",
                     nivel=r["nivel"])
            for r in registros
        ]
        return Lineas(fuente=fuente, lineas=lineas, cursor=cursor, reiniciado=reiniciado)
    if not _real():
        todas = mock.lineas(fuente)
        reiniciado = desde is None or desde > len(todas)
        nuevas = todas[-limite:] if reiniciado else todas[desde:]
        return Lineas(fuente=fuente, lineas=[LineaLog(texto=l, nivel=lector.nivel(l)) for l in nuevas],
                      cursor=len(todas), reiniciado=reiniciado)
    ruta = _rutas()[fuente]
    try:
        lectura = lector.leer(ruta, desde, limite)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"{ruta} aún no existe: aparece cuando arranca el proceso")
    except PermissionError:
        raise HTTPException(status_code=403, detail=f"Sin permiso para leer {ruta}: arranca el portal con sudo")
    return Lineas(
        fuente=fuente,
        lineas=[LineaLog(texto=l, nivel=lector.nivel(l)) for l in lectura.lineas],
        cursor=lectura.cursor,
        reiniciado=lectura.reiniciado,
        aviso="Se han saltado líneas: el log crece más deprisa de lo que se lee" if lectura.saltado else None,
    )


def _sesiones() -> Sesiones:
    return Sesiones(get_ajustes().archivo)


@router.get("/sesiones", response_model=SesionesGuardadas)
def sesiones() -> SesionesGuardadas:
    """Las sesiones guardadas al detener el laboratorio, de la más reciente a la más antigua."""
    s = _sesiones()
    lista = [
        SesionGuardada(
            id=sesion,
            fin=fin_de_sesion(sesion),
            ficheros=[{"nombre": n, "bytes": b} for n, b in s.ficheros(sesion)],
            problemas=s.problemas(sesion),
        )
        for sesion in s.ids()
    ]
    return SesionesGuardadas(carpeta=str(s.carpeta), existe=s.carpeta.is_dir(), sesiones=lista)


@router.get("/sesiones/{sesion}/{fichero}", response_model=LineasFichero)
def lineas_fichero(
    sesion: str, fichero: str, buscar: str = "", problemas: bool = False, limite: int = 500
) -> LineasFichero:
    """Las últimas líneas de un fichero de una sesión guardada: todas, las que contienen `buscar` o
    solo errores y avisos (`problemas=true`)."""
    resultado = _sesiones().lineas(sesion, fichero, buscar, problemas, max(1, min(limite, 5000)))
    if resultado is None:
        raise HTTPException(status_code=404, detail=f"Fichero '{fichero}' de la sesión '{sesion}' no encontrado")
    lineas, total = resultado
    return LineasFichero(sesion=sesion, fichero=fichero, total=total, lineas=lineas)
