# Módulo Logs (T25)

Logs en vivo del gNB, del UE (srsue) y de sus consolas, el log del propio portal, y los ficheros de
las sesiones guardadas al detener el laboratorio. Solo lectura: nada de aquí cambia el laboratorio.

## Qué hace cada fichero

| Fichero | Para qué |
|---|---|
| `schemas.py` | El contrato de la API |
| `router.py` | Rutas: `/fuentes`, `/vivo/{fuente}`, `/sesiones`, `/sesiones/{sesion}/{fichero}` |
| `lector.py` | Lee solo el final de un log que crece (el del gNB crece 15-20 MB por minuto) y su nivel |
| `portal.py` | El log del portal: guarda en memoria los últimos 2000 mensajes de uvicorn y de los módulos |
| `sesiones.py` | Sesiones guardadas (antes en Seguridad UE, que sigue pasando sus registros al historial) |
| `ajustes.py` | Dónde está cada log: las mismas variables `NEMOTEL_*` que Seguridad UE y `lab.sh` |
| `collectors/mock.py` | Logs de ejemplo con el formato real (`NEMOTEL_SOURCE=mock`) |

## Fuentes

| Fuente | Fichero | Variable |
|---|---|---|
| gNB | el `filename` de `log:` en `gnb_zmq.yaml`, o `/tmp/gnb.log` | `NEMOTEL_GNB_LOG` |
| UE (srsue) | el `filename` de `[log]` en `ue_zmq.conf`, o `/tmp/ue.log` | `NEMOTEL_UE_LOG` |
| Consola del gNB / del UE | `<Logs>/gnb_consola.log`, `<Logs>/ue_consola.log` (las escriben `lab.sh` y el control de Seguridad UE) | `NEMOTEL_LAB_LOGS` |
| Portal | en memoria (uvicorn, peticiones con error o que cambian algo, y los registradores `nemotel.*`, p. ej. cada paso de la secuencia de arranque) | — |

Las rutas se configuran en `nemotel.env` (ver `nemotel.env.example` y `docs/INSTALAR.md`). Los módulos
no se importan entre sí, así que `ajustes.py` repite la búsqueda de `seguridad_ue/ajustes.py`: si
cambia una, hay que cambiar la otra (o llevar las dos a `app/core/`, si el grupo lo acepta).

## Cómo se lee «en vivo»

La pantalla pregunta cada 2 s por lo nuevo: `GET /vivo/gnb?desde=<cursor>`. El backend devuelve
las líneas añadidas desde ese byte y el cursor siguiente; la primera vez, las últimas líneas (como
mucho 512 kB del final). Si el fichero encoge (srsue lo sobrescribe al arrancar, o se vacía la
consola al guardar la sesión), responde `reiniciado: true` y la pantalla empieza de cero. Una línea a
medio escribir espera a la siguiente lectura. Si entre dos lecturas se ha escrito más de 1 MB, se
salta al final y se avisa.

Cada línea lleva su nivel (`[E]`, `[W]`, `[I]`, `[D]` de srsRAN y OCUDU; en las consolas, palabras
como «error» o «fail» la marcan como aviso). La pantalla guarda las últimas 2000 líneas y filtra por
nivel y por texto al momento, sin volver a pedir nada.

En el log del portal, las peticiones GET correctas (el sondeo de las pantallas, varias por segundo)
se ocultan salvo que se marque «Incluir las peticiones GET correctas».

Los logs del gNB y del UE los escribe root: si el portal no corre con `sudo` y no se pueden leer, la
fuente sale como «Sin permiso» con el motivo.

## Pruebas

```bash
./.venv/bin/pytest tests/test_logs.py
```
