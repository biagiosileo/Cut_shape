// File generato da R (build_service_worker). Non modificarlo a mano.
const CACHE = "lumina-3ab96a035c";
const FILES = [
  "./",
  "./assets/battle-bg.png",
  "./assets/fonts/jersey-15.woff2",
  "./assets/icon-180.png",
  "./assets/icon-192.png",
  "./assets/icon-512.png",
  "./assets/sprites/bed.png",
  "./assets/sprites/bell.png",
  "./assets/sprites/berry.png",
  "./assets/sprites/flamaro.png",
  "./assets/sprites/fountain.png",
  "./assets/sprites/gocciolo.png",
  "./assets/sprites/lantern.png",
  "./assets/sprites/lia.png",
  "./assets/sprites/mossling.png",
  "./assets/sprites/ortensia.png",
  "./assets/sprites/player.png",
  "./assets/sprites/rino.png",
  "./assets/sprites/sign.png",
  "./assets/sprites/tommaso.png",
  "./assets/tiles/tiles.png",
  "./css/game.css",
  "./data/creatures.json",
  "./data/dialogues.json",
  "./data/items.json",
  "./data/maps/house_01.json",
  "./data/maps/index.json",
  "./data/maps/route_01.json",
  "./data/maps/town_01.json",
  "./data/moves.json",
  "./data/rules.json",
  "./data/tiles.json",
  "./data/trainers.json",
  "./index.html",
  "./js/assets.js",
  "./js/audio.js",
  "./js/battle.js",
  "./js/battle_scene.js",
  "./js/data.js",
  "./js/input.js",
  "./js/main.js",
  "./js/menu.js",
  "./js/renderer.js",
  "./js/storage.js",
  "./js/ui.js",
  "./js/world.js",
  "./manifest.webmanifest"
];

self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(CACHE)
      .then(cache => cache.addAll(FILES.map(url => new Request(url, { cache: "reload" }))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys
        .filter(key => key.startsWith("lumina-") && key !== CACHE)
        .map(key => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", event => {
  if (event.request.method !== "GET") return;
  event.respondWith(
    caches.open(CACHE)
      .then(cache => cache.match(event.request, { ignoreSearch: true }))
      .then(hit => hit || fetch(event.request))
  );
});
