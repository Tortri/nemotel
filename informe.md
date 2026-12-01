---
titulo: NEMOTEL · Informe del backend de Salud (Fase 0)
fecha: 2026-12-02
tags: [nemotel, backend, fastapi, 5g, salud]
estado: borrador
---

# NEMOTEL · Informe del backend de Salud (Fase 0)

> [!abstract] Resumen
> NEMOTEL es una consola web de control para una red 5G privada de laboratorio (gNB OCUDU + Core Open5GS + UEs srsue). Este informe explica el esqueleto del backend creado en la Fase 0: qué contiene cada carpeta y cada fichero, cómo se conecta todo, qué falta por hacer y cuáles son los siguientes pasos.

## 1. Contexto y objetivo

La propuesta de trabajo de ARM plantea una interfaz gráfica de control que unifique cuatro funciones, cada una en su pestaña:

| Pestaña | Qué hace | Rama de trabajo |
|---|---|---|
| Salud | Estado en tiempo real de la infraestructura (CPU, RAM, disco, conectividad) con detalle por gNB, Core y proceso | `main` |
| Logs | Detecta errores del sistema, muestra su historial y la solución que anotó el administrador | `feat/logs` |
| Seguridad UE | Detecta UEs maliciosos (p. ej. DDoS) con aprendizaje automático y puede limitarlos o bloquearlos | `feat/seguridad-ue` |
| Asistente | Chatbot con un agente que aplica cambios de configuración en lenguaje natural | `feat/asistente` |

El primer módulo en construirse es **Salud**, y es el que da forma a la base común del proyecto.

> [!note] Criterio de diseño
> Cada pestaña es un módulo independiente. El equipo puede repartirse el trabajo en ramas distintas sin pisarse, porque cada módulo vive en su propia carpeta y se descubre solo.

## 2. Arquitectura prevista para Salud

```mermaid
flowchart TD
    A[srsRAN / OCUDU gNB] -- JSON por WebSocket --> B[Backend NEMOTEL]
    C[Open5GS Core] -- /metrics HTTP --> P[Prometheus]
    D[Host y contenedores] -- node_exporter / process-exporter --> P
    P -- consultas PromQL --> B
    B -- API REST + WebSocket --> F[Frontend]
```

Ideas clave:

- **Dos vías de datos.** Las cifras en vivo llegan por el WebSocket del gNB y por consultas de último valor; las gráficas históricas se piden a Prometheus.
- **El estado se calcula en el servidor.** El backend decide si cada métrica está bien, en aviso o en crítico. Así hay una sola fuente de verdad y el frontend solo pinta.
- **"Sin datos" no es "Correcto".** Si una sonda deja de responder, pasa a gris, nunca a verde.

## 3. Estructura del proyecto

```
nemotel/
├─ backend/                      ← el servidor (lo único con código)
│  ├─ requirements.txt
│  ├─ pytest.ini
│  ├─ app/
│  │  ├─ __init__.py
│  │  ├─ main.py                 ← punto de entrada
│  │  ├─ core/
│  │  │  ├─ __init__.py
│  │  │  └─ config.py            ← ajustes por variables de entorno
│  │  └─ modules/
│  │     ├─ __init__.py
│  │     └─ salud/
│  │        ├─ __init__.py
│  │        └─ router.py         ← rutas del módulo Salud
│  └─ tests/
│     └─ test_salud_meta.py
├─ frontend/                     ← vacío (README)
├─ design/                       ← referencia visual
│  ├─ stitch/                    ← DESIGN.md y las 4 pantallas
│  └─ logo/                      ← SVG y componentes React
├─ README.md
├─ CONTRIBUTING.md
└─ .gitignore
```

## 4. Qué hace cada fichero

### 4.1 Raíz del repositorio

- **`README.md`**: portada. Qué es NEMOTEL, la tabla de pestañas, la estructura y cómo arrancar y probar el backend.
- **`CONTRIBUTING.md`**: normas de equipo. Ramas por funcionalidad, `main` protegida, cómo se organizan los módulos y qué carpetas son compartidas (`core/` y `design/`).
- **`.gitignore`**: ficheros que git no guarda. Los importantes son `.venv/` (entorno de Python, se regenera), `__pycache__/` (temporales), `.env` (donde irían contraseñas, nunca deben subirse) y `node_modules/` (frontend futuro).

### 4.2 `backend/app/main.py` · el punto de entrada

Hace tres cosas:

1. **Crea la aplicación** con `FastAPI(...)`. FastAPI es el framework que convierte funciones de Python en rutas web.
2. **Define `/api/health`**, que responde `{"status": "ok"}`. Sirve para comprobar que el servidor está vivo.
3. **Descubre los módulos automáticamente.** La función `_montar_modulos()` recorre `app/modules/` y, por cada carpeta que tenga un `router.py`, monta sus rutas bajo `/api/<nombre-de-la-carpeta>`. Cuando un compañero cree `modules/logs/router.py`, sus rutas aparecerán sin tocar `main.py`.

