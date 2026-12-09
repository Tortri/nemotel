## Qué cambia

T21: cada tarjeta de Salud enseña las IPs y puertos de su componente, comprobados en vivo.

- `collectors/direcciones.py`: lo esperado sale de `nemotel.env` (valores de la guía por defecto) y se comprueba: IP del gNB en una interfaz del equipo, mensajes del WebSocket de métricas, IP del contenedor del core (AMF N2 38412/SCTP, UPF N3 2152/UDP), `ogstun` (N6) dentro del contenedor, IP del UE en `tun_srsue` (necesita `sudo`) y ruta a los UEs; en el host, sus interfaces y si Grafana responde. Lo que no se puede comprobar queda «sin datos», nunca «correcto». Se comprueba como mucho cada 10 s.
- `schemas.py`: campo opcional `addresses` en `Tarjeta`. Sin comprobador no cambia nada de lo que había.
- `cards.js` y `salud.css`: bloque «Direcciones» en cada tarjeta, con insignia y motivo si algo no se ve.

**Va encima de la rama `salud`** (toca los mismos ficheros). Hasta que se fusione, este pull request enseña también sus commits. Revisad solo el último.

## Módulo

- [ ] Logs
- [ ] Seguridad UE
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
- [x] Si añado dependencias, están al final de `backend/requirements.txt` bajo un comentario con el nombre del módulo. (No añade ninguna; usa `psutil`, que ya estaba.)
- [x] He probado la pantalla en el navegador (`http://127.0.0.1:8000/`).

## Zonas compartidas tocadas (si las hay)

Es el módulo de Borja (Salud): `schemas.py`, `collectors/real.py`, `collectors/mock.py`, `collectors/direcciones.py` (nuevo), `frontend/js/modules/salud/cards.js` y `frontend/css/salud.css`.

## Cómo probarlo

```bash
cd backend && ./.venv/bin/pytest tests/test_salud_direcciones.py tests/test_real.py
```

```bash
scripts/arrancar.sh --mock
```

Con el laboratorio: `scripts/arrancar.sh` (con `sudo` también se ve la IP del UE).


🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01Upfo97YTXFmx4VGmSqP98c