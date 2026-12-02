// Flujo de datos: llama a un "cargador" cada cierto tiempo y avisa de lo que ocurre.
// Hoy pregunta a la API cada segundo (polling). En la Fase 5 se sustituirá por un
// WebSocket cambiando solo este fichero: quien lo usa recibe los mismos eventos.
//
// Eventos:
//   "data"   detail = lo que devolvió el cargador
//   "error"  detail = el error de la última petición
//   "status" detail = connecting | live | paused | reconnecting | offline

export class Stream extends EventTarget {
  #loader;
  #interval;
  #timer = null;
  #running = false;
  #paused = false;
  #busy = false;
  #failures = 0;

  /** Marca de tiempo (ms) de la próxima consulta; null si está parado o en pausa. */
  nextAt = null;
  status = "connecting";

  constructor(loader, { intervalMs = 1000 } = {}) {
    super();
    this.#loader = loader;
    this.#interval = intervalMs;
  }

  start() {
    if (this.#running) return;
    this.#running = true;
    this.#tick();
  }

  stop() {
    this.#running = false;
    clearTimeout(this.#timer);
    this.#timer = null;
    this.nextAt = null;
  }

  setInterval(ms) {
    if (ms > 0) this.#interval = ms;
  }

  setPaused(paused) {
    if (paused === this.#paused) return;
    this.#paused = paused;
    if (paused) {
      clearTimeout(this.#timer);
      this.nextAt = null;
      this.#emitStatus("paused");
    } else {
      this.#emitStatus(this.#failures > 0 ? "reconnecting" : "live");
      this.refreshNow();
    }
  }

  /** Pide datos ya, sin esperar al siguiente ciclo. */
  refreshNow() {
    if (!this.#running) return;
    clearTimeout(this.#timer);
    this.#tick();
  }

  async #tick() {
    if (!this.#running || this.#paused || this.#busy) return;
    this.#busy = true;
    try {
      const data = await this.#loader();
      this.#failures = 0;
      this.#emitStatus("live");
      this.dispatchEvent(new CustomEvent("data", { detail: data }));
    } catch (error) {
      this.#failures += 1;
      this.#emitStatus(this.#failures >= 3 ? "offline" : "reconnecting");
      this.dispatchEvent(new CustomEvent("error", { detail: error }));
    } finally {
      this.#busy = false;
      this.#schedule();
    }
  }

  #schedule() {
    clearTimeout(this.#timer);
    if (!this.#running || this.#paused) {
      this.nextAt = null;
      return;
    }
    // Con fallos se espera más entre intentos (hasta 5 s) para no saturar.
    const delay = this.#failures
      ? Math.min(5000, this.#interval * 2 ** Math.min(this.#failures, 3))
      : this.#interval;
    this.nextAt = Date.now() + delay;
    this.#timer = setTimeout(() => this.#tick(), delay);
  }

  #emitStatus(status) {
    if (status === this.status) return;
    this.status = status;
    this.dispatchEvent(new CustomEvent("status", { detail: status }));
  }
}