> [!tip] Detalle del código
> Si una carpeta no tiene `router.py`, se ignora (módulo en preparación). Pero si el `router.py` existe y falla por dentro, el error se muestra. Así no se esconden fallos reales.

### 4.3 `backend/app/core/config.py` · los ajustes

Una clase `Settings` con cuatro valores y su valor por defecto:

| Ajuste | Variable de entorno | Por defecto |
|---|---|---|
| Nombre del nodo | `NEMOTEL_NODE_NAME` | `lab-arm-edge01` |
| PLMN | `NEMOTEL_PLMN` | `00101` |
| Lista de gNB | `NEMOTEL_GNBS` | `gnb0` |
| Intervalo de telemetría (ms) | `NEMOTEL_TELEMETRY_INTERVAL_MS` | `1000` |

Se pueden cambiar sin tocar código. Por ejemplo, `NEMOTEL_GNBS=gnb0,gnb1` declara dos gNB. La función `get_settings()` devuelve los ajustes leídos.

### 4.4 `backend/app/modules/salud/router.py` · el primer módulo

- `router = APIRouter()` es el conjunto de rutas del módulo.
- `class Meta(BaseModel)` describe la forma de la respuesta con **Pydantic**, que valida los datos: si algo no encaja con esa forma, falla en lugar de enviar basura.
- `@router.get("/meta")` registra la ruta. `main.py` le añade el prefijo, así que la dirección final es **`/api/salud/meta`**.
- La función `meta()` lee los ajustes y devuelve un `Meta`; FastAPI lo convierte a JSON.

### 4.5 Los ficheros `__init__.py`

Hay seis y están vacíos a propósito. Indican a Python que esa carpeta es un paquete. Sin ellos fallarían las importaciones entre carpetas y el descubrimiento automático de módulos.

### 4.6 `backend/requirements.txt`

| Librería | Para qué sirve | ¿Se usa ya? |
|---|---|---|
| `fastapi` | Framework web | Sí |
| `uvicorn` | Servidor que ejecuta la aplicación | Sí |
| `pydantic` | Validar y describir datos | Sí |
| `pytest` | Ejecutar las pruebas | Sí |
| `httpx` | Peticiones web; lo exigen las pruebas y servirá para consultar Prometheus | Indirectamente |
| `websockets` | Conectar con el gNB y emitir en directo al frontend | No (fases 4-5) |
| `psutil` | Leer información de procesos del sistema | No (fase 4) |
| `pyyaml` | Leer el fichero de umbrales | No (fase 3) |

> [!warning] Dependencias adelantadas
> `websockets`, `psutil` y `pyyaml` se incluyeron por adelantado para las fases siguientes. Hoy no se usan.

### 4.7 `backend/pytest.ini` y `backend/tests/test_salud_meta.py`

- El test usa `TestClient`, que ejecuta la aplicación dentro de la propia prueba, sin arrancar el servidor. Comprueba que `/api/health` responde `ok` y que `/api/salud/meta` devuelve PLMN `00101`, un solo gNB (`gnb0`) y 1000 ms de intervalo.
- `pytest.ini` indica dónde están las pruebas (`tests`) y que `backend/` es la raíz de importación, para que funcione `from app.main import app`.

### 4.8 `design/` y `frontend/`

- **`design/stitch/`**: lo descargado de Stitch. `5g_noc_precision_console/DESIGN.md` es la guía visual estricta (colores, tipografías Inter y JetBrains Mono, rejilla de 4 px, radios, estados). Las carpetas por pantalla (`salud_del_sistema`, `logs_de_red`, `seguridad_ue`, `asistente_de_configuraci_n`) contienen el HTML y una captura.
- **`design/logo/`**: SVG del logo NEMO/NEMOTEL en versión clara y oscura, y componentes React. Su README avisa de que el texto NEMOTEL depende de la fuente Inter.
- **`frontend/`**: solo un `README` que indica que está pendiente.

> [!note] Incoherencia de marca
> El diseño de Stitch muestra "5G NOC" y "CORE 5G SA", mientras que el logo es NEMO/NEMOTEL. El frontend usará el logo.

## 5. Cómo viaja una petición

```mermaid
sequenceDiagram
    participant N as Navegador
    participant U as uvicorn
    participant F as FastAPI
    participant R as salud/router.py
    participant C as config.py
    N->>U: GET /api/salud/meta
    U->>F: entrega la petición
    F->>R: prefijo /api/salud + ruta /meta
    R->>C: get_settings()
    C-->>R: ajustes (variables de entorno o valores por defecto)
    R-->>F: Meta validado por Pydantic
    F-->>N: JSON
```

