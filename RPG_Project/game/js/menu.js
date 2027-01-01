// Menu di pausa, squadra, borsa, salvataggi e impostazioni.
import { asset } from "./assets.js";
import { expForLevel, statsOf } from "./battle.js";
import { ACTIONS, DEFAULT_KEYS } from "./input.js";
import { SLOTS, packSave, validateSave } from "./storage.js";
import { el } from "./ui.js";

const btn = (text, onclick, props = {}) => el("button", { type: "button", onclick, ...props }, text);
const keyName = code => ({ Space: "Spazio", Enter: "Invio", Escape: "Esc", ArrowUp: "↑", ArrowDown: "↓", ArrowLeft: "←", ArrowRight: "→", Tab: "Tab" })[code] ?? code.replace(/^(Key|Digit)/, "");
export const keyLabel = (input, action) => keyName(input.keys[action][0]);

export function createMenus({ data, ui, input, storage, settings, saveSettings, game }) {
  const typeLabel = t => data.rules.types[t].label;
  const time = s => `${Math.floor(s / 3600)}:${String(Math.floor(s / 60) % 60).padStart(2, "0")} di gioco`;

  function creatureCard(c, actions = []) {
    const d = data.creature(c.creature_id), s = statsOf(data, c);
    return el("article", { class: "creature" },
      el("img", { src: asset(`./assets/sprites/${d.sprite}.png`), alt: "", width: 96, height: 96 }),
      el("div", {}, el("h3", {}, `${d.name} `, el("small", {}, `Lv ${c.level}`)),
        el("p", {}, el("span", { class: `tag t-${d.type1}` }, typeLabel(d.type1)), ` ${c.hp}/${s.max_hp} PS${c.status ? " · Scottatura" : ""}`),
        el("p", { class: "dim" }, `Attacco ${s.attack} · Difesa ${s.defense} · Velocità ${s.speed}`),
        el("p", { class: "dim" }, c.level < data.rules.max_level ? `${expForLevel(c.level + 1) - c.exp} punti al prossimo livello` : "Livello massimo"),
        el("p", {}, c.moves.map((id, i) => `${data.move(id).name} ${c.pp[i]}/${data.move(id).pp}`).join(" · ")),
        actions.length ? el("div", { class: "row" }, ...actions) : null));
  }

  const party = () => ui.sheet("Squadra", done => game.state.party.length
    ? game.state.party.map((c, i) => creatureCard(c, i ? [btn("Metti in testa", () => {
        game.state.party.splice(i, 1); game.state.party.unshift(c); done("again");
      })] : []))
    : el("p", {}, "Non hai ancora compagni. Parla con Ortensia nella piazza del borgo."))
    .then(v => v === "again" ? party() : null);

  const bag = () => ui.sheet("Borsa", done => {
    const ids = Object.keys(game.state.inventory);
    return ids.length ? ids.map(id => {
      const it = data.item(id);
      return el("article", { class: "item" }, el("img", { src: asset(`./assets/sprites/${it.sprite}.png`), alt: "", width: 48, height: 48 }),
        el("div", {}, el("h3", {}, `${it.name} ×${game.state.inventory[id]}`), el("p", {}, it.description)),
        it.effect === "heal_hp" ? btn("Usa", () => done(id)) : null);
    }) : el("p", {}, "La borsa è vuota.");
  }).then(async id => {
    if (!id) return;
    const c = await ui.sheet("A chi la dai?", done => game.state.party.map(c => creatureCard(c, [
      btn("Dai la bacca", () => done(c), { disabled: c.hp <= 0 || c.hp >= statsOf(data, c).max_hp })])));
    if (c) {
      c.hp = Math.min(statsOf(data, c).max_hp, c.hp + data.item(id).value);
      if (--game.state.inventory[id] <= 0) delete game.state.inventory[id];
      ui.toast(`${data.creature(c.creature_id).name} recupera PS`);
    }
    return bag();
  });

  async function readSlots() {
    return Promise.all(SLOTS.map(async slot => {
      const raw = await storage.get("saves", slot).catch(() => null);
      if (!raw) return { slot };
      try { return { slot, save: validateSave(data, raw) }; } catch (e) { return { slot, error: e.message }; }
    }));
  }
  const slotName = s => s === "auto" ? "Automatico" : `Posto ${s}`;
  const describe = s => s.error ?? (s.save
    ? `${data.map(s.save.state.scene).name} · ${time(s.save.state.play_seconds)} · ${new Date(s.save.saved_at).toLocaleString("it-IT", { dateStyle: "short", timeStyle: "short" })}` : "Vuoto");

  /** mode: "save" o "load". Restituisce lo stato caricato, oppure null. */
  async function saves(mode) {
    const slots = await readSlots();
    const act = await ui.sheet(mode === "save" ? "Salva la partita" : "Carica una partita", done => [
      storage.persistent ? null : el("p", { class: "warn" }, "Questo browser non permette salvataggi permanenti: usa Esporta per conservare la partita."),
      ...slots.filter(s => mode === "load" || s.slot !== "auto").map(s => el("article", { class: "slot" },
        el("div", {}, el("h3", {}, slotName(s.slot)), el("p", {}, describe(s))),
        el("div", { class: "row" },
          mode === "save" ? btn("Salva qui", () => done({ do: "save", s })) : btn("Carica", () => done({ do: "load", s }), { disabled: !s.save }),
          s.save || s.error ? btn("Elimina", () => done({ do: "delete", s }), { class: "quiet" }) : null))),
      el("div", { class: "row" }, mode === "save" ? btn("Esporta in JSON", () => done({ do: "export" })) : null, btn("Importa da JSON", () => done({ do: "import" })))
    ].filter(Boolean));
    if (!act) return null;
    try {
      if (act.do === "load") return act.s.save.state;
      if (act.do === "save") {
        if ((act.s.save || act.s.error) && !await ui.confirm("Sovrascrivere?", `${slotName(act.s.slot)} contiene già una partita.`, "Sovrascrivi")) return saves(mode);
        await storage.put("saves", act.s.slot, packSave(game.state));
        ui.toast("Partita salvata");
      } else if (act.do === "delete") {
        if (await ui.confirm("Eliminare il salvataggio?", `${slotName(act.s.slot)} andrà perso per sempre.`, "Elimina")) await storage.remove("saves", act.s.slot);
      } else if (act.do === "export") await exportSave();
      else { const state = await importSave(); if (state) return state; }
    } catch (e) { ui.toast(`Operazione non riuscita: ${e.message}`); }
    return saves(mode);
  }

  const exportSave = () => ui.sheet("Esporta", () => {
    const json = JSON.stringify(packSave(game.state), null, 1);
    const area = el("textarea", { id: "export-json", value: json, readOnly: true, rows: 8, "aria-label": "Salvataggio in formato JSON" });
    return [el("p", {}, "Scarica il file oppure copia il testo: servirà per riprendere la partita su un altro dispositivo."), area,
      el("div", { class: "row" },
        btn("Scarica il file", () => {
          const url = URL.createObjectURL(new Blob([json], { type: "application/json" }));
          el("a", { href: url, download: "borgo-lumina.json" }).click();
          setTimeout(() => URL.revokeObjectURL(url), 5000);
        }),
        btn("Copia", async () => {
          try { await navigator.clipboard.writeText(json); ui.toast("Copiato"); } catch { area.focus(); area.select(); ui.toast("Testo selezionato: copialo dal menu"); }
        }))];
  });

  const importSave = () => ui.sheet("Importa", done => {
    const area = el("textarea", { id: "import-json", rows: 8, placeholder: "Incolla qui il salvataggio", "aria-label": "Salvataggio in formato JSON" });
    const error = el("p", { class: "warn", role: "alert" });
    const load = text => {
      try {
        if (text.length > 200000) throw new Error("File troppo grande.");
        let parsed; try { parsed = JSON.parse(text); } catch { throw new Error("Il testo non è un JSON valido."); }
        done(validateSave(data, parsed).state);
      } catch (e) { error.textContent = e.message; }
    };
    const file = el("input", { id: "import-file", type: "file", accept: "application/json,.json", onchange: async () => {
      const f = file.files[0];
      if (!f) return;
      if (f.size > 200000) { error.textContent = "File troppo grande."; return; }
      load(await f.text());
    } });
    return [el("label", { for: "import-file" }, "Scegli un file"), file, el("p", {}, "oppure"), area, error, el("div", { class: "row" }, btn("Carica il testo", () => load(area.value)))];
  });

  function options() {
    return ui.sheet("Impostazioni", () => {
      const toggle = (key, text) => {
        const b = btn("", () => { settings[key] = !settings[key]; paint(); saveSettings(); }, { class: "toggle" });
        const paint = () => { b.textContent = `${text}: ${settings[key] ? "sì" : "no"}`; b.setAttribute("aria-pressed", settings[key]); };
        paint(); return b;
      };
      const sizes = ["Normale", "Grande", "Molto grande"];
      const size = btn("", () => { settings.text = (settings.text + 1) % 3; size.textContent = `Testo: ${sizes[settings.text]}`; saveSettings(); }, { class: "toggle" });
      size.textContent = `Testo: ${sizes[settings.text]}`;
      const keyButtons = Object.keys(ACTIONS).map(a => {
        const b = btn("", async () => {
          b.textContent = `${ACTIONS[a]}: premi un tasto...`;
          const r = await input.captureKey(a);
          if (r.error) ui.toast(r.error); else { settings.keys = structuredClone(input.keys); saveSettings(); }
          repaint();
        }, { class: "toggle" });
        b.paint = () => { b.textContent = `${ACTIONS[a]}: ${input.keys[a].map(keyName).join(", ")}`; };
        return b;
      });
      const repaint = () => keyButtons.forEach(b => b.paint());
      repaint();
      return [toggle("sound", "Suoni"), toggle("calm", "Animazioni ridotte"), size, el("h3", {}, "Tasti"), ...keyButtons,
        btn("Ripristina i tasti", () => { input.setKeys(DEFAULT_KEYS); settings.keys = null; saveSettings(); repaint(); }, { class: "quiet" })];
    });
  }

  /** Menu di pausa. Restituisce {load: stato}, "title" oppure null. */
  async function pause() {
    for (;;) {
      const pick = await ui.sheet("Pausa", done => [
        el("p", { class: "goal" }, game.goal()),
        ...[["Squadra", "party"], ["Borsa", "bag"], ["Salva", "save"], ["Carica", "load"], ["Impostazioni", "options"], ["Torna al titolo", "title"]]
          .map(([t, v]) => btn(t, () => done(v), { class: "wide" }))], { closeLabel: "Riprendi" });
      if (!pick) return null;
      if (pick === "party") await party();
      else if (pick === "bag") await bag();
      else if (pick === "options") await options();
      else if (pick === "title") {
        if (await ui.confirm("Tornare al titolo?", "La partita viene salvata: potrai riprenderla con Continua.", "Torna al titolo")) return "title";
      } else { const state = await saves(pick); if (state) return { load: state }; }
    }
  }
  return { pause, saves, options, readSlots };
}
