"""Datos de un proceso que Prometheus no da: su PID y su política de planificación.

Solo funcionan si el backend corre en el mismo equipo que el proceso (por eso el backend se arranca en
el equipo y no en un contenedor). Si no encuentra el proceso, devuelve None.
"""

import os

import psutil

_POLITICAS = {
    getattr(os, "SCHED_OTHER", 0): "SCHED_OTHER",
    getattr(os, "SCHED_FIFO", 1): "SCHED_FIFO",
    getattr(os, "SCHED_RR", 2): "SCHED_RR",
    getattr(os, "SCHED_BATCH", 3): "SCHED_BATCH",
    getattr(os, "SCHED_IDLE", 5): "SCHED_IDLE",
}


def _texto_politica(numero: int, prioridad: int) -> str:
    nombre = _POLITICAS.get(numero, f"política {numero}")
    if nombre in ("SCHED_FIFO", "SCHED_RR"):
        return f"{nombre} (prioridad {prioridad})"
    return nombre


def info_proceso(nombre: str, listar=psutil.process_iter, planificador=None, parametros=None) -> dict | None:
    """{"pid", "threads", "policy"} del primer proceso con ese nombre, o None si no está."""
    planificador = planificador or getattr(os, "sched_getscheduler", None)
    parametros = parametros or getattr(os, "sched_getparam", None)
    for proceso in listar(["pid", "name"]):
        if proceso.info.get("name") != nombre:
            continue
        pid = proceso.info["pid"]
        try:
            hilos = proceso.num_threads()
        except psutil.Error:
            hilos = None
        politica = None
        if planificador and parametros:
            try:
                politica = _texto_politica(planificador(pid), parametros(pid).sched_priority)
            except OSError:
                politica = None
        return {"pid": pid, "threads": hilos, "policy": politica}
    return None
