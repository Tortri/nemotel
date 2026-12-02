---
titulo: NEMOTEL · Informe de Salud: backend y frontend
fecha: 2026-12-02
tags: [nemotel, backend, fastapi, 5g, salud]
estado: en curso
actualizado: 2026-12-02
---

# NEMOTEL · Informe de Salud: backend y frontend

> [!abstract] Resumen
> NEMOTEL es una consola web de control para una red 5G privada de laboratorio (gNB OCUDU + Core Open5GS + UEs srsue). Este informe explica el esqueleto del backend creado en la Fase 0 (ya probado), la Fase 1 (contrato de datos, datos de ejemplo y rutas), la configuración de la Fase 2 y el frontend de la pantalla de Salud (sobre datos de ejemplo): qué contiene cada carpeta y cada fichero, cómo se conecta todo, qué falta por hacer y cuáles son los siguientes pasos. La sección 13 recoge el registro de avance con las pruebas realizadas.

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
│  │        ├─ router.py         ← rutas del módulo Salud
│  │        ├─ schemas.py        ← contrato de datos (Fase 1)
│  │        └─ collectors/
│  │           ├─ __init__.py
│  │           └─ mock.py        ← datos de ejemplo (Fase 1.3)
│  └─ tests/
│     ├─ test_salud_meta.py
│     ├─ test_salud_schemas.py
│     ├─ test_salud_bloques.py
│     ├─ test_salud_mock.py
│     ├─ test_salud_rutas.py
│     └─ test_frontend.py
├─ deploy/                       ← pila de monitorización (Fase 2)
│  ├─ compose.monitoring.yml
│  ├─ prometheus/prometheus.yml
│  ├─ process-exporter/config.yml
│  └─ verificar_fase2.sh
├─ frontend/                     ← interfaz web (HTML, CSS y JavaScript sin compilar)
│  ├─ index.html
│  ├─ css/                       ← tokens, base, shell, components, salud
│  ├─ assets/                    ← logotipo NEMO / NEMOTEL
│  └─ js/
│     ├─ main.js                 ← arranque y enrutado por módulos
│     ├─ config.js
│     ├─ core/                   ← api, stream, store, dom, iconos, formato, estados, tema
│     ├─ shared/                 ← componentes comunes (barra, panel, controles…)
│     ├─ shell/                  ← cabecera, barra lateral, atajos, avisos
│     └─ modules/
│        ├─ registry.js          ← lista de pestañas
│        ├─ salud/               ← pantalla de Salud (implementada)
│        └─ logs/ seguridad-ue/ asistente/   ← vistas «en desarrollo»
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

### 4.9 `backend/app/modules/salud/schemas.py` · el contrato de datos (Fase 1.1)

Define **la forma** de lo que devolverá la API de Salud. Se escribe antes de conectar datos reales porque, una vez fijada la forma, el frontend y el backend se pueden construir en paralelo y el frontend puede trabajar con datos de ejemplo.

```python
class Estado(str, Enum):
    ok = "ok"              # correcto
    warning = "warning"    # aviso
    serious = "serious"    # grave (fallo funcional, caída de enlace)
    critical = "critical"  # crítico
    nodata = "nodata"      # debería responder y no lo hace
    na = "na"              # no aplica en este laboratorio


class Umbrales(BaseModel):
    warn: float | None = None
    crit: float | None = None


class Metrica(BaseModel):
    value: float | str | None
    unit: str | None = None
    state: Estado
    thresholds: Umbrales | None = None
    ts: datetime
    source: str
```

| Pieza | Para qué sirve |
|---|---|
| `Estado` | Lista cerrada de valores permitidos. Un estado que no exista (`"verde"`, `"raro"`) se rechaza |
| `Umbrales` | Límite de aviso y límite crítico; ambos opcionales porque algunas sondas no tienen límites numéricos |
| `Metrica` | Unidad básica de la pantalla: valor, unidad, estado, umbrales, marca de tiempo y origen del dato |

> [!note] Decisiones de diseño
> - Los seis estados salen del diseño: los cuatro de telemetría (correcto, aviso, grave, crítico) más `nodata` y `na`, que se distinguen a propósito.
> - `serious` (grave) no sale de un umbral numérico: se asignará a mano en casos como una caída de enlace. Los umbrales solo producirán `warning` y `critical`.
> - `value` admite número, texto (por ejemplo "Señal fijada (Lock)") o nada.
> - Pendiente para la Fase 3: algunos umbrales son "por encima de" (uso de RAM) y otros "por debajo de" (espacio libre en disco). El modelo actual todavía no distingue el sentido.

### 4.10 `backend/tests/test_salud_schemas.py` · pruebas del contrato

| Prueba | Qué comprueba |
|---|---|
| `test_estados_son_exactamente_los_seis_del_diseno` | La lista de estados es exactamente `ok`, `warning`, `serious`, `critical`, `nodata`, `na` |
| `test_metrica_valida_se_serializa_a_json` | Una métrica válida se convierte a JSON con estado, valor, umbrales y fecha esperados |
| `test_estado_inventado_se_rechaza` | Un estado como `"raro"` provoca un error de validación que menciona `state` |
| `test_el_estado_se_acepta_como_texto_valido` | El texto `"critical"` se convierte en el estado `Estado.critical` |
| `test_el_valor_admite_numero_texto_o_nada` (×3) | `value` acepta `26.4`, un texto y `None` |
| `test_umbrales_son_opcionales` | Sin umbrales ni unidad, ambos quedan en `None` |

### 4.11 Modelos de los bloques de la pantalla (Fase 1.2)

Se añaden a `schemas.py` los modelos que corresponden a cada zona de la pantalla de Salud del diseño. Cada uno se apoya en `Metrica`, así que todos comparten la misma forma de valor, estado y origen.

| Modelo | Zona de la pantalla | Contenido principal |
|---|---|---|
| `Indicador` | Cualquier celda con una cifra | Una `Metrica` con `id` y `label` («RAM residente», «CPU carga»…) |
| `Punto` y `Serie` | Mini-gráficas (sparklines) | Título, resumen corto («Estable», «Óptimo») y lista de puntos con fecha y valor |
| `ResumenGlobal` | Aviso global superior | Estado, titular, detalle, subsistemas evaluados, total y recuento por estado |
| `Tarjeta` | Las cuatro tarjetas | `id` (`gnb`, `core`, `ues`, `host`), título, subtítulo, estado, indicadores y tendencia opcional |
| `Overview` | Respuesta de `GET /api/salud/overview` | Fecha, `global_status` y las tarjetas |
| `Proceso` | Inspección de proceso | Nombre, PID, hilos, política de planificación e indicadores (memoria, E/S, uptime, reinicios) |
| `Comprobacion` y `TablaComprobaciones` | Tabla de comprobaciones de salud | Filas (un `Indicador` con `detail`), número de sondas y nota |
| `UEConectado` y `TablaUEs` | Tabla de UEs | RNTI, IMSI opcional, SNR, BLER, MCS, bajada y subida, estado y motivo; totales de tráfico |

