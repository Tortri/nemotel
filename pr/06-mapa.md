## Qué cambia

T23 y T35: pestaña Mapa con un plano del laboratorio, el gNB en un punto fijo y el UE moviéndose por una ruta simulada. Es solo visual: la potencia y la radio real (ZMQ) no cambian.

- Módulo `mapa`: `GET /api/mapa/escenario` (plano, gNB, ruta, longitud y periodo) y `GET /api/mapa/posicion?t=` (dónde está el UE y a qué distancia del gNB).
- `escenario.yaml`: plano ilustrativo en metros, gNB en el rack y ruta por el laboratorio, el pasillo y el aula. Para T35 se edita o se indica otro con `NEMOTEL_MAPA`; se valida al leerlo y el error dice qué falla.
- La posición depende solo del reloj: todas las pantallas ven lo mismo y la pantalla lo anima con la misma cuenta que el backend.
- SVG sin dependencias ni internet: anillos de 5, 10 y 15 m, ruta, estela, distancia al gNB, tramo y avance; pausa y velocidad ×1, ×2, ×4 solo en la vista.

## Módulo

- [ ] Logs
- [ ] Seguridad UE
- [ ] Asistente
- [x] Salud / base del proyecto (módulo nuevo: Mapa)

## Lista de comprobación

- [ ] `pytest` pasa en mi equipo (desde `backend/`). Las pruebas sin FastAPI pasan; las de rutas las ejecuta el flujo «Pruebas».
- [ ] Solo he tocado las carpetas de mi módulo (si he tocado una zona compartida, lo explico abajo).
- [x] El contrato (`schemas.py`) está definido y lo opcional es opcional.
- [ ] Hay datos de ejemplo (`collectors/mock.py`) coherentes entre sí y con `source="mock"`. (No hace falta: el escenario es el mismo con datos de ejemplo y reales.)
- [x] Hay pruebas de las rutas, incluido el caso de error (404).
- [x] Un dato que no responde es `nodata`, nunca `ok`.
- [x] El frontend usa los componentes de `frontend/js/shared/` y los estados con icono y texto.
- [x] Mis estilos están en `frontend/css/<id>.css` y declarados en `styles` del módulo, sin editar `index.html`.
- [x] Si añado dependencias, están al final de `backend/requirements.txt` bajo un comentario con el nombre del módulo. (No añade ninguna.)
- [x] He probado la pantalla en el navegador (`http://127.0.0.1:8000/`).

## Zonas compartidas tocadas (si las hay)

- `frontend/js/modules/registry.js`: una línea para la pestaña (atajo `g m`), como permite `docs/MODULOS.md` §6.
- `backend/tests/test_frontend.py`: la lista de pestañas esperadas incluye `mapa`.

## Cómo probarlo

```bash
cd backend && ./.venv/bin/pytest tests/test_mapa.py tests/test_frontend.py
```

```bash
scripts/arrancar.sh --mock
```

`http://127.0.0.1:8000/#mapa`.


🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01Upfo97YTXFmx4VGmSqP98c