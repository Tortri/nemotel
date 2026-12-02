// Tema claro/oscuro. El oscuro es el predeterminado (centros de control, turnos largos).

import { store } from "./store.js";

function apply(theme) {
  document.documentElement.dataset.theme = theme;
}

export function initTheme() {
  apply(store.get().theme);
  store.subscribe((state, changed) => {
    if ("theme" in changed) apply(state.theme);
  });
}

export function toggleTheme() {
  store.set({ theme: store.get().theme === "dark" ? "light" : "dark" });
}
