/**
 * Atom : cartes et chips Lovelace.
 *
 * Servi par l'intégration `atom` (custom_components/atom/www/atom-cards.js) et chargé automatiquement
 * sur tous les tableaux de bord : rien à ajouter dans les ressources. Aucune dépendance, aucun build.
 *
 * Ce fichier est la source des cartes : modifie-le directement.
 */
const ATOM_CARDS_VERSION = "0.1.0";

console.info(
  `%c ATOM-CARDS %c v${ATOM_CARDS_VERSION} `,
  "color:white;background:#0b6e8a;font-weight:700;border-radius:4px 0 0 4px;padding:2px 6px;",
  "color:#0b6e8a;background:#d9eef4;border-radius:0 4px 4px 0;padding:2px 6px;"
);

window.customCards = window.customCards || [];

/* ---------- utilitaires ---------- */

const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (n, d = 0) => Number(n).toLocaleString("fr-FR", { maximumFractionDigits: d });

function remaining(ms) {
  const s = Math.max(0, Math.round(ms / 1000));
  if (s < 90) return `${s} s`;
  if (s < 5400) return `${Math.round(s / 60)} min`;
  if (s < 129600) return `${Math.round(s / 3600)} h`;
  return `${Math.round(s / 86400)} j`;
}
function ago(ms) {
  const s = Math.max(0, Math.round((Date.now() - ms) / 1000));
  if (s < 5) return "à l'instant";
  if (s < 60) return `il y a ${s} s`;
  if (s < 3600) return `il y a ${Math.round(s / 60)} min`;
  if (s < 86400) return `il y a ${Math.round(s / 3600)} h`;
  return `il y a ${Math.round(s / 86400)} j`;
}

const STYLE = `
:host{display:block}
ha-card{padding:14px 16px;overflow:hidden}
.t{display:flex;justify-content:space-between;align-items:baseline;gap:8px;font-size:16px;font-weight:600;color:var(--primary-text-color);margin-bottom:10px}
.t small{font-size:12px;font-weight:400;color:var(--secondary-text-color)}
.sub{font-size:12px;color:var(--secondary-text-color)}
.muted{color:var(--secondary-text-color)}
.empty{padding:14px 0;text-align:center;color:var(--secondary-text-color)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(78px,1fr));gap:8px}
.tile{background:var(--secondary-background-color);border-radius:8px;padding:8px 10px;cursor:pointer;min-width:0}
.tile b{display:block;font-size:20px;font-weight:600;font-variant-numeric:tabular-nums;color:var(--primary-text-color)}
.bars{display:flex;align-items:flex-end;gap:3px;height:64px;margin-top:14px}
.bars i{flex:1;background:var(--primary-color);border-radius:2px 2px 0 0;min-height:2px;position:relative}
.bars s{position:absolute;left:0;right:0;bottom:0;background:var(--error-color,#db4437);display:block}
.axis{display:flex;justify-content:space-between;font-size:10px;color:var(--secondary-text-color);margin-top:3px}
.row{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:8px 0;border-top:1px solid var(--divider-color);min-width:0}
.row:first-of-type{border-top:0}
.row .l{min-width:0;flex:1}
.row .l b{display:block;font-weight:500;color:var(--primary-text-color);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.row .r{display:flex;align-items:center;gap:6px;flex:none}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px;background:var(--disabled-text-color,#9e9e9e)}
.dot.g{background:var(--success-color,#43a047)}.dot.r{background:var(--error-color,#db4437)}.dot.y{background:var(--warning-color,#ffa600)}
.pill{font-size:11px;font-weight:600;padding:2px 8px;border-radius:99px;background:var(--secondary-background-color);color:var(--secondary-text-color);white-space:nowrap}
.pill.g{background:color-mix(in srgb,var(--success-color,#43a047) 18%,transparent);color:var(--success-color,#43a047)}
.pill.y{background:color-mix(in srgb,var(--warning-color,#ffa600) 20%,transparent);color:var(--warning-color,#ffa600)}
.pill.r{background:color-mix(in srgb,var(--error-color,#db4437) 18%,transparent);color:var(--error-color,#db4437)}
button{font:inherit;font-size:13px;border:1px solid var(--divider-color);background:transparent;color:var(--primary-text-color);border-radius:8px;padding:5px 10px;cursor:pointer}
button:hover{background:var(--secondary-background-color)}
button.on{background:var(--primary-color);border-color:var(--primary-color);color:var(--text-primary-color,#fff)}
button:disabled{opacity:.5;cursor:default}
button.sm{padding:3px 8px;font-size:12px}
.btns{display:flex;flex-wrap:wrap;gap:6px}
.sw{position:relative;width:38px;height:22px;border-radius:99px;background:var(--disabled-text-color,#9e9e9e);cursor:pointer;flex:none;border:0;padding:0}
.sw::after{content:"";position:absolute;top:3px;left:3px;width:16px;height:16px;border-radius:50%;background:#fff;transition:transform .15s}
.sw.on{background:var(--primary-color)}.sw.on::after{transform:translateX(16px)}
.big{display:flex;align-items:center;gap:12px}
.big .ic{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;background:color-mix(in srgb,var(--success-color,#43a047) 18%,transparent);color:var(--success-color,#43a047)}
.big .ic.y{background:color-mix(in srgb,var(--warning-color,#ffa600) 20%,transparent);color:var(--warning-color,#ffa600)}
.big .ic.r{background:color-mix(in srgb,var(--error-color,#db4437) 18%,transparent);color:var(--error-color,#db4437)}
.big .grow{flex:1;min-width:0}
.big .grow b{display:block;font-size:16px}
.rk{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 10px;margin-top:6px}
.rk span:first-child{font-family:var(--code-font-family,monospace);font-size:12.5px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.rk u{grid-column:1/-1;height:4px;border-radius:2px;background:var(--primary-color);display:block;margin-bottom:4px}
.rk.bl u{background:var(--error-color,#db4437)}
.log .row{padding:6px 0}
.log .mono{font-family:var(--code-font-family,monospace);font-size:12.5px}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chip{display:inline-flex;align-items:center;gap:6px;background:var(--ha-card-background,var(--card-background-color));color:var(--primary-text-color);border-radius:99px;padding:5px 12px 5px 6px;font-size:13px;font-weight:500;cursor:pointer;border:0;box-shadow:var(--ha-card-box-shadow,0 1px 2px rgba(0,0,0,.12))}
.chip i{width:22px;height:22px;border-radius:50%;display:grid;place-items:center;font-size:11px;font-style:normal;font-weight:700;background:color-mix(in srgb,var(--primary-color) 18%,transparent);color:var(--primary-color)}
.chip.g i{background:color-mix(in srgb,var(--success-color,#43a047) 18%,transparent);color:var(--success-color,#43a047)}
.chip.y i{background:color-mix(in srgb,var(--warning-color,#ffa600) 20%,transparent);color:var(--warning-color,#ffa600)}
.chip.r i{background:color-mix(in srgb,var(--error-color,#db4437) 18%,transparent);color:var(--error-color,#db4437)}
.chip small{font-weight:400;color:var(--secondary-text-color)}
input{font:inherit;flex:1;min-width:0;background:var(--secondary-background-color);color:var(--primary-text-color);border:1px solid var(--divider-color);border-radius:8px;padding:7px 10px}
`;

