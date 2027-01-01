import test from "node:test";
import assert from "node:assert/strict";
import { packSave, validateSave } from "../../game/js/storage.js";
import { makeCreature } from "../../game/js/battle.js";
import { data } from "./helper.mjs";

const good = () => packSave({ scene: "town_01", player: { x: 9, y: 11, facing: "up" }, party: [makeCreature(data, 1, 5)],
  inventory: { berry: 3 }, flags: { starter: true, "picked:town_01:town_berry": true }, rng: 77, play_seconds: 12 });

test("andata e ritorno attraverso JSON", () => {
  const s = good(); assert.deepEqual(validateSave(data, JSON.parse(JSON.stringify(s))), s);
});
test("i campi sconosciuti vengono scartati", () => {
  const s = good(); s.state.extra = 1; s.state.party[0].attack = 9999;
  const v = validateSave(data, s); assert.ok(!("extra" in v.state)); assert.ok(!("attack" in v.state.party[0]));
});
for (const [name, change] of Object.entries({
  "nullo": () => null, "schema futuro": s => { s.schema_version = 2; }, "mappa ignota": s => { s.state.scene = "x"; },
  "dentro un muro": s => { s.state.player.x = 0; }, "coordinate frazionarie": s => { s.state.player.x = 9.5; },
  "direzione ignota": s => { s.state.player.facing = "toString"; }, "creatura ignota": s => { s.state.party[0].creature_id = 99; },
  "PS oltre il massimo": s => { s.state.party[0].hp = 9999; }, "livello oltre il massimo": s => { s.state.party[0].level = 99; },
  "oggetto ignoto": s => { s.state.inventory.spada = 1; }, "quantità negativa": s => { s.state.inventory.berry = -1; },
  "PP non coerenti": s => { s.state.party[0].pp = []; }, "squadra troppo grande": s => { s.state.party = Array(9).fill(s.state.party[0]); },
  "flag non booleano": s => { s.state.flags.starter = "sì"; }, "seed mancante": s => { delete s.state.rng; }
})) test(`rifiuta: ${name}`, () => {
  let s = good(); const r = change(s); if (r === null) s = null;
  assert.throws(() => validateSave(data, s), /Salvataggio non valido/);
});
