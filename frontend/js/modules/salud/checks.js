// Tabla de comprobaciones de salud: una fila por sonda, con su valor, sus umbrales y su estado.
// Datos de /api/salud/comprobaciones.

import { h, clear } from "../../core/dom.js";
import { icon } from "../../core/icons.js";
import { fmt, fmtValue, withUnit } from "../../core/format.js";
import { badge } from "../../core/status.js";
import { panelHead } from "../../shared/panel.js";
import { stateMessage } from "../../shared/state-message.js";

/** { warn: 80, crit: 90 } con unidad % → "A: 80 % · C: 90 %" */
function thresholdsText(row) {
  const t = row.thresholds;
  if (!t) return null;
  const parts = [];
  if (typeof t.warn === "number") parts.push(`A: ${withUnit(fmt(t.warn), row.unit)}`);
  if (typeof t.crit === "number") parts.push(`C: ${withUnit(fmt(t.crit), row.unit)}`);
  return parts.join(" · ") || null;
}

function valueText(row) {
  if (row.state === "na") return "No aplica";
  if (row.state === "nodata" && (row.value === null || row.value === undefined)) return "Inaccesible";
  return fmtValue(row);
}

export function renderChecks(el, tabla, error) {
  clear(el);
  el.append(
    panelHead({
      id: "chk-titulo",
      title: "Comprobaciones de salud de gNB",
      subtitle: "Matriz técnica de tolerancias operativas",
      right: tabla && h("span", { class: "chip mono num" }, `${tabla.probes} sondas`),
    }),
  );

  if (!tabla) {
    el.append(
      stateMessage({
        icon: "slash-circle",
        title: "No se pudo cargar la tabla de comprobaciones",
        detail: error ?? "La API no devolvió datos. Se reintentará en el siguiente ciclo.",
        compact: true,
      }),
    );
    return;
  }

  el.append(
    h(
      "div",
      { class: "table-wrap" },
      h(
        "table",
        { class: "data", "aria-labelledby": "chk-titulo" },
        h(
          "thead",
          {},
          h(
            "tr",
            {},
            h("th", { scope: "col" }, "Parámetro"),
            h("th", { scope: "col" }, "Valor actual"),
            h("th", { scope: "col" }, "Umbrales"),
            h("th", { scope: "col", class: "state-col" }, "Estado"),
          ),
        ),
        h("tbody", {}, tabla.rows.map(row)),
      ),
    ),
    tabla.note && h("div", { class: "note-box" }, icon("info", { size: 16 }), h("p", {}, tabla.note)),
  );
}

function row(r) {
  const limits = thresholdsText(r);
  return h(
    "tr",
    { class: ["warning", "serious", "critical"].includes(r.state) ? `row--${r.state}` : null },
    h("th", { scope: "row", class: "mono", style: "font-weight:400" }, r.label),
    h("td", { class: `mono num v-${r.state}` }, valueText(r)),
    h("td", { class: "mono muted" }, limits ?? r.detail ?? "—"),
    h("td", { class: "state-col" }, badge(r.state, { compact: true })),
  );
}
