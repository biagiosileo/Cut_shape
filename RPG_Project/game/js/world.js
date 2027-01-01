// Regole di esplorazione: funzioni pure, senza DOM.
export const DIRS = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] };
export const OPPOSITE = { up: "down", down: "up", left: "right", right: "left" };
const BLOCKING = new Set(["npc", "prop", "item"]);

/** `when` è un elenco di flag; "!flag" significa "non ancora impostato". */
export const passes = (when, flags) =>
  (when ?? []).every(f => f[0] === "!" ? !flags[f.slice(1)] : !!flags[f]);

export const pickedFlag = (mapId, objectId) => `picked:${mapId}:${objectId}`;

export const visibleObjects = (map, flags) => map.objects.filter(o =>
  passes(o.when, flags) && !(o.type === "item" && flags[pickedFlag(map.id, o.id)]));

export const objectAt = (map, x, y, flags) =>
  visibleObjects(map, flags).find(o => o.x === x && o.y === y);

export const inside = (map, x, y) =>
  Number.isInteger(x) && Number.isInteger(y) && x >= 0 && y >= 0 && x < map.width && y < map.height;

export function isBlocked(map, x, y, flags) {
  if (!inside(map, x, y) || map.layers.collision[y][x] === 1) return true;
  const o = objectAt(map, x, y, flags);
  return !!o && BLOCKING.has(o.type);
}

export function inFront(player) {
  const [dx, dy] = DIRS[player.facing];
  return { x: player.x + dx, y: player.y + dy };
}

/** Il primo evento le cui condizioni sono soddisfatte. */
export const eventFor = (object, flags) => object.events?.find(e => passes(e.when, flags))?.run ?? null;

/** Estrae un incontro casuale, oppure null. */
export function rollEncounter(data, map, x, y, rng) {
  if (!map.encounters || !data.tile(map.layers.ground[y][x]).encounter) return null;
  if (rng() >= map.encounters.rate) return null;
  const table = map.encounters.table;
  let pick = rng() * table.reduce((s, t) => s + t.weight, 0);
  const row = table.find(t => (pick -= t.weight) < 0) ?? table.at(-1);
  return { creature_id: row.creature_id, level: row.min + Math.floor(rng() * (row.max - row.min + 1)) };
}