**Cómo se anidan los modelos** (de fuera hacia dentro):

```
Overview                                   ← respuesta de /overview
├─ ts
├─ global_status: ResumenGlobal            (state, headline, detail, evaluated, total, counts)
└─ cards: [Tarjeta × 4]
   ├─ id, title, subtitle, state
   ├─ indicators: [Indicador]              ← Indicador = Metrica + id + label
   └─ trend: Serie
      └─ points: [Punto(ts, value)]

Proceso                                    ← respuesta de /process/{nombre}
└─ indicators: [Indicador]

TablaComprobaciones                        ← respuesta de /comprobaciones
└─ rows: [Comprobacion]                    ← Comprobacion = Indicador + detail

TablaUEs                                   ← respuesta de /ues
└─ ues: [UEConectado]
```

> [!note] Decisiones de diseño
> - `Tarjeta.id` solo admite `gnb`, `core`, `ues` y `host` (tipo `Literal`): un identificador desconocido se rechaza.
> - El campo del aviso global se llama `global_status` porque `global` es una palabra reservada de Python.
> - En el recuento (`counts`), los estados se serializan como texto: `{"ok": 12, "warning": 1, "nodata": 1}`.
> - Los datos que pueden no estar disponibles son opcionales (`imsi`, `pid`, `hilos`, `policy`, `trend`), de modo que su ausencia no rompe la respuesta.
> - `Comprobacion` hereda de `Indicador`, que a su vez hereda de `Metrica`: una sonda «No aplica» o «Sin datos» usa los estados `na` y `nodata` ya definidos.

### 4.12 `backend/tests/test_salud_bloques.py` · pruebas de los bloques

| Prueba | Qué comprueba |
|---|---|
| `test_overview_se_serializa_con_cuatro_tarjetas` | `Overview` produce JSON con las tarjetas `gnb`, `core`, `ues` y `host`, y la serie de tendencia con 3 puntos |
| `test_el_recuento_global_usa_los_estados_como_texto` | `counts` sale como `{"ok": 12, "warning": 1, "nodata": 1}` |
| `test_tarjeta_con_id_desconocido_se_rechaza` | Un `id` como `router` da error de validación |
| `test_indicador_exige_etiqueta` | Un indicador sin `label` se rechaza |
| `test_punto_sin_valor_se_rechaza` | Un punto de serie sin `value` se rechaza |
| `test_proceso_admite_datos_que_no_se_pueden_leer` | `pid`, `threads` y `policy` pueden ser `None` |
| `test_comprobaciones_con_sonda_no_aplicable_y_sin_datos` | Filas con estados `na` y `nodata`, y su `detail` |
| `test_tabla_de_ues_admite_un_ue_sin_imsi` | Un UE sin IMSI es válido y el RNTI se serializa |
| `test_ue_con_snr_bajo_lleva_su_motivo` | Un UE en aviso conserva su `reason` |

### 4.13 `backend/app/modules/salud/collectors/mock.py` · datos de ejemplo (Fase 1.3)

Fuente de datos de ejemplo para desarrollar el frontend sin el laboratorio. Más adelante, en la Fase 4, los recolectores reales ocuparán su lugar en la misma carpeta `collectors/` y devolverán los mismos modelos.

| Función | Devuelve | Para qué ruta |
|---|---|---|
| `overview(ahora=None)` | `Overview`: aviso global y las cuatro tarjetas con sus tendencias | `GET /api/salud/overview` |
| `proceso(nombre, ahora=None)` | `Proceso` (solo existe `gnb`; otro nombre lanza `KeyError`) | `GET /api/salud/process/{nombre}` |
| `comprobaciones(ahora=None)` | `TablaComprobaciones` con 6 sondas | Tabla de comprobaciones |
| `ues(ahora=None)` | `TablaUEs` con 3 UEs | `GET /api/salud/ues` |

Todas aceptan `ahora` para fijar la fecha en las pruebas. Todos los valores llevan `source="mock"`.

**Ajustes sobre la captura del diseño**, para que los datos sean coherentes entre sí:

- **RAM del gNB al 87 %** (aviso, con límites 80 % y 90 %), en lugar del 91 % de la captura, que con esos límites sería crítico.
- **Totales calculados a partir de la tabla de UEs.** El bitrate total de bajada sale 47,2 Mb/s (28,9 + 14,1 + 4,2) y el BLER medio 0,63 %. La captura mostraba 84,2 Mb/s y 0,02 %, que no cuadraban con su propia tabla.
- **Etiquetas del laboratorio:** `OCUDU CU-DU`, Open5GS `v2.7.6`, banda `n3` y `SISO` (la captura decía OAI, n78 y MIMO 2x2).
- **Recuento global:** 14 subsistemas, con 11 correctos, 2 avisos (RAM del gNB y SNR del UE 4603) y 1 sin datos (sonda RRU). La captura decía «1 Aviso», pero mostraba dos elementos en aviso.
- La memoria residente del proceso (6,96 GB) no lleva umbrales propios: su estado de aviso viene del porcentaje de RAM, no del valor en GB.

### 4.14 `backend/tests/test_salud_mock.py` · pruebas de coherencia

