// Ajustes de la interfaz. Lo que depende del entorno vive aquí, no repartido por los módulos.

export const CONFIG = {
  // Dirección de la API. Vacía = el mismo servidor que sirve la interfaz.
  // Para apuntar a otra: window.NEMOTEL_API_BASE = "http://127.0.0.1:8000" antes de cargar main.js.
  apiBase: window.NEMOTEL_API_BASE ?? "",

  // Tiempo máximo de espera de cada petición a la API.
  requestTimeoutMs: 4000,

  // Grafana del laboratorio (guía §5.3 del entorno ARM).
  grafanaUrl: "http://127.0.0.1:3300",

  // Retención de Prometheus (debe coincidir con deploy/compose.monitoring.yml).
  retentionHours: 24,

  // Proceso que se inspecciona en la pantalla de Salud.
  processName: "gnb",
};
