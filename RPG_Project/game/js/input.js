// Tastiera e touch producono le stesse azioni astratte.
export const ACTIONS = {
  up: "Su", down: "Giù", left: "Sinistra", right: "Destra",
  confirm: "Conferma / interagisci", cancel: "Annulla / corri", menu: "Menu"
};
export const DEFAULT_KEYS = {
  up: ["ArrowUp", "KeyW"], down: ["ArrowDown", "KeyS"], left: ["ArrowLeft", "KeyA"], right: ["ArrowRight", "KeyD"],
  confirm: ["KeyE", "Enter", "Space"], cancel: ["KeyX", "Escape"], menu: ["KeyM"]
};
const DIR = ["up", "down", "left", "right"];

export function createInput() {
  const held = [];           // azioni premute, la più recente per ultima
  let keys = structuredClone(DEFAULT_KEYS);
  let listener = () => {};
  let capture = null;        // rimappatura in corso
  const actionOf = code => Object.keys(keys).find(a => keys[a].includes(code));
  const press = a => { if (!held.includes(a)) held.push(a); listener(a); };
  const release = a => { const i = held.indexOf(a); if (i >= 0) held.splice(i, 1); };

  return {
    onPress: fn => { listener = fn; },
    direction: () => held.findLast(a => DIR.includes(a)) ?? null,
    isHeld: a => held.includes(a),
    clear: () => { held.length = 0; },
    get keys() { return keys; },
    setKeys(k) {
      // Accetta solo una mappa completa e ben formata.
      const ok = k && Object.keys(ACTIONS).every(a => Array.isArray(k[a]) && k[a].length && k[a].every(c => typeof c === "string"));
      keys = structuredClone(ok ? k : DEFAULT_KEYS);
    },
    /** Assegna il prossimo tasto premuto ad `action`; gli altri suoi tasti restano. */
    captureKey: action => new Promise(resolve => { capture = { action, resolve }; }),
    bind(target) {
      target.addEventListener("keydown", e => {
        if (capture) {
          e.preventDefault();
          const { action, resolve } = capture; capture = null;
          const taken = actionOf(e.code);
          if (taken && taken !== action && keys[taken].length === 1) return resolve({ error: `Tasto già usato da "${ACTIONS[taken]}".` });
          if (taken) keys[taken] = keys[taken].filter(c => c !== e.code);
          keys[action] = [e.code, ...keys[action].filter(c => c !== e.code)].slice(0, 3);
          return resolve({ code: e.code });
        }
        if (e.ctrlKey || e.metaKey || e.altKey || e.target.closest?.("textarea, input, select")) return;
        const a = actionOf(e.code);
        if (!a) return;
        e.preventDefault();
        if (!e.repeat) press(a);
        else if (DIR.includes(a)) listener(a, true);
      });
      target.addEventListener("keyup", e => {
        const a = actionOf(e.code);
        if (!a) return;
        if (!e.target.closest?.("textarea, input, select")) e.preventDefault();
        release(a);
      });
      target.addEventListener("blur", () => { held.length = 0; });
    },
    /** Pulsanti touch: <button data-action="up">. */
    bindButtons(root) {
      for (const b of root.querySelectorAll("[data-action]")) {
        const a = b.dataset.action;
        const end = () => { release(a); b.classList.remove("on"); };
        b.addEventListener("pointerdown", e => {
          e.preventDefault();
          b.setPointerCapture(e.pointerId);
          b.classList.add("on");
          press(a);
        });
        for (const t of ["pointerup", "pointercancel", "lostpointercapture"]) b.addEventListener(t, end);
        b.addEventListener("contextmenu", e => e.preventDefault());
        // Attivazione da tecnologie assistive: click senza puntatore.
        b.addEventListener("click", e => { if (e.detail === 0) { press(a); release(a); } });
      }
      // Scivolare col pollice da una direzione all'altra.
      root.querySelector(".dpad")?.addEventListener("pointermove", e => {
        const from = e.target.closest("[data-action]");
        if (!from || !from.hasPointerCapture(e.pointerId)) return;
        const to = document.elementFromPoint(e.clientX, e.clientY)?.closest(".dpad [data-action]");
        if (!to || to === from) return;
        from.releasePointerCapture(e.pointerId);
        release(from.dataset.action); from.classList.remove("on");
        to.setPointerCapture(e.pointerId); to.classList.add("on");
        press(to.dataset.action);
      });
    }
  };
}