| Prueba | Qué comprueba |
|---|---|
| `test_overview_tiene_las_cuatro_tarjetas_en_orden` | Tarjetas `gnb`, `core`, `ues` y `host` |
| `test_el_recuento_global_cuadra_con_los_subsistemas_evaluados` | `11 + 2 + 1 = 14 = evaluados = total` |
| `test_la_ram_del_gnb_es_87_y_coincide_en_todas_las_pantallas` | Tarjeta, tabla de comprobaciones y titular dicen lo mismo |
| `test_los_estados_con_umbrales_siguen_la_regla_provisional` | Ningún dato de ejemplo contradice su umbral (>= crítico, >= aviso, si no correcto) |
| `test_los_totales_de_la_tarjeta_salen_de_la_tabla_de_ues` | Bitrate, BLER medio y número de UEs cuadran con la tabla |
| `test_el_ue_4603_esta_en_aviso_con_su_motivo` | `0x4603` en aviso con «SNR bajo» |
| `test_comprobaciones_incluyen_una_sonda_sin_datos` | 6 sondas y la RRU en `nodata` sin valor |
| `test_proceso_gnb_tiene_los_datos_de_inspeccion` | PID 1849, 24 hilos, política y 5 indicadores |
| `test_un_proceso_desconocido_lanza_keyerror` | Un proceso que no existe da `KeyError` |
| `test_las_series_acaban_en_la_fecha_indicada` | Las series terminan en `ahora` y están ordenadas en el tiempo |
| `test_la_tendencia_de_ram_sube_14_puntos` | La tendencia va de 73 a 87 con resumen «+14 pp» |
| `test_todo_el_mock_viene_marcado_como_mock` | Todos los indicadores tienen `source="mock"` |
| `test_el_overview_sobrevive_a_ida_y_vuelta_por_json` | Convertir a JSON y volver a validar da el mismo objeto |

> [!tip] Por qué esta prueba de la regla de umbrales
> Evita que se repita el problema de la captura: un dato de ejemplo que contradice sus propios umbrales. Si alguien cambia el mock y deja un estado incoherente, la prueba falla.

### 4.15 `backend/app/modules/salud/router.py` · las rutas de Salud (Fase 1.4)

Se amplía el router del módulo Salud con las rutas que sirven los datos de ejemplo. El prefijo `/api/salud` lo añade `main.py`.

| Ruta | Función | Modelo de respuesta | Comportamiento |
|---|---|---|---|
| `GET /api/salud/meta` | `meta()` | `Meta` | Ya existía: nodo, PLMN, gNB e intervalo |
| `GET /api/salud/overview` | `overview()` | `Overview` | Aviso global y las cuatro tarjetas |
| `GET /api/salud/process/{nombre}` | `process(nombre)` | `Proceso` | Inspección de un proceso; si no existe, responde `404` con `{"detail": "Proceso '<nombre>' no encontrado"}` |
| `GET /api/salud/ues` | `ues()` | `TablaUEs` | Tabla de UEs con totales |
| `GET /api/salud/comprobaciones` | `comprobaciones()` | `TablaComprobaciones` | Las 6 sondas de salud |

Conceptos que aparecen en el código:

- **`response_model`:** le dice a FastAPI qué forma debe tener la respuesta. FastAPI la valida y la documenta en `/docs`.
- **`from .collectors import mock as fuente`:** el router no sabe de dónde vienen los datos, solo habla con `fuente`. En la Fase 4 se cambiará esta línea por los recolectores reales, sin tocar las rutas.
- **`KeyError` convertido en `404`:** `fuente.proceso()` lanza `KeyError` si el nombre no existe, y el router lo traduce a un error HTTP con un mensaje claro.
- Se añadió `/comprobaciones`, que no estaba en la lista inicial de rutas, porque la tabla de sondas es un bloque propio de la pantalla.

### 4.16 `backend/tests/test_salud_rutas.py` · pruebas de las rutas (Fase 1.5)

| Prueba | Qué comprueba |
|---|---|
| `test_overview_devuelve_el_aviso_global_y_las_cuatro_tarjetas` | Tarjetas en orden, estado global `warning`, recuento 11/2/1 y titular |
| `test_overview_incluye_indicadores_con_estado_y_umbrales` | La RAM del gNB: 87, `warning`, umbrales 80/90 y `source` `mock` |
| `test_process_gnb_devuelve_la_inspeccion` | PID, hilos y política de planificación |
| `test_process_desconocido_responde_404_con_mensaje` | `404` y el mensaje exacto |
| `test_ues_devuelve_la_tabla_con_totales` | 3 UEs y totales 47,2 / 7,1 Mb/s |
| `test_comprobaciones_devuelve_seis_sondas_con_una_sin_datos` | 6 sondas y una en `nodata` |
| `test_las_cifras_cuadran_entre_rutas` | El bitrate de la tarjeta de UEs coincide con el total de `/ues` |
| `test_las_rutas_aparecen_en_la_documentacion_automatica` | Las cinco rutas figuran en `/openapi.json` |

### 4.17 `deploy/` · pila de monitorización (Fase 2)

Prometheus guarda las métricas a lo largo del tiempo; `node_exporter` y `process-exporter` son los programas que le entregan los datos del equipo y de cada proceso. Se levantan los tres con un solo fichero de Docker Compose.

| Fichero | Para qué sirve |
|---|---|
| `compose.monitoring.yml` | Define los tres contenedores, sus puertos y volúmenes |
| `prometheus/prometheus.yml` | Dice a Prometheus a quién preguntar y cada cuánto |
| `process-exporter/config.yml` | Dice qué procesos medir: `gnb`, `srsue` y las funciones de red de Open5GS |
| `verificar_fase2.sh` | Script que comprueba, con un resultado claro, que todo funciona |

```mermaid
flowchart LR
    NE[node_exporter<br/>CPU, RAM, disco, red del host] --> P[Prometheus<br/>retención 24 h]
    PE[process-exporter<br/>gnb, srsue, open5gs-*] --> P
    P --> API[Backend NEMOTEL<br/>Fase 4]
```

**Decisiones de configuración**

| Decisión | Motivo |
|---|---|
| Retención de **24 h** (`--storage.tsdb.retention.time=24h`) | Es la que indica el pie de la pantalla de Salud |
| Consulta cada **5 s** (tiempo máximo de respuesta 4 s) | Más estable que 1 s para tendencias e histórico; las cifras en vivo a 1 s llegarán del gNB en las Fases 4 y 5 |
| Prometheus en el puerto **9091** del equipo | Evita choques con otros servicios que usen el 9090 |
| Todos los puertos publicados solo en `127.0.0.1` | No quedan expuestos a la red |
| `node_exporter` con `network_mode: host` | Así las métricas de red son las del equipo y no las de un contenedor; Prometheus lo alcanza por `host.docker.internal` |
| `process-exporter` con `pid: host` y `SYS_PTRACE` | Ve los procesos del equipo, incluidos los del contenedor del core, y puede leer la E/S del gNB, que corre como root |
| Versiones de imagen fijadas | Resultados reproducibles; ver el aviso más abajo |

> [!warning] Sin verificar contra los contenedores reales
> Las etiquetas de imagen (`prom/prometheus:v2.55.1`, `prom/node-exporter:v1.8.2`, `ncabatoff/process-exporter:0.8.4`) y los nombres de proceso del core de Open5GS se han fijado de memoria y no se han descargado ni ejecutado todavía. Si una imagen no se descarga o un proceso no aparece, se corrige el fichero correspondiente.

