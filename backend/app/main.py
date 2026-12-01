"""Punto de entrada de la API de NEMOTEL.

Descubre automáticamente cada módulo de app/modules/<nombre>/ que tenga un router.py
y lo monta bajo /api/<nombre>. Añadir un módulo no exige editar este fichero.
"""

import importlib
import pkgutil

from fastapi import FastAPI

from . import modules

app = FastAPI(title="NEMOTEL API", version="0.1.0")


@app.get("/api/health", tags=["core"])
def health() -> dict[str, str]:
    return {"status": "ok"}


def _montar_modulos() -> None:
    for info in pkgutil.iter_modules(modules.__path__):
        if not info.ispkg:
            continue
        try:
            mod = importlib.import_module(f"{modules.__name__}.{info.name}.router")
        except ModuleNotFoundError as exc:
            # Paquete sin router.py (todavía en preparación): se ignora.
            if exc.name == f"{modules.__name__}.{info.name}.router":
                continue
            raise
        app.include_router(mod.router, prefix=f"/api/{info.name}", tags=[info.name])


_montar_modulos()
