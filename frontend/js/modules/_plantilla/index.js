// PLANTILLA de módulo del frontend. No está en registry.js, así que no aparece como pestaña.
//
// Cómo usarla:
//   1. Copiar la carpeta:  cp -r frontend/js/modules/_plantilla frontend/js/modules/logs
//   2. Cambiar ID por el de vuestro módulo (el mismo que la carpeta del backend).
//   3. Añadir una línea a registry.js:
//        { id: "logs", title: "Logs", shortcut: "l", loader: () => import("./logs/index.js") },
//   4. Sustituir el título, las columnas y el dibujo por los vuestros.
//
// Este ejemplo pide /api/<ID>/listado cada 2 s y lo dibuja con los componentes comunes.
// No publica nada en el store: lo que muestra la cabecera (aviso global, topología) es de Salud.

import { getJSON } from "../../core/api.js";
import { clear, h } from "../../core/dom.js";
import { Stream } from "../../core/stream.js";
import { badge } from "../../core/status.js";
import { panelHead } from "../../shared/panel.js";
import { stateMessage } from "../../shared/state-message.js";

const ID = "plantilla";

export default {
  // Hojas de estilo propias, si las necesitáis (se cargan antes de mount):
  // styles: [`css/${ID}.css`],

  mount(container) {
    const panel = h("section", { class: "panel", "aria-labelledby": `${ID}-titulo` });
    container.append(panel);

    const stream = new Stream(() => getJSON(`/api/${ID}/listado`), { intervalMs: 2000 });

    function render(listado) {
      clear(panel);
      panel.append(panelHead({ id: `${ID}-titulo`, title: "Título del módulo", subtitle: "Qué muestra esta pantalla" }));

      if (listado.elementos.length === 0) {
        panel.append(
          stateMessage({
            icon: "info",
            title: "Todavía no hay elementos",
            detail: "Cuando existan, aparecerán aquí.",
            compact: true,
          }),
        );
        return;
      }

      panel.append(
        h(
          "div",
          { class: "table-wrap" },
          h(
            "table",
            { class: "data", "aria-labelledby": `${ID}-titulo` },
            h(
              "thead",
              {},
              h("tr", {}, h("th", { scope: "col" }, "Nombre"), h("th", { scope: "col", class: "state-col" }, "Estado")),
            ),
            h(
              "tbody",
              {},
              listado.elementos.map((e) =>
                h(
                  "tr",
                  {},
                  h("th", { scope: "row", style: "font-weight:400" }, e.nombre),
                  h("td", { class: "state-col" }, badge(e.estado, { compact: true })),
                ),
              ),
            ),
          ),
        ),
      );
    }

    stream.addEventListener("data", (event) => render(event.detail));
    stream.addEventListener("error", (event) => {
      clear(panel);
      panel.append(
        stateMessage({
          icon: "x-circle",
          title: "No se pudieron cargar los datos",
          detail: event.detail.message,
          action: { label: "Reintentar", onClick: () => stream.refreshNow() },
        }),
      );
    });
    stream.start();

    return {
      unmount() {
        stream.stop(); // siempre parar temporizadores y suscripciones
      },
    };
  },
};