**Consultas previstas para la pantalla** (provisionales, se confirmarán en la Fase 4 con datos reales):

| Dato de la pantalla | Consulta (PromQL) |
|---|---|
| CPU del gNB (% de un núcleo) | `100 * sum(rate(namedprocess_namegroup_cpu_seconds_total{groupname="gnb"}[30s]))` |
| RAM residente del gNB (bytes) | `namedprocess_namegroup_memory_bytes{groupname="gnb",memtype="resident"}` |
| RAM del gNB (% del equipo) | `100 * namedprocess_namegroup_memory_bytes{groupname="gnb",memtype="resident"} / node_memory_MemTotal_bytes` |
| Hilos del proceso | `namedprocess_namegroup_num_threads{groupname="gnb"}` |
| Uptime del proceso (s) | `time() - namedprocess_namegroup_oldest_start_time_seconds{groupname="gnb"}` |
| Reinicios en 24 h | `changes(namedprocess_namegroup_oldest_start_time_seconds{groupname="gnb"}[24h])` |
| Escritura a disco (logs, PCAP) | `rate(namedprocess_namegroup_write_bytes_total{groupname="gnb"}[30s])` |
| CPU del equipo (%) | `100 * (1 - avg(rate(node_cpu_seconds_total{mode="idle"}[30s])))` |
| RAM del equipo (%) | `100 * (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)` |
| Disco usado (%) | `100 * (1 - node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"})` |

**El script `verificar_fase2.sh`** comprueba cinco cosas y termina con código 0 (todo bien) o 1 (algún fallo):

1. Prometheus responde.
2. Los tres orígenes (`prometheus`, `node`, `processes`) están activos (`up = 1`).
3. La retención es de 24 h.
4. `node_exporter` mide el equipo (muestra la RAM total).
5. Se ven los procesos del laboratorio (`gnb`, `srsue`, `open5gs-amfd`, `open5gs-smfd`, `open5gs-upfd`). Si alguno no se ve, da un **aviso** y no un fallo, porque puede que el laboratorio no esté arrancado.

**Cómo se arranca y se comprueba** (con el laboratorio en marcha):

```bash
docker compose -f deploy/compose.monitoring.yml up -d
```

```bash
./deploy/verificar_fase2.sh
```

### 4.18 Qué se ha probado de la Fase 2 y qué no

| Comprobación | Resultado |
|---|---|
| Sintaxis del script (`bash -n`) | Correcta |
| Validación del fichero de Compose (`docker compose config`) | Correcta |
| Lectura de los tres ficheros YAML | Correcta |
| Script contra un Prometheus que no responde | `[FALLO]` claro y código de salida 1 |
| Script contra un Prometheus **simulado** en buen estado | Todo `[OK]`, tres `[AVISO]` por procesos que el simulador no ofrece, código 0 |
| Script contra un Prometheus **simulado** en mal estado | Tres `[FALLO]` (job caído, retención incorrecta, sin procesos), código 1 |
| Arranque de los contenedores reales y medida de los procesos del laboratorio | **Pendiente** |

> [!note] Alcance de la prueba
> El simulador solo comprueba que el script interpreta bien las respuestas de la API de Prometheus. No demuestra que los exporters vean vuestros procesos.

### 4.19 Cambios del backend para poder servir la interfaz

| Cambio | Para qué |
|---|---|
| `Meta` gana `lab_name` («ARM-LAB») y `version` | La cabecera y la barra lateral los muestran sin escribirlos a mano en el frontend |
| `Indicador` gana `note` (opcional) | El diseño pone una línea de apoyo bajo algunas cifras («Sin pérdida IQ», «0 reinicios fortuitos») |
| `main.py` sirve la carpeta `frontend/` desde `/` | La interfaz y la API comparten servidor: no hace falta CORS ni Node, basta con `uvicorn` |
| Ruta comodín `/api/{ruta}` que responde 404 en JSON | Un error de la API sigue siendo JSON y no el texto de error de la interfaz |
| `APP_VERSION` en `config.py` | Una sola fuente para la versión |

`/docs` y `/openapi.json` no cambian: las rutas de la API se registran antes de montar la interfaz.

### 4.20 Frontend de Salud: decisiones de partida

**Sin compilador ni Node.** La interfaz es HTML, CSS y JavaScript con módulos ES nativos, y la sirve el propio backend. Motivos: Node no está instalado en el equipo, no añade dependencias, se puede explicar entera y se prueba abriendo el navegador. Contrapartida: no hay TypeScript, ni empaquetado, ni pruebas de JavaScript con un ejecutor; si el proyecto crece se puede migrar a Vite sin cambiar la estructura de carpetas.

**Diseño estricto.** `css/tokens.css` reproduce las variables de `DESIGN.md` (superficies, tintas, colores de entidad y de estado, radios) con tema oscuro por defecto y claro opcional. Reglas aplicadas: rejilla de 4 px, cero sombras y degradados, bordes de 1 px, insignias de estado con icono y texto, cifras tabulares, tipografía Inter y JetBrains Mono, tablas de filas de 36 px y cabeceras de 32 px.

**Dos ajustes de contraste respecto al diseño**, para cumplir WCAG AA en texto pequeño:

- En el tema claro, el texto atenuado usa `#6b6a65` en lugar de `#898781` (el original da 3,5:1).
- El texto de los estados usa versiones más oscuras en el tema claro y un rojo más claro en el oscuro. Los rellenos, bordes e iconos de estado son exactamente los del diseño.

**Otras decisiones:**

- Los iconos son SVG escritos a mano en `core/icons.js`: no dependen de ninguna fuente externa. Las tipografías Inter y JetBrains Mono se piden a Google Fonts; sin internet se usan las del sistema.
- El LED de «En vivo» es un cuadrado de 8 px con esquinas de 2 px, como indica el diseño para los indicadores lógicos.
- Los controles que todavía no pueden funcionar (ventanas de 15 min, 1 h, 24 h, «Personalizado», «Ajustes», «Detalle físico PHY») están desactivados y lo dicen, en vez de aparentar que hacen algo.
- Un chip «Datos de ejemplo» aparece en la cabecera mientras algún dato venga de la fuente `mock`, para que nadie confunda los datos de ejemplo con los del laboratorio.

### 4.21 Qué hace cada fichero del frontend