/* ---------- base des cartes ---------- */

class AtomCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._sig = null;
    this.shadowRoot.addEventListener("click", (e) => this._onClick && this._onClick(e));
  }
  static get defaults() { return {}; }
  setConfig(config) {
    this._config = { ...this.constructor.defaults, ...(config || {}) };
    this._sig = null;
    if (this._hass) this._update();
  }
  set hass(hass) {
    this._hass = hass;
    if (this._config) this._update();
  }
  getCardSize() { return 3; }
  connectedCallback() { if (this._start) this._start(); }
  disconnectedCallback() { if (this._stop) this._stop(); }

  _state(id) { return this._hass && this._hass.states[id]; }
  _attrs(id) { const s = this._state(id); return (s && s.attributes) || {}; }
  _num(id) { const s = this._state(id); return s && s.state !== "unavailable" && s.state !== "unknown" ? Number(s.state) : null; }
  _sigOf(ids) { return ids.map((i) => { const s = this._state(i); return s ? s.state + "|" + s.last_updated : "-"; }).join(";"); }
  _update() {
    const sig = this._signature();
    if (sig === this._sig) return;
    this._sig = sig;
    this._draw();
  }
  _set(html) { this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card>${html}</ha-card>`; }
  _title(def, sub) {
    const t = this._config.title === undefined ? def : this._config.title;
    return t ? `<div class="t"><span>${esc(t)}</span>${sub ? `<small>${esc(sub)}</small>` : ""}</div>` : "";
  }
  _call(domain, service, data) { return this._hass.callService(domain, service, data).catch((e) => this._toast(e)); }
  _press(entity) { return this._call("button", "press", { entity_id: entity }); }
  _more(entity) { this.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId: entity }, bubbles: true, composed: true })); }
  _toast(e) {
    this.dispatchEvent(new CustomEvent("hass-notification", { detail: { message: (e && e.message) || String(e) }, bubbles: true, composed: true }));
  }
  // chaque élément portant data-more="entité" ouvre sa fiche
  _moreClick(e) {
    const m = e.target.closest("[data-more]");
    if (m) { this._more(m.dataset.more); return true; }
    return false;
  }
}

/* ---------- éditeurs (formulaire natif de Home Assistant) ---------- */

function makeEditor(schema, labels) {
  return class extends HTMLElement {
    setConfig(c) { this._config = c; this._build(); }
    set hass(h) { this._hass = h; if (this._form) this._form.hass = h; }
    _build() {
      if (!this._form) {
        this._form = document.createElement("ha-form");
        this._form.computeLabel = (s) => labels[s.name] || s.name;
        this._form.addEventListener("value-changed", (ev) => {
          ev.stopPropagation();
          this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: ev.detail.value }, bubbles: true, composed: true }));
        });
        this.appendChild(this._form);
      }
      this._form.schema = schema;
      this._form.data = this._config;
      if (this._hass) this._form.hass = this._hass;
    }
  };
}
const F = {
  title: { name: "title", selector: { text: {} } },
  limit: (def, max) => ({ name: "limit", selector: { number: { min: 1, max, mode: "box" } } }),
  bool: (name) => ({ name, selector: { boolean: {} } }),
};
const LABELS = {
  title: "Titre", compact: "Affichage compact", show_chart: "Courbe des 24 heures", hide_when_ok: "Masquer quand tout va bien",
  show_groups: "Afficher les groupes", show_queries: "Afficher le nombre de requêtes", kind: "Classement", limit: "Nombre de lignes",
  only_blocked: "Seulement les requêtes bloquées", chips: "Chips affichés", always: "Toujours afficher les alertes",
};

function register(tag, cls, name, description, schema, stub) {
  customElements.define(tag, cls);
  customElements.define(tag + "-editor", makeEditor(schema, LABELS));
  cls.getConfigElement = () => document.createElement(tag + "-editor");
  cls.getStubConfig = () => ({ ...stub });
  window.customCards.push({ type: tag, name, description, preview: true, documentationURL: "https://github.com/zephyroff/atom-ha" });
}

/* ---------- atom-stats-card ---------- */

class AtomStatsCard extends AtomCard {
  static get defaults() { return { show_chart: true, compact: false }; }
  _signature() { return this._sigOf(["sensor.atom_queries", "sensor.atom_blocked_percent", "sensor.atom_latency", "sensor.atom_cache_hit", "sensor.atom_hourly"]); }
  getCardSize() { return this._config.show_chart && !this._config.compact ? 4 : 2; }
  _onClick(e) { this._moreClick(e); }
  _draw() {
    const v = (id, d = 0) => { const n = this._num(id); return n == null ? "–" : fmt(n, d); };
    const tile = (id, label, value) => `<div class="tile" data-more="${id}"><b>${value}</b><span class="sub">${label}</span></div>`;
    let chart = "";
    const hours = this._attrs("sensor.atom_hourly").hours;
    if (this._config.show_chart && !this._config.compact && Array.isArray(hours) && hours.length) {
      const max = Math.max(10, ...hours.map((h) => h[0]));
      const now = new Date().getHours();
      chart = `<div class="bars">${hours.map((h, i) => {
        const hh = (now - (hours.length - 1 - i) + 24) % 24;
        return `<i style="height:${Math.max(2, (h[0] / max) * 100)}%" title="${String(hh).padStart(2, "0")}h : ${fmt(h[0])} requêtes, ${fmt(h[1])} bloquées"><s style="height:${h[0] ? (h[1] / h[0]) * 100 : 0}%"></s></i>`;
      }).join("")}</div><div class="axis"><span>-24 h</span><span>-12 h</span><span>maintenant</span></div>`;
    }
    this._set(`${this._title("Atom", "dernières 24 h")}<div class="tiles">
      ${tile("sensor.atom_queries", "requêtes", v("sensor.atom_queries"))}
      ${tile("sensor.atom_blocked_percent", "bloquées", v("sensor.atom_blocked_percent", 1) + (this._num("sensor.atom_blocked_percent") == null ? "" : " %"))}
      ${this._config.compact ? "" : tile("sensor.atom_latency", "latence", v("sensor.atom_latency") + (this._num("sensor.atom_latency") == null ? "" : " ms"))}
      ${this._config.compact ? "" : tile("sensor.atom_cache_hit", "du cache", v("sensor.atom_cache_hit") + (this._num("sensor.atom_cache_hit") == null ? "" : " %"))}
    </div>${chart}`);
  }
}
register("atom-stats-card", AtomStatsCard, "Atom : statistiques", "Requêtes, part bloquée, latence, cache et courbe des 24 dernières heures.",
  [F.title, F.bool("show_chart"), F.bool("compact")], { type: "custom:atom-stats-card" });

/* ---------- atom-cluster-card ---------- */

class AtomClusterCard extends AtomCard {
  _signature() { return this._sigOf(["sensor.atom_nodes_online"]); }
  getCardSize() { return 2; }
  _draw() {
    const a = this._attrs("sensor.atom_nodes_online");
    const nodes = a.nodes || [];
    const latest = nodes.map((n) => n.version).filter(Boolean).sort((x, y) => x.localeCompare(y, undefined, { numeric: true })).pop();
    const rows = nodes.map((n) => {
      const dot = !n.ok ? "r" : n.dns_ok === false ? "y" : "g";
      const bits = [n.self ? "ce nœud" : n.ok ? `${n.latency_ms} ms` : "injoignable"];
      if (n.ok && !n.self && Math.abs(n.skew_ms) > 5000) bits.push(`horloge ${n.skew_ms > 0 ? "+" : "−"}${Math.round(Math.abs(n.skew_ms) / 1000)} s`);
      if (n.ok && n.behind_ops) bits.push(`${n.behind_ops} modif. en attente`);
      if (n.dns_ok === false) bits.push("DNS arrêté");
      return `<div class="row"><div class="l"><b><span class="dot ${dot}"></span>${esc(n.name)}</b><span class="sub">${esc(bits.join(" · "))}</span></div>
        <div class="r">${n.version ? `<span class="pill ${n.version !== latest ? "y" : ""}">${esc(n.version)}</span>` : ""}</div></div>`;
    }).join("");
    this._set(`${this._title("Cluster Atom", a.total != null ? `${this._num("sensor.atom_nodes_online")}/${a.total} en ligne` : "")}${rows || '<div class="empty">Aucune donnée</div>'}`);
  }
}
register("atom-cluster-card", AtomClusterCard, "Atom : cluster", "État, version, latence et horloge de chaque nœud.", [F.title], { type: "custom:atom-cluster-card" });

/* ---------- atom-health-card ---------- */

class AtomHealthCard extends AtomCard {
  static get defaults() { return { hide_when_ok: false }; }
  _signature() { return this._sigOf(["sensor.atom_problems"]); }
  getCardSize() { return 2; }
  _draw() {
    const probs = this._attrs("sensor.atom_problems").problems || [];
    this.style.display = this._config.hide_when_ok && !probs.length ? "none" : "";
    const rows = probs.map((p) => `<div class="row"><div class="l"><b><span class="dot ${p.level === "bad" ? "r" : "y"}"></span>${esc(p.scope)}</b><span class="sub" style="white-space:normal">${esc(p.text)}</span></div>
      <div class="r"><span class="pill ${p.level === "bad" ? "r" : "y"}">${p.level === "bad" ? "important" : "à surveiller"}</span></div></div>`).join("");
    this._set(`${this._title("Santé", probs.length ? `${probs.length} alerte${probs.length > 1 ? "s" : ""}` : "")}${rows || '<div class="empty"><span class="pill g">Tout va bien</span></div>'}`);
  }
}
register("atom-health-card", AtomHealthCard, "Atom : alertes de santé", "Les problèmes détectés par Atom : version différente, nœud injoignable, certificat qui expire.",
  [F.title, F.bool("hide_when_ok")], { type: "custom:atom-health-card" });

/* ---------- atom-pause-card ---------- */

class AtomPauseCard extends AtomCard {
  _signature() { return this._sigOf(["switch.atom_filtering", "sensor.atom_pause_until", "binary_sensor.atom_filtering", "sensor.atom_blocked_percent"]); }
  _start() { this._timer = setInterval(() => { if (this._pausedUntil()) { this._sig = null; this._update(); } }, 1000); }
  _stop() { clearInterval(this._timer); }
  getCardSize() { return 2; }
  _pausedUntil() { const s = this._state("sensor.atom_pause_until"); const t = s && Date.parse(s.state); return t && t > Date.now() ? t : null; }
  _onClick(e) {
    const b = e.target.closest("[data-b]");
    if (!b) return;
    if (b.dataset.b === "toggle") this._call("switch", "toggle", { entity_id: "switch.atom_filtering" });
    else this._press("button.atom_" + b.dataset.b);
  }
  _draw() {
    const on = this._state("switch.atom_filtering") && this._state("switch.atom_filtering").state === "on";
    const until = this._pausedUntil();
    const pct = this._num("sensor.atom_blocked_percent");
    const cls = until ? "y" : on ? "" : "r";
    const title = until ? "Filtrage en pause" : on ? "Filtrage actif" : "Filtrage désactivé";
    const sub = until ? `reprend dans ${remaining(until - Date.now())}` : pct == null ? "" : `${fmt(pct, 1)} % des requêtes bloquées`;
    this._set(`${this._title("")}<div class="big"><div class="ic ${cls}"><ha-icon icon="${until ? "mdi:shield-off-outline" : on ? "mdi:shield-check" : "mdi:shield-off"}"></ha-icon></div>
      <div class="grow"><b>${title}</b><span class="sub">${esc(sub)}</span></div><button class="sw ${on ? "on" : ""}" data-b="toggle" aria-label="Activer ou désactiver le filtrage"></button></div>
      <div class="btns" style="margin-top:12px">${until
        ? '<button class="on" data-b="resume">Reprendre maintenant</button>'
        : [5, 30, 60].map((m) => `<button data-b="pause_${m}" ${on ? "" : "disabled"}>Pause ${m} min</button>`).join("")}</div>`);
  }
}
register("atom-pause-card", AtomPauseCard, "Atom : filtrage et pause", "Interrupteur du filtrage et boutons de pause avec compte à rebours.", [F.title], { type: "custom:atom-pause-card" });

/* ---------- atom-clients-card ---------- */

class AtomClientsCard extends AtomCard {
  static get defaults() { return { show_groups: true, show_queries: true }; }
  _signature() {
    const ids = Object.keys((this._hass && this._hass.states) || {}).filter((k) => k.startsWith("switch.atom_internet_"));
    return this._sigOf(ids) + "|" + (this._loadedAt || 0);
  }
  getCardSize() { return 4; }
  _start() { this._load(); this._timer = setInterval(() => this._load(), 60000); this._tick = setInterval(() => { this._sig = null; this._update(); }, 30000); }
  _stop() { clearInterval(this._timer); clearInterval(this._tick); }
  setConfig(c) { super.setConfig(c); if (this.isConnected) this._load(); }
  async _load() {
    if (!this._hass) return;
    try { this._data = await this._hass.callWS({ type: "atom/clients" }); this._err = null; } catch (e) { this._err = e.message || String(e); }
    this._loadedAt = Date.now();
    this._update();
  }
  set hass(h) { const first = !this._hass; this._hass = h; if (first && this.isConnected) this._load(); if (this._config) this._update(); }
  _onClick(e) {
    const b = e.target.closest("[data-ent]");
    if (!b || !b.dataset.ent) return;
    const ent = b.dataset.ent, st = this._state(ent);
    if (b.dataset.min) this._call("atom", "block_client", { entity_id: ent, minutes: Number(b.dataset.min) });
    else this._call("switch", "toggle", { entity_id: ent });
    void st;
  }
  _row(r) {
    const st = r.entity_id && this._state(r.entity_id);
    const on = st ? st.state === "on" : !r.block_internet;
    const a = (st && st.attributes) || {};
    const until = a.blocked_until ? Date.parse(a.blocked_until) : null;
    const sub = [r.group_name || (r.members != null ? `${r.members} appareil(s)` : ""), this._config.show_queries ? `${fmt(r.queries)} requêtes` : ""].filter(Boolean).join(" · ");
    const dis = st ? "" : "disabled";
    return `<div class="row"><div class="l"><b>${esc(r.name)}</b><span class="sub">${esc(sub)}</span></div><div class="r">
      ${on ? [1, 4, 24].map((h) => `<button class="sm" data-ent="${esc(r.entity_id)}" data-min="${h * 60}" ${dis} title="Couper Internet pendant ${h} h">${h} h</button>`).join("")
        : `<span class="pill r">coupé${until ? ` · ${remaining(until - Date.now())}` : ""}</span>`}
      <button class="sw ${on ? "on" : ""}" data-ent="${esc(r.entity_id || "")}" ${dis} aria-label="Internet ${esc(r.name)}"></button></div></div>`;
  }
  _draw() {
    if (this._err) { this._set(`${this._title("Clients")}<div class="empty">${esc(this._err)}</div>`); return; }
    if (!this._data) { this._set(`${this._title("Clients")}<div class="empty">Chargement…</div>`); return; }
    const c = this._data.clients.map((r) => this._row(r)).join("");
    const g = this._config.show_groups ? this._data.groups.map((r) => this._row(r)).join("") : "";
    this._set(`${this._title("Clients", "accès Internet")}${c || g ? c + (g ? `<div class="sub" style="margin-top:8px">Groupes</div>${g}` : "") : '<div class="empty">Aucun client enregistré dans Atom</div>'}`);
  }
}
register("atom-clients-card", AtomClientsCard, "Atom : clients et coupures", "Clients et groupes avec un interrupteur Internet et des coupures de 1, 4 ou 24 h.",
  [F.title, F.bool("show_groups"), F.bool("show_queries")], { type: "custom:atom-clients-card" });

/* ---------- atom-top-card ---------- */

const TOPS = {
  blocked: ["top_blocked", "Plus bloqués", "bl"], domains: ["top_domains", "Plus demandés", ""], clients: ["top_clients", "Clients les plus actifs", ""],
};
class AtomTopCard extends AtomCard {
  static get defaults() { return { kind: "blocked", limit: 5 }; }
  _signature() { return this._sigOf(["sensor.atom_hourly"]); }
  getCardSize() { return 3; }
  _draw() {
    const [attr, label, cls] = TOPS[this._config.kind] || TOPS.blocked;
    const rows = (this._attrs("sensor.atom_hourly")[attr] || []).slice(0, Number(this._config.limit) || 5);
    const max = Math.max(1, ...rows.map((r) => r.count));
    this._set(`${this._title(label, "24 h")}${rows.length ? `<div class="rk ${cls}">${rows.map((r) => `<span title="${esc(r.name)}">${esc(r.name)}</span><span class="sub">${fmt(r.count)}</span><u style="width:${(r.count / max) * 100}%"></u>`).join("")}</div>` : '<div class="empty">Aucune donnée</div>'}`);
  }
}
register("atom-top-card", AtomTopCard, "Atom : classements", "Domaines les plus demandés ou bloqués, clients les plus actifs.",
  [F.title, { name: "kind", selector: { select: { options: [{ value: "blocked", label: "Domaines les plus bloqués" }, { value: "domains", label: "Domaines les plus demandés" }, { value: "clients", label: "Clients les plus actifs" }] } } }, F.limit(5, 10)],
  { type: "custom:atom-top-card", kind: "blocked", limit: 5 });

/* ---------- atom-log-card ---------- */

const RES = { blocked: ["bloquée", "r"], allowed: ["ok", "g"], rewritten: ["réécrite", ""], zone: ["zone", ""], error: ["erreur", "y"] };
class AtomLogCard extends AtomCard {
  static get defaults() { return { limit: 10, only_blocked: false }; }
  _signature() { return String(this._loadedAt || 0); }
  getCardSize() { return 4; }
  _start() { this._load(); this._timer = setInterval(() => this._load(), 5000); }
  _stop() { clearInterval(this._timer); }
  setConfig(c) { super.setConfig(c); if (this.isConnected) this._load(); }
  set hass(h) { const first = !this._hass; this._hass = h; if (first && this.isConnected) this._load(); if (this._config) this._update(); }
  async _load() {
    if (!this._hass || this._busy) return;
    this._busy = true;
    try {
      this._rows = await this._hass.callWS({ type: "atom/log", limit: Number(this._config.limit) || 10, status: this._config.only_blocked ? "blocked" : "" });
      this._err = null;
    } catch (e) { this._err = e.code === "unauthorized" ? "Le journal est réservé aux administrateurs." : e.message || String(e); }
    this._busy = false;
    this._loadedAt = Date.now();
    this._update();
  }
  _onClick(e) {
    const b = e.target.closest("[data-allow]");
    if (b) this._call("atom", "allow_domain", { domain: b.dataset.allow, minutes: 60 }).then(() => this._toast({ message: `${b.dataset.allow} autorisé pendant 1 h` }));
  }
  _draw() {
    if (this._err) { this._set(`${this._title("Journal")}<div class="empty">${esc(this._err)}</div>`); return; }
    const rows = (this._rows || []).map((r) => {
      const [t, c] = RES[r.result] || [r.result, ""];
      return `<div class="row"><div class="l"><b class="mono" title="${esc(r.name)}">${esc(r.name)}</b><span class="sub">${esc(r.client_name || r.client)} · ${ago(r.ts)}${r.cached ? " · cache" : ""}</span></div>
        <div class="r"><span class="pill ${c}">${t}</span>${r.result === "blocked" ? `<button class="sm" data-allow="${esc(r.name)}" title="Autoriser ce domaine pendant 1 h">1 h</button>` : ""}</div></div>`;
    }).join("");
    this._set(`${this._title("Journal", this._config.only_blocked ? "bloquées" : "dernières requêtes")}<div class="log">${rows || '<div class="empty">Aucune requête</div>'}</div>`);
  }
}
register("atom-log-card", AtomLogCard, "Atom : journal", "Dernières requêtes DNS, avec autorisation d'1 h d'un domaine bloqué (administrateurs).",
  [F.title, F.limit(10, 50), F.bool("only_blocked")], { type: "custom:atom-log-card", limit: 10 });

/* ---------- atom-upstreams-card ---------- */

class AtomUpstreamsCard extends AtomCard {
  _ups() {
    return Object.values(this._hass.states).filter((s) => s.attributes && s.attributes.atom_role === "upstream").sort((a, b) => (a.attributes.order || 0) - (b.attributes.order || 0));
  }
  _signature() { return this._ups().map((s) => s.entity_id + s.state + s.last_updated).join(";"); }
  getCardSize() { return 3; }
  _onClick(e) { this._moreClick(e); }
  _draw() {
    const rows = this._ups().map((s) => {
      const a = s.attributes, on = s.state === "on";
      const dot = !a.enabled ? "" : on ? "g" : "r";
      return `<div class="row" data-more="${s.entity_id}" style="cursor:pointer"><div class="l"><b><span class="dot ${dot}"></span>${esc(a.name)}</b><span class="sub">${esc(a.address)}${a.enabled ? "" : " · désactivé"}${a.error && !on && a.enabled ? " · " + esc(a.error) : ""}</span></div>
        <div class="r">${a.backup ? '<span class="pill y">secours</span>' : ""}<span class="pill">${on && a.latency_ms != null ? a.latency_ms + " ms" : "–"}</span></div></div>`;
    }).join("");
    this._set(`${this._title("Upstreams", "ordre de priorité")}${rows || '<div class="empty">Aucun upstream</div>'}`);
  }
}
register("atom-upstreams-card", AtomUpstreamsCard, "Atom : upstreams", "État et latence des serveurs amont, avec le badge « secours ».", [F.title], { type: "custom:atom-upstreams-card" });

/* ---------- atom-check-card ---------- */

class AtomCheckCard extends AtomCard {
  _signature() { return "static"; }
  getCardSize() { return 3; }
  _draw() {
    this._set(`${this._title("Tester un domaine")}<div class="btns" style="flex-wrap:nowrap"><input id="d" placeholder="www.exemple.com" aria-label="Domaine"><button class="on" data-a="go">Tester</button></div><div id="out" style="margin-top:10px"></div>`);
    const input = this.shadowRoot.getElementById("d");
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") this._go(); });
  }
  async _go() {
    const d = this.shadowRoot.getElementById("d").value.trim();
    const out = this.shadowRoot.getElementById("out");
    if (!d) return;
    out.innerHTML = '<span class="sub">Test en cours…</span>';
    try {
      const r = await this._hass.callWS({ type: "atom/check", domain: d });
      const [t, c] = RES[r.result] || [r.result, ""];
      out.innerHTML = `<span class="pill ${c}">${esc(r.result === "blocked" ? "Bloquée" : r.result === "allowed" ? "Autorisée" : t)}</span> <span class="sub">${r.rule ? `par ${esc(r.rule)}${r.list ? ` · ${esc(r.list)}` : ""}` : esc(r.detail || "")}</span>
        ${r.result === "blocked" ? `<div class="btns" style="margin-top:8px"><button class="sm" data-allow="${esc(d)}" data-min="15">Autoriser 15 min</button><button class="sm" data-allow="${esc(d)}" data-min="60">Autoriser 1 h</button></div>` : ""}`;
    } catch (e) { out.innerHTML = `<span class="pill r">${esc(e.message || e)}</span>`; }
  }
  _onClick(e) {
    const a = e.target.closest("[data-a]");
    if (a) { this._go(); return; }
    const b = e.target.closest("[data-allow]");
    if (b) this._call("atom", "allow_domain", { domain: b.dataset.allow, minutes: Number(b.dataset.min) }).then(() => this._toast({ message: `${b.dataset.allow} autorisé` }));
  }
}
register("atom-check-card", AtomCheckCard, "Atom : testeur de domaine", "Saisis un domaine : Atom dit s'il serait bloqué, par quelle règle, et propose une autorisation temporaire.", [F.title], { type: "custom:atom-check-card" });

/* ---------- atom-chips-card ---------- */

const CHIP_IDS = ["toggle", "pct", "cluster", "alert", "paused", "dns", "latency", "cut"];
const CHIP_LABELS = { toggle: "Filtrage", pct: "Part bloquée", cluster: "Nœuds en ligne", alert: "Alertes de santé", paused: "Pause en cours", dns: "DNS arrêté", latency: "Latence", cut: "Clients coupés" };

class AtomChipsCard extends AtomCard {
  static get defaults() { return { chips: CHIP_IDS }; }
  _cut() { return Object.values(this._hass.states).filter((s) => s.entity_id.startsWith("switch.atom_internet_") && s.state === "off"); }
  _signature() {
    return this._sigOf(["switch.atom_filtering", "binary_sensor.atom_filtering", "sensor.atom_pause_until", "sensor.atom_blocked_percent", "sensor.atom_nodes_online", "sensor.atom_problems", "binary_sensor.atom_dns", "sensor.atom_latency"]) + this._cut().map((s) => s.entity_id).join();
  }
  _start() { this._timer = setInterval(() => { if (this._pausedUntil()) { this._sig = null; this._update(); } }, 1000); }
  _stop() { clearInterval(this._timer); }
  getCardSize() { return 1; }
  _pausedUntil() { const s = this._state("sensor.atom_pause_until"); const t = s && Date.parse(s.state); return t && t > Date.now() ? t : null; }
  _chips() {
    const want = new Set(this._config.chips || CHIP_IDS);
    const out = [];
    const add = (id, cls, icon, text, sub, tap) => want.has(id) && out.push({ id, cls, icon, text, sub, tap });
    const sw = this._state("switch.atom_filtering");
    const enabled = sw && sw.state === "on";
    const until = this._pausedUntil();
    add("toggle", !enabled ? "r" : until ? "y" : "g", "✓", !enabled ? "Filtrage désactivé" : until ? "Filtrage en pause" : "Filtrage actif", "", enabled ? (until ? "button.atom_resume" : "button.atom_pause_30") : "switch.atom_filtering");
    const pct = this._num("sensor.atom_blocked_percent");
    if (pct != null) add("pct", "", "%", `${fmt(pct, 1)} % bloquées`, "", "more:sensor.atom_blocked_percent");
    const online = this._num("sensor.atom_nodes_online"), total = this._attrs("sensor.atom_nodes_online").total;
    if (online != null && total) add("cluster", online === total ? "g" : online > 1 ? "y" : "r", String(online), `${online}/${total} nœud${total > 1 ? "s" : ""}`, "", "more:sensor.atom_nodes_online");
    const probs = this._attrs("sensor.atom_problems").problems || [];
    if (probs.length) add("alert", probs.some((p) => p.level === "bad") ? "r" : "y", "!", `${probs.length} alerte${probs.length > 1 ? "s" : ""}`, probs[0].scope, "more:sensor.atom_problems");
    if (until) add("paused", "y", "⏸", "Pause", remaining(until - Date.now()), "button.atom_resume");
    const dns = this._state("binary_sensor.atom_dns");
    if (dns && dns.state === "off") add("dns", "r", "×", "DNS arrêté", "", "more:binary_sensor.atom_dns");
    const lat = this._num("sensor.atom_latency");
    if (lat != null) add("latency", "", "ms", `${fmt(lat)} ms`, "", "more:sensor.atom_latency");
    const cut = this._cut();
    if (cut.length) add("cut", "y", "⛔", "Internet coupé", String(cut.length), "");
    return out;
  }
  _onClick(e) {
    const c = e.target.closest("[data-tap]");
    if (!c || !c.dataset.tap) return;
    const t = c.dataset.tap;
    if (t.startsWith("more:")) this._more(t.slice(5));
    else if (t.startsWith("button.")) this._press(t);
    else if (t.startsWith("switch.")) this._call("switch", "turn_on", { entity_id: t });
  }
  _draw() {
    this._set(`<div class="chips">${this._chips().map((c) => `<button class="chip ${c.cls}" data-tap="${esc(c.tap)}"><i>${esc(c.icon)}</i>${esc(c.text)}${c.sub ? ` <small>${esc(c.sub)}</small>` : ""}</button>`).join("")}</div>`);
    this.shadowRoot.querySelector("ha-card").style.cssText = "background:transparent;box-shadow:none;padding:0";
  }
}
register("atom-chips-card", AtomChipsCard, "Atom : chips", "Pastilles d'état : filtrage, part bloquée, nœuds, alertes, pause, DNS, latence, clients coupés.",
  [{ name: "chips", selector: { select: { multiple: true, options: CHIP_IDS.map((id) => ({ value: id, label: CHIP_LABELS[id] })) } } }],
  { type: "custom:atom-chips-card", chips: CHIP_IDS });
