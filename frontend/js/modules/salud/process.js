// Inspección de proceso: PID, hilos, política de planificación y cuatro baldosas
// (memoria, E/S de lectura, E/S de escritura y uptime). Datos de /api/salud/process/{nombre}.

import { h, clear } from "../../core/dom.js";
import { icon } from "../../core/icons.js";
import { CONFIG } from "../../config.js";
import { fmtValue } from "../../core/format.js";
import { badge } from "../../core/status.js";
import { panelHead } from "../../shared/panel.js";
import { stateMessage } from "../../shared/state-message.js";

// Qué indicadores del proceso se muestran como baldosas, y en qué orden.
const TILES = ["mem_residente", "io_lectura", "io_escritura", "uptime"];

export function renderProcess(el, proceso, error) {
  clear(el);
  if (!proceso) {
    el.append(
      panelHead({ id: "proc-titulo", title: `Inspección de proceso: ${CONFIG.processName}`, iconName: "terminal" }),
      stateMessage({
        icon: "slash-circle",
        title: "No se pudo cargar la inspección del proceso",
        detail: error ?? "La API no devolvió datos. Se reintentará en el siguiente ciclo.",
        compact: true,
      }),
    );
    return;
  }

  const byId = Object.fromEntries(proceso.indicators.map((i) => [i.id, i]));
  const details = [
    proceso.threads != null && `Hilos del kernel: ${proceso.threads}`,
    proceso.policy && `Política RT ${proceso.policy}`,
  ].filter(Boolean);

  el.append(
    panelHead({
      id: "proc-titulo",
      title: `Inspección de proceso: ${proceso.name}`,
      subtitle: details.join(" · ") || null,
      iconName: "terminal",
      right: h(
        "div",
        { class: "crumbs__tools" },
        proceso.pid != null && h("span", { class: "chip mono num" }, `PID: ${proceso.pid}`),
        h(
          "a",
          { class: "btn", href: CONFIG.grafanaUrl, target: "_blank", rel: "noopener noreferrer" },
          "Ver en Grafana",
          icon("external", { size: 14 }),
        ),
      ),
    }),
    h(
      "div",
      { class: "process__tiles" },
      TILES.map((id) => byId[id]).filter(Boolean).map(processTile),
    ),
  );
}

function processTile(indicator) {
  return h(
    "div",
    { class: "tile" },
    h(
      "div",
      { class: "tile__head" },
      h("span", { class: "label-caps muted" }, indicator.label),
      indicator.state !== "ok" && badge(indicator.state, { compact: true }),
    ),
    h("div", { class: `tile__value tile__value--lg num v-${indicator.state}` }, fmtValue(indicator)),
    indicator.note && h("div", { class: "tile__note" }, indicator.note),
  );
}
