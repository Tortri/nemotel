## Qué cambia

El portal y `lab.sh` funcionan en nativo y en una máquina virtual sin tocar código: todo lo que cambia entre equipos (usuario, carpetas, ejecutables, contenedores, IPs) va en `nemotel.env`.

- `nemotel.env.example` con todas las variables comentadas; `nemotel.env` no se sube.
- `scripts/arrancar.sh` y `lab.sh` lo cargan (de `$NEMOTEL_ENV`, la raíz del repositorio o `~/.config/nemotel/`) como texto, sin ejecutarlo. El entorno gana al fichero.
- Lo que no se fija se busca solo: `~/ARM` o la carpeta personal del usuario que lanzó `sudo`, `~/Downloads`, `~/Descargas`, el PATH con `/usr/local/bin` y las carpetas de compilación de OCUDU y srsRAN 4G.
- Si algo falta, el mensaje dice dónde se ha buscado y qué variable fijar: en el control del laboratorio, en el panel «Configuración del laboratorio» (`GET /api/seguridad_ue/configuracion`) y en `lab.sh config`.
- `docs/INSTALAR.md`: guía con los comandos para nativo y para VM (túnel SSH, VM sin internet, problemas frecuentes).

**Depende de** `feat/seguridad-ue-sesiones`: hasta que se fusione, este pull request enseña también ese commit. Revisad solo el último.

## Módulo

- [ ] Logs
- [x] Seguridad UE
- [ ] Asistente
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

- `scripts/arrancar.sh`: carga `nemotel.env`, avisa si falta el entorno virtual o si el control necesita `sudo`, y escucha solo en `127.0.0.1`.
- `.gitignore`: añade `nemotel.env`.
- `docs/INSTALAR.md` (nuevo) y `nemotel.env.example` (nuevo, en la raíz).

Salud no cambia: sus variables (`NEMOTEL_PROMETHEUS_URL`, `NEMOTEL_GNB_WS_URL`…) ya se leían del entorno y ahora salen también de `nemotel.env`.

## Cómo probarlo

```bash
cp nemotel.env.example nemotel.env
```

```bash
backend/app/modules/seguridad_ue/lab.sh config
```

```bash
cd backend && ./.venv/bin/pytest tests/test_seguridad_ue_ajustes.py tests/test_seguridad_ue_real.py
```

```bash
scripts/arrancar.sh --mock
```

Después, `http://127.0.0.1:8000/#seguridad-ue` → «Configuración del laboratorio».


🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01Upfo97YTXFmx4VGmSqP98c