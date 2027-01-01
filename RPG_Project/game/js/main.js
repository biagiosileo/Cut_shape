// Avvio, ciclo di gioco e interprete degli eventi definiti nei dialoghi.
import { asset } from "./assets.js";
import { healCreature, makeCreature, makeRng, statsOf } from "./battle.js";
import { createAudio } from "./audio.js";
import { createBattle } from "./battle_scene.js";
import { loadData } from "./data.js";
import { createInput } from "./input.js";
import { createMenus, keyLabel } from "./menu.js";
import { createRenderer } from "./renderer.js";
import { openStorage, packSave } from "./storage.js";
import { createUI, el } from "./ui.js";
import { DIRS, OPPOSITE, eventFor, inFront, inside, isBlocked, objectAt, pickedFlag, rollEncounter } from "./world.js";

const $ = id => document.getElementById(id);
const STEP_MS = 190, RUN_MS = 115;

// Niente cache offline dentro l'editor Shiny: mostrerebbe dati vecchi.
// Si risolve a true quando il primo download per l'offline è completo.
const offlineReady = (async () => {
  if (!("serviceWorker" in navigator) || window.self !== window.top || globalThis.LUMINA_FILES || new URLSearchParams(location.search).has("dev")) return false;
  const first = !navigator.serviceWorker.controller;
  try {
    await navigator.serviceWorker.register("./service-worker.js");
    await navigator.serviceWorker.ready;
    navigator.storage?.persist?.().catch(() => {}); // chiede al browser di non eliminare i salvataggi
    return first;
  } catch (err) { console.warn("Service Worker non registrato", err); return false; }
})();

