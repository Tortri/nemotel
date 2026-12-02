// Cabecera común de los paneles: icono opcional, título, subtítulo y algo a la derecha.

import { h } from "../core/dom.js";
import { icon } from "../core/icons.js";

export function panelHead({ id, title, subtitle, iconName, right }) {
  return h(
    "header",
    { class: "panel__head" },
    h(
      "div",
      { class: "panel__titles" },
      iconName && h("span", { class: "panel__icon" }, icon(iconName, { size: 20 })),
      h(
        "div",
        {},
        h("h2", { id, class: "panel__title" }, title),
        subtitle && h("p", { class: "panel__sub mono" }, subtitle),
      ),
    ),
    right,
  );
}
