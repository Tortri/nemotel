// Pestaña Logs (T25): logs en vivo del gNB, del UE (y sus consolas) y del propio portal, y los
// ficheros de las sesiones guardadas al detener el laboratorio.
//
// En vivo: se pide cada 2 s solo lo nuevo (el backend devuelve un cursor) y se guardan las últimas
// 2000 líneas; el filtro por nivel y la búsqueda se aplican aquí, al momento. Las sesiones
// guardadas se filtran en el backend, porque sus ficheros pueden ser grandes.

import { getJSON } from "../../core/api.js";
import { clear, h } from "../../core/dom.js";
import { fmt, fmt1, withUnit } from "../../core/format.js";
import { icon } from "../../core/icons.js";
import { badge } from "../../core/status.js";
import { panelHead } from "../../shared/panel.js";
import { stateMessage } from "../../shared/state-message.js";

const API = "/api/logs";
const MAX_LINEAS = 2000;
const INTERVALO_MS = 2000;

const NIVELES = [
  { id: "todos", label: "Todos" },
  { id: "error", label: "Errores" },
  { id: "aviso", label: "Avisos" },
  { id: "info", label: "Info" },
];

function tamano(bytes) {
  if (bytes == null) return "";
  if (bytes >= 1e6) return withUnit(fmt1(bytes / 1e6), "MB");
  if (bytes >= 1e3) return withUnit(fmt1(bytes / 1e3), "kB");
  return withUnit(fmt(bytes), "B");
}

function hora(ts) {
  const fecha = new Date(ts);
  const dia = fecha.toLocaleDateString("es-ES", { day: "2-digit", month: "2-digit" });
  return `${dia} ${fecha.toLocaleTimeString("es-ES", { hour12: false })}`;
}

// --- Logs en vivo --------------------------------------------------------------------------------