async function boot() {
  const data = await loadData();
  const storage = await openStorage();
  const settings = { sound: true, calm: matchMedia("(prefers-reduced-motion: reduce)").matches, text: 0, keys: null,
    ...await storage.get("settings", "main").catch(() => null) };
  const input = createInput(), audio = createAudio();
  const ui = createUI({ panel: $("panel"), sheetRoot: $("sheets"), toastRoot: $("toast"), audio, settings });
  const renderer = await createRenderer($("game-canvas"), data);
  new ResizeObserver(() => $("stage").style.setProperty("--cq", `${$("stage").clientWidth / 100}px`)).observe($("stage"));
  const applySettings = () => {
    audio.enabled = settings.sound;
    document.documentElement.dataset.text = settings.text;
    document.documentElement.classList.toggle("calm", settings.calm);
    $("help").textContent = `Muovi: frecce o ${["up", "left", "down", "right"].map(a => input.keys[a].at(-1).replace("Key", "")).join("")} · Interagisci: ${keyLabel(input, "confirm")} · Corri: ${keyLabel(input, "cancel")} · Menu: ${keyLabel(input, "menu")}`;
  };
  if (settings.keys) input.setKeys(settings.keys);
  applySettings();
  const saveSettings = () => { applySettings(); storage.put("settings", "main", { ...settings }).catch(() => {}); };

  // ---- Stato --------------------------------------------------------------
  const newState = () => {
    const m = data.map(data.rules.start_map);
    return { scene: m.id, player: { ...m.spawn }, party: [], inventory: {}, flags: {}, rng: 1 + Math.floor(Math.random() * 2147483645), play_seconds: 0 };
  };
  let state = newState(), map = data.map(state.scene), rng = makeRng(state);
  let mode = "title";            // title | exploration | script | battle
  let motion = null;             // passo in corso: {fx, fy, t, ms, foot}
  let foot = 1, fadeLevel = 0, bumped = 0, battle = null, faces = {}, clock = 0;

  const game = {
    get state() { return state; },
    goal() {
      const f = state.flags;
      return !f.starter ? "Parla con Ortensia, vicino al laghetto di Borgo Lumina."
        : f.finished ? "La Lanterna splende di nuovo. Esplora liberamente."
        : f.lantern ? "Riporta la Lanterna a Ortensia."
        : f.rino_beaten ? "Prendi la Lanterna dall'altare in cima al sentiero."
        : "Trova la Lanterna in cima al Sentiero dei Salici, a nord.";
    }
  };
  function useState(s) {
    state = s; map = data.map(s.scene); rng = makeRng(state); motion = null; faces = {};
    battle = createBattle({ data, ui, hud: $("hud"), audio, settings, rng, state });
  }
  const autosave = () => storage.put("saves", "auto", packSave(state)).catch(() => ui.toast("Salvataggio automatico non riuscito"));
  const menus = createMenus({ data, ui, input, storage, settings, saveSettings, game });
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  async function fade(to) {
    const from = fadeLevel, steps = settings.calm ? 1 : 8;
    for (let i = 1; i <= steps; i++) { fadeLevel = from + (to - from) * i / steps; await sleep(28); }
  }
  function goTo(to) {
    state.scene = to.map; map = data.map(to.map); faces = {};
    Object.assign(state.player, { x: to.x, y: to.y, facing: to.facing });
  }
  const healParty = () => state.party.forEach(c => healCreature(data, c));

  // ---- Eventi dai dati ------------------------------------------------------
  async function runScript(id) {
    for (const s of data.dialogues[id]) {
      if (s.say) await ui.say(s.say, { who: s.who });
      if (s.set) state.flags[s.set] = true;
      if (s.heal) { healParty(); audio.play("heal"); }
      if (s.give) {
        state.inventory[s.give] = (state.inventory[s.give] ?? 0) + s.n;
        audio.play("pick");
        await ui.say(`Ottieni ${data.item(s.give).name}${s.n > 1 ? ` ×${s.n}` : ""}.`);
      }
      if (s.take) { state.inventory[s.take] -= s.n; if (state.inventory[s.take] <= 0) delete state.inventory[s.take]; }
      if (s.choose_starter) {
        const id = await chooseStarter(s.choose_starter);
        state.party.push(makeCreature(data, id, s.level));
        audio.play("level");
        await ui.say(`${data.creature(id).name} viene con te!`);
      }
      if (s.step) {
        const [dx, dy] = DIRS[s.step];
        state.player.facing = s.step;
        if (!isBlocked(map, state.player.x + dx, state.player.y + dy, state.flags)) await walk(dx, dy);
      }
      if (s.battle) {
        const t = data.trainer(s.battle);
        if (await fight({ foes: t.party.map(m => makeCreature(data, m.creature_id, m.level)), trainer: t }) !== "win") return;
      }
      if (s.ending) await ending();
    }
  }
  const chooseStarter = ids => ui.sheet("Chi viene con te?", done => el("div", { class: "starters" }, ...ids.map(id => {
    const c = data.creature(id);
    return el("button", { type: "button", class: `starter t-${c.type1}`, onclick: () => done(id) },
      el("img", { src: asset(`./assets/sprites/${c.sprite}.png`), alt: "", width: 144, height: 144 }),
      el("b", {}, c.name), el("span", { class: "tag" }, data.rules.types[c.type1].label), el("span", {}, c.description));
  })), { closeLabel: null });

  const ending = () => ui.sheet("La luce è tornata", done => [
    el("p", {}, "La Lanterna splende di nuovo su Borgo Lumina."),
    el("div", { class: "team" }, ...state.party.map(c => el("figure", {}, el("img", { src: asset(`./assets/sprites/${data.creature(c.creature_id).sprite}.png`), alt: "", width: 96, height: 96 }),
      el("figcaption", {}, `${data.creature(c.creature_id).name} Lv ${c.level}`)))),
    el("p", {}, `Hai completato la storia in ${Math.max(1, Math.round(state.play_seconds / 60))} minuti. Puoi continuare a esplorare.`),
    el("button", { type: "button", onclick: () => done() }, "Continua")], { closeLabel: null });

  async function fight(setup) {
    audio.play("encounter");
    await fade(1); mode = "battle"; document.body.dataset.mode = mode; fadeLevel = 0;
    const result = await battle.run(setup);
    await fade(1);
    mode = "script"; document.body.dataset.mode = mode;
    if (result === "lose") {
      healParty();
      goTo(data.rules.respawn);
      await fade(0);
      await ui.say("La squadra è esausta. Ti risvegli accanto alla fontana del borgo, di nuovo in forze.");
    } else await fade(0);
    return result;
  }

  /** Esegue fn bloccando il movimento, poi torna all'esplorazione. */
  async function scripted(fn) {
    if (mode !== "exploration") return;
    mode = "script"; document.body.dataset.mode = mode;
    const token = state;
    try { await fn(); } catch (e) { console.error(e); ui.toast("Qualcosa è andato storto in questa scena."); }
    input.clear(); fadeLevel = 0;
    if (mode === "script") { mode = "exploration"; document.body.dataset.mode = mode; if (state === token) await autosave(); }
  }

  // ---- Esplorazione ----------------------------------------------------------
  function startStep(dx, dy) {
    const p = state.player;
    motion = { fx: p.x, fy: p.y, t: 0, ms: input.isHeld("cancel") ? RUN_MS : STEP_MS, foot };
    foot = 3 - foot; p.x += dx; p.y += dy;
  }
  async function walk(dx, dy) { startStep(dx, dy); while (motion) await sleep(16); }

  function interact() {
    const { x, y } = inFront(state.player), o = objectAt(map, x, y, state.flags);
    if (!o) return;
    if (o.type === "item") return scripted(async () => {
      state.flags[pickedFlag(map.id, o.id)] = true;
      state.inventory[o.item] = (state.inventory[o.item] ?? 0) + o.n;
      audio.play("pick");
      await ui.say(`Trovi ${data.item(o.item).name}${o.n > 1 ? ` ×${o.n}` : ""}!`);
    });
    const id = eventFor(o, state.flags);
    if (!id || o.type === "trigger" || o.type === "warp") return;
    if (o.type === "npc") faces[o.id] = OPPOSITE[state.player.facing];
    audio.play("tick");
    scripted(() => runScript(id));
  }

  function arrived() {
    const { x, y } = state.player, o = objectAt(map, x, y, state.flags);
    if (o?.type === "warp") return scripted(async () => { await fade(1); goTo(o.to); await fade(0); ui.toast(map.name); });
    if (o?.type === "trigger") { const id = eventFor(o, state.flags); if (id) return scripted(() => runScript(id)); }
    if (!state.party.some(c => c.hp > 0)) return;
    const wild = rollEncounter(data, map, x, y, rng);
    if (wild) scripted(() => fight({ foes: [makeCreature(data, wild.creature_id, wild.level)] }));
  }

  function update(dt) {
    if (mode !== "title") { clock += dt; if (clock >= 1000) { state.play_seconds += Math.floor(clock / 1000); clock %= 1000; } }
    if (bumped > 0) bumped -= dt;
    if (motion) {
      motion.t += dt / motion.ms;
      if (motion.t < 1) return;
      motion = null;
      if (mode === "exploration") arrived();
    }
    if (mode !== "exploration" || motion || ui.busy) return;
    const dir = input.direction();
    if (!dir) return;
    const [dx, dy] = DIRS[dir], p = state.player;
    p.facing = dir;
    if (isBlocked(map, p.x + dx, p.y + dy, state.flags)) { if (bumped <= 0) { audio.play("bump"); bumped = 400; } }
    else startStep(dx, dy);
  }

  function render(time) {
    if (mode === "battle") renderer.battle(battle.scene, time, settings.calm);
    else {
      const p = state.player, k = motion ? Math.min(1, motion.t) : 1;
      renderer.world(map, {
        x: motion ? motion.fx + (p.x - motion.fx) * k : p.x, y: motion ? motion.fy + (p.y - motion.fy) * k : p.y,
        facing: p.facing, frame: motion && k < 0.7 ? motion.foot : 0, faces, hidden: mode === "title", glow: state.flags.finished && map.id === "town_01"
      }, state.flags, settings.calm ? 0 : time);
    }
    renderer.fade(fadeLevel);
  }

  // ---- Titolo ------------------------------------------------------------------
  async function title() {
    mode = "title"; document.body.dataset.mode = mode;
    useState(newState()); state.player.x = 11; state.player.y = 6;
    for (;;) {
      const slots = await menus.readSlots();
      const latest = slots.filter(s => s.save).sort((a, b) => b.save.saved_at.localeCompare(a.save.saved_at))[0];
      const pick = await new Promise(resolve => {
        const b = (t, v, disabled) => el("button", { type: "button", disabled: !!disabled, onclick: () => resolve(v) }, t);
        $("title-menu").replaceChildren(...latest ? [b("Continua", "continue")] : [], b("Nuova partita", "new"), b("Carica", "load"), b("Impostazioni", "options"));
        titleMenu = () => $("title-menu").querySelectorAll("button");
        titleMenu()[0].focus({ preventScroll: true });
      });
      audio.unlock(); titleMenu = null;
      let loaded = null;
      if (pick === "options") { await menus.options(); continue; }
      if (pick === "continue") loaded = latest.save.state;
      if (pick === "load") { loaded = await menus.saves("load"); if (!loaded) continue; }
      if (pick === "new" && slots[0].save && !await ui.confirm("Nuova partita?", "Il salvataggio automatico verrà sostituito. I posti 1, 2 e 3 restano.", "Inizia")) continue;
      await fade(1);
      useState(loaded ?? newState());
      mode = "exploration"; document.body.dataset.mode = mode; input.clear();
      await fade(0);
      if (!loaded) await scripted(() => runScript("intro"));
      return;
    }
  }
  let titleMenu = null;

  async function openMenu() {
    let next = null;
    await scripted(async () => {
      next = await menus.pause();
      if (next?.load) useState(next.load);
    });
    if (next === "title") title();
  }

  input.onPress((action, repeat) => {
    audio.unlock();
    if (ui.handle(action, repeat)) return;
    if (titleMenu) {
      const list = [...titleMenu()], i = list.indexOf(document.activeElement);
      if (action === "confirm" && !repeat) list[Math.max(0, i)].click();
      else if (action === "down" || action === "right") list[(i + 1) % list.length].focus();
      else if (action === "up" || action === "left") list[(i + list.length - 1) % list.length].focus();
      return;
    }
    if (repeat || mode !== "exploration" || motion) return;
    if (action === "confirm") interact();
    else if (action === "menu") openMenu();
  });
  input.bind(window);
  input.bindButtons($("controls"));
  document.addEventListener("pointerdown", () => audio.unlock());
  document.addEventListener("visibilitychange", () => {
    input.clear();
    // Mai durante una scena: si salverebbe a metà evento.
    if (document.hidden && mode === "exploration" && !motion) autosave();
  });

  // Solo lettura, per i test automatici.
  window.__game = { get state() { return structuredClone(state); }, get mode() { return mode; }, get moving() { return !!motion; }, get busy() { return ui.busy; },
    map: id => data.map(id), blocked: (x, y) => isBlocked(map, x, y, state.flags), maxHp: c => statsOf(data, c).max_hp, inside: (x, y) => inside(map, x, y) };

  let last = performance.now();
  requestAnimationFrame(function loop(t) {
    const dt = Math.min(50, Math.max(0, t - last)); last = t;
    update(dt); render(t);
    requestAnimationFrame(loop);
  });
  $("loading").remove();
  title();
  offlineReady.then(first => { if (first) ui.toast("Pronto: ora puoi giocare anche offline"); });
}

boot().catch(e => {
  console.error(e);
  $("loading").textContent = "Il gioco non si è avviato. Controlla la connessione e ricarica la pagina.";
});
