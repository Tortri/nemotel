## Qué cambia

T24: la secuencia de arranque queda registrada con una marca de tiempo por paso: parar lo anterior → lanzar el gNB → «gNB started» → N2 con el AMF → ruta y espacio de nombres → lanzar el UE → IP del UE → túnel → ping al core.

- `secuencia.py` apunta cada paso con su inicio, fin y duración, y el total. Los pasos esperados aparecen como pendientes desde el principio y los que no hacen falta, como omitidos.
- La secuencia en curso, o la última, llega en `GET /control` y se guarda en el historial (tabla `secuencias`). Se conserva hasta el siguiente intento, también tras reiniciar el backend. `GET /secuencias` da los últimos arranques.
- Panel «Secuencia de arranque»: lista numerada con estado, duración y tiempo desde el inicio de cada paso, el total, y los arranques anteriores con la media de los correctos.
- Un ping que falla es un aviso, no un error. La espera de «gNB started» y la de N2 son ahora dos pasos, con los mismos 90 s entre los dos.

**Depende de** `feat/configuracion-lab`. Revisad solo el último commit.

## Módulo

- [ ] Logs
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

Ninguna.

## Cómo probarlo

```bash
cd backend && ./.venv/bin/pytest tests/test_seguridad_ue_real.py -k secuencia
```

Con datos de ejemplo hay cuatro secuencias (una fallida): `scripts/arrancar.sh --mock` y `http://127.0.0.1:8000/#seguridad-ue` → «Secuencia de arranque». Con el laboratorio: `sudo scripts/arrancar.sh` (con `NEMOTEL_SEGURIDAD_CONTROL=1`) y «Iniciar UE».


🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01Upfo97YTXFmx4VGmSqP98c