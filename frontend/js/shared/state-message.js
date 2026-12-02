// Mensaje de estado para vacío, error o sin conexión.
// Siempre dice qué pasó, por qué y qué hacer.

import { h } from "../core/dom.js";
import { icon } from "../core/icons.js";

/**
 * stateMessage({ icon: "x-circle", title: "…", detail: "…", action: { label, onClick }, compact })
 */
export function stateMessage({ icon: iconName = "info", title, detail, action, compact = false }) {
  return h(
    "div",
    { class: `state-msg${compact ? " state-msg--compact" : ""}`, role: "status" },
    h("div", { class: "state-msg__title" }, icon(iconName, { size: 16 }), title),
    detail && h("p", { class: "state-msg__detail" }, detail),
    action && h("button", { class: "btn", type: "button", onClick: action.onClick }, action.label),
  );
}
