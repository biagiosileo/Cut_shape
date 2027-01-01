// Disegno su Canvas 240x160 (15x10 tile da 16 px), ingrandito dal CSS.
import { asset } from "./assets.js";
import { visibleObjects } from "./world.js";
export const W = 240, H = 160, T = 16;

const loadImage = src => new Promise((resolve, reject) => {
  const i = new Image();
  i.onload = () => resolve(i); i.onerror = () => reject(new Error(`Immagine mancante: ${src}`)); i.src = asset(src);
});

export async function createRenderer(canvas, data) {
  const ctx = canvas.getContext("2d");
  canvas.width = W; canvas.height = H;
  ctx.imageSmoothingEnabled = false;
  const names = new Set(["player", ...data.creatures.map(c => c.sprite), ...data.items.map(i => i.sprite),
    ...data.maps.flatMap(m => m.objects.map(o => o.sprite).filter(Boolean))]);
  const sprites = {};
  const [tiles, battleBg] = await Promise.all([loadImage("./assets/tiles/tiles.png"), loadImage("./assets/battle-bg.png"),
    ...[...names].map(async n => { sprites[n] = await loadImage(`./assets/sprites/${n}.png`); })]);

  function camera(map, px, py) {
    const axis = (p, size, view) => size * T <= view ? -Math.floor((view - size * T) / 2)
      : Math.max(0, Math.min(size * T - view, Math.round(p * T + T / 2 - view / 2)));
    return [axis(px, map.width, W), axis(py, map.height, H)];
  }
  const shadow = (x, y, rx = 5) => {
    ctx.fillStyle = "rgba(30,40,40,.28)";
    ctx.beginPath(); ctx.ellipse(x, y, rx, rx / 2.6, 0, 0, 7); ctx.fill();
  };
  function person(name, facing, frame, x, y) {
    const row = { down: 0, up: 1, left: 2, right: 2 }[facing] ?? 0;
    shadow(x + 8, y + 14);
    ctx.save();
    ctx.translate(x + (facing === "right" ? T : 0), y - 2);
    if (facing === "right") ctx.scale(-1, 1);
    ctx.drawImage(sprites[name], frame * T, row * T, T, T, 0, 0, T, T);
    ctx.restore();
  }

  function world(map, view, flags, time) {
    const [cx, cy] = camera(map, view.x, view.y);
    ctx.fillStyle = "#231f2e"; ctx.fillRect(0, 0, W, H);
    const phase = Math.floor(time / 600) % 2;
    for (let y = Math.max(0, Math.floor(cy / T)); y < map.height && y * T < cy + H; y++)
      for (let x = Math.max(0, Math.floor(cx / T)); x < map.width && x * T < cx + W; x++) {
        let id = map.layers.ground[y][x];
        if (phase) id = data.tile(id).anim_id ?? id;
        ctx.drawImage(tiles, (id - 1) * T, 0, T, T, x * T - cx, y * T - cy, T, T);
      }
    const things = visibleObjects(map, flags).filter(o => o.sprite).map(o => ({ y: o.y, draw() {
      const x = o.x * T - cx, y = o.y * T - cy;
      if (o.type === "npc") person(o.sprite, view.faces?.[o.id] ?? o.facing, 0, x, y);
      else {
        const bob = o.type === "item" || o.sprite === "lantern" ? Math.round(Math.sin(time / 350)) : 0;
        if (o.type === "item") shadow(x + 8, y + 14, 4);
        ctx.drawImage(sprites[o.sprite], x, y - 1 + bob);
      }
    } }));
    if (!view.hidden) things.push({ y: view.y + 0.01, draw: () => {
      const x = Math.round(view.x * T) - cx, y = Math.round(view.y * T) - cy;
      person("player", view.facing, view.frame, x, y);
      const gx = Math.round(view.x), gy = Math.round(view.y);
      // L'erba alta copre i piedi.
      if (data.tile(map.layers.ground[gy]?.[gx] ?? 1).encounter)
        ctx.drawImage(tiles, (map.layers.ground[gy][gx] - 1) * T, 10, T, 6, x, y + 10, T, 6);
    } });
    things.sort((a, b) => a.y - b.y).forEach(t => t.draw());
    if (view.glow) { // la Lanterna è tornata: luce calda
      const g = ctx.createRadialGradient(W / 2, H / 2, 10, W / 2, H / 2, 150);
      g.addColorStop(0, "rgba(255,216,107,.22)"); g.addColorStop(1, "rgba(255,150,60,.05)");
      ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    }
  }

  function fighter(f, time, calm) {
    if (!f.sprite || f.gone) return;
    const img = sprites[f.sprite], bob = calm ? 0 : Math.round(Math.sin(time / 380 + (f.flip ? 1.5 : 0)));
    const h = Math.round(48 * (1 - (f.fall ?? 0)));
    if (h <= 0 || (f.blink && Math.floor(time / 60) % 2)) return;
    shadow(f.x, f.y, 17);
    ctx.save();
    ctx.translate(Math.round(f.x + (f.dx ?? 0)), Math.round(f.y - h + bob + 2));
    if (f.flip) ctx.scale(-1, 1);
    const s = f.scale ?? 1;
    ctx.drawImage(img, 0, 0, 48, h, -24 * s, 48 * (1 - s), 48 * s, h * s);
    ctx.restore();
  }
  function battle(scene, time, calm) {
    ctx.drawImage(battleBg, 0, 0);
    fighter(scene.b, time, calm); fighter(scene.a, time, calm);
    for (const p of scene.particles) {
      ctx.fillStyle = p.color; ctx.fillRect(Math.round(p.x), Math.round(p.y), p.size, p.size);
    }
    if (scene.bell) ctx.drawImage(sprites.bell, Math.round(scene.bell.x - 8), Math.round(scene.bell.y - 8));
  }
  const fade = a => { if (a > 0) { ctx.fillStyle = `rgba(28,20,34,${a})`; ctx.fillRect(0, 0, W, H); } };
  return { world, battle, fade };
}
