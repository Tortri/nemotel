// Los seis estados del contrato (backend/app/modules/salud/schemas.py → Estado)
// y la insignia que los dibuja: siempre icono + texto, nunca solo color.

import { h } from "./dom.js";
import { icon } from "./icons.js";

export const STATES = {
  ok: { label: "Correcto", icon: "check-circle" },
  warning: { label: "Aviso", icon: "alert-triangle" },
  serious: { label: "Grave", icon: "alert-octagon" },
  critical: { label: "Crítico", icon: "x-circle" },
  nodata: { label: "Sin datos", icon: "slash-circle" },
  na: { label: "No aplica", icon: "minus-circle" },
};

/** Estado desconocido → se trata como "sin datos" (nunca como correcto). */
export const known = (state) => (state in STATES ? state : "nodata");

/**
 * Insignia de estado.
 *   badge("warning")                       → icono + AVISO
 *   badge("warning", { label: "Aviso · SNR bajo", compact: true })
 */
export function badge(state, { label, compact = false, large = false } = {}) {
  const s = known(state);
  const classes = ["badge", `badge--${s}`];
  if (compact) classes.push("badge--compact");
  if (large) classes.push("badge--lg");
  return h(
    "span",
    { class: classes.join(" ") },
    icon(STATES[s].icon, { size: compact ? 12 : 14 }),
    h("span", {}, label ?? STATES[s].label),
  );
}
