import { readFileSync, readdirSync } from "node:fs";
import { indexData } from "../../game/js/data.js";
const read = p => JSON.parse(readFileSync(new URL(p, import.meta.url)));
const D = "../../game/data/";
export const fixtures = read("./fixtures.json");
export const data = indexData({
  ...Object.fromEntries(["creatures", "moves", "tiles", "items", "rules", "trainers", "dialogues"].map(n => [n, read(`${D}${n}.json`)])),
  maps: readdirSync(new URL(D + "maps/", import.meta.url)).filter(f => f !== "index.json").map(f => read(`${D}maps/${f}`))
});
