# NEMOTEL

Consola web de control para una red 5G privada de laboratorio (gNB OCUDU + Core Open5GS + UEs srsue).
Unifica cuatro módulos, cada uno en su pestaña:

| Pestaña | Estado | Rama de trabajo |
|---|---|---|
| Salud | En desarrollo | `main` |
| Logs | Pendiente | `feat/logs` |
| Seguridad UE | Pendiente | `feat/seguridad-ue` |
| Asistente | Pendiente | `feat/asistente` |

## Estructura

```
nemotel/
├─ backend/        API en FastAPI. Un paquete por módulo en app/modules/
├─ frontend/       Interfaz (pendiente)
├─ design/         Referencia visual: DESIGN.md, pantallas y logo
├─ CONTRIBUTING.md Cómo colaborar (ramas, módulos, convenciones)
└─ README.md
```

## Arrancar el backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- Documentación interactiva de la API: <http://127.0.0.1:8000/docs>
- Comprobación de vida: <http://127.0.0.1:8000/api/health>

## Probar

```bash
cd backend
pytest
```

## Diseño

La referencia visual estricta es `design/stitch/5g_noc_precision_console/DESIGN.md`.
El logo (NEMO / NEMOTEL) está en `design/logo/`.
