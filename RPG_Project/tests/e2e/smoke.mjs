// Prova completa nel browser: node tests/e2e/smoke.mjs [cartella-screenshot] [scenario]
// Scenari: storia, finale, telefono, offline, unico (file singolo). Senza scenario li esegue tutti in parallelo.
// Richiede Playwright. Gioca davvero, con tastiera o touch, fino al finale.
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import { readFile } from "node:fs/promises";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";

const { chromium, devices } = createRequire(import.meta.url)("playwright");
const ROOT = fileURLToPath(new URL("../../game/", import.meta.url)), SHOTS = process.argv[2], ONLY = process.argv[3];
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".png": "image/png", ".woff2": "font/woff2", ".webmanifest": "application/manifest+json" };
const server = createServer(async (req, res) => {
  // Il gioco sta in una sottocartella, come su GitHub Pages.
  const full = decodeURIComponent(new URL(req.url, "http://x").pathname);
  if (!full.startsWith("/gioco/")) return res.writeHead(404).end();
  const path = full.slice("/gioco".length);
  if (ONLY === "unico") { // deve bastare un solo file: ogni altra richiesta fallisce
    if (path !== "/") return res.writeHead(404).end();
    return res.writeHead(200, { "content-type": "text/html" }).end(await readFile(join(ROOT, "../dist/borgo-lumina.html")));
  }
  try {
    const body = await readFile(join(ROOT, normalize(path === "/" ? "/index.html" : path)));
    res.writeHead(200, { "content-type": TYPES[extname(path)] ?? "text/html" }).end(body);
  } catch { res.writeHead(404).end(); }
});
if (!ONLY) { // un processo per scenario: offline deve poter spegnere il proprio server
  const codes = await Promise.all(["storia", "finale", "telefono", "offline", "unico"].map(n => new Promise(r =>
    spawn(process.execPath, [fileURLToPath(import.meta.url), SHOTS ?? "", n], { stdio: "inherit" }).on("exit", r))));
  process.exit(codes.some(c => c !== 0) ? 1 : 0);
}
await new Promise(r => server.listen(0, "127.0.0.1", r));
const URL_ = `http://127.0.0.1:${server.address().port}/gioco/`;
const browser = await chromium.launch();

async function open(options, calm = true) {
  const context = await browser.newContext({ reducedMotion: calm ? "reduce" : "no-preference", ...options });
  const page = await context.newPage(), errors = [];
  page.on("pageerror", e => errors.push(String(e)));
  page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
  await page.goto(URL_);
  await page.waitForSelector("#title-menu button");
  return { context, page, errors };
}
const shot = (page, name) => SHOTS ? page.screenshot({ path: join(SHOTS, `${ONLY === "unico" ? "unico-" : ""}${name}.png`) }) : null;
const st = page => page.evaluate(() => ({ ...window.__game.state, mode: window.__game.mode, busy: window.__game.busy, moving: window.__game.moving }));
const KEYS = { up: "ArrowUp", down: "ArrowDown", left: "ArrowLeft", right: "ArrowRight", confirm: "e" };

