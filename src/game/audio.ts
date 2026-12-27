/** All sounds are synthesised here, so there are no audio files and no licences to manage. Silent until switched on. */
let ctx: AudioContext | null = null, out: GainNode | null = null, on = false
export function setSound(v: boolean) {
  on = v; if (!v) return
  try { ctx ??= new AudioContext(); if (!out) { out = ctx.createGain(); out.gain.value = 0.22; out.connect(ctx.destination) } void ctx.resume() } catch { on = false }
}
function tone(f0: number, f1: number, d: number, type: OscillatorType = 'sine', v = 1, at = 0) {
  if (!on || !ctx || !out) return; const t = ctx.currentTime + at, o = ctx.createOscillator(), g = ctx.createGain(); o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + d)
  g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(v, t + 0.012); g.gain.exponentialRampToValueAtTime(0.0001, t + d); o.connect(g).connect(out); o.start(t); o.stop(t + d + 0.02)
}
function hiss(d: number, f: number, v: number) {
  if (!on || !ctx || !out) return; const n = Math.floor(ctx.sampleRate * d), b = ctx.createBuffer(1, n, ctx.sampleRate), a = b.getChannelData(0); for (let i = 0; i < n; i++) a[i] = (Math.random() * 2 - 1) * (1 - i / n) ** 2
  const s = ctx.createBufferSource(), q = ctx.createBiquadFilter(), g = ctx.createGain(); s.buffer = b; q.type = 'bandpass'; q.frequency.value = f; g.gain.value = v; s.connect(q).connect(g).connect(out); s.start()
}
export const sfx = {
  boost: () => { hiss(0.16, 900, 1.1); tone(150, 260, 0.12, 'triangle', 0.35) },
  star: (big = false) => { tone(880, 900, 0.09, 'sine', 0.6); tone(1320, 1340, 0.16, 'sine', 0.55, 0.07); if (big) tone(1760, 1780, 0.24, 'sine', 0.5, 0.15) },
  pass: () => tone(520, 560, 0.06, 'triangle', 0.22),
  hit: () => { hiss(0.4, 320, 1.8); tone(320, 60, 0.5, 'sawtooth', 0.4) },
  over: () => { [392, 330, 262].forEach((f, i) => tone(f, f * 0.98, 0.26, 'triangle', 0.5, 0.35 + i * 0.17)) },
  unlock: () => { [523, 659, 784, 1047].forEach((f, i) => tone(f, f, 0.22, 'triangle', 0.45, i * 0.08)) },
  tick: () => tone(700, 640, 0.05, 'triangle', 0.25),
}
