// Cliente de la API. Es el único fichero que sabe cómo se piden los datos:
// si mañana cambian las rutas o llega el WebSocket, se toca aquí y en stream.js.

import { CONFIG } from "../config.js";

export class ApiError extends Error {
  constructor(message, { status = null, cause = null } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.cause = cause;
  }
}

/** GET que devuelve JSON. Lanza ApiError con un mensaje comprensible si algo falla. */
export async function getJSON(path, { timeoutMs = CONFIG.requestTimeoutMs } = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(CONFIG.apiBase + path, {
      headers: { Accept: "application/json" },
      signal: controller.signal,
    });
    if (!response.ok) {
      let detail = "";
      try {
        detail = (await response.json()).detail ?? "";
      } catch {
        // la respuesta de error no era JSON
      }
      throw new ApiError(`HTTP ${response.status}${detail ? `: ${detail}` : ""}`, {
        status: response.status,
      });
    }
    return await response.json();
  } catch (error) {
    if (error instanceof ApiError) throw error;
    const aborted = error?.name === "AbortError";
    throw new ApiError(
      aborted ? "La API no respondió a tiempo" : "No se puede contactar con la API",
      { cause: error },
    );
  } finally {
    clearTimeout(timer);
  }
}

/** Rutas del módulo Salud (backend: /api/salud/...). */
export const saludApi = {
  meta: () => getJSON("/api/salud/meta"),
  overview: () => getJSON("/api/salud/overview"),
  ues: () => getJSON("/api/salud/ues"),
  comprobaciones: () => getJSON("/api/salud/comprobaciones"),
  proceso: (nombre) => getJSON(`/api/salud/process/${encodeURIComponent(nombre)}`),
};
