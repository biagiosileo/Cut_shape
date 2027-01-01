// Carica i JSON esportati da R.
import { embedded } from "./assets.js";

const getJson = async path => {
  if (embedded(path)) return embedded(path);
  const res = await fetch(path);
  if (!res.ok) throw new Error(`${path}: ${res.status}`);
  return res.json();
};

/** Indicizza i dati grezzi; usato anche dai test in Node. */
export function indexData(raw) {
  const by = (list, what) => {
    const m = new Map(list.map(x => [x.id, x]));
    return id => {
      if (!m.has(id)) throw new Error(`${what} inesistente: ${id}`);
      return m.get(id);
    };
  };
  return {
    ...raw,
    creature: by(raw.creatures, "creatura"), move: by(raw.moves, "mossa"), tile: by(raw.tiles, "tile"),
    item: by(raw.items, "oggetto"), map: by(raw.maps, "mappa"), trainer: by(raw.trainers, "sfidante")
  };
}

export async function loadData(base = "./data/") {
  const names = ["creatures", "moves", "tiles", "items", "rules", "trainers", "dialogues"];
  const [ids, ...parts] = await Promise.all([getJson(base + "maps/index.json"), ...names.map(n => getJson(`${base}${n}.json`))]);
  const raw = Object.fromEntries(names.map((n, i) => [n, parts[i]]));
  raw.maps = await Promise.all(ids.map(id => getJson(`${base}maps/${id}.json`)));
  return indexData(raw);
}
