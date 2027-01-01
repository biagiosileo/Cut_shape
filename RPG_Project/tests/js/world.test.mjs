import test from "node:test";
import assert from "node:assert/strict";
import { eventFor, inFront, isBlocked, objectAt, passes, pickedFlag, rollEncounter } from "../../game/js/world.js";
import { gainExp, makeCreature, makeRng } from "../../game/js/battle.js";
import { createInput } from "../../game/js/input.js";
import { data } from "./helper.mjs";

const town = data.map("town_01"), route = data.map("route_01");
test("collisioni: bordi, muri, acqua, NPC", () => {
  assert.ok(isBlocked(town, -1, 3, {})); assert.ok(isBlocked(town, 20, 3, {}));
  assert.ok(isBlocked(town, 0, 0, {})); assert.ok(isBlocked(town, 14, 9, {}));
  assert.ok(isBlocked(town, 12, 7, {})); assert.ok(!isBlocked(town, 9, 11, {}));
});
test("un oggetto raccolto sparisce", () => {
  assert.ok(isBlocked(town, 5, 10, {}));
  assert.ok(!isBlocked(town, 5, 10, { [pickedFlag("town_01", "town_berry")]: true }));
});
test("Rino blocca il passaggio finché non è battuto", () => {
  assert.ok(isBlocked(route, 8, 5, {})); assert.ok(!isBlocked(route, 8, 5, { rino_beaten: true }));
});
test("condizioni ed eventi", () => {
  assert.ok(passes(["a", "!b"], { a: true })); assert.ok(!passes(["a", "!b"], { a: true, b: true }));
  const o = objectAt(town, 12, 7, {});
  assert.equal(eventFor(o, {}), "ortensia_start"); assert.equal(eventFor(o, { starter: true }), "ortensia_wait");
  assert.equal(eventFor(o, { starter: true, lantern: true }), "ortensia_end");
  assert.deepEqual(inFront({ x: 2, y: 2, facing: "left" }), { x: 1, y: 2 });
});
test("porte: andata e ritorno su celle libere", () => {
  for (const m of data.maps) for (const o of m.objects.filter(o => o.type === "warp"))
    assert.ok(!isBlocked(data.map(o.to.map), o.to.x, o.to.y, {}), `${m.id}/${o.id}`);
});
test("incontri solo nell'erba alta", () => {
  const rng = makeRng(5); let n = 0;
  for (let i = 0; i < 2000; i++) {
    assert.equal(rollEncounter(data, route, 8, 24, rng), null);
    const e = rollEncounter(data, route, 3, 10, rng);
    if (e) { n++; assert.ok(e.level >= 2 && e.level <= 4); data.creature(e.creature_id); }
  }
  assert.ok(n > 200 && n < 360, String(n));
});
test("salire di livello insegna le mosse", () => {
  const c = makeCreature(data, 2, 6); assert.deepEqual(c.moves, [4, 2]);
  const ev = gainExp(data, c, 7 ** 3 - 6 ** 3);
  assert.deepEqual(ev, [{ t: "level", level: 7 }, { t: "learn", move: 5 }]); assert.deepEqual(c.moves, [4, 2, 5]);
});
test("tastiera: stesse azioni per frecce e WASD, pulizia alla perdita di focus", () => {
  const h = {}, input = createInput(), seen = [];
  input.bind({ addEventListener: (t, f) => { h[t] = f; } }); input.onPress(a => seen.push(a));
  const ev = code => ({ code, target: {}, preventDefault() {} });
  h.keydown(ev("KeyW")); h.keydown(ev("ArrowLeft")); assert.equal(input.direction(), "left");
  h.keyup(ev("ArrowLeft")); assert.equal(input.direction(), "up");
  h.blur(); assert.equal(input.direction(), null); assert.deepEqual(seen, ["up", "left"]);
});