| Fichero | Función |
|---|---|
| `index.html` | Esqueleto: barra lateral, cabecera, zona de contenido y enlace «Saltar al contenido» |
| `js/main.js` | Arranca todo y carga cada módulo cuando se visita su pestaña (`#salud`, `#logs`…) |
| `js/config.js` | Ajustes: dirección de la API, URL de Grafana, retención de 24 h, proceso a inspeccionar |
| `js/core/api.js` | Único fichero que conoce las rutas de la API; traduce los fallos a mensajes comprensibles |
| `js/core/stream.js` | Decide cuándo se piden datos (cada segundo), gestiona pausa, reintentos y estados de conexión |
| `js/core/store.js` | Tablón común: el módulo publica y la cabecera y la barra lateral leen; solo avisa de lo que cambia |
| `js/core/dom.js` | Construye el DOM con `textContent`: ningún dato de la API puede inyectar HTML |
| `js/core/icons.js` | Los iconos SVG |
| `js/core/format.js` | Números con coma decimal, unidades con espacio fino, «hace 2 s», fechas UTC |
| `js/core/status.js` | Los seis estados del contrato y la insignia (icono + texto) |
| `js/core/theme.js` | Tema claro/oscuro guardado en el navegador |
| `js/shared/` | Barra de progreso con marcas de umbral, cabecera de panel, mensajes de estado, selector de gNB y botón de pausa |
| `js/shell/header.js` | Cabecera de tres filas: marca y aviso global, pestañas, filtros |
| `js/shell/sidebar.js` | Logotipo, topología con el estado de cada entidad y datos del equipo |
| `js/shell/shortcuts.js` | Atajos: Espacio (pausa), `g` + letra (cambiar de pestaña), `?` (ayuda) |
| `js/modules/registry.js` | Lista de pestañas: una línea por módulo |
| `js/modules/salud/index.js` | Orquesta la pantalla: pide datos, los pinta y publica en el store |
| `js/modules/salud/*.js` | `banner`, `cards`, `sparkline`, `process`, `checks`, `ues` y `footer`: cada uno dibuja un bloque |

### 4.22 Cómo se conecta todo: el ciclo de un segundo

```mermaid
flowchart TD
    API["API /api/salud/..."] -->|fetch cada 1 s| STREAM[core/stream.js]
    STREAM -->|evento data| SALUD[modules/salud/index.js]
    SALUD -->|pinta| VISTA["banner, cards, process, checks, ues"]
    SALUD -->|publica aviso, topología, conexión, meta| STORE[core/store.js]
    STORE --> HEADER[shell/header.js]
    STORE --> SIDEBAR[shell/sidebar.js]
    HEADER -->|pausa, gNB, tema| STORE
    STORE -->|paused| SALUD
```

1. `stream.js` llama a `load()` del módulo Salud, que pide a la API `meta`, `overview`, `ues`, `comprobaciones` y `process/gnb` a la vez. Solo `overview` es imprescindible: si otra falla, solo esa sección muestra un error.
2. Con la respuesta, el módulo calcula una huella de los datos sin las marcas de tiempo. Si no cambió nada, no repinta (así no parpadea ni se pierde el foco).
3. Si cambió, redibuja los bloques y publica en el store el aviso global, la topología, si hay datos de ejemplo y la hora de la última respuesta.
4. La cabecera y la barra lateral, suscritas al store, actualizan solo lo que cambió.
5. Si el usuario pulsa Espacio o un botón de pausa, el cambio va al store y el módulo detiene el `Stream`. «Forzar sincronización» pide los datos al instante.
6. Al cambiar de pestaña, `unmount()` detiene el `Stream` y las suscripciones.

### 4.23 Cómo reacciona la interfaz según la situación

| Situación | Qué se ve |
|---|---|
| Primera carga | Cuatro esqueletos de tarjeta (solo la primera vez) |
| Funcionando | LED verde «En vivo», «Actualizado hace N s», aviso global con el peor estado |
| Pausa (Espacio o botón) | LED ámbar «Pausado»; la cuenta atrás dice «PAUSADO»; ambos botones cambian a «Reanudar» |
| Fallo puntual de la API | «Reconectando…» y el contenido se atenúa, conservando lo último recibido |
| 3 fallos seguidos | Aviso gris «Sin conexión · la API no responde» (nunca un verde o un aviso heredado) y se oculta «Actualizado» |
| Nunca llegaron datos | En lugar de esqueletos eternos, un mensaje que dice qué pasa, cómo arrancar el servidor y un botón «Reintentar» |
| Falla una sola sección | Esa sección muestra «No se pudo cargar…» y el resto sigue funcionando |
| Estado desconocido que envíe la API | Se trata como «Sin datos», nunca como «Correcto» |
| Sonda sin valor y sin datos | La fila muestra «Inaccesible» con insignia «Sin datos» |
| Sin UEs conectados | Mensaje «No hay UEs conectados en la celda» con qué esperar |

### 4.24 Pruebas del frontend y qué no está comprobado

**Pruebas automáticas** (`backend/tests/test_frontend.py`, sin Node): la interfaz se sirve con su tipo de fichero; `/docs`, `/openapi.json` y la API siguen funcionando; una ruta `/api/...` inexistente da 404 en JSON; todos los `import` de la interfaz apuntan a ficheros que existen (sustituye a un compilador); cada módulo del registro tiene su `index.js`; y ningún fichero inserta HTML con datos (solo `icons.js` asigna `innerHTML`, con constantes). **Resultado: `50 passed`** en toda la batería.

**Comprobado a mano en el navegador integrado** (ventana de 1255×678, sin errores en la consola):

| Comprobación | Resultado |
|---|---|
| Cuatro tarjetas con los mismos datos que devuelve la API | Correcto |
| Aviso global, recuento «14/14 subsistemas · 2 Avisos · 1 Sin datos» y hora UTC del último dato | Correcto |
| Baldosas del proceso, tabla de comprobaciones y tabla de UEs | Correctas |
| Vista «Gráficas» de UEs, con cada barra descrita para lectores de pantalla | Correcta |
| Pausa con la tecla Espacio y con los botones; cuenta atrás «PAUSADO»; reanudar | Correcto |
| Tema claro: cambia, se guarda y cambia el logotipo | Correcto |
| Cambio a `#logs` (vista «en desarrollo») y vuelta a `#salud` | Correcto |
| Parada del servidor: aviso gris «Sin conexión», contenido atenuado | Correcto |

