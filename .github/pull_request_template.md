## Qué cambia

<!-- Una o dos frases: qué módulo y qué se añade o corrige. -->

## Módulo

- [ ] Logs
- [ ] Seguridad UE
- [ ] Asistente
- [ ] Salud / base del proyecto

## Lista de comprobación

- [ ] `pytest` pasa en mi equipo (desde `backend/`).
- [ ] Solo he tocado las carpetas de mi módulo (si he tocado una zona compartida, lo explico abajo).
- [ ] El contrato (`schemas.py`) está definido y lo opcional es opcional.
- [ ] Hay datos de ejemplo (`collectors/mock.py`) coherentes entre sí y con `source="mock"`.
- [ ] Hay pruebas de las rutas, incluido el caso de error (404).
- [ ] Un dato que no responde es `nodata`, nunca `ok`.
- [ ] El frontend usa los componentes de `frontend/js/shared/` y los estados con icono y texto.
- [ ] Mis estilos están en `frontend/css/<id>.css` y declarados en `styles` del módulo, sin editar `index.html`.
- [ ] Si añado dependencias, están al final de `backend/requirements.txt` bajo un comentario con el nombre del módulo.
- [ ] He probado la pantalla en el navegador (`http://127.0.0.1:8000/`).

## Zonas compartidas tocadas (si las hay)

<!-- Núcleo, shell, componentes comunes, diseño… y por qué ha hecho falta. -->

## Cómo probarlo

<!-- Comandos o pasos para ver el cambio funcionando. -->