/** Un giocatore automatico: usa solo tastiera, pulsanti touch e clic. */
function player(page, touch = false, onBattle = () => {}) {
  async function act(a, ms = 40) {
    if (!touch) return page.keyboard.press(KEYS[a], { delay: ms });
    const b = page.locator(`#controls [data-action="${a}"]`);
    await b.dispatchEvent("pointerdown", { pointerId: 1, pointerType: "touch", isPrimary: true });
    await page.waitForTimeout(ms);
    await b.dispatchEvent("pointerup", { pointerId: 1, pointerType: "touch", isPrimary: true });
  }
  /** Porta avanti dialoghi e combattimenti finché il gioco torna libero. */
  async function settle(starter = "Flamaro") {
    for (let i = 0; i < 3000; i++) {
      const s = await st(page);
      if (s.mode === "exploration" && !s.busy && !s.moving) return s;
      if (s.mode === "battle") await onBattle(page);
      const did = await page.evaluate(name => {
        const visible = [...document.querySelectorAll("#sheets .sheet:last-child button, #panel button")].filter(b => b.offsetParent && !b.disabled);
        const find = t => visible.find(b => b.textContent.includes(t));
        const heal = window.__game.state.party;
        const b = find(name) ?? (find("Mosse") || find("efficace") || visible.find(x => /t-(Fire|Grass|Water)/.test(x.className) && !x.textContent.includes("Linfa")) || visible.find(x => !x.classList.contains("back")));
        if (b) { b.click(); return true; }
        return false;
      }, starter);
      if (!did && await page.locator("#panel .say").count()) await act("confirm", 10);
      await page.waitForTimeout(25);
    }
    throw new Error("Il gioco non torna libero");
  }
  /** Percorso più breve; avoid = evita l'erba alta. */
  const route = (x, y, adjacent) => page.evaluate(([tx, ty, adjacent]) => {
    const g = window.__game, s = g.state, m = g.map(s.scene), key = (a, b) => `${a},${b}`;
    const warps = new Set(m.objects.filter(o => o.type === "warp").map(o => key(o.x, o.y)));
    const cost = { [key(s.player.x, s.player.y)]: [0, null] }, open = [[0, s.player.x, s.player.y]];
    while (open.length) {
      open.sort((a, b) => a[0] - b[0]);
      const [c, cx, cy] = open.shift();
      if (adjacent ? Math.abs(cx - tx) + Math.abs(cy - ty) === 1 : cx === tx && cy === ty) {
        const path = []; let k = key(cx, cy);
        while (cost[k][1]) { path.unshift(cost[k][2]); k = cost[k][1]; }
        return path;
      }
      for (const [d, dx, dy] of [["up", 0, -1], ["down", 0, 1], ["left", -1, 0], ["right", 1, 0]]) {
        const nx = cx + dx, ny = cy + dy, k = key(nx, ny);
        if (g.blocked(nx, ny) || (warps.has(k) && !(nx === tx && ny === ty))) continue;
        const n = c + (m.layers.ground[ny][nx] === 4 ? 12 : 1);
        if (!cost[k] || n < cost[k][0]) { cost[k] = [n, key(cx, cy), d]; open.push([n, nx, ny]); }
      }
    }
    return null;
  }, [x, y, adjacent]);
  async function step(dir) {
    const before = await st(page);
    if (!touch) await page.keyboard.down("x"); // di corsa
    await act(dir, 30);
    await page.waitForFunction(() => !window.__game.moving);
    if (!touch) await page.keyboard.up("x");
    return before;
  }
  async function goTo(x, y, adjacent = false) {
    const scene = (await st(page)).scene;
    for (let i = 0; i < 400; i++) {
      const s = await settle();
      if (s.scene !== scene) return s;
      const path = await route(x, y, adjacent);
      assert.ok(path, `percorso verso ${x},${y} in ${s.scene}`);
      if (!path.length) return s;
      await step(path[0]);
    }
    throw new Error("Percorso troppo lungo");
  }
  async function talk(x, y, starter) {
    await goTo(x, y, true);
    const p = (await st(page)).player;
    await act(x > p.x ? "right" : x < p.x ? "left" : y > p.y ? "down" : "up");
    await act("confirm");
    await page.waitForTimeout(60);
    return settle(starter);
  }
  return { act, settle, goTo, talk, step };
}

// 1. Desktop: tutta la storia, da tastiera.
async function story() {
  const { page, errors, context } = await open({ viewport: { width: 1280, height: 800 } });
  await shot(page, "titolo");
  let shots = 0;
  const me = player(page, false, async p => { if (shots < 3 && await p.locator("#panel .ask").count()) await shot(p, `battaglia-${++shots}`); });
  await page.keyboard.press("Enter");
  await page.waitForSelector("#panel .say"); await page.waitForTimeout(200); await shot(page, "dialogo");
  await me.settle();
  // Il cancello nord rimanda indietro chi non ha una creatura.
  await me.goTo(9, 2); await me.step("up"); let s = await me.settle();
  assert.equal(s.player.y, 2, "il cancello deve respingere"); assert.equal(s.party.length, 0);
  s = await me.talk(12, 7, "Gocciolo");
  assert.equal(s.party.length, 1); assert.equal(s.inventory.berry, 3); assert.ok(s.flags.starter);
  s = await me.talk(5, 10); assert.equal(s.inventory.berry, 5);
  await me.goTo(4, 4); s = await me.settle(); assert.equal(s.scene, "house_01"); await shot(page, "casa");
  await me.goTo(4, 6); s = await me.settle(); assert.equal(s.scene, "town_01");
  await shot(page, "borgo");
  const north = async () => { while ((await st(page)).scene !== "route_01") { await me.goTo(9, 0); await me.settle(); } };
  await north();
  s = await me.talk(11, 19); assert.ok(s.inventory.bell >= 5); await shot(page, "sentiero");
  // Allenamento nell'erba alta, curandosi alla fontana.
  for (let i = 0; i < 400; i++) {
    s = await st(page);
    if (s.party[0].level >= 6) break;
    if (s.scene !== "route_01") { await north(); continue; }
    const max = await page.evaluate(() => window.__game.maxHp(window.__game.state.party[0]));
    if (s.party[0].hp < max * 0.5 || s.party[0].pp.at(-1) < 4) { await me.talk(13, 13); continue; }
    await me.goTo(i % 2 ? 3 : 5, 16);
  }
  assert.ok(s.party[0].level >= 6, "il giocatore cresce di livello");
  assert.deepEqual(errors, []); await context.close();
  return `inizio, dialoghi, mappe, crescita (livello ${s.party[0].level})`;
}