**Fallos encontrados y corregidos durante las pruebas:** la mini-gráfica del Core exageraba una variación de 2 puntos con un zigzag que contradecía la etiqueta «Estable» (ahora la escala nunca es menor que el 25 % del valor medio); los nombres de la barra lateral se cortaban con «…» (ahora se parten en dos líneas); la insignia del UE 4603 mostraba solo «SNR bajo» sin la palabra del estado (ahora «Aviso · SNR bajo»); y una prueba daba un falso positivo por la palabra «innerHTML» en un comentario.

> [!warning] Sin comprobar
> - Firefox, Safari y otros navegadores.
> - Anchos por debajo de 1024 px y móvil (el CSS está escrito, pero no se ha visto).
> - Lector de pantalla y recorrido completo con el teclado.
> - Comparación píxel a píxel con las capturas del diseño.
> - Las tipografías Inter y JetBrains Mono (no se confirmó si se cargaron).
> - Comportamiento con datos reales que cambian cada segundo (con los de ejemplo no hay repintado).
> - No hay pruebas de JavaScript con un ejecutor, porque falta Node.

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
- Commits locales: `34e3a06 Estructura inicial de NEMOTEL`, `11cf151 Create informe.md`, `026c529 Añade contrato de datos de Salud y actualiza el informe` `ff22126 Añade modelos de la pantalla de Salud y datos de ejemplo` y `5638e82 Añade las rutas de Salud con datos de ejemplo`.
- Commit posterior: `869d741 Añade la pila de monitorización de la Fase 2`.
- Sin commit todavía (frontend de Salud): la carpeta `frontend/` completa, los cambios del backend (`Meta`, `Indicador.note`, servir la interfaz, ruta comodín 404), `test_frontend.py`, el `README.md`, el `CONTRIBUTING.md` y este informe.
- Pendiente de confirmar: que el repositorio remoto en GitHub esté creado y que `main` esté subida (la herramienta `gh` no estaba instalada, así que se hace desde la web).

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
| 0 | Herramientas y esqueleto del repositorio (**hecho y probado**) | `uvicorn` arranca, `/docs` abre y `pytest` pasa |
| 1 | Contrato de datos (`schemas.py`) y fuente `mock` con los números de la captura (**hecha y probada**) | `curl` devuelve el JSON de ejemplo; el frontend puede empezar |
| 2 | Prometheus con retención de 24 h, `node_exporter` y `process-exporter` (**en curso: configuración creada, pendiente de arrancar**) | Los objetivos aparecen en verde y la consulta de CPU del gNB devuelve datos |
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
- `GET /api/salud/overview`: aviso global y las cuatro tarjetas (**ya existe, con datos de ejemplo**).
- `GET /api/salud/process/{nombre}`: inspección de un proceso (**ya existe, con datos de ejemplo**).
- `GET /api/salud/ues`: tabla de UEs (**ya existe, con datos de ejemplo**).
- `GET /api/salud/comprobaciones`: tabla de las sondas de salud (**ya existe, con datos de ejemplo**).
- `GET /api/salud/series`: histórico para sparklines y ventanas de 15 min, 1 h y 24 h.
- `WS /api/salud/stream`: empuja el estado cada segundo.
- `POST /api/salud/sync`: el botón "Forzar sincronización".

### 8.3 Desglose de la Fase 1

- [x] **1.1** Estados y modelo de una métrica (`Estado`, `Umbrales`, `Metrica`).
- [x] **1.2** Modelos de cada bloque de la pantalla: tarjetas (gNB, Core, UEs, Host), inspección de proceso, tabla de comprobaciones y tabla de UEs.
- [x] **1.3** Fuente de datos de ejemplo (`mock`) con los números de la captura.
- [x] **1.4** Rutas `overview`, `process`, `ues` y `comprobaciones`.
- [x] **1.5** Pruebas que fijan el contrato de cada ruta (`test_salud_rutas.py`).

> [!tip] Mejora posible
> Guardar una copia de `/openapi.json` y comparar en una prueba, para detectar cambios accidentales del contrato antes de que rompan el frontend.

### 8.4 Desglose de la Fase 2

- [x] **2.1** Fichero de Docker Compose con Prometheus, `node_exporter` y `process-exporter`.
- [x] **2.2** Configuración de Prometheus (cada 5 s, retención de 24 h).
- [x] **2.3** Configuración de `process-exporter` con `gnb`, `srsue` y las funciones de red de Open5GS.
- [x] **2.4** Script de verificación, probado con un Prometheus simulado.
- [ ] **2.5** Comprobar los nombres reales de proceso en el equipo del laboratorio.
- [ ] **2.6** Arrancar la pila con el laboratorio en marcha y ejecutar el script.
- [ ] **2.7** Probar a mano las consultas de la tabla de la sección 4.17 en `http://127.0.0.1:9091`.

### 8.5 Desglose del frontend de Salud

- [x] Estructura, tokens del diseño y temas oscuro/claro.
- [x] Cabecera de tres filas, pestañas, filtros, barra lateral, atajos de teclado y avisos.
- [x] Pantalla de Salud: aviso global, cuatro tarjetas, inspección de proceso, comprobaciones, UEs (tabla y gráficas) y pie.
- [x] Estados: carga, pausa, reconexión, sin conexión, fallo parcial, datos de ejemplo.
- [x] Pestañas Logs, Seguridad UE y Asistente como vistas «en desarrollo».
- [ ] Ventanas de tiempo (15 min, 1 h, 24 h): necesitan una ruta de histórico (Fase 4).
- [ ] Datos reales en lugar de los de ejemplo (Fase 4).
- [ ] WebSocket y «Forzar sincronización» en el servidor (Fase 5); hoy el botón solo repite la consulta.
- [ ] Revisar el aspecto por debajo de 1024 px y en móvil.
- [ ] Auditoría de accesibilidad con teclado y lector de pantalla.
- [ ] Comparar con las capturas del diseño y ajustar diferencias.
- [ ] «Ajustes» y el avatar son marcadores sin función (aún no hay usuarios).

## 9. Pasos

