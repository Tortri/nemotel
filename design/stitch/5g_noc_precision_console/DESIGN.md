---
name: 5G NOC Precision Console
colors:
  surface: '#141410'
  surface-dim: '#141410'
  surface-bright: '#3a3934'
  surface-container-lowest: '#0f0e0b'
  surface-container-low: '#1c1c18'
  surface-container: '#20201b'
  surface-container-high: '#2b2a26'
  surface-container-highest: '#363530'
  on-surface: '#e6e2db'
  on-surface-variant: '#c9c4d4'
  inverse-surface: '#e6e2db'
  inverse-on-surface: '#31302c'
  outline: '#928f9d'
  outline-variant: '#474552'
  surface-tint: '#c7bfff'
  primary: '#c7bfff'
  on-primary: '#2d1d80'
  primary-container: '#9085e9'
  on-primary-container: '#27157a'
  inverse-primary: '#5c51b1'
  secondary: '#a6c8ff'
  on-secondary: '#003060'
  secondary-container: '#006bc7'
  on-secondary-container: '#e4ecff'
  tertiary: '#ffb59b'
  on-tertiary: '#5b1a00'
  tertiary-container: '#ed6a36'
  on-tertiary-container: '#521700'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#e4dfff'
  primary-fixed-dim: '#c7bfff'
  on-primary-fixed: '#170065'
  on-primary-fixed-variant: '#443797'
  secondary-fixed: '#d5e3ff'
  secondary-fixed-dim: '#a6c8ff'
  on-secondary-fixed: '#001c3b'
  on-secondary-fixed-variant: '#004787'
  tertiary-fixed: '#ffdbcf'
  tertiary-fixed-dim: '#ffb59b'
  on-tertiary-fixed: '#380d00'
  on-tertiary-fixed-variant: '#812900'
  background: '#141410'
  on-background: '#e6e2db'
  surface-variant: '#363530'
typography:
  headline-xl:
    fontFamily: Inter
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
    letterSpacing: -0.02em
  headline-xl-mobile:
    fontFamily: Inter
    fontSize: 26px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-lg:
    fontFamily: Inter
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-md:
    fontFamily: Inter
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 28px
  headline-sm:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '600'
    lineHeight: 24px
  body-lg:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 24px
  body-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  body-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
  mono-lg:
    fontFamily: JetBrains Mono
    fontSize: 16px
    fontWeight: '500'
    lineHeight: 24px
  mono-md:
    fontFamily: JetBrains Mono
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  mono-sm:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '400'
    lineHeight: 16px
  label-caps:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '600'
    lineHeight: 16px
    letterSpacing: 0.05em
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  gutter: 1rem
  gutter-desktop: 1.5rem
  margin: 1rem
  margin-desktop: 1.5rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 0.75rem
  space-lg: 1rem
  space-xl: 1.5rem
---

## Brand & Style

Este sistema de diseño está concebido para ingenieros de telecomunicaciones, operadores NOC (Network Operations Center) e investigadores que gestionan y diagnostican despliegues 5G Standalone (SA) privados de laboratorio (Open5GS, OAI gNB CU/DU, srsRAN / srsUE).

### Principios de Diseño
- **Ingeniería de Precisión:** La interfaz actúa como instrumentación técnica calibrada, no como un portal de consumo. Prima la densidad informacional legible, la certidumbre operativa y la reducción radical de fatiga visual en turnos prolongado de laboratorio.
- **Superficies Planas y Geometría Estricta:** Cero sombras difusas, sin degradados cosméticos ni capas translúcidas distractivas. La profundidad se establece exclusivamente por líneas delimitadoras mecánicas de 1px y segregación tonal neutra.
- **Semántica Inquebrantable:** Cada tono cromático comunica un estrato de la topología 5G (RAN vs Core vs UE) o un vector de telemetría de alarma (ITU-T X.733). Ningún color se emplea por adorno.
- **Accesibilidad Operativa (WCAG 2.1 AA):** Ratios de contraste calculados en ambos temas. Ningún estado de alarma o enlace crítico se codifica únicamente por color; siempre se acompaña de glifo vectorial y descriptor textual unívoco.

## Colors

El sistema implementa una arquitectura dual estricta (Light / Dark) donde el modo predeterminado es **Dark** para entornos de visualización continua y centros de control.

### 1. Superficies y Textos

#### Modo Claro
- **Canvas Base:** `#f9f9f7`
- **Superficie / Tarjetas:** `#fcfcfb`
- **Texto Principal:** `#0b0b0b`
- **Texto Secundario:** `#52514e`
- **Texto Atenuado / Placeholder:** `#898781`
- **Borde Estructural:** `rgba(11, 11, 11, 0.10)`
- **Líneas de Rejilla:** `#e1e0d9`

