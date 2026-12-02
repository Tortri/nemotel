// Barra de progreso con marcas en los umbrales de aviso y crítico.
// Lleva role="meter" para que los lectores de pantalla anuncien el valor.

import { h } from "../core/dom.js";

const clamp = (n) => Math.max(0, Math.min(100, n));

/**
 * bar({ value: 87, max: 100, thresholds: { warn: 80, crit: 90 }, state: "warning", label: "RAM" })
 * Con `entity: true` usa el color de la entidad en vez del de estado.
 */
export function bar({ value, max = 100, thresholds, state = "ok", label, entity = false }) {
  const pct = typeof value === "number" ? clamp((value / max) * 100) : 0;
  const el = h(
    "div",
    {
      class: `bar ${entity ? "bar--entity" : `bar--${state}`}`,
      role: "meter",
      "aria-valuemin": 0,
      "aria-valuemax": max,
      "aria-valuenow": typeof value === "number" ? value : null,
      "aria-label": label,
    },
    h("div", { class: "bar__fill", style: `width:${pct}%` }),
  );
  for (const limit of [thresholds?.warn, thresholds?.crit]) {
    if (typeof limit === "number") {
      el.append(
        h("span", { class: "bar__tick", style: `left:${clamp((limit / max) * 100)}%`, "aria-hidden": "true" }),
      );
    }
  }
  return el;
}