## 6. Estado de git

- Repositorio local en `~/Documentos/GitHub/nemotel`, rama `main`.
- Un único commit local: `34e3a06 Estructura inicial de NEMOTEL`.
- **No se ha subido nada a GitHub.** Falta crear el repositorio remoto (la herramienta `gh` no estaba instalada).
- Este `informe.md` está sin añadir a git.

## 7. Qué datos pide la pantalla de Salud

El diseño de Stitch define qué necesita mostrar la pantalla. Esa es la lista de lo que el backend deberá proporcionar:

| Bloque de la pantalla | Datos | Fuente prevista |
|---|---|---|
| Aviso global | "14/14 subsistemas, 1 Aviso, 1 Sin datos" y su motivo | Evaluador propio (peor estado de las sondas) |
| Tarjeta gNB | RAM residente, CPU, disco `/var`, tendencia de RAM a 15 min | `process-exporter` + `node_exporter` |
| Tarjeta Core | CPU, RAM, UEs registrados, sesiones PDU | `process-exporter` + `/metrics` de Open5GS |
| Tarjeta UEs | UEs en celda, bitrate total, BLER medio, rendimiento PDSCH | WebSocket JSON del gNB |
| Tarjeta Host | CPU, RAM, temperatura SoC, enlace SFP+ | `node_exporter` |
| Inspección de proceso | PID, hilos, política RT, memoria, E/S, uptime, reinicios | `process-exporter` + lectura de `/proc` |
| Tabla de comprobaciones | 6 sondas con valor, umbrales y estado | YAML de umbrales + evaluador |
| Tabla de UEs | RNTI, IMSI, SNR, BLER, MCS, bajada/subida | WebSocket del gNB |
| Pie y cabecera | Retención de 24 h, ciclo de 1000 ms, PLMN, "Forzar sincronización" | Configuración del backend |

### 7.1 Diferencias entre el diseño y el laboratorio

El diseño parece pensado para hardware real, y el laboratorio usa radio virtual ZeroMQ sobre WSL:

- **No existen hoy:** sincronización GPS/1PPS, sonda RRU, enlace SFP+, temperatura del SoC, y probablemente el segundo gNB (`gnb1`).
- **Dudoso:** "E/S lectura (SDR)". Con ZeroMQ ese tráfico va por sockets, no por disco.
- **Sin fuente clara:** el IMSI de cada UE. El JSON del gNB suele traer el RNTI; falta verificar si trae el IMSI.
- **Textos de ejemplo:** "OAI CU/DU v2024.w12" y "Open5GS v2.7.1" no corresponden al laboratorio (OCUDU y Open5GS v2.7.6).

> [!tip] Propuesta
> Cada sonda llevará una marca `applicable` en el YAML. Las que no existan en el laboratorio se muestran como "No aplica" y no cuentan en el estado global. "Sin datos" se reserva para una sonda que debería responder y no lo hace.

## 8. Hoja de ruta del backend de Salud

| Fase | Qué se hace | Cómo se comprueba |
|---|---|---|
| 0 | Herramientas y esqueleto del repositorio (**hecho, pendiente de probar**) | `uvicorn` arranca, `/docs` abre y `pytest` pasa |
| 1 | Contrato de datos (`schemas.py`) y fuente `mock` con los números de la captura | `curl` devuelve el JSON de ejemplo; el frontend puede empezar |
| 2 | Prometheus con retención de 24 h, `node_exporter` y `process-exporter` | Los objetivos aparecen en verde y la consulta de CPU del gNB devuelve datos |
| 3 | `thresholds.yaml`, evaluador y pruebas | Pruebas de estado, "peor de" y `nodata`/`na` |
| 4 | Recolectores reales: PromQL por tarjeta, lectura de `/proc`, cliente del WebSocket del gNB con reconexión | Los valores reales sustituyen a los de ejemplo |
| 5 | WebSocket de salida, marca de obsolescencia y "Forzar sincronización" | El frontend se actualiza cada segundo y se puede pausar |
| 6 | Contenedor, CORS, arranque en el compose común e integración continua | Todo levanta con un solo comando |

### 8.1 Forma de cada valor (contrato previsto)

```json
{
  "value": 91.0,
  "unit": "%",
  "state": "warning",
  "thresholds": { "warn": 80, "crit": 90 },
  "ts": "2026-12-01T21:46:00Z",
  "source": "process-exporter"
}
```

Estados posibles: `ok`, `warning`, `serious`, `critical`, `nodata` y `na`. Si un dato supera su tiempo máximo sin actualizarse, el backend lo pasa a `nodata` aunque el último valor fuera bueno.

### 8.2 Rutas previstas

