// Registro de módulos: una línea por pestaña. Es el único fichero común que hay que tocar
// para añadir un módulo nuevo.
//
// Contrato de un módulo (el index.js de su carpeta exporta por defecto):
//   { mount(container, { store, toast }) → { unmount() } }
//   - mount dibuja el módulo dentro de `container` y devuelve cómo deshacerlo.
//   - unmount debe parar temporizadores y suscripciones al store.

export const MODULES = [
  { id: "salud", title: "Salud", shortcut: "s", loader: () => import("./salud/index.js") },
  { id: "logs", title: "Logs", shortcut: "l", loader: () => import("./logs/index.js") },
  { id: "seguridad-ue", title: "Seguridad UE", shortcut: "u", loader: () => import("./seguridad-ue/index.js") },
  { id: "asistente", title: "Asistente", shortcut: "a", loader: () => import("./asistente/index.js") },
];