function panelVivo({ toast }) {
  const estado = {
    fuente: "gnb",
    fuentes: [],
    lineas: [],
    cursor: null,
    nivel: "todos",
    buscar: "",
    siguiendo: true,
    peticiones: false,
    temporizador: null,
    vivo: true,
    pedido: 0,
  };

  const selector = h("div", { class: "seg logs-fuentes", role: "group", "aria-label": "Log que se muestra" });
  const ruta = h("p", { class: "mono muted logs-ruta" });
  const chips = h("div", { class: "logs-niveles", role: "group", "aria-label": "Filtrar por nivel" });
  const buscar = h("input", {
    class: "select logs-buscar",
    type: "search",
    placeholder: "Buscar (NGAP, RRC, PDU, Registration…)",
    "aria-label": "Buscar en el log",
    onInput: (event) => {
      estado.buscar = event.target.value.trim().toLowerCase();
      pintarLineas();
    },
  });
  const seguir = h(
    "button",
    { type: "button", class: "btn btn--active", "aria-pressed": "true", onClick: () => alternarSeguir() },
    icon("pause", { size: 14 }),
    h("span", {}, "Pausar"),
  );
  const peticiones = h(
    "label",
    { class: "logs-peticiones", hidden: true },
    h("input", {
      type: "checkbox",
      onChange: (event) => {
        estado.peticiones = event.target.checked;
        reiniciar();
      },
    }),
    "Incluir las peticiones GET correctas",
  );
  const cuenta = h("p", { class: "cell-sub logs-cuenta", role: "status" });
  const aviso = h("div");
  const texto = h("pre", { class: "logs-texto mono", tabindex: "0", "aria-label": "Líneas del log", "aria-live": "off" });

  function pintarFuentes() {
    clear(selector);
    for (const f of estado.fuentes) {
      selector.append(
        h(
          "button",
          {
            type: "button",
            "aria-pressed": String(f.id === estado.fuente),
            title: f.nota ?? f.ruta ?? "",
            onClick: () => {
              estado.fuente = f.id;
              reiniciar();
            },
          },
          f.nombre,
          f.estado !== "ok" && h("span", { class: "logs-fuente__marca" }, badge(f.estado, { compact: true, label: f.estado === "nodata" ? "No existe" : "Sin permiso" })),
        ),
      );
    }
    const actual = estado.fuentes.find((f) => f.id === estado.fuente);
    ruta.textContent = actual
      ? [actual.ruta ?? "en memoria", actual.bytes != null ? tamano(actual.bytes) : null, actual.modificado ? `modificado ${hora(actual.modificado)}` : null]
          .filter(Boolean)
          .join(" · ")
      : "";
    clear(aviso);
    if (actual?.nota && actual.estado !== "ok") {
      aviso.append(h("p", { class: "su-note logs-nota" }, icon("info", { size: 16 }), h("span", {}, actual.nota)));
    }
    peticiones.hidden = estado.fuente !== "portal";
  }

  function visibles() {
    return estado.lineas.filter(
      (l) =>
        (estado.nivel === "todos" || l.nivel === estado.nivel) &&
        (!estado.buscar || l.texto.toLowerCase().includes(estado.buscar)),
    );
  }

  function pintarChips() {
    const cuentas = { todos: estado.lineas.length, error: 0, aviso: 0, info: 0 };
    for (const l of estado.lineas) if (l.nivel in cuentas) cuentas[l.nivel] += 1;
    clear(chips);
    for (const n of NIVELES) {
      chips.append(
        h(
          "button",
          {
            type: "button",
            class: `chip logs-chip logs-chip--${n.id}`,
            "aria-pressed": String(estado.nivel === n.id),
            onClick: () => {
              estado.nivel = n.id;
              pintarChips();
              pintarLineas();
            },
          },
          n.label,
          h("span", { class: "mono num" }, fmt(cuentas[n.id])),
        ),
      );
    }
  }

  function pintarLineas() {
    const lista = visibles();
    clear(texto);
    for (const l of lista) {
      texto.append(h("span", { class: `logs-linea${l.nivel ? ` logs-linea--${l.nivel}` : ""}` }, l.texto), "\n");
    }
    if (lista.length === 0) texto.append(estado.lineas.length ? "(ninguna línea cumple el filtro)" : "(sin líneas todavía)");
    cuenta.textContent =
      lista.length === estado.lineas.length
        ? `${fmt(estado.lineas.length)} líneas (se guardan las últimas ${fmt(MAX_LINEAS)})`
        : `${fmt(lista.length)} de ${fmt(estado.lineas.length)} líneas`;
    if (estado.siguiendo) texto.scrollTop = texto.scrollHeight;
  }

  async function sondear() {
    clearTimeout(estado.temporizador);
    if (!estado.vivo) return;
    const pedido = ++estado.pedido;
    const q = new URLSearchParams({ limite: "1000" });
    if (estado.cursor != null) q.set("desde", String(estado.cursor));
    if (estado.fuente === "portal" && estado.peticiones) q.set("peticiones", "true");
    try {
      const r = await getJSON(`${API}/vivo/${encodeURIComponent(estado.fuente)}?${q}`);
      if (pedido !== estado.pedido) return; // se cambió de log mientras tanto
      if (r.reiniciado) estado.lineas = [];
      estado.lineas = estado.lineas.concat(r.lineas).slice(-MAX_LINEAS);
      estado.cursor = r.cursor;
      if (r.aviso) toast(r.aviso);
      if (r.reiniciado || r.lineas.length > 0) {
        pintarChips();
        pintarLineas();
      }
    } catch (error) {
      if (pedido !== estado.pedido) return;
      estado.lineas = [];
      clear(texto);
      texto.append(`No se puede leer este log: ${error.message}`);
      cuenta.textContent = "";
      pintarChips();
    }
    if (estado.siguiendo && estado.vivo) estado.temporizador = setTimeout(sondear, INTERVALO_MS);
  }

  async function cargarFuentes() {
    try {
      const datos = await getJSON(`${API}/fuentes`);
      estado.fuentes = datos.fuentes;
      pintarFuentes();
    } catch (error) {
      clear(aviso);
      aviso.append(stateMessage({ icon: "x-circle", title: "No se pudo leer la lista de logs", detail: error.message, compact: true }));
    }
  }

  function reiniciar() {
    estado.cursor = null;
    estado.lineas = [];
    pintarFuentes();
    pintarChips();
    pintarLineas();
    sondear();
  }

  function alternarSeguir() {
    estado.siguiendo = !estado.siguiendo;
    seguir.setAttribute("aria-pressed", String(estado.siguiendo));
    seguir.classList.toggle("btn--active", estado.siguiendo);
    clear(seguir);
    seguir.append(icon(estado.siguiendo ? "pause" : "play", { size: 14 }), h("span", {}, estado.siguiendo ? "Pausar" : "Seguir"));
    if (estado.siguiendo) sondear();
    else clearTimeout(estado.temporizador);
  }

  const panel = h(
    "section",
    { class: "panel", "aria-labelledby": "logs-vivo-titulo" },
    panelHead({
      id: "logs-vivo-titulo",
      title: "Logs en vivo",
      subtitle: "gNB, UE y el propio portal · se actualiza cada 2 s",
      iconName: "terminal",
      right: seguir,
    }),
    selector,
    ruta,
    aviso,
    h("div", { class: "logs-controles" }, chips, buscar, peticiones),
    cuenta,
    texto,
  );

  return {
    panel,
    async iniciar() {
      await cargarFuentes();
      reiniciar();
    },
    refrescarFuentes: cargarFuentes,
    parar() {
      estado.vivo = false;
      clearTimeout(estado.temporizador);
    },
  };
}

// --- Sesiones guardadas ------------------------------------------------------------------------------

