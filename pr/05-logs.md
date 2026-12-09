## Qué cambia

T25: pestaña Logs con los logs en vivo del gNB, del UE (y sus consolas) y del propio portal, y las sesiones guardadas. Solo lectura.

- `GET /api/logs/fuentes`, `GET /api/logs/vivo/{fuente}?desde=` (solo lo nuevo desde un cursor en bytes; nunca se lee un log entero: el del gNB crece 15–20 MB por minuto), `GET /api/logs/sesiones` y `GET /api/logs/sesiones/{sesion}/{fichero}`.
- Nivel de cada línea (`[E]`, `[W]`, `[I]`, `[D]` de srsRAN y OCUDU) con recuentos y filtro; búsqueda al momento; pausa.
- Log del portal: un manejador de `logging` en memoria (uvicorn y registradores `nemotel.*`, p. ej. los pasos de la secuencia de arranque), sin el sondeo de las pantallas salvo que se pida. Se engancha desde el propio módulo, sin tocar `main.py`.
- El visor de sesiones guardadas pasa de Seguridad UE a esta pestaña; Seguridad UE sigue importando sus registros al historial.
- Las rutas de los logs salen de las mismas variables `NEMOTEL_*` que Seguridad UE (`nemotel.env`).

Nadie tenía `feat/logs` (no existía la rama y `docs/MODULOS.md` dice «por asignar»); el plan asigna T25 a Jacob. Si se acepta, habría que poner el responsable en `docs/MODULOS.md` y `CODEOWNERS` (no lo cambio aquí).

**Depende de** `feat/levantar-todo`. Revisad solo el último commit.

## Módulo

- [x] Logs
- [x] Seguridad UE
- [ ] Asistente
- [ ] Salud / base del proyecto

## Lista de comprobación

- [ ] `pytest` pasa en mi equipo (desde `backend/`). Las pruebas sin FastAPI pasan; las de rutas las ejecuta el flujo «Pruebas».
- [x] Solo he tocado las carpetas de mi módulo (si he tocado una zona compartida, lo explico abajo).
- [x] El contrato (`schemas.py`) está definido y lo opcional es opcional.
- [x] Hay datos de ejemplo (`collectors/mock.py`) coherentes entre sí y con `source="mock"`.
- [x] Hay pruebas de las rutas, incluido el caso de error (404).
- [x] Un dato que no responde es `nodata`, nunca `ok`.
- [x] El frontend usa los componentes de `frontend/js/shared/` y los estados con icono y texto.
- [x] Mis estilos están en `frontend/css/<id>.css` y declarados en `styles` del módulo, sin editar `index.html`.
- [x] Si añado dependencias, están al final de `backend/requirements.txt` bajo un comentario con el nombre del módulo. (No añade ninguna.)
- [x] He probado la pantalla en el navegador (`http://127.0.0.1:8000/`).

## Zonas compartidas tocadas (si las hay)

Ninguna: la línea de Logs ya estaba en `registry.js` y `frontend/js/modules/logs/` era la carpeta reservada para el módulo.

## Cómo probarlo

```bash
cd backend && ./.venv/bin/pytest tests/test_logs.py
```

```bash
scripts/arrancar.sh --mock
```

`http://127.0.0.1:8000/#logs`. Con el laboratorio, los logs del gNB y del UE los escribe root: el portal necesita `sudo` para leerlos (la pestaña lo dice).


🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01Upfo97YTXFmx4VGmSqP98c