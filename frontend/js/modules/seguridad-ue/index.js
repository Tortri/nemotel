// Módulo Seguridad UE: detecta UEs maliciosos y propone cómo mitigarlos.
//
// Cómo encaja todo:
//   1. mount() dibuja el esqueleto y un Stream que pide el panorama cada 2 s.
//   2. El backend evalúa cada UE con sus reglas (riesgo, estado, recomendación): aquí solo se pinta.
//   3. El operador elige la política de mitigación (POST /modo) y selecciona un UE para ver
//      por qué se marcó y su tráfico frente a lo habitual.
//   4. Las acciones (limitar, bloquear, liberar) se muestran pero aún no se ejecutan: falta el
//      servicio compartido de acciones (docs/MODULOS.md, sección 10).
//
// La API es /api/seguridad_ue/... (con guion bajo: es el nombre de la carpeta del backend).

import { getJSON, postJSON } from "../../core/api.js";
import { clear, h } from "../../core/dom.js";
import { fmt, fmt1, withUnit } from "../../core/format.js";
import { icon } from "../../core/icons.js";
import { badge } from "../../core/status.js";
import { Stream } from "../../core/stream.js";
import { bar } from "../../shared/bar.js";
import { panelHead } from "../../shared/panel.js";
import { stateMessage } from "../../shared/state-message.js";
import { trafficChart } from "./chart.js";

const API = "/api/seguridad_ue";

const MODOS = [
  { id: "avisar", label: "Solo avisar" },
  { id: "semiautomatico", label: "Semiautomático" },
  { id: "automatico", label: "Automático" },
];

const SEGURIDAD = {
  normal: "Normal",
  observacion: "En observación",
  sospechoso: "Sospechoso",
  bloqueado: "Bloqueado",
  sin_datos: "Sin datos",
};

const ACCION = { vigilar: "Vigilar", limitar: "Limitar", bloquear: "Bloquear", liberar: "Liberar" };

const TRAMITE = {
  solo_aviso: "Solo aviso",
  requiere_aprobacion: "Requiere aprobación",
  automatica: "Se aplicaría sola",
};

const mbps = (v) => (typeof v === "number" ? withUnit(fmt1(v), "Mb/s") : "—");
const ueName = (ue) => (ue.rnti ? `UE ${String(ue.rnti).replace(/^0x/i, "")}` : ue.id);

async function load() {
  const [panorama, modo] = await Promise.all([getJSON(`${API}/panorama`), getJSON(`${API}/modo`)]);
  return { panorama, modo };
}

