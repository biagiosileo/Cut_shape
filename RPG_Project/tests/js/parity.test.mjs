// R calcola, JavaScript deve ottenere lo stesso risultato.
import test from "node:test";
import assert from "node:assert/strict";
import { calculateDamage, captureChance, expGain, makeRng, simulateBattle } from "../../game/js/battle.js";
import { data, fixtures as fx } from "./helper.mjs";

test("generatore casuale", () => { const r = makeRng(42); for (const v of fx.rng) assert.ok(Math.abs(r() - v) < 1e-14); });
test("danno", () => { for (const d of fx.damage) assert.equal(calculateDamage(d.level, d.power, d.attack, d.defense, d.stab, d.effect, d.random), d.result); });
test("cattura", () => { for (const c of fx.capture) assert.ok(Math.abs(captureChance(c.rate, c.hp, 20, c.status) - c.result) < 1e-12); });
test("esperienza", () => { for (const e of fx.exp) assert.equal(expGain(90, e.level, 1.5), e.gain); });
test("combattimenti completi, turno per turno", () => {
  assert.ok(fx.battles.length >= 50);
  for (const b of fx.battles) {
    assert.deepEqual(simulateBattle(data, b.a, b.b, b.level, b.seed), { winner: b.winner, turns: b.turns, trace: b.trace }, `${b.a} contro ${b.b}, seed ${b.seed}`);
  }
});
