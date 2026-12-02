// Carga de hojas de estilo propias de un módulo.
// Un módulo las declara en su index.js (styles: ["css/logs.css"]) y main.js las carga
// antes de dibujarlo. Así nadie tiene que editar index.html para añadir su CSS.

/** Añade la hoja al <head> una sola vez. Se resuelve cuando carga (o falla: sin estilos la vista sigue funcionando). */
export function loadStyles(href) {
  const already = [...document.querySelectorAll('link[rel="stylesheet"]')].some(
    (link) => link.getAttribute("href") === href,
  );
  if (already) return Promise.resolve();

  return new Promise((resolve) => {
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = href;
    link.addEventListener("load", resolve, { once: true });
    link.addEventListener("error", () => {
      console.warn(`No se pudo cargar la hoja de estilos ${href}`);
      resolve();
    }, { once: true });
    document.head.append(link);
  });
}