export default {
  id: "seguridad-ue",
  title: "Seguridad UE",
  styles: ["css/seguridad-ue.css"],

  mount(container, { store, toast }) {
    const local = { data: null, selected: null, changingMode: false };
    const cleanups = [];

    // --- Esqueleto --------------------------------------------------------------------------
    const modeDesc = h("p", { class: "su-mode__desc" }, "—");
    const modeButtons = MODOS.map((m) =>
      h("button", { type: "button", "aria-pressed": "false", onClick: () => changeMode(m.id) }, m.label),
    );
    const modePanel = h(
      "section",
      { class: "panel", "aria-labelledby": "su-modo-titulo" },
      panelHead({
        id: "su-modo-titulo",
        title: "Política de mitigación",
        subtitle: "Qué pasa cuando se detecta un UE sospechoso",
        iconName: "shield",
        right: h("div", { class: "seg", role: "group", "aria-label": "Política de mitigación" }, modeButtons),
      }),
      modeDesc,
      h(
        "p",
        { class: "su-note" },
        icon("info", { size: 16 }),
        h(
          "span",
          {},
          "Las acciones aún no se ejecutan: falta el servicio compartido de acciones (docs/MODULOS.md, sección 10). ",
          "Por ahora el módulo detecta, explica y recomienda.",
        ),
      ),
    );

    const tablePanel = h("section", { class: "panel", "aria-labelledby": "su-ues-titulo" });
    const chartPanel = h("section", { class: "panel", "aria-labelledby": "su-trafico-titulo" });
    const whyPanel = h("section", { class: "panel", "aria-labelledby": "su-motivos-titulo" });
    const rulesPanel = h("section", { class: "panel", "aria-labelledby": "su-reglas-titulo" });

    const root = h(
      "div",
      { class: "su" },
      modePanel,
      tablePanel,
      h("div", { class: "su__detail" }, chartPanel, whyPanel),
      rulesPanel,
    );
    container.append(root);
    tablePanel.append(h("div", { class: "skeleton", "aria-hidden": "true" }));

    // --- Política de mitigación ---------------------------------------------------------------
    function renderMode(modo) {
      for (const [i, m] of MODOS.entries()) {
        modeButtons[i].setAttribute("aria-pressed", String(m.id === modo.modo));
        modeButtons[i].disabled = local.changingMode;
      }
      modeDesc.textContent = modo.descripcion;
    }

    async function changeMode(modo) {
      if (local.changingMode || local.data?.modo.modo === modo) return;
      local.changingMode = true;
      if (local.data) renderMode(local.data.modo);
      try {
        const nuevo = await postJSON(`${API}/modo?modo=${encodeURIComponent(modo)}`);
        toast(`Política de mitigación: ${MODOS.find((m) => m.id === nuevo.modo)?.label ?? nuevo.modo}`);
      } catch (error) {
        toast(`No se pudo cambiar la política: ${error.message}`);
      } finally {
        local.changingMode = false;
        stream.refreshNow();
      }
    }

    // --- Tabla de UEs -------------------------------------------------------------------------
    function summary(p) {
      const r = p.resumen;
      const chips = [
        [r.sospechosos, "sospechosos"],
        [r.observacion, "en observación"],
        [r.normales, "normales"],
        [r.bloqueados, "bloqueados"],
        [r.sin_datos, "sin datos"],
      ].map(([n, texto]) => h("span", { class: "chip" }, `${n} ${texto}`));
      if (p.source === "mock") chips.unshift(h("span", { class: "chip chip--info" }, "Datos de ejemplo"));
      return h("div", { class: "su-chips" }, chips);
    }

    function riskCell(ue) {
      if (typeof ue.riesgo !== "number") return h("td", { class: "su-risk" }, h("span", { class: "muted mono" }, "—"));
      return h(
        "td",
        { class: "su-risk" },
        h("div", { class: "su-risk__value mono num" }, `${ue.riesgo}/100`),
        bar({ value: ue.riesgo, max: 100, state: ue.estado, label: `Riesgo de ${ueName(ue)}` }),
      );
    }

    function renderTable(p) {
      clear(tablePanel);
      tablePanel.append(
        panelHead({
          id: "su-ues-titulo",
          title: "UEs en la celda",
          subtitle: `Detección por reglas · ${p.resumen.total} UEs · selecciona uno para ver el detalle`,
          iconName: "network",
          right: summary(p),
        }),
      );
      if (p.ues.length === 0) {
        tablePanel.append(
          stateMessage({
            icon: "info",
            title: "No hay UEs en la celda",
            detail: "Cuando un UE se conecte al gNB aparecerá aquí con su evaluación.",
            compact: true,
          }),
        );
        return;
      }

      const rows = p.ues.map((ue) => {
        const selected = ue.id === local.selected;
        const rec = ue.recomendacion;
        return h(
          "tr",
          { class: `row--${ue.estado}${selected ? " su-row--selected" : ""}`, "aria-selected": String(selected) },
          h(
            "th",
            { scope: "row" },
            h(
              "button",
              {
                type: "button",
                class: "su-ue",
                "data-ue": ue.id,
                "aria-pressed": String(selected),
                onClick: () => select(ue.id, true),
              },
              ueName(ue),
            ),
            h("div", { class: "cell-sub" }, ue.imsi ? `IMSI ${ue.imsi}` : "IMSI desconocido"),
          ),
          h(
            "td",
            {},
            h("div", { class: "mono" }, ue.ip ?? "Sin IP"),
            h("div", { class: "cell-sub" }, ue.dnn ? `DNN ${ue.dnn}` : "Sin sesión PDU"),
          ),
          riskCell(ue),
          h("td", {}, badge(ue.estado, { label: SEGURIDAD[ue.seguridad] ?? ue.seguridad, compact: true })),
          h(
            "td",
            { class: "num-col" },
            h("div", { class: "mono num" }, `${mbps(ue.ul_mbps)} / ${mbps(ue.dl_mbps)}`),
            // La proporción solo se destaca cuando el backend la ha marcado como exceso
            ue.factores.some((f) => f.id === "exceso_ul") &&
              h("div", { class: "cell-sub" }, `subida ×${fmt1(ue.ratio_ul)} lo habitual`),
          ),
          h(
            "td",
            { class: "num-col mono num" },
            typeof ue.registros_ultimo_min === "number"
              ? `${ue.registros_ultimo_min} (${ue.fallos_registro_ultimo_min ?? 0} fallidos)`
              : "—",
          ),
          h(
            "td",
            {},
            rec
              ? [h("div", { class: "mono" }, ACCION[rec.accion] ?? rec.accion), h("div", { class: "cell-sub" }, TRAMITE[rec.tramite] ?? rec.tramite)]
              : h("span", { class: "muted mono" }, "Ninguna"),
          ),
        );
      });

      tablePanel.append(
        h(
          "div",
          { class: "table-wrap" },
          h(
            "table",
            { class: "data su-table", "aria-labelledby": "su-ues-titulo" },
            h(
              "thead",
              {},
              h(
                "tr",
                {},
                h("th", { scope: "col" }, "UE"),
                h("th", { scope: "col" }, "IP / DNN"),
                h("th", { scope: "col" }, "Riesgo"),
                h("th", { scope: "col" }, "Seguridad"),
                h("th", { scope: "col", class: "num-col" }, "Subida / bajada"),
                h("th", { scope: "col", class: "num-col" }, "Registros / min"),
                h("th", { scope: "col" }, "Recomendación"),
              ),
            ),
            h("tbody", {}, rows),
          ),
        ),
      );
    }

    // --- Detalle del UE seleccionado ------------------------------------------------------------
    function tile(label, value, note) {
      return h(
        "div",
        { class: "tile" },
        h("div", { class: "label-caps muted" }, label),
        h("div", { class: "tile__value num" }, value),
        note && h("div", { class: "tile__note" }, note),
      );
    }

    function renderChart(ue) {
      clear(chartPanel);
      chartPanel.append(
        panelHead({
          id: "su-trafico-titulo",
          title: `Subida frente a lo habitual · ${ueName(ue)}`,
          subtitle: "Últimos minutos · la línea discontinua es su percentil 95",
          iconName: "chart",
        }),
        h(
          "div",
          { class: "su-tiles" },
          tile("Subida actual", mbps(ue.ul_mbps)),
          tile("Habitual (P95)", mbps(ue.linea_base_ul_mbps), ue.linea_base_ul_mbps == null ? "Sin historial suficiente" : null),
          tile("Proporción", typeof ue.ratio_ul === "number" ? `×${fmt1(ue.ratio_ul)}` : "—"),
        ),
      );
      if (ue.serie_ul.length < 2) {
        chartPanel.append(
          stateMessage({
            icon: "slash-circle",
            title: "Sin historial de tráfico",
            detail: "La fuente no tiene medidas de subida de este UE.",
            compact: true,
          }),
        );
        return;
      }
      chartPanel.append(
        h(
          "div",
          { class: `su-chart-wrap su-chart-wrap--${ue.estado}` },
          trafficChart(ue.serie_ul, ue.linea_base_ul_mbps, `Subida de ${ueName(ue)} en los últimos minutos`),
        ),
      );
    }

    function renderWhy(ue) {
      clear(whyPanel);
      whyPanel.append(
        panelHead({
          id: "su-motivos-titulo",
          title: ue.factores.length ? "¿Por qué se marcó?" : "Evaluación",
          subtitle: `${ueName(ue)} · ${SEGURIDAD[ue.seguridad] ?? ue.seguridad}`,
          iconName: "alert-triangle",
          right: badge(ue.estado, { label: typeof ue.riesgo === "number" ? `Riesgo ${ue.riesgo}` : "Sin datos" }),
        }),
      );

      if (ue.factores.length === 0) {
        const sinDatos = ue.seguridad === "sin_datos";
        whyPanel.append(
          stateMessage({
            icon: sinDatos ? "slash-circle" : "check-circle",
            title: sinDatos ? "Sin datos para evaluar" : "Ninguna regla ha detectado riesgo",
            detail: sinDatos
              ? "No hay medidas de tráfico ni de registros de este UE. Sin datos no se puede decir que sea correcto."
              : ue.seguridad === "bloqueado"
                ? "Está bloqueado, así que ahora no genera tráfico ni registros."
                : "Su tráfico y sus registros están dentro de lo esperado.",
            compact: true,
          }),
        );
      } else {
        whyPanel.append(
          h(
            "ol",
            { class: "su-factors" },
            ue.factores.map((f) =>
              h(
                "li",
                { class: "su-factor" },
                h(
                  "div",
                  { class: "su-factor__head" },
                  h("span", { class: "su-factor__title" }, f.titulo),
                  badge(f.estado, { label: `+${f.puntos}`, compact: true }),
                ),
                h("p", { class: "su-factor__detail" }, f.detalle),
              ),
            ),
          ),
        );
      }

      const rec = ue.recomendacion;
      if (rec) {
        whyPanel.append(
          h(
            "div",
            { class: "su-rec" },
            h(
              "div",
              { class: "su-rec__text" },
              h("div", { class: "label-caps muted" }, `Recomendación · ${TRAMITE[rec.tramite] ?? rec.tramite}`),
              h("div", { class: "su-rec__action" }, ACCION[rec.accion] ?? rec.accion),
              h("p", { class: "su-rec__motivo" }, rec.motivo),
              rec.nota && h("p", { class: "su-rec__nota mono" }, rec.nota),
            ),
            rec.accion !== "vigilar" &&
              h(
                "button",
                {
                  type: "button",
                  class: "btn",
                  "aria-disabled": String(!rec.ejecutable),
                  title: rec.ejecutable ? null : rec.nota,
                  onClick: () => {
                    if (!rec.ejecutable) toast("Aún no se puede ejecutar: falta el servicio compartido de acciones");
                  },
                },
                ACCION[rec.accion] ?? rec.accion,
              ),
          ),
        );
      }
    }

    function select(id, focus = false) {
      local.selected = id;
      render();
      if (focus) tablePanel.querySelector(`button[data-ue="${CSS.escape(id)}"]`)?.focus();
    }

    // --- Reglas (no cambian: se piden una vez) -----------------------------------------------------
    function renderRules(lista, error) {
      clear(rulesPanel);
      rulesPanel.append(
        panelHead({
          id: "su-reglas-titulo",
          title: "Reglas de detección",
          subtitle: "Cada factor suma puntos; el riesgo es la suma, hasta 100",
          iconName: "sliders",
        }),
      );
      if (error) {
        rulesPanel.append(stateMessage({ icon: "x-circle", title: "No se pudieron cargar las reglas", detail: error, compact: true }));
        return;
      }
      rulesPanel.append(
        h(
          "div",
          { class: "table-wrap" },
          h(
            "table",
            { class: "data", "aria-labelledby": "su-reglas-titulo" },
            h(
              "thead",
              {},
              h("tr", {}, h("th", { scope: "col" }, "Regla"), h("th", { scope: "col" }, "Qué vigila"), h("th", { scope: "col" }, "Umbrales")),
            ),
            h(
              "tbody",
              {},
              lista.map((r) =>
                h(
                  "tr",
                  {},
                  h("th", { scope: "row", class: "su-rule-name" }, r.titulo),
                  h("td", { class: "su-rule-desc" }, r.descripcion),
                  h(
                    "td",
                    { class: "cell-sub su-rule-limits" },
                    Object.entries(r.umbrales).map(([nombre, valor]) => h("div", {}, `${nombre}: ${fmt(valor)}`)),
                  ),
                ),
              ),
            ),
          ),
        ),
        h(
          "p",
          { class: "panel__foot" },
          "Registro de auditoría de acciones: llegará con el servicio compartido de acciones. El modelo de aprendizaje automático podrá sustituir o complementar estas reglas.",
        ),
      );
    }

    getJSON(`${API}/reglas`)
      .then((lista) => renderRules(lista, null))
      .catch((error) => renderRules([], error.message));

    // --- Pintar todo ------------------------------------------------------------------------------
    function render() {
      const { data } = local;
      if (!data) return;
      const p = data.panorama;
      if (!p.ues.some((u) => u.id === local.selected)) local.selected = p.ues[0]?.id ?? null;
      renderMode(data.modo);
      renderTable(p);
      const ue = p.ues.find((u) => u.id === local.selected);
      chartPanel.hidden = whyPanel.hidden = !ue;
      if (ue) {
        renderChart(ue);
        renderWhy(ue);
      }
    }

    const stream = new Stream(load, { intervalMs: 2000 });

    stream.addEventListener("data", (event) => {
      // Si el foco estaba en un botón de UE, se devuelve al mismo botón tras repintar
      const focused = document.activeElement?.dataset?.ue ?? null;
      local.data = event.detail;
      render();
      if (focused) tablePanel.querySelector(`button[data-ue="${CSS.escape(focused)}"]`)?.focus();
    });

    stream.addEventListener("error", (event) => {
      if (local.data) return; // se conserva lo último que se vio; el estado de conexión lo marca
      clear(tablePanel);
      tablePanel.append(
        stateMessage({
          icon: "x-circle",
          title: "No se pudieron cargar los UEs",
          detail: `${event.detail.message}. Comprueba que la API está en marcha y pulsa Reintentar.`,
          action: { label: "Reintentar", onClick: () => stream.refreshNow() },
        }),
      );
      chartPanel.hidden = whyPanel.hidden = true;
    });

    stream.addEventListener("status", (event) => {
      root.classList.toggle("is-stale", event.detail === "reconnecting" || event.detail === "offline");
    });

    // Pausa desde la cabecera o el atajo de teclado, como en Salud
    cleanups.push(
      store.subscribe((state, changed) => {
        if ("paused" in changed) stream.setPaused(state.paused);
      }),
    );
    stream.setPaused(store.get().paused);
    stream.start();

    return {
      unmount() {
        stream.stop();
        cleanups.forEach((fn) => fn());
      },
    };
  },
};