// 1b. Dal sentiero al finale, partendo da un salvataggio importato.
async function finale() {
  const { page, errors, context } = await open({ viewport: { width: 1280, height: 800 } });
  const me = player(page);
  const mon = (creature_id, level, hp, moves, pp) => ({ creature_id, level, exp: level ** 3, hp, moves, pp, status: "" });
  const save = { schema_version: 1, game_version: "0.1.0", saved_at: "2027-01-01T10:00:00.000Z", state: {
    scene: "route_01", player: { x: 8, y: 6, facing: "up" }, rng: 4242, play_seconds: 600, inventory: { berry: 3 }, flags: { starter: true, lia_gift: true },
    party: [mon(3, 9, 42, [4, 3, 6], [35, 25, 20]), mon(1, 7, 35, [4, 1, 6], [35, 25, 20])] } };
  await page.locator("#title-menu button", { hasText: "Carica" }).click();
  await page.locator("#sheets button", { hasText: "Importa" }).click();
  await page.locator("#import-json").fill(JSON.stringify(save));
  await page.locator("#sheets button", { hasText: "Carica il testo" }).click();
  let s = await me.settle(); assert.equal(s.scene, "route_01");
  const north = async () => { while ((await st(page)).scene !== "route_01") { await me.goTo(9, 0); await me.settle(); } };
  for (let i = 0; i < 12 && !(await st(page)).flags.rino_beaten; i++) {
    await north(); await me.talk(13, 13); await me.talk(8, 5);
  }
  s = await st(page); assert.ok(s.flags.rino_beaten, "Rino è battibile");
  s = await me.talk(8, 2); assert.equal(s.inventory.lantern, 1);
  while ((await st(page)).scene !== "town_01") { await me.goTo(8, 25); await me.settle(); }
  s = await me.talk(12, 7); assert.ok(s.flags.finished); assert.ok(!s.inventory.lantern);
  await shot(page, "finale"); assert.deepEqual(errors, []); await context.close();
  return "Rino, Lanterna e finale";
}

// 2. Telefono: touch e layout verticale, orizzontale, schermo piccolo.
async function phone() {
  const { page, errors, context } = await open({ ...devices["iPhone 13"], defaultBrowserType: undefined });
  await shot(page, "telefono-titolo");
  await page.locator("#title-menu button").first().tap();
  const me = player(page, true);
  await page.waitForSelector("#panel .say"); await shot(page, "telefono-dialogo");
  await me.settle();
  let s = await me.talk(12, 7, "Mossling"); assert.equal(s.party[0].creature_id, 2);
  await shot(page, "telefono-borgo");
  while ((await st(page)).scene !== "route_01") { await me.goTo(9, 0); await me.settle(); }
  await me.goTo(3, 17);
  for (let i = 0; i < 200 && (await st(page)).mode === "exploration"; i++) await me.step(i % 2 ? "down" : "up");
  for (let i = 0; i < 100 && !await page.locator("#panel .options").count(); i++) { await me.act("confirm"); await page.waitForTimeout(50); }
  await page.waitForSelector("#panel .options", { timeout: 15000 });
  const fits = async label => {
    const bad = await page.evaluate(() => [...document.querySelectorAll("#panel button, #controls button")].filter(b => b.offsetParent).flatMap(b => {
      const r = b.getBoundingClientRect(), out = [];
      if (r.left < 0 || r.top < 0 || r.right > innerWidth + 1 || r.bottom > innerHeight + 1) out.push(`${b.textContent} fuori schermo`);
      if (r.height < 43 || r.width < 43) out.push(`${b.textContent} troppo piccolo`);
      for (const [kx, ky] of [[.5, .5], [.06, .5], [.94, .5], [.5, .08], [.5, .92]]) {
        const hit = document.elementFromPoint(r.left + r.width * kx, r.top + r.height * ky);
        if (hit !== b && !b.contains(hit)) { out.push(`${b.textContent} coperto`); break; }
      }
      return out;
    }));
    assert.deepEqual(bad, [], label);
  };
  await shot(page, "telefono-battaglia"); await fits("verticale");
  await page.locator("#panel button", { hasText: "Mosse" }).tap();
  await page.waitForSelector("#panel .back"); await shot(page, "telefono-mosse"); await fits("mosse");
  await page.setViewportSize({ width: 844, height: 390 }); await page.waitForTimeout(150);
  await shot(page, "telefono-orizzontale"); await fits("orizzontale");
  await page.setViewportSize({ width: 375, height: 667 }); await page.waitForTimeout(150);
  await shot(page, "telefono-piccolo"); await fits("schermo piccolo");
  await page.setViewportSize({ width: 375, height: 553 }); await page.waitForTimeout(150);
  await shot(page, "telefono-basso"); await fits("schermo basso");
  assert.deepEqual(errors, []); await context.close();
  return "touch e layout";
}