#### Modo Oscuro (Por Defecto)
- **Canvas Base:** `#0d0d0d`
- **Superficie / Tarjetas:** `#1a1a19`
- **Texto Principal:** `#f0efec`
- **Texto Secundario:** `#c3c2b7`
- **Texto Atenuado / Placeholder:** `#898781`
- **Borde Estructural:** `rgba(255, 255, 255, 0.10)`
- **Líneas de Rejilla:** `#2c2c2a`

### 2. Identidad de Entidades 5G
- **gNB (O-CU / O-DU / Radio):** Light `#2a78d6` | Dark `#3987e5`
- **Core 5G (AMF, UPF, SMF Open5GS):** Light `#eb6834` | Dark `#d95926`
- **UEs (Dispositivos / srsUE SIM):** Light `#1baf7a` | Dark `#199e70`
- **Host / Bare-Metal / Hypervisor:** Neutro `#898781`
- **Acento Interactivo (Focus / Active):** Light `#6250d6` | Dark `#9085e9`

### 3. Estados de Telemetría y Alarmas
- **Correcto (Nominal / Synced):** `#0ca30c`
- **Aviso (Degradado / Alerta menor):** `#fab219` *(Nota obligatoria: El texto sobre pastillas `#fab219` siempre debe ser `#0b0b0b` para cumplir contraste WCAG AA).*
- **Grave (Error funcional / Caída de enlace):** `#ec835a`
- **Crítico (Pánico de kernel / Caída total de celda):** `#d03b3b`
- **Sin datos / Desconectado:** `#898781`

## Typography

El emparejamiento tipográfico combina **Inter** para la navegación y lectura analítica con **JetBrains Mono** (o `ui-monospace`) para todo dato técnico computacional.

### Reglas de Renderizado
- **Cifras Tabulares:** En todas las tablas numéricas, métricas de rendimiento (BLER, throughput Mbps, RSRP/RSRQ, latencia RTT, PDUs) y timestamps, es forzoso aplicar `font-feature-settings: "tnum" 1` o `font-variant-numeric: tabular-nums`.
- **Datos Monospaciados:** Todo IMSI, IMEI, IP de túnel GTP-U, MCC/MNC, comandos CLI, trazas NGAP/NAS y payloads de paquetes Wireshark debe imprimirse en `mono-sm` o `mono-md`.
- **Etiquetas de Parámetros:** Las claves de configuración y headers de telemetría compacta utilizan `label-caps` en mayúsculas sostenidas con tracking positivo.

## Layout & Spacing

El ritmo compositivo se rige por una **rejilla base de 4px** estricta. Ningún espaciado interno o margen estructural debe apartarse de múltiplos exactos de 4px.

### Modelo de Layout
- **Consola NOC / Desktop (> 1280px):** Cuadrícula fluida modular de 12 o 24 columnas con gutter de 24px (`gutter-desktop`). Las vistas de topología y gráficos temporales utilizan layouts anidados con scroll horizontal independiente si es necesario.
- **Portátil / Consola de Campo (768px - 1279px):** Rejilla fluida de 8 columnas, gutters y márgenes de 16px.
- **Móvil / Terminal de Diagnóstico (< 768px):** Rejilla monocolumna fluida de 4 columnas con márgenes laterales de 16px. Los paneles de métricas se apilan verticalmente.

### Ritmo y Separadores
- Los contenedores se separan mediante líneas de rejilla explícitas de 1px usando el token `Rejilla` (`#e1e0d9` / `#2c2c2a`) o márgenes espaciados por tokens `space-*`.
- Densidad compacta por defecto: los rows de tablas tienen una altura objetivo de 32px o 36px para maximizar la cantidad de UEs visibles simultáneamente en pantalla sin scroll forzado.

## Elevation & Depth

Este sistema prescribe una **profundidad plana pura de instrumentación** (Flat Engineering Hierarchy):

1. **Eliminación Total de Sombras:** No existen sombras paralelas (`box-shadow: none`), brillos difusos (`drop-shadow: none`) ni gradientes de iluminación simulación 3D.
2. **Capas Tácticas por Borde de 1px:** La separación de capas se materializa mediante bordes sólidos perimetrales de 1px:
   - Modo claro: `1px solid rgba(11, 11, 11, 0.10)`
   - Modo oscuro: `1px solid rgba(255, 255, 255, 0.10)`
3. **Estratificación Tonal de Superficies:**
   - **Plano Base (Nivel 0):** Canvas de aplicación (`#f9f9f7` / `#0d0d0d`).
   - **Plano de Tarjeta / Módulo (Nivel 1):** Superficie de widgets y paneles (`#fcfcfb` / `#1a1a19`).
   - **Plano Flotante / Modales / Tooltips (Nivel 2):** Misma superficie Nivel 1 reforzada por un borde de acento neutro (`#898781`) de 1px para delimitar el corte sobre la información inferior.