function panelSesiones({ toast }) {
  const lista = h("div");
  const visor = h("div", { class: "logs-visor", hidden: true });
  const actual = { sesion: null, fichero: null, fin: null, buscar: "", problemas: false };

  const titulo = h("h3", { class: "su-hist__titulo" });
  const buscar = h("input", {
    class: "select logs-buscar",
    type: "search",
    placeholder: "Buscar en el fichero (Intro)",
    "aria-label": "Buscar en el fichero",
    onChange: (event) => {
      actual.buscar = event.target.value;
      verFichero();
    },
  });
  const soloProblemas = h(
    "button",
    {
      type: "button",
      class: "btn",
      "aria-pressed": "false",
      onClick: () => {
        actual.problemas = !actual.problemas;
        soloProblemas.setAttribute("aria-pressed", String(actual.problemas));
        soloProblemas.classList.toggle("btn--active", actual.problemas);
        verFichero();
      },
    },
    "Solo errores y avisos",
  );
  const cuenta = h("p", { class: "cell-sub logs-cuenta", role: "status" });
  const texto = h("pre", { class: "logs-texto mono", tabindex: "0", "aria-label": "Contenido del fichero" });
  visor.append(titulo, h("div", { class: "logs-controles" }, buscar, soloProblemas), cuenta, texto);

  async function verFichero() {
    if (!actual.sesion) return;
    const q = new URLSearchParams({ buscar: actual.buscar, problemas: String(actual.problemas), limite: "1000" });
    const ruta = `${API}/sesiones/${encodeURIComponent(actual.sesion)}/${encodeURIComponent(actual.fichero)}?${q}`;
    titulo.textContent = `${actual.fichero.replace(/\.gz$/, "")} · sesión que terminó el ${hora(actual.fin)}`;
    visor.hidden = false;
    try {
      const r = await getJSON(ruta);
      texto.textContent = r.lineas.join("\n") || "(ninguna línea cumple el filtro)";
      cuenta.textContent =
        r.total > r.lineas.length ? `Últimas ${fmt(r.lineas.length)} de ${fmt(r.total)} líneas` : `${fmt(r.total)} líneas`;
      texto.scrollTop = texto.scrollHeight;
    } catch (error) {
      texto.textContent = "";
      cuenta.textContent = `No se pudo leer el fichero: ${error.message}`;
    }
  }

  function abrir(sesion, fichero, fin) {
    Object.assign(actual, { sesion, fichero, fin });
    verFichero();
  }

  function pintar(datos) {
    clear(lista);
    if (datos.sesiones.length === 0) {
      lista.append(
        stateMessage({
          icon: "info",
          title: "Aún no hay sesiones guardadas",
          detail: `Se guardan en ${datos.carpeta} al detener el laboratorio («Detener todo» en Seguridad UE o lab.sh stop).`,
          compact: true,
        }),
      );
      return;
    }
    lista.append(
      h(
        "div",
        { class: "table-wrap" },
        h(
          "table",
          { class: "data", "aria-label": "Sesiones guardadas" },
          h(
            "thead",
            {},
            h(
              "tr",
              {},
              h("th", { scope: "col" }, "Fin de la sesión"),
              h("th", { scope: "col" }, "Errores y avisos"),
              h("th", { scope: "col" }, "Ficheros"),
            ),
          ),
          h(
            "tbody",
            {},
            datos.sesiones.map((s) =>
              h(
                "tr",
                {},
                h("td", { class: "mono" }, hora(s.fin)),
                h(
                  "td",
                  {},
                  s.problemas > 0
                    ? badge("warning", { label: s.problemas === 1 ? "1 línea" : `${fmt(s.problemas)} líneas`, compact: true })
                    : badge("ok", { label: "Ninguno", compact: true }),
                ),
                h(
                  "td",
                  {},
                  h(
                    "div",
                    { class: "logs-ficheros" },
                    s.ficheros.map((f) =>
                      h(
                        "button",
                        { type: "button", class: "btn", title: tamano(f.bytes), onClick: () => abrir(s.id, f.nombre, s.fin) },
                        f.nombre.replace(/\.gz$/, ""),
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }

  async function cargar() {
    try {
      pintar(await getJSON(`${API}/sesiones`));
    } catch (error) {
      clear(lista);
      lista.append(stateMessage({ icon: "x-circle", title: "No se pudieron cargar las sesiones", detail: error.message, compact: true }));
    }
  }

  const actualizar = h(
    "button",
    {
      type: "button",
      class: "btn",
      onClick: async () => {
        await cargar();
        toast("Sesiones actualizadas");
      },
    },
    "Actualizar",
  );

  const panel = h(
    "section",
    { class: "panel", "aria-labelledby": "logs-ses-titulo" },
    panelHead({
      id: "logs-ses-titulo",
      title: "Sesiones guardadas",
      subtitle: "Los logs de cada sesión del laboratorio, guardados al detenerlo · sus registros pasan al historial de Seguridad UE",
      iconName: "table",
      right: actualizar,
    }),
    lista,
    visor,
  );

  return { panel, cargar };
}

export default {
  styles: ["css/logs.css"],

  mount(container, { toast }) {
    const vivo = panelVivo({ toast });
    const sesiones = panelSesiones({ toast });
    container.append(h("div", { class: "logs" }, vivo.panel, sesiones.panel));
    vivo.iniciar();
    sesiones.cargar();
    // El tamaño y la fecha de cada log se actualizan cada 10 s (por si aparece uno que no existía)
    const fuentes = setInterval(vivo.refrescarFuentes, 10000);
    return {
      unmount() {
        vivo.parar();
        clearInterval(fuentes);
      },
    };
  },
};
