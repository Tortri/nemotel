// Barra lateral: logotipo, topología de red (con el estado de cada entidad) y datos del equipo.
// La lista sale de lo que publica el módulo Salud en el store (topology).

import { h } from "../core/dom.js";
import { store } from "../core/store.js";
import { badge } from "../core/status.js";

export function mountSidebar(root) {
  const logo = h("img", { class: "brand__logo", alt: "NEMOTEL" });
  const list = h("ul", { class: "topo" });
  const version = h("span", { class: "mono muted" });
  const host = h("div", { class: "sidebar__host mono" });

  root.append(
    h(
      "div",
      { class: "sidebar__top" },
      h("div", { class: "brand" }, logo),
      h(
        "nav",
        { class: "sidebar__section", "aria-label": "Entidades de la red" },
        h("span", { class: "label-caps" }, "Topología de red"),
        list,
      ),
    ),
    h(
      "div",
      { class: "sidebar__foot" },
      h("div", { class: "sidebar__foot-row" }, h("span", { class: "label-caps muted" }, "NEMOTEL"), version),
      host,
    ),
  );

  function goToCard(id) {
    const card = document.getElementById(`card-${id}`);
    if (card) {
      card.scrollIntoView({ behavior: "smooth", block: "center" });
      card.focus?.();
    }
  }

  function render(state) {
    logo.src = `assets/nemotel-lockup-${state.theme === "dark" ? "dark" : "light"}.svg`;
    version.textContent = state.meta ? `v${state.meta.version}` : "";
    host.textContent = `Host: ${state.meta?.node_name ?? "—"}`;
    list.replaceChildren(
      ...state.topology.map((item) =>
        h(
          "li",
          {},
          h(
            "button",
            { class: "topo__item", type: "button", "data-entity": item.id, onClick: () => goToCard(item.id) },
            h("span", { class: "topo__label" }, h("span", { class: "dot", "aria-hidden": "true" }), h("span", {}, item.label)),
            badge(item.state, { compact: true }),
          ),
        ),
      ),
    );
  }

  render(store.get());
  store.subscribe((state, changed) => {
    if ("theme" in changed || "meta" in changed || "topology" in changed) render(state);
  });
}
