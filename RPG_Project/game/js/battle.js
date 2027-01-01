// Regole di combattimento: funzioni pure, senza DOM.
// Gemello di R/game_rules.R, R/creatures.R e R/battle.R. L'ordine delle
// chiamate a rng() fa parte delle regole; la parità è verificata dai test.

/** Park-Miller. `store.rng` contiene lo stato, così la sequenza è salvabile. */
export function makeRng(store) {
  if (typeof store === "number") store = { rng: store };
  store.rng %= 2147483647;
  if (store.rng <= 0) store.rng += 2147483646;
  return () => {
    store.rng = (store.rng * 48271) % 2147483647;
    return store.rng / 2147483647;
  };
}

export function calculateDamage(level, power, attack, defense, stab = 1, effect = 1, random = 1) {
  const base = (((2 * level / 5 + 2) * power * attack / Math.max(1, defense)) / 50) + 2;
  return Math.floor(base * stab * effect * random);
}

export const stagedAttack = (attack, stage) => Math.floor(attack * 2 / (2 + stage));
export const captureChance = (rate, hp, maxHp, hasStatus) =>
  Math.min(0.95, rate * (1 - 2 / 3 * hp / maxHp) * (hasStatus ? 1.5 : 1));
export const expForLevel = level => level ** 3;
export const expGain = (baseExp, level, multiplier = 1) => Math.floor(baseExp * level / 7 * multiplier);

export function typeEffect(rules, attackType, defendType) {
  const t = rules.types[attackType];
  if (t.strong?.includes(defendType)) return rules.strong_multiplier;
  if (t.weak?.includes(defendType)) return rules.weak_multiplier;
  return 1;
}

const stat = (base, level) => Math.floor(2 * base * level / 100) + 5;
export function statsOf(data, c) {
  const s = data.creature(c.creature_id);
  return {
    max_hp: Math.floor(2 * s.hp * c.level / 100) + 2 * c.level + 15,
    attack: stat(s.attack, c.level), defense: stat(s.defense, c.level), speed: stat(s.speed, c.level)
  };
}

export function makeCreature(data, creature_id, level) {
  const moves = data.creature(creature_id).learnset
    .filter(l => l.level <= level).map(l => l.move_id).slice(-4);
  const c = { creature_id, level, exp: expForLevel(level), hp: 0, moves, pp: moves.map(id => data.move(id).pp), status: "" };
  c.hp = statsOf(data, c).max_hp;
  return c;
}

export function healCreature(data, c) {
  c.hp = statsOf(data, c).max_hp;
  c.status = "";
  c.pp = c.moves.map(id => data.move(id).pp);
}

/** Aggiunge esperienza; restituisce gli eventi di crescita. */
export function gainExp(data, c, amount) {
  const events = [];
  if (c.level >= data.rules.max_level) return events;
  c.exp += amount;
  while (c.level < data.rules.max_level && c.exp >= expForLevel(c.level + 1)) {
    const before = statsOf(data, c).max_hp;
    c.level++;
    c.hp += statsOf(data, c).max_hp - before;
    events.push({ t: "level", level: c.level });
    for (const l of data.creature(c.creature_id).learnset) {
      if (l.level !== c.level || c.moves.includes(l.move_id) || c.moves.length >= 4) continue;
      c.moves.push(l.move_id);
      c.pp.push(data.move(l.move_id).pp);
      events.push({ t: "learn", move: l.move_id });
    }
  }
  return events;
}

/** Un combattente è una creatura più lo stato che vale solo in battaglia. */
export const makeFighter = (data, c) =>
  ({ c, stage: 0, type: data.creature(c.creature_id).type1, ...statsOf(data, c) });

const moveInSlot = (data, f, slot) => slot < 0 ? data.rules.struggle : data.move(f.c.moves[slot]);

export function chooseMove(data, me, foe, rng) {
  const r = data.rules;
  const slots = me.c.pp.flatMap((pp, i) => pp > 0 ? [i] : []);
  if (!slots.length) return -1;
  if (rng() < r.ai_random_chance) return slots[Math.floor(rng() * slots.length)];
  let best = slots[0], bestScore = -1;
  for (const s of slots) {
    const m = data.move(me.c.moves[s]);
    const score = m.effect === "heal"
      ? (me.c.hp / me.max_hp < r.ai_heal_below ? 1000 : 0)
      : m.power * m.accuracy * typeEffect(r, m.type, foe.type) * (m.type === me.type ? r.stab : 1);
    if (score > bestScore) { best = s; bestScore = score; }
  }
  return best;
}

