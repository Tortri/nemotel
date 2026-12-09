## Qué cambia

Riesgo R7 y T36: las rutas con efecto real piden, además del origen local y la cabecera `X-Nemotel`, un token de acciones en `X-Nemotel-Token`. Así tampoco puede pedirlas otro programa u otro usuario del equipo, que sí podría enviar las dos cabeceras.

- `app/core/seguridad.py`: el token es `NEMOTEL_TOKEN` o el de `~/.config/nemotel/token` (permisos 0600, del usuario que lanzó `sudo`), que se crea la primera vez y se reutiliza. Se compara en tiempo constante. Al arrancar, el portal escribe en la terminal el enlace `http://127.0.0.1:8000/#token=…`; no va al log del portal.
- `frontend/js/shared/token.js`: recoge `#token=…` al cargar la página (desde `main.js`, antes de enrutar), lo guarda en el navegador, lo quita de la dirección y lo añade con `cabecerasAccion()`.
- Seguridad UE (`postAccion`) y Asistente (`api.js`) lo envían.

**Va encima de `feat/asistente`**, porque `proteger()` vive en `app/core/seguridad.py` desde esa rama. Hasta que se fusione, este pull request enseña también sus commits. Revisad solo el último.

## Módulo

- [ ] Logs
- [x] Seguridad UE
- [x] Asistente
- [x] Salud / base del proyecto

## Lista de comprobación

- [ ] `pytest` pasa en mi equipo (desde `backend/`). Las pruebas sin FastAPI pasan; las de rutas las ejecuta el flujo «Pruebas».
- [ ] Solo he tocado las carpetas de mi módulo (si he tocado una zona compartida, lo explico abajo).
- [x] El contrato (`schemas.py`) está definido y lo opcional es opcional.
- [x] Hay datos de ejemplo (`collectors/mock.py`) coherentes entre sí y con `source="mock"`.
- [x] Hay pruebas de las rutas, incluido el caso de error (404).
- [x] Un dato que no responde es `nodata`, nunca `ok`.
- [x] El frontend usa los componentes de `frontend/js/shared/` y los estados con icono y texto.
- [x] Mis estilos están en `frontend/css/<id>.css` y declarados en `styles` del módulo, sin editar `index.html`.
- [x] Si añado dependencias, están al final de `backend/requirements.txt` bajo un comentario con el nombre del módulo. (No añade ninguna.)
- [x] He probado la pantalla en el navegador (`http://127.0.0.1:8000/`).

## Zonas compartidas tocadas (si las hay)

Propuesta para el grupo (seguridad común, hace falta su acuerdo):

- `backend/app/core/seguridad.py`: el token en `proteger()`.
- `frontend/js/main.js`: una línea, `capturarToken()` antes de enrutar.
- `frontend/js/shared/token.js` (nuevo).
- `backend/tests/conftest.py` (nuevo): fija un token de pruebas para que las pruebas no lean ni escriban `~/.config/nemotel/token`.
- Módulo de Raúl: `frontend/js/modules/asistente/api.js` (las cabeceras de las acciones) y `backend/tests/test_asistente_agente.py` (el cliente de pruebas envía el token).

Pendiente: `scripts/arrancar.sh` podría exportar `NEMOTEL_PORT` para que el enlace lleve el puerto correcto cuando no es el 8000.

## Cómo probarlo

```bash
cd backend && ./.venv/bin/pytest tests/test_token.py tests/test_seguridad_ue.py tests/test_asistente_agente.py
```

```bash
scripts/arrancar.sh --mock
```

Abrid el enlace que se escribe en la terminal. Sin el token, una acción responde 403 «Falta el token de acciones…».


🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01Upfo97YTXFmx4VGmSqP98c