> [!note] Estado
> Los pasos 1 y 2 están hechos y verificados (ver sección 13). El paso 4 (Fase 1) está completo: contrato, modelos, datos de ejemplo, rutas y pruebas. La Fase 2 está en curso: la configuración está creada y falta arrancarla y verificarla con el laboratorio (sección 8.4). El frontend de Salud está construido sobre los datos de ejemplo (sección 8.5).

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
- [x] Confirmar que `pytest` pasa y que `/docs` abre (verificado el 2026-12-02: 10 pruebas pasan).
- [ ] Decidir cómo tratar las sondas que no existen en el laboratorio (propuesta: marca `applicable`, "No aplica").
- [ ] Averiguar si el JSON del gNB trae el IMSI del UE o solo el RNTI.
- [ ] Verificar si Open5GS tiene activado el bloque `metrics` en su configuración.
- [ ] Capturar un mensaje JSON real del gNB (WebSocket `172.19.1.1:8001`) para fijar sus claves.
- [ ] Definir los umbrales concretos tras observar el sistema sano con carga.
- [ ] Instalar Node.js (necesario para el frontend y para validar la paleta de colores).
- [x] Hacer commit del contrato (Fase 1.1) y de este informe (commit `026c529`).
- [x] Hacer commit de las Fases 1.2 y 1.3 (modelos, datos de ejemplo y pruebas): commit `ff22126`.
- [x] Hacer commit de la Fase 1.4 (rutas y pruebas): commit `5638e82`.
- [x] Hacer commit de la Fase 2 (carpeta `deploy/`): commit `869d741`.
- [ ] Hacer commit del frontend de Salud y de los cambios del backend.
- [ ] Abrir `http://127.0.0.1:8000/` en vuestro navegador y revisar el aspecto, sobre todo las tipografías (Inter y JetBrains Mono necesitan internet; sin ella se usan las del sistema).
- [ ] Decidir si se instala Node.js para añadir más adelante Vite, TypeScript o pruebas de JavaScript.
- [ ] Decidir si la URL de Grafana (`frontend/js/config.js`) debe venir de `/api/salud/meta`.
- [ ] Decidir qué hacer con «Ajustes» y el avatar, que hoy no tienen función.
- [ ] Contrastar con una herramienta de accesibilidad los dos ajustes de contraste respecto al diseño.
- [ ] Comprobar los nombres reales de proceso con `ps -eo comm | sort -u | grep -E "gnb|srsue|open5gs"` y corregir `process-exporter/config.yml` si hace falta.
- [ ] Arrancar la pila de monitorización y ejecutar `./deploy/verificar_fase2.sh` con el laboratorio en marcha. Si una imagen no se descarga, revisar las etiquetas de versión.
- [ ] Definir el denominador de «RAM residente (%)»: porcentaje de la RAM del equipo o del límite del proceso (el diseño habla de «% del heap asignado»).
- [ ] Decidir si Open5GS expone métricas propias (`/metrics`, puerto 9090 dentro del contenedor del core) y, si es así, añadirlas como cuarto origen de Prometheus.
- [x] Valores de ejemplo de la Fase 1.3 decididos: RAM del gNB al 87 % (aviso coherente con los límites 80/90).
- [ ] Fijar en la Fase 3 si la regla de umbrales usa `>=` o `>` (hoy el mock y su prueba asumen `>=`).
- [ ] Revisar cuando haya datos reales: el mock tiene 3 UEs, 2 avisos y una sonda RRU sin datos; el laboratorio real tiene 1 UE y no tiene RRU, GPS/1PPS ni SFP+ (marcarlas como «No aplica»).
- [ ] Fase 3: decidir cómo se comparan los umbrales según su sentido ("por encima de" o "por debajo de").
- [ ] Validar los ajustes al arrancar el servidor, no en cada petición (hoy un valor mal escrito provoca un error 500 en la primera consulta).
- [ ] Revisar el aviso de obsolescencia de `httpx` en las pruebas si pasa a ser un error en una futura versión de FastAPI.

## 12. Notas para la memoria

- La decisión de **contrato primero** permite trabajar en equipo y probar sin el laboratorio.
- El **descubrimiento automático de módulos** reduce los conflictos de git entre compañeros.
- Calcular el **estado en el servidor** da una sola fuente de verdad y permite probar las reglas con pruebas automáticas.
- **"Sin datos" distinto de "Correcto"**: un monitor que se vuelve verde cuando deja de recibir datos es peor que uno que se pone en rojo.
- Se parte del stack oficial de srsRAN/OCUDU (Telegraf, InfluxDB y Grafana) ya funcionando en el laboratorio y se integra en una arquitectura unificada con Prometheus. Grafana se mantiene como herramienta de análisis técnico profundo.

## 13. Registro de avance

### 2026-12-01 · Fase 0 verificada

Resultados observados en las terminales del proyecto:

| Prueba | Resultado |
|---|---|
| `pytest` (2 pruebas iniciales) | `2 passed` |
| `GET /api/health` | `{"status":"ok"}` |
| `GET /api/salud/meta` con valores por defecto | `plmn` `00101`, `gnbs` `["gnb0"]`, 1000 ms |
| Cabecera con `curl -i` | `HTTP/1.1 200 OK` |
| Arranque con `NEMOTEL_GNBS=gnb0,gnb1 NEMOTEL_PLMN=99999` | `plmn` `99999` y `gnbs` `["gnb0","gnb1"]` |
| `/docs` | Carga (`200 OK` en el log del servidor) |

La configuración por variables de entorno llega hasta la respuesta de la API.

> [!warning] Sin evidencia todavía
> Las pruebas opcionales 6 (ruta inexistente → 404), 7 (módulo `prueba` con descubrimiento automático) y 8 (ajuste mal escrito → error 500) no constan en las terminales revisadas.

**Incidencias y lecciones**

- **No se podía crear el entorno virtual.** Faltaba `ensurepip`, que en Debian/Ubuntu viene en el paquete `python3.12-venv`. Solución: `sudo apt install python3.12-venv`, borrar la carpeta `.venv` a medias y recrearla. La comprobación previa (`python3 -m venv --help`) no detecta este fallo; hay que intentar crear un entorno de verdad.
- **El primer `git add informe.md` falló** porque se ejecutó dentro de `backend/` y el fichero está en la raíz del proyecto. Hay que lanzar los comandos de git desde la carpeta correcta o usar `../informe.md`.
- **Aviso de obsolescencia en las pruebas:** Starlette indica que `httpx` en su cliente de pruebas está obsoleto y sugiere `httpx2`. Es un aviso, no un error; no se ha cambiado nada.
- **Debilidad detectada en la configuración:** los ajustes se leen en cada petición y no se validan al arrancar. Un valor no numérico en `NEMOTEL_TELEMETRY_INTERVAL_MS` haría que el servidor arrancara bien y fallara en la primera consulta (previsto, aún sin probar).

### 2026-12-02 · Fase 1.1: contrato de datos

