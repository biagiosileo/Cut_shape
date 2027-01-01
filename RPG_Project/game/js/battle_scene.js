// Regia del combattimento: collega il motore puro (battle.js) a UI e Canvas.
import { chooseMove, endTurn, expGain, captureChance, expForLevel, gainExp, makeFighter, performMove, resolveTurn, typeEffect } from "./battle.js";
import { el } from "./ui.js";

const COLORS = { Fire: ["#ffb52e", "#f0522f", "#fff0a0"], Grass: ["#a5d06c", "#4c8a3f", "#d8f08a"], Water: ["#bdeef2", "#4bb0d6", "#ffffff"], Normal: ["#ffffff", "#f7ede0", "#e3c68f"] };

export function createBattle({ data, ui, hud, audio, settings, rng, state }) {
  const scene = { a: {}, b: {}, particles: [], bell: null };
  let a, b, foes, trainer, hudParts = {};
  const name = c => data.creature(c.creature_id).name;
  const label = side => side === "a" ? name(a.c) : `${name(b.c)} ${trainer ? "avversario" : "selvatico"}`;
  const typeLabel = t => data.rules.types[t].label;

  /** Anima fn(0..1) per ms; immediata con movimento ridotto. */
  const tween = (ms, fn) => new Promise(resolve => {
    if (settings.calm || document.hidden) { fn(1); return resolve(); }
    const t0 = performance.now();
    // Il timer garantisce la fine anche se la pagina smette di disegnare.
    const guard = setTimeout(() => { fn(1); resolve(); }, ms + 400);
    const step = t => {
      const k = Math.min(1, Math.max(0, (t - t0) / ms)); fn(k);
      if (k < 1) requestAnimationFrame(step); else { clearTimeout(guard); resolve(); }
    };
    requestAnimationFrame(step);
  });
  const wait = ms => new Promise(r => setTimeout(r, settings.calm ? ms / 2 : ms));

  function card(side, f) {
    const fill = el("i"), nums = el("span"), status = el("em"), xp = el("i");
    const box = el("div", { class: `card ${side}` },
      el("div", { class: "line" }, el("b", {}, name(f.c)), el("span", {}, `Lv ${f.c.level}`)),
      el("div", { class: "bar" }, fill), el("div", { class: "line small" }, status, side === "a" ? nums : null),
      side === "a" ? el("div", { class: "bar xp" }, xp) : null);
    hudParts[side]?.box.remove();
    hudParts[side] = { box, fill, nums, status, xp };
    hud.append(box);
    setHp(side, f, f.c.hp);
  }
  function setHp(side, f, hp) {
    const p = hudParts[side], k = hp / f.max_hp;
    p.fill.style.width = `${k * 100}%`;
    p.fill.className = k < 0.25 ? "low" : k < 0.5 ? "mid" : "";
    p.nums.textContent = `${hp} / ${f.max_hp} PS`;
    p.status.textContent = f.c.status === "burn" ? "Scottatura" : typeLabel(f.type);
    const base = expForLevel(f.c.level), next = expForLevel(f.c.level + 1);
    p.xp.style.width = `${Math.min(100, (f.c.exp - base) / (next - base) * 100)}%`;
  }
  async function enter(side, c) {
    const f = makeFighter(data, c);
    if (side === "a") a = f; else b = f;
    scene[side] = { sprite: data.creature(c.creature_id).sprite, x: side === "a" ? 62 : 176, y: side === "a" ? 132 : 90, flip: side === "a", dx: side === "a" ? -130 : 130 };
    card(side, f);
    const from = scene[side].dx;
    await tween(350, k => { scene[side].dx = from * (1 - k) ** 2; });
  }
  async function burst(side, type) {
    const s = scene[side], colors = COLORS[type];
    const ps = Array.from({ length: 16 }, (_, i) => ({ an: i / 16 * 6.28, v: 14 + (i * 7) % 18, color: colors[i % 3], size: 2 + i % 3 }));
    await tween(320, k => { scene.particles = k >= 1 ? [] : ps.map(p => ({ ...p, x: s.x + Math.cos(p.an) * p.v * k * 1.6, y: s.y - 24 + Math.sin(p.an) * p.v * k * 1.4 })); });
  }

  async function play(events) {
    let type = "Normal";
    for (const e of events) {
      const s = scene[e.side], f = e.side === "a" ? a : b;
      const text = t => ui.say(t, { auto: 750 });
      if (e.t === "use") {
        type = e.move.type;
        const said = text(`${label(e.side)} usa ${e.move.name}!`);
        const dir = e.side === "a" ? 1 : -1;
        await tween(260, k => { s.dx = Math.sin(k * Math.PI) * 16 * dir; });
        await said;
      } else if (e.t === "damage") {
        audio.play(e.effect > 1 || e.crit ? "strong" : "hit");
        const from = Number(hudParts[e.side].nums.textContent.split(" ")[0]);
        s.blink = !settings.calm;
        await Promise.all([burst(e.side, type), tween(420, k => setHp(e.side, f, Math.round(from + (e.hp - from) * k)))]);
        s.blink = false; setHp(e.side, f, e.hp);
        if (e.crit) await text("Colpo critico!");
        if (e.effect > 1) await text("È molto efficace!");
        if (e.effect < 1) await text("Non è molto efficace...");
      } else if (e.t === "heal") { audio.play("heal"); setHp(e.side, f, e.hp); await burst(e.side, "Grass"); await text(`${label(e.side)} recupera PS.`); }
      else if (e.t === "miss") await text("Ma il colpo non va a segno.");
      else if (e.t === "burned") { setHp(e.side, f, f.c.hp); await text(`${label(e.side)} resta scottato!`); }
      else if (e.t === "burn_tick") { await burst(e.side, "Fire"); setHp(e.side, f, e.hp); await text(`${label(e.side)} soffre per la scottatura.`); }
      else if (e.t === "attack_down") await text(`L'attacco di ${label(e.side)} diminuisce.`);
      else if (e.t === "no_effect") await text("Non succede niente.");
      else if (e.t === "faint") {
        audio.play("faint");
        await tween(450, k => { s.fall = k; }); s.gone = true;
        await text(`${label(e.side)} è senza forze.`);
      }
    }
  }

  const foeTurn = async () => {
    const ev = performMove(data, b, a, "b", chooseMove(data, b, a, rng), rng);
    ev.push(...endTurn(data, a, b));
    await play(ev);
  };
  const useItem = id => { if (--state.inventory[id] <= 0) delete state.inventory[id]; };

  async function pickParty(title, ok, cancel = true) {
    return ui.ask(title, state.party.map(c => ({
      label: name(c), detail: `Lv ${c.level} · ${c.hp}/${makeFighter(data, c).max_hp} PS`, disabled: !ok(c)
    })), { cancel, grid: true });
  }

  async function ring() {
    useItem("bell");
    audio.play("bell");
    const said = ui.say("Suoni una Campanella...", { auto: 700 });
    const from = { x: 70, y: 110 };
    await tween(550, k => { scene.bell = { x: from.x + (b0().x - from.x) * k, y: from.y + (b0().y - 24 - from.y) * k - Math.sin(k * Math.PI) * 40 }; });
    const sp = data.creature(b.c.creature_id);
    const ok = rng() < captureChance(sp.catch_rate, b.c.hp, b.max_hp, !!b.c.status);
    for (let i = 0; i < 2; i++) { await tween(260, k => { scene.b.dx = Math.sin(k * 6.28) * 4; }); await wait(120); }
    scene.bell = null; scene.b.dx = 0;
    await said;
    if (!ok) await ui.say(`${sp.name} ascolta un momento, poi scuote la testa.`, { auto: 900 });
    return ok;
  }
  const b0 = () => scene.b;

  /** Un'azione del giocatore. Restituisce "caught", "run" oppure null. */
  async function playerTurn() {
    for (;;) {
      const bells = state.inventory.bell ?? 0, berries = state.inventory.berry ?? 0;
      const pick = await ui.ask(`Che cosa fa ${name(a.c)}?`, [
        { label: "Mosse", cls: "main" },
        { label: "Squadra", disabled: !state.party.some(c => c !== a.c && c.hp > 0) },
        { label: "Borsa", disabled: !berries && (!bells || trainer) },
        { label: "Fuga", disabled: !!trainer }], { grid: true });
      if (pick === 0) {
        let slot = -1;
        if (a.c.pp.some(p => p > 0)) {
          slot = await ui.ask("Scegli una mossa", a.c.moves.map((id, i) => {
            const m = data.move(id), k = m.power ? typeEffect(data.rules, m.type, b.type) : 1;
            return { label: m.name, detail: `${typeLabel(m.type)} · ${a.c.pp[i]}/${m.pp}${k > 1 ? " · efficace" : k < 1 ? " · debole" : ""}`, disabled: a.c.pp[i] <= 0, cls: `t-${m.type}` };
          }), { cancel: true, grid: true });
          if (slot < 0) continue;
        }
        await play(resolveTurn(data, a, b, slot, chooseMove(data, b, a, rng), rng));
        return null;
      }
      if (pick === 1) {
        const i = await pickParty("Chi entra in campo?", c => c !== a.c && c.hp > 0);
        if (i < 0) continue;
        await enter("a", state.party[i]);
        await foeTurn();
        return null;
      }
      if (pick === 2) {
        const bag = ["berry", "bell"].filter(id => state.inventory[id]);
        const i = await ui.ask("Che cosa usi?", bag.map(id => ({ label: `${data.item(id).name} ×${state.inventory[id]}`, detail: data.item(id).description, disabled: id === "bell" && !!trainer })), { cancel: true });
        if (i < 0) continue;
        if (bag[i] === "bell") {
          if (state.party.length >= data.rules.max_party) { await ui.say("La squadra è al completo."); continue; }
          if (await ring()) return "caught";
        } else {
          if (a.c.hp >= a.max_hp) { await ui.say(`${name(a.c)} ha già tutti i PS.`); continue; }
          useItem("berry");
          a.c.hp = Math.min(a.max_hp, a.c.hp + data.item("berry").value);
          await play([{ t: "heal", side: "a", hp: a.c.hp }]);
        }
        await foeTurn();
        return null;
      }
      const chance = a.speed >= b.speed ? 0.9 : 0.6;
      if (rng() < chance) { await ui.say("Ve la date a gambe!", { auto: 800 }); return "run"; }
      await ui.say("Non riesci a fuggire!", { auto: 800 });
      await foeTurn();
      return null;
    }
  }

  async function reward() {
    const gain = expGain(data.creature(b.c.creature_id).base_exp, b.c.level, trainer ? data.rules.trainer_exp_multiplier : 1);
    for (const c of state.party) {
      if (c.hp <= 0) continue;
      const n = c === a.c ? gain : Math.floor(gain / 2);
      const ev = gainExp(data, c, n);
      await ui.say(`${name(c)} ottiene ${n} punti esperienza.`, { auto: 800 });
      for (const e of ev) {
        if (e.t === "level") { audio.play("level"); await ui.say(`${name(c)} sale al livello ${e.level}!`); }
        else await ui.say(`${name(c)} impara ${data.move(e.move).name}!`);
      }
      if (c === a.c) { const stage = a.stage; a = { ...makeFighter(data, c), stage }; card("a", a); }
    }
  }

  /** Esito: "win", "lose", "run" o "caught". */
  async function run({ foes: list, trainer: t = null }) {
    foes = [...list]; trainer = t; scene.a = {}; scene.b = {}; hud.hidden = false;
    try {
      await enter("b", foes.shift());
      await ui.say(trainer ? `${trainer.name} manda in campo ${name(b.c)}!` : `Appare ${name(b.c)} selvatico!`);
      await enter("a", state.party.find(c => c.hp > 0));
      for (;;) {
        const out = await playerTurn();
        if (out === "caught") {
          state.party.push(b.c);
          audio.play("win");
          await ui.say(`${name(b.c)} si unisce alla squadra!`);
          return out;
        }
        if (out) return out;
        // Prima si controlla la sconfitta del giocatore, come in R.
        if (a.c.hp <= 0 && !state.party.some(c => c.hp > 0)) return "lose";
        if (b.c.hp <= 0) {
          await reward();
          if (!foes.length) { audio.play("win"); return "win"; }
          await enter("b", foes.shift());
          await ui.say(`${trainer.name} manda in campo ${name(b.c)}!`);
        }
        if (a.c.hp <= 0) {
          const i = await pickParty("Chi continua?", c => c.hp > 0, false);
          await enter("a", state.party[i]);
        }
      }
    } finally {
      hud.hidden = true; hud.replaceChildren(); hudParts = {}; scene.particles = []; scene.bell = null;
    }
  }
  return { run, scene };
}
