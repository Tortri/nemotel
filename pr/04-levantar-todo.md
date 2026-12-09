## Qué cambia

T15: «Levantar todo» y «Detener todo» en el panel «Laboratorio» de Seguridad UE, lo que hacen `lab.sh start` y `lab.sh stop`.

- **Levantar todo:** core si está parado, red de métricas de Grafana si el gNB la usa, la secuencia del UE (gNB recién arrancado, N2, UE, IP, túnel y ping), reinicio de Telegraf y NAT para salir a Internet. Lo que ya estaba en marcha no se toca. Todo queda en la secuencia de arranque (T24).
- **Detener todo:** simulador, UE y gNB; guarda los logs de la sesión con el mismo formato y la misma marca que `lab.sh` (`archivo.guardar_sesion`), así que nunca se guarda dos veces; quita el NAT. El core sigue en marcha, como supone el plan.
- **Detener todo y el core:** además `docker compose down` de Grafana y del core, ruta a los UEs y espacio de nombres.
- Los dos «Detener» piden una segunda pulsación.

La tarea T15 es de Borja en el plan; esta es una propuesta que él puede revisar o cambiar.

**Depende de** `feat/seguridad-ue-secuencia`. Revisad solo el último commit.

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
cd backend && ./.venv/bin/pytest tests/test_seguridad_ue_real.py -k "levantar or detener or guardar_sesion"
```

Con el laboratorio (core parado o en marcha): `sudo scripts/arrancar.sh` con `NEMOTEL_SEGURIDAD_CONTROL=1`, pestaña Seguridad UE → «Levantar todo», mirar «Secuencia de arranque», y después «Detener todo»: la sesión aparece en `Logs/old/`.


🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01Upfo97YTXFmx4VGmSqP98c