/** `side` è "a" o "b". Modifica i combattenti e restituisce eventi per la UI. */
export function performMove(data, me, foe, side, slot, rng) {
  const r = data.rules, other = side === "a" ? "b" : "a";
  const m = moveInSlot(data, me, slot);
  const ev = [{ t: "use", side, move: m }];
  if (slot >= 0) me.c.pp[slot]--;
  if (m.effect === "heal") {
    me.c.hp = Math.min(me.max_hp, me.c.hp + Math.max(1, Math.floor(me.max_hp * r.heal_fraction)));
    ev.push({ t: "heal", side, hp: me.c.hp });
    return ev;
  }
  if (rng() * 100 >= m.accuracy) { ev.push({ t: "miss", side }); return ev; }
  if (m.power > 0) {
    const crit = rng() < r.crit_chance ? r.crit_multiplier : 1;
    const rf = (r.random_min + (1 - r.random_min) * rng()) * crit;
    const effect = typeEffect(r, m.type, foe.type);
    const d = calculateDamage(me.c.level, m.power, stagedAttack(me.attack, me.stage), foe.defense,
      m.type === me.type ? r.stab : 1, effect, rf);
    foe.c.hp = Math.max(0, foe.c.hp - Math.max(1, d));
    ev.push({ t: "damage", side: other, hp: foe.c.hp, effect, crit: crit > 1 });
  }
  if (m.effect && foe.c.hp > 0 && rng() * 100 < m.effect_chance) {
    if (m.effect === "burn" && !foe.c.status && foe.type !== "Fire") {
      foe.c.status = "burn";
      ev.push({ t: "burned", side: other });
    }
    if (m.effect === "attack_down") {
      if (foe.stage < r.max_attack_stage) { foe.stage++; ev.push({ t: "attack_down", side: other }); }
      else ev.push({ t: "no_effect", side: other });
    }
  }
  if (foe.c.hp <= 0) ev.push({ t: "faint", side: other });
  return ev;
}

/** Danno da scottatura a fine turno. */
export function endTurn(data, a, b) {
  const ev = [];
  for (const [side, f] of [["a", a], ["b", b]]) {
    if (f.c.hp <= 0 || f.c.status !== "burn") continue;
    f.c.hp = Math.max(0, f.c.hp - Math.max(1, Math.floor(f.max_hp * data.rules.burn_fraction)));
    ev.push({ t: "burn_tick", side, hp: f.c.hp });
    if (f.c.hp <= 0) ev.push({ t: "faint", side });
  }
  return ev;
}

export function resolveTurn(data, a, b, slotA, slotB, rng) {
  const pa = moveInSlot(data, a, slotA).priority, pb = moveInSlot(data, b, slotB).priority;
  const aFirst = pa !== pb ? pa > pb : a.speed !== b.speed ? a.speed > b.speed : rng() < 0.5;
  const ev = [];
  const doA = () => ev.push(...performMove(data, a, b, "a", slotA, rng));
  const doB = () => ev.push(...performMove(data, b, a, "b", slotB, rng));
  if (aFirst) { doA(); if (b.c.hp > 0) doB(); } else { doB(); if (a.c.hp > 0) doA(); }
  ev.push(...endTurn(data, a, b));
  return ev;
}

/** Combattimento automatico, usato dai test di parità con R. */
export function simulateBattle(data, idA, idB, level, seed, maxTurns = 100) {
  const rng = makeRng(seed);
  const a = makeFighter(data, makeCreature(data, idA, level));
  const b = makeFighter(data, makeCreature(data, idB, level));
  const trace = [];
  while (a.c.hp > 0 && b.c.hp > 0 && trace.length < maxTurns) {
    const sa = chooseMove(data, a, b, rng), sb = chooseMove(data, b, a, rng);
    resolveTurn(data, a, b, sa, sb, rng);
    trace.push([a.c.hp, b.c.hp]);
  }
  const winner = a.c.hp > 0 && b.c.hp > 0 ? "draw" : a.c.hp <= 0 ? "b" : "a";
  return { winner, turns: trace.length, trace };
}
