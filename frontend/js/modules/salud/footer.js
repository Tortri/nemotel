// Pie de la pantalla: política de retención, cuenta atrás hasta la próxima recogida de
// datos y el botón "Forzar sincronización".

import { h } from "../../core/dom.js";
import { icon } from "../../core/icons.js";
import { CONFIG } from "../../config.js";
import { fmt1 } from "../../core/format.js";

/**
 * Devuelve { el, update(), destroy() }.
 *   getNextAt()  → marca de tiempo (ms) de la próxima consulta, o null
 *   isPaused()   → true si el flujo está en pausa
 *   onForce()    → se llama al pulsar "Forzar sincronización"
 */
export function createFooter({ getNextAt, isPaused, getHost, onForce }) {
  const host = h("span", { class: "mono" });
  const countdown = h("span", { class: "mono num", style: "color:var(--text)" });

  const el = h(
    "footer",
    { class: "panel" },
    h(
      "div",
      { class: "footer-line mono" },
      icon("shield", { size: 16 }),
      h("span", {}, `Política NOC: retención de telemetría de ${CONFIG.retentionHours} horas activa en host `),
      host,
    ),
    h(
      "div",
      { class: "footer-line mono muted", style: "margin-top:8px" },
      h("span", {}, "Próximo ciclo de recolección en: "),
      countdown,
      h("button", { class: "btn btn--link", type: "button", onClick: onForce }, "Forzar sincronización"),
    ),
  );

  function update() {
    host.textContent = getHost() ?? "—";
    if (isPaused()) {
      countdown.textContent = "PAUSADO";
      return;
    }
    const nextAt = getNextAt();
    if (nextAt == null) {
      countdown.textContent = "—";
      return;
    }
    countdown.textContent = `${fmt1(Math.max(0, nextAt - Date.now()) / 1000)} s`;
  }

  const timer = setInterval(update, 200);
  update();
  return { el, update, destroy: () => clearInterval(timer) };
}
