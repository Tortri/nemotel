// Formato de números, unidades y fechas en español de España (coma decimal, hora de 24 h).

const NBSP = " "; // espacio que no se parte entre el número y su unidad

const nf = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 2 });
const nf1 = new Intl.NumberFormat("es-ES", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

/** 6.96 → "6,96" */
export const fmt = (value) => nf.format(value);

/** 26.4 → "26,4"; 0 → "0,0" (siempre un decimal, para columnas que deben alinearse) */
export const fmt1 = (value) => nf1.format(value);

/** ("87", "%") → "87 %" con espacio fino que no se parte */
export function withUnit(text, unit) {
  return unit ? `${text}${NBSP}${unit}` : text;
}

/** Texto de un indicador de la API: número con unidad, texto tal cual o "—" si no hay valor. */
export function fmtValue(indicator) {
  const value = indicator.value;
  if (value === null || value === undefined) return "—";
  if (typeof value === "string") return value;
  return withUnit(fmt(value), indicator.unit);
}

/** Tiempo transcurrido: "hace 2 s", "hace 3 min", "hace 1 h". */
export function ago(sinceMs, nowMs = Date.now()) {
  const s = Math.max(0, Math.round((nowMs - sinceMs) / 1000));
  if (s < 60) return `hace ${s} s`;
  const m = Math.floor(s / 60);
  if (m < 60) return `hace ${m} min`;
  return `hace ${Math.floor(m / 60)} h`;
}

/** Fecha ISO en UTC sin milésimas: 2026-12-02T10:00:03Z */
export function utc(ts) {
  return new Date(ts).toISOString().replace(/\.\d+Z$/, "Z");
}

/** "UE 4601 [1]" a partir del RNTI y el identificador. */
export function ueName(ue) {
  return `UE ${String(ue.rnti).replace(/^0x/i, "")} [${ue.ue_id}]`;
}