4. **Foco Técnico:** El foco de teclado o selección de elemento activo se indica con un outline de precisión de 1.5px continuo en `#6250d6` (light) o `#9085e9` (dark) con un offset exacto de 2px.

## Shapes

La geometría del sistema equilibra la precisión de instrumentación con la ergonomía moderna mediante radios estrictamente controlados:

- **Módulos Principales y Tarjetas Contenedoras:** Radio invariable de `12px` (`rounded-lg` contextual).
- **Controles Interactivos y Elementos de Bloque:** Botones, inputs, selects, paneles desplegables, terminales de log y modales adoptan un radio exacto de `8px` (`0.5rem`).
- **Pastillas de Estado (Badges / Chips):** Radio completo de 8px (o 4px en chips de densidad ultra-compacta dentro de celdas de tabla). Evitar el pill-shape (9999px) en elementos de instrumentación crítica para mantener la sobriedad técnica.
- **Micro-indicadores (Luces LED lógicas):** Cuadrados redondeados de 6x6px u 8x8px con radio de 2px, o círculos perfectos de 8px exclusivamente cuando representen presencia de portadora RF.

## Components

### 1. Botones (Buttons)
- **Geometría:** Altura de 32px (compacto/tabla) o 40px (predeterminado). Radio de 8px. Borde de 1px.
- **Jerarquía:**
  - *Primario:* Fondo sólido de acento `#6250d6` / `#9085e9`, texto `#ffffff` / `#0b0b0b`, sin sombra.
  - *Secundario / Outline:* Fondo transparente, borde `rgba(11,11,11,0.10)` o `rgba(255,255,255,0.10)`, texto principal.
  - *Acción Destructiva / Drop UE:* Fondo transparente, borde `#d03b3b`, texto `#d03b3b`. Estado hover: fondo `#d03b3b` con texto blanco.
- **Pestados:** Hover con cambio tonal plano de fondo (+4% de luminancia o tintado suave), sin translaciones ni animaciones elásticas.

### 2. Pastillas de Estado (Status Badges)
- **Construcción Obligatoria:** Un badge de estado jamás se presenta solo con color. Requiere:
  1. Icono de estado (Check, Triángulo de alerta, Cruz, Punto de desconexión).
  2. Etiqueta textual en mayúsculas (`mono-sm` o `label-caps`).
- **Casos Específicos:**
  - *Aviso (`#fab219`):* Fondo `#fab219`, texto `#0b0b0b` garantizado para WCAG AA.
  - *Correcto (`#0ca30c`), Grave (`#ec835a`), Crítico (`#d03b3b`):* Fondos con 12% de opacidad del color del estado, borde de 1px del mismo tono al 30% y texto en el color sólido nominal.

### 3. Tarjetas e Instrumentos (Cards & Metric Panels)
- **Estructura:** Superficie `#fcfcfb` / `#1a1a19`, borde perimetral de 1px, radio de 12px, padding interno de 16px (`space-lg`).
- **Encabezado Técnico:** Línea separadora horizontal de 1px (`Rejilla`). Contiene título de la entidad, badge de subred (gNB/Core/UE) y timestamp ISO UTC en `mono-sm`.

### 4. Campos de Entrada (Input Fields & Selects)
- **Aspecto:** Altura 36px, radio 8px, fondo idéntico al canvas base para crear contraste bajo con la tarjeta. Borde 1px.
- **Tipografía:** Tipografía monoespaciada para valores de IP, puertos SCTP/UDP, rangos de frecuencia o PLMN. Inter para búsquedas descriptivas.

### 5. Tablas de Telemetría (Data Grids)
- **Filas:** Altura fija de 36px. Borde inferior de 1px en color `Rejilla`.
- **Cabeceras:** Altura 32px, fondo `#f4f4f0` / `#141413`, texto `label-caps` en color Atenuado `#898781`.
- **Alineación:** Datos numéricos alineados a la derecha con `tabular-nums`; identificadores y estados alineados a la izquierda.

### 6. Controles de Selección (Checkboxes & Radios)
- **Dimensiones:** Caja cuadrada de 16x16px con radio de 4px (checkbox) o círculo de 16x16px (radio). Borde de 1px.
- **Check activo:** Fondo con acento violeta (`#6250d6` / `#9085e9`) con glifo blanco de 10px centrado.

### 7. Componentes Especializados 5G
- **Consola de Logs en Vivo:** Contenedor negro `#050505` con texto `mono-sm`, scroll vertical nativo, prefijos coloreados por entidad (azul gNB, naranja Core, aguamarina UE) y selector de nivel de log (DEBUG, INFO, WARN, ERROR).
- **Indicador de Enlace RF (Topology Node):** Nodo de red cuadrado con esquinas de 8px, identificador de nodo y conector vectorial SVG sin curvas Bézier decorativas (líneas ortogonales a 90 grados con trazo de 1px).