- `GET /api/salud/meta`: nodo, PLMN, lista de gNB e intervalo de telemetría (**ya existe**).
- `GET /api/salud/overview`: aviso global y las cuatro tarjetas.
- `GET /api/salud/process/{nombre}`: inspección de un proceso.
- `GET /api/salud/ues`: tabla de UEs.
- `GET /api/salud/series`: histórico para sparklines y ventanas de 15 min, 1 h y 24 h.
- `WS /api/salud/stream`: empuja el estado cada segundo.
- `POST /api/salud/sync`: el botón "Forzar sincronización".

## 9. Pasos inmediatos

### Paso 1 · Arrancar y probar lo que hay

```bash
cd ~/Documentos/GitHub/nemotel/backend && python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

```bash
pytest
```

Debe indicar que pasan 2 pruebas. Después, el servidor:

```bash
uvicorn app.main:app --reload
```

Abrir `http://127.0.0.1:8000/docs`: aparece la documentación automática de la API y se puede probar `/api/salud/meta` con un botón.

### Paso 2 · Ver la configuración en acción

Parar el servidor con `Ctrl+C` y arrancarlo cambiando un ajuste:

```bash
NEMOTEL_GNBS=gnb0,gnb1 uvicorn app.main:app --reload
```

Comprobar en `/api/salud/meta` que `gnbs` tiene ahora dos valores.

### Paso 3 · Subir a GitHub

1. Crear en GitHub un repositorio `nemotel`, preferiblemente privado y **sin** README, `.gitignore` ni licencia.
2. Conectarlo y subir (sustituir la URL):

```bash
git remote add origin https://github.com/TU_USUARIO/nemotel.git
```

```bash
git push -u origin main
```

### Paso 4 · Fase 1: el contrato de datos

Escribir `schemas.py`: define cómo es una métrica (valor, unidad, estado, umbrales, marca de tiempo) y los estados posibles. Va primero porque, una vez fijada la forma de los datos, el frontend y el backend se pueden construir en paralelo, y el frontend puede usar datos de ejemplo sin esperar al laboratorio.

## 10. Glosario

| Término | Significado |
|---|---|
| **Backend** | El servidor: recoge datos, calcula estados y los ofrece por una API |
| **API / endpoint** | Conjunto de direcciones web a las que se pide información; cada una es un endpoint |
| **FastAPI** | Framework de Python para crear APIs |
| **uvicorn** | Servidor que ejecuta una aplicación FastAPI |
| **Router** | Grupo de rutas de un módulo, que se monta bajo un prefijo |
| **Pydantic** | Librería que define la forma de los datos y los valida |
| **Entorno virtual (`venv`)** | Carpeta aislada con las librerías del proyecto |
| **pytest** | Herramienta para ejecutar pruebas automáticas |
| **Prometheus** | Base de datos de series temporales que guarda métricas a lo largo del tiempo |
| **Exporter** | Programa que expone métricas de un sistema para que Prometheus las recoja |
| **PromQL** | Lenguaje de consulta de Prometheus |
| **WebSocket** | Conexión abierta que permite enviar datos en directo sin volver a preguntar |
| **PLMN** | Identificador de la red móvil (aquí `00101`) |
| **RNTI** | Identificador temporal de un UE dentro de una celda |
| **BLER / SNR / MCS** | Tasa de error de bloques / relación señal-ruido / esquema de modulación y codificación |

## 11. Puntos abiertos

- [ ] Crear el repositorio remoto en GitHub y subir `main`.
- [ ] Confirmar que `pytest` pasa y que `/docs` abre.
- [ ] Decidir cómo tratar las sondas que no existen en el laboratorio (propuesta: marca `applicable`, "No aplica").
- [ ] Averiguar si el JSON del gNB trae el IMSI del UE o solo el RNTI.
- [ ] Verificar si Open5GS tiene activado el bloque `metrics` en su configuración.
- [ ] Capturar un mensaje JSON real del gNB (WebSocket `172.19.1.1:8001`) para fijar sus claves.
- [ ] Definir los umbrales concretos tras observar el sistema sano con carga.
- [ ] Instalar Node.js (necesario para el frontend y para validar la paleta de colores).

## 12. Notas para la memoria

- La decisión de **contrato primero** permite trabajar en equipo y probar sin el laboratorio.
- El **descubrimiento automático de módulos** reduce los conflictos de git entre compañeros.
- Calcular el **estado en el servidor** da una sola fuente de verdad y permite probar las reglas con pruebas automáticas.
- **"Sin datos" distinto de "Correcto"**: un monitor que se vuelve verde cuando deja de recibir datos es peor que uno que se pone en rojo.
- Se parte del stack oficial de srsRAN/OCUDU (Telegraf, InfluxDB y Grafana) ya funcionando en el laboratorio y se integra en una arquitectura unificada con Prometheus. Grafana se mantiene como herramienta de análisis técnico profundo.
