# Cómo colaborar en NEMOTEL

## Idea general

Cada pestaña de la aplicación es un módulo independiente. Trabajáis en vuestra carpeta
y casi nunca tocáis ficheros comunes, así se evitan los conflictos.

## Ramas

- `main` está protegida: solo se cambia con pull request revisada por otra persona.
- Cada funcionalidad se desarrolla en su rama: `feat/logs`, `feat/seguridad-ue`, `feat/asistente`.
- Actualizad vuestra rama desde `main` a menudo (al menos una vez por semana):

```bash
git fetch origin && git merge origin/main
```

## Módulos del backend

- Cada módulo vive en `backend/app/modules/<nombre>/` y expone un `router` en `router.py`.
- `app/main.py` descubre los módulos solo: no hay que registrar nada a mano.
- Prefijo de la API por módulo: `/api/<nombre>/...`.
- Las pruebas de cada módulo van en `backend/tests/`.

## Módulos del frontend

- Cada pestaña es una carpeta en `frontend/js/modules/<id>/` con un `index.js` que exporta por defecto
  `{ mount(container, { store, toast }) → { unmount() } }`.
- Para añadir una pestaña solo se toca una línea de `frontend/js/modules/registry.js`.
- Los módulos hablan con la cabecera y la barra lateral a través del `store`, nunca directamente.
- El detalle está en `frontend/README.md`.

## Zonas compartidas

`backend/app/core/`, `frontend/js/core/`, `frontend/js/shared/`, `frontend/js/shell/`, `frontend/css/` y
`design/` los toca solo quien mantiene la base. Si necesitáis algo ahí, abrid una issue.

## Convenciones

- Mensajes de commit en español, en imperativo y cortos: `Añade endpoint de overview`.
- Todo cambio de lógica lleva su prueba.
- Los textos de la interfaz siguen la guía de `design/stitch/5g_noc_precision_console/DESIGN.md`.
