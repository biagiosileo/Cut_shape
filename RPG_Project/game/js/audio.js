// Effetti sonori sintetizzati: nessun file audio da scaricare o mettere in cache.
const SOUNDS = {
  tick: [[660, 0.03]], confirm: [[520, 0.05], [780, 0.07]], bump: [[120, 0.06]],
  pick: [[660, 0.07], [880, 0.07], [1320, 0.12]], hit: [[200, 0.05], [110, 0.1]], strong: [[320, 0.05], [180, 0.06], [90, 0.14]],
  heal: [[523, 0.08], [659, 0.08], [784, 0.14]], faint: [[330, 0.1], [247, 0.1], [165, 0.2]],
  level: [[523, 0.08], [659, 0.08], [784, 0.08], [1047, 0.22]], encounter: [[392, 0.07], [523, 0.07], [392, 0.07], [523, 0.07], [784, 0.15]],
  win: [[523, 0.12], [659, 0.12], [784, 0.12], [1047, 0.12], [784, 0.1], [1047, 0.35]], bell: [[1568, 0.12], [1319, 0.12], [1568, 0.3]]
};
export function createAudio() {
  let ctx = null, on = true;
  return {
    set enabled(v) { on = v; },
    /** Da chiamare durante un gesto dell'utente. */
    unlock() { try { ctx ??= new AudioContext(); ctx.resume().catch(() => {}); } catch { /* audio assente */ } },
    play(name) {
      if (!on || ctx?.state !== "running") return;
      let t = ctx.currentTime;
      for (const [freq, len] of SOUNDS[name]) {
        const o = ctx.createOscillator(), g = ctx.createGain();
        o.type = "square"; o.frequency.value = freq;
        g.gain.setValueAtTime(0.05, t); g.gain.exponentialRampToValueAtTime(0.001, t + len);
        o.connect(g).connect(ctx.destination); o.start(t); o.stop(t + len);
        t += len * 0.9;
      }
    }
  };
}
