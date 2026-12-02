// Aviso breve y no intrusivo (se anuncia a lectores de pantalla con aria-live).

import { h } from "../core/dom.js";

let region = null;
let timer = null;

export function toast(message) {
  if (!region) {
    region = h("div", { class: "toast", role: "status", "aria-live": "polite" });
    document.body.append(region);
  }
  region.textContent = message;
  region.classList.add("toast--show");
  clearTimeout(timer);
  timer = setTimeout(() => region.classList.remove("toast--show"), 3500);
}
