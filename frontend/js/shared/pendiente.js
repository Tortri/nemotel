// Vista de los módulos que aún no existen (Logs, Seguridad UE, Asistente).
// Quien desarrolle un módulo sustituye el index.js de su carpeta por el suyo
// y deja de usar esta vista.

import { h } from "../core/dom.js";
import { icon } from "../core/icons.js";

export function vistaPendiente({ titulo, descripcion, rama }) {
  return {
    mount(container) {
      container.append(
        h(
          "section",
          { class: "panel", "aria-labelledby": "pendiente-titulo" },
          h("h2", { id: "pendiente-titulo", class: "panel__title" }, titulo),
          h("p", { class: "panel__sub mono" }, "Módulo en desarrollo"),
          h(
            "div",
            { class: "note-box" },
            icon("tool", { size: 16 }),
            h(
              "div",
              {},
              h("p", {}, descripcion),
              h("p", { class: "mono muted" }, `Rama de trabajo: ${rama}`),
            ),
          ),
        ),
      );
      return { unmount() {} };
    },
  };
}
