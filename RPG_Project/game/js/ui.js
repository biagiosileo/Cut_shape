// Dialoghi e menu in HTML. Tutto passa da say(), ask() e sheet().
export function el(tag, props = {}, ...children) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === "class") e.className = v;
    else if (k === "style") e.style.cssText = v;
    else if (k.startsWith("aria-") || k === "role" || k === "for") e.setAttribute(k, v);
    else e[k] = v;
  }
  e.append(...children.filter(c => c != null));
  return e;
}

export function createUI({ panel, sheetRoot, toastRoot, audio, settings }) {
  let current = null; // { root, onCancel, advance, last }
  const buttons = () => current ? [...current.root.querySelectorAll("button:not(:disabled), textarea, input, select")].filter(b => b.offsetParent) : [];

  function open(root, handlers) {
    const previous = current;
    current = { root, ...handlers };
    root.hidden = false;
    return () => {
      root.hidden = true; root.replaceChildren();
      current = previous;
      current?.last?.focus?.();
    };
  }

  /** Instrada un'azione astratta; true se la UI l'ha consumata. */
  function handle(action, repeat) {
    if (!current) return false;
    if (current.advance) {
      if (!repeat && (action === "confirm" || action === "cancel")) current.advance();
      return true;
    }
    const list = buttons(), i = list.indexOf(document.activeElement);
    if (action === "confirm") { if (!repeat) (i >= 0 ? list[i] : list[0])?.click(); }
    else if (action === "cancel" || action === "menu") { if (!repeat) current.onCancel?.(); }
    else if (list.length) {
      if (i < 0) { list[0].focus(); return true; }
      // Spostamento geometrico: funziona con liste e griglie.
      const a = list[i].getBoundingClientRect(), horiz = action === "left" || action === "right", sign = action === "right" || action === "down" ? 1 : -1;
      let best = null, bestD = Infinity;
      for (const b of list) {
        const r = b.getBoundingClientRect();
        const dx = r.left + r.width / 2 - a.left - a.width / 2, dy = r.top + r.height / 2 - a.top - a.height / 2;
        const main = (horiz ? dx : dy) * sign, side = Math.abs(horiz ? dy : dx);
        if (b === list[i] || main < 4 || (horiz && side > 10)) continue;
        const d = main + side * 0.3;
        if (d < bestD) { best = b; bestD = d; }
      }
      if (best) { best.focus(); best.scrollIntoView({ block: "nearest" }); audio.play("tick"); }
    }
    return true;
  }

  /** Mostra un testo; `auto` (ms) lo fa avanzare da solo. */
  function say(text, { who = "", auto = 0 } = {}) {
    return new Promise(resolve => {
      const p = el("p", { class: "text" });
      const more = el("span", { class: "more", "aria-hidden": "true" }, "▼");
      const box = el("div", { class: "say", role: "status" }, who ? el("b", { class: "who" }, who) : null, p, more);
      panel.replaceChildren(box);
      const full = [...text];
      let n = settings.calm ? full.length : 0, timer, done = false;
      // Il testo intero è subito disponibile ai lettori di schermo.
      const rest = el("span", { class: "unseen" });
      const shown = document.createTextNode("");
      p.append(shown, rest);
      const paint = () => { shown.data = full.slice(0, n).join(""); rest.textContent = full.slice(n).join(""); box.classList.toggle("ready", n >= full.length); };
      const finish = () => { if (done) return; done = true; clearTimeout(timer); box.onclick = null; close(); resolve(); };
      const tick = () => {
        n = Math.min(full.length, n + 2); paint();
        if (n < full.length) timer = setTimeout(tick, 24);
        else if (auto) timer = setTimeout(finish, auto);
      };
      const advance = () => { if (n < full.length) { clearTimeout(timer); n = full.length; paint(); if (auto) timer = setTimeout(finish, auto); } else finish(); };
      const close = open(panel, { advance });
      box.onclick = advance;
      paint(); tick();
    });
  }

  /** Scelta nel riquadro in basso. options: {label, detail, disabled, cls}. Annulla -> -1. */
  function ask(prompt, options, { cancel = false, grid = false } = {}) {
    return new Promise(resolve => {
      const done = i => { close(); audio.play("confirm"); resolve(i); };
      const list = el("div", { class: "options" + (grid ? " grid" : "") }, ...options.map((o, i) =>
        el("button", { type: "button", disabled: !!o.disabled, class: o.cls ?? "", onclick: () => done(i) },
          el("span", {}, o.label), o.detail ? el("small", {}, o.detail) : null)));
      panel.replaceChildren(el("div", { class: "ask" }, el("p", { class: "text" }, prompt), list,
        cancel ? el("button", { type: "button", class: "back", onclick: () => done(-1) }, "Indietro") : null));
      const close = open(panel, { onCancel: cancel ? () => done(-1) : null });
      current.last = null;
      buttons()[0]?.focus({ preventScroll: true });
    });
  }

  /** Foglio a tutto schermo. build(done) restituisce i nodi del contenuto. */
  function sheet(title, build, { closeLabel = "Chiudi", cls = "" } = {}) {
    const previousFocus = document.activeElement;
    return new Promise(resolve => {
      const root = el("section", { class: "sheet " + cls, role: "dialog", "aria-modal": "true", "aria-label": title });
      sheetRoot.append(root);
      const done = v => { close(); root.remove(); previousFocus?.focus?.(); resolve(v); };
      const close = open(root, { onCancel: closeLabel ? () => done(null) : null });
      const content = build(done);
      root.append(el("header", {}, el("h2", {}, title), closeLabel ? el("button", { type: "button", class: "back", onclick: () => done(null) }, closeLabel) : null),
        el("div", { class: "body" }, ...[content].flat()));
      (root.querySelector(".body button:not(:disabled)") ?? root.querySelector("button"))?.focus();
    });
  }

  const confirm = (title, text, yes) => sheet(title, done => [el("p", {}, text),
    el("div", { class: "row" }, el("button", { type: "button", onclick: () => done(false) }, "No, torna indietro"),
      el("button", { type: "button", class: "danger", onclick: () => done(true) }, yes))], { closeLabel: null, cls: "small" }).then(Boolean);

  let toastTimer;
  function toast(text) {
    clearTimeout(toastTimer);
    toastRoot.textContent = text; toastRoot.classList.add("on");
    toastTimer = setTimeout(() => toastRoot.classList.remove("on"), 2200);
  }
  return { say, ask, sheet, confirm, toast, handle, get busy() { return !!current; } };
}
