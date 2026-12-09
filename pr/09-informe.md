## Qué cambia

`informe.md`: nueva sección 13 «Módulo Seguridad UE» (fuentes de datos, reglas, control del laboratorio con «Levantar todo» y «Detener todo», secuencia de arranque con tiempos, simulador y acciones, historial, instalación en nativo o VM, seguridad, pruebas, limitaciones y en qué rama está cada parte). El registro de avance pasa a ser la sección 14.

Se inserta antes del registro de avance para no chocar con lo que `salud` y `feat/asistente` añaden al final. Al fusionar con `salud`, el resumen del principio («La sección 13 recoge el registro de avance») debería decir 14.

## Módulo

- [ ] Logs
- [x] Seguridad UE
- [ ] Asistente
- [ ] Salud / base del proyecto

## Lista de comprobación

- [x] `pytest` pasa en mi equipo (desde `backend/`). (Solo cambia el informe.)
- [ ] Solo he tocado las carpetas de mi módulo (si he tocado una zona compartida, lo explico abajo).
- [x] El contrato (`schemas.py`) está definido y lo opcional es opcional.
- [x] Hay datos de ejemplo (`collectors/mock.py`) coherentes entre sí y con `source="mock"`.
- [x] Hay pruebas de las rutas, incluido el caso de error (404).
- [x] Un dato que no responde es `nodata`, nunca `ok`.
- [x] El frontend usa los componentes de `frontend/js/shared/` y los estados con icono y texto.
- [x] Mis estilos están en `frontend/css/<id>.css` y declarados en `styles` del módulo, sin editar `index.html`.
- [x] Si añado dependencias, están al final de `backend/requirements.txt` bajo un comentario con el nombre del módulo.
- [ ] He probado la pantalla en el navegador (`http://127.0.0.1:8000/`). (No cambia la pantalla.)

## Zonas compartidas tocadas (si las hay)

`informe.md` (documento común).

## Cómo probarlo

Leer la sección 13 de `informe.md`.


🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01Upfo97YTXFmx4VGmSqP98c