// 3. Offline: nuova partita, combattimento, salvataggio, ricarica, tutto senza rete.
async function offline() {
  const { page, errors, context } = await open({ viewport: { width: 1000, height: 800 } });
  await page.waitForFunction(() => document.querySelector("#toast").textContent.includes("offline"));
  await page.waitForFunction(() => navigator.serviceWorker.controller);
  await context.setOffline(true); server.closeAllConnections(); await new Promise(r => server.close(r));
  await page.reload(); await page.waitForSelector("#title-menu button");
  const me = player(page);
  await page.keyboard.press("Enter"); await page.waitForSelector("#panel .say"); await me.settle();
  await me.talk(12, 7, "Flamaro");
  while ((await st(page)).scene !== "route_01") { await me.goTo(9, 0); await me.settle(); }
  const exp = (await st(page)).party[0].exp;
  for (let i = 0; i < 300 && (await st(page)).party[0].exp === exp; i++) {
    if ((await st(page)).scene !== "route_01") await me.goTo(9, 0); else await me.goTo(i % 2 ? 3 : 5, 16);
    await me.settle();
  }
  assert.ok((await st(page)).party[0].exp > exp, "combattimento vinto offline");
  const button = t => page.locator("#sheets .sheet:last-child button", { hasText: t }).first();
  await page.keyboard.press("m"); await button("Salva").click(); await button("Salva qui").click();
  await page.waitForFunction(() => document.querySelector("#toast").textContent === "Partita salvata");
  await shot(page, "salvataggi");
  await button("Esporta").click();
  const json = await page.locator("#export-json").inputValue(); await button("Chiudi").click();
  // Sovrascrivere chiede conferma.
  await button("Salva qui").click(); await button("No, torna").click();
  await button("Chiudi").click(); await button("Riprendi").click();
  const saved = await me.settle();
  await page.reload(); await page.waitForSelector("#title-menu button");
  await page.locator("#title-menu button", { hasText: "Continua" }).click();
  let back = await me.settle();
  for (const k of ["scene", "player", "party", "inventory", "flags"]) assert.deepEqual(back[k], saved[k], k);
  // Importazione: un file alterato viene rifiutato, quello buono accettato.
  await page.keyboard.press("m"); await button("Carica").click(); await button("Importa").click();
  const bad = JSON.parse(json); bad.state.party[0].hp = 99999;
  await page.locator("#import-json").fill(JSON.stringify(bad)); await button("Carica il testo").click();
  assert.match(await page.locator(".sheet:last-child .warn").textContent(), /non valido/);
  await page.locator("#import-json").fill(json); await button("Carica il testo").click();
  back = await me.settle(); assert.deepEqual(back.party, saved.party);
  await page.keyboard.press("m"); await button("Squadra").click(); await shot(page, "squadra");
  await button("Chiudi").click(); await button("Impostazioni").click(); await shot(page, "impostazioni");
  await button("Menu:").click(); await page.keyboard.press("p"); await button("Chiudi").click(); await button("Riprendi").click();
  await me.settle(); await page.keyboard.press("p"); await page.waitForSelector(".sheet"); // tasto rimappato
  assert.deepEqual(errors.filter(e => !/ERR_(INTERNET_DISCONNECTED|CONNECTION)/.test(e)), []); await context.close();
  return "offline, salvataggi, importazione, tasti";
}

const deadline = new Promise((_, no) => setTimeout(() => no(new Error("Tempo scaduto")), 150000));
let code = 0;
try { console.log("ok  ", await Promise.race([{ storia: story, finale, telefono: phone, offline, unico: phone }[ONLY](), deadline])); }
catch (e) { code = 1; console.log("FAIL", ONLY, e.stack); }
await browser.close();
process.exit(code);