- Creados `schemas.py` y `test_salud_schemas.py` (secciones 4.9 y 4.10).
- **Resultado de las pruebas:** `10 passed` (2 de la Fase 0 y 8 nuevas), con el aviso de `httpx` ya descrito.
- **Comprobación manual 1** (métrica válida): devuelve `{"value":91.0,"unit":"%","state":"warning","thresholds":null,"ts":"…Z","source":"demo"}`.
- **Comprobación manual 2** (estado inventado `"raro"`): falla con `ValidationError`, `Input should be 'ok', 'warning', 'serious', 'critical', 'nodata' or 'na'`.

> [!note] Dos observaciones del comportamiento
> - El valor `91` (entero) se devuelve como `91.0`: Pydantic lo convierte a decimal porque el campo admite `float | str | None`. Para el frontend es equivalente, pero conviene saberlo.
> - Si no se indican umbrales, la respuesta los devuelve como `null`, no los omite.

Se hizo el commit `026c529` con el contrato y el informe.

### 2026-12-02 · Fase 1.2: modelos de los bloques

- Ampliado `schemas.py` con `Indicador`, `Punto`, `Serie`, `ResumenGlobal`, `Tarjeta`, `Overview`, `Proceso`, `Comprobacion`, `TablaComprobaciones`, `UEConectado` y `TablaUEs` (sección 4.11).
- Creado `test_salud_bloques.py` con 9 pruebas (sección 4.12).
- **Resultado de las pruebas:** `19 passed` (2 de la Fase 0, 8 del contrato y 9 de los bloques), con el aviso de `httpx` ya descrito.

> [!warning] Incoherencia en los datos de ejemplo del diseño
> En la captura de Stitch, «Uso de memoria gNB» marca 91 % con umbrales A: 80 % y C: 90 %, y aun así aparece en estado «Aviso» (y el titular dice «Aviso crítico»). Con esos umbrales, 91 % superaría el límite crítico. Los datos de ejemplo de la Fase 1.3 deben decidirse con una regla coherente.

**Decisión tomada:** usar 87 % de RAM en los datos de ejemplo, para que el estado «Aviso» sea coherente con los límites 80/90.

### 2026-12-02 · Fase 1.3: fuente de datos de ejemplo

- Creados `collectors/mock.py` y `test_salud_mock.py` (secciones 4.13 y 4.14).
- **Resultado de las pruebas:** `32 passed` (19 anteriores y 13 nuevas), con el aviso de `httpx` ya descrito.
- Los totales y promedios del mock se calculan a partir de la tabla de UEs, de modo que los números del diseño cuadran entre sí.

> [!warning] Más incoherencias detectadas en los datos de la captura de Stitch
> - Bitrate total de la tarjeta de UEs: 84,2 Mb/s, mientras que su propia tabla suma 47,2 Mb/s de bajada.
> - BLER medio: 0,02 %, mientras que los BLER de la tabla (0,0, 0,1 y 1,8) dan 0,63 %.
> - RAM del gNB: 7,28 GB en la tarjeta frente a 7,24 GB en la inspección de proceso.
> - «1 Aviso» en el resumen, pero dos elementos en aviso (la RAM del gNB y el UE 4603).
>
> Los datos de ejemplo son coherentes; la captura no debe tomarse como fuente de números.

Se hizo el commit `ff22126` con los modelos y los datos de ejemplo.

### 2026-12-02 · Fase 1.4 y 1.5: rutas y pruebas

- Añadidas al router las rutas `overview`, `process/{nombre}`, `ues` y `comprobaciones` (sección 4.15).
- Creado `test_salud_rutas.py` con 8 pruebas (sección 4.16).
- **Resultado de las pruebas:** `40 passed` (32 anteriores y 8 nuevas), con el aviso de `httpx` ya descrito.
- **Comprobación con un servidor real** (puerto temporal, ya parado): `/api/salud/ues` devolvió la tabla con banda `n3` y `SISO`; `/api/salud/process/no-existe` devolvió `HTTP/1.1 404 Not Found` con `{"detail":"Proceso 'no-existe' no encontrado"}`; `/api/salud/overview` devolvió estado global `warning`, titular «RAM del gNB al 87 %», recuento 11/2/1 y tarjetas `gnb` en `warning` y `core`, `ues` y `host` en `ok`.

> [!success] Fase 1 completada
> La API de Salud ya devuelve el JSON completo de la pantalla con datos de ejemplo. El frontend puede empezar a construirse contra estas rutas sin esperar al laboratorio.

Se hizo el commit `5638e82` con las rutas y sus pruebas.

### 2026-12-02 · Fase 2: monitorización (configuración creada)

- Creada la carpeta `deploy/` con el Compose, la configuración de Prometheus, la de `process-exporter` y el script de verificación (secciones 4.17 y 4.18).
- **Validado sin descargar imágenes:** sintaxis del script, `docker compose config` y lectura de los tres YAML, todo correcto.
- **Script probado con un Prometheus simulado:** en buen estado termina con todo `[OK]` y tres `[AVISO]` (código 0); en mal estado da tres `[FALLO]` (código 1); sin Prometheus da un `[FALLO]` claro (código 1).
- **Pendiente:** arrancar los contenedores reales, comprobar los nombres de proceso del laboratorio y probar las consultas con datos reales.

Se hizo el commit `869d741` con la pila de monitorización.

### 2026-12-02 · Frontend de Salud (sobre datos de ejemplo)

- Construido el frontend completo de la pantalla de Salud, con tokens del diseño, cabecera, barra lateral, atajos y todos los bloques (secciones 4.19 a 4.24).
- Ampliado el backend: `Meta` con `lab_name` y `version`, `Indicador.note`, servir la interfaz desde `/` y ruta comodín 404 en JSON.
- **Resultado de las pruebas:** `50 passed` (40 anteriores, 2 sobre la nota de los indicadores y 8 de la interfaz; además se ampliaron las comprobaciones de `meta`), con el aviso de `httpx` ya descrito.
- **Comprobado en el navegador integrado:** renderizado fiel a la API, vista de gráficas, pausa por teclado y botones, tema claro, cambio de pestaña y estado sin conexión.
- **Fallos hallados y corregidos:** mini-gráfica engañosa, nombres cortados en la barra lateral, insignia sin la palabra del estado y falso positivo en una prueba.
- **Sin comprobar:** otros navegadores, anchos pequeños, lector de pantalla, recorrido con teclado y comparación píxel a píxel con el diseño.

**Siguiente paso:** puntos 2.5 a 2.7 del desglose de la Fase 2 (sección 8.4), que requieren el laboratorio en marcha, y revisar el frontend en vuestro navegador (sección 8.5).
