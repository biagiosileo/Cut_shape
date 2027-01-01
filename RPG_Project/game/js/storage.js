// Salvataggi versionati su IndexedDB, con esportazione e importazione JSON.
import { expForLevel, statsOf } from "./battle.js";
import { DIRS, isBlocked } from "./world.js";

export const SCHEMA_VERSION = 1;
export const GAME_VERSION = "0.1.0";
export const SLOTS = ["auto", "1", "2", "3"];

export const packSave = state => ({
  schema_version: SCHEMA_VERSION, game_version: GAME_VERSION,
  saved_at: new Date().toISOString(), state: structuredClone(state)
});

const isInt = (v, min, max) => Number.isInteger(v) && v >= min && v <= max;
const need = (ok, msg) => { if (!ok) throw new Error(`Salvataggio non valido: ${msg}.`); };
const isObj = v => v !== null && typeof v === "object" && !Array.isArray(v);

/** Controlla un salvataggio e ne restituisce una copia con i soli campi noti. */
export function validateSave(data, save) {
  need(isObj(save) && isObj(save.state), "struttura mancante");
  need(save.schema_version === SCHEMA_VERSION, `versione ${String(save.schema_version).slice(0, 12)} non supportata`);
  const s = save.state, r = data.rules;
  need(isInt(s.rng, 1, 2147483646), "seed");
  need(isInt(s.play_seconds, 0, 1e9), "tempo di gioco");
  const map = data.maps.find(m => m.id === s.scene);
  need(map, "mappa sconosciuta");

  need(isObj(s.flags) && Object.keys(s.flags).length < 500, "progressi");
  const flags = {};
  for (const [k, v] of Object.entries(s.flags)) {
    need(/^[\w:-]{1,80}$/.test(k) && k !== "__proto__" && v === true, "progressi");
    flags[k] = true;
  }
  need(isObj(s.player) && Object.hasOwn(DIRS, s.player.facing), "posizione");
  const { x, y, facing } = s.player;
  need(!isBlocked(map, x, y, flags), "posizione");

  need(isObj(s.inventory), "inventario");
  const inventory = {};
  for (const [k, n] of Object.entries(s.inventory)) {
    need(data.items.some(i => i.id === k) && isInt(n, 0, 999), "inventario");
    if (n) inventory[k] = n;
  }
  need(Array.isArray(s.party) && s.party.length <= r.max_party, "squadra");
  const party = s.party.map(c => {
    need(isObj(c) && data.creatures.some(d => d.id === c.creature_id), "creatura sconosciuta");
    need(isInt(c.level, 1, r.max_level), "livello");
    need(isInt(c.exp, expForLevel(c.level), 1e7), "esperienza");
    need(isInt(c.hp, 0, statsOf(data, c).max_hp), "PS");
    need(Array.isArray(c.moves) && c.moves.length >= 1 && c.moves.length <= 4 &&
      c.moves.every(id => data.moves.some(m => m.id === id)), "mosse");
    need(Array.isArray(c.pp) && c.pp.length === c.moves.length &&
      c.pp.every((p, i) => isInt(p, 0, data.move(c.moves[i]).pp)), "PP");
    need(c.status === "" || c.status === "burn", "stato");
    return { creature_id: c.creature_id, level: c.level, exp: c.exp, hp: c.hp, moves: [...c.moves], pp: [...c.pp], status: c.status };
  });
  need(!flags.starter || party.some(c => c.hp > 0), "squadra");
  const when = new Date(save.saved_at);
  return {
    schema_version: SCHEMA_VERSION, game_version: String(save.game_version ?? "").slice(0, 20),
    saved_at: isNaN(when) ? new Date(0).toISOString() : when.toISOString(),
    state: { scene: map.id, player: { x, y, facing }, party, inventory, flags, rng: s.rng, play_seconds: s.play_seconds }
  };
}

/** Archivio chiave/valore. Se IndexedDB manca, resta in memoria e lo segnala. */
export async function openStorage(name = "borgo-lumina") {
  let db = null;
  try {
    db = await new Promise((resolve, reject) => {
      const req = indexedDB.open(name, 1);
      req.onupgradeneeded = () => { req.result.createObjectStore("saves"); req.result.createObjectStore("settings"); };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
      req.onblocked = () => reject(new Error("IndexedDB bloccato"));
    });
  } catch { /* navigazione privata o frame isolato */ }
  const memory = { saves: new Map(), settings: new Map() };
  const run = (store, mode, fn) => new Promise((resolve, reject) => {
    const tx = db.transaction(store, mode), req = fn(tx.objectStore(store));
    tx.oncomplete = () => resolve(req.result);
    tx.onabort = tx.onerror = () => reject(tx.error ?? new Error("Scrittura non riuscita"));
  });
  return {
    persistent: !!db,
    get: async (store, key) => db ? run(store, "readonly", s => s.get(key)) : memory[store].get(key),
    put: async (store, key, value) => db ? run(store, "readwrite", s => s.put(value, key)) : memory[store].set(key, value),
    remove: async (store, key) => db ? run(store, "readwrite", s => s.delete(key)) : memory[store].delete(key)
  };
}
