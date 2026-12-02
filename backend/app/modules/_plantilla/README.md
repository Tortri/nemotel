# Plantilla de módulo del backend

Esta carpeta **no es un módulo**: el nombre empieza por `_`, así que `main.py` no la monta.
Es un punto de partida que funciona y tiene sus pruebas (`backend/tests/test_plantilla.py`).

## Cómo usarla

1. Copiar la carpeta con el nombre de vuestro módulo (el mismo que la pestaña):

   ```bash
   cp -r backend/app/modules/_plantilla backend/app/modules/logs
   ```

2. Borrar el `README.md` de la copia y renombrar lo que sea de ejemplo (`Elemento`, `Listado`, `listado`…).
3. Copiar y adaptar las pruebas:

   ```bash
   cp backend/tests/test_plantilla.py backend/tests/test_logs.py
   ```

4. Arrancar el servidor. Las rutas aparecen solas en `http://127.0.0.1:8000/docs` bajo `/api/logs/...`.

## Qué hace cada fichero

| Fichero | Para qué |
|---|---|
| `schemas.py` | El contrato: la forma de lo que devuelve la API. Se escribe primero |
| `collectors/mock.py` | Datos de ejemplo, para que el frontend avance sin depender de nada |
| `router.py` | Las rutas. Solo habla con `fuente` (el mock hoy, los recolectores reales después) |

## Reglas

- Importar los estados de `app.core.estado`, no definir otros: así el color y el icono significan lo mismo en todas las pestañas.
- No importar de otros módulos (`app.modules.salud`…). Lo que compartís va en `app/core/`, que mantiene quien lleva la base.
- Todo valor que pueda no existir es opcional (`str | None`), para que su ausencia no rompa la respuesta.
- Un dato que no responde es `nodata`, nunca `ok`.
