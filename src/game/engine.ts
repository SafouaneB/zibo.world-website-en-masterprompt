/**
 * ZIBO Jump: simulation only. No canvas, no DOM, fixed time step, seeded randomness.
 * The world is always H units high; its width follows the screen.
 */
export const H = 640, STEP = 1 / 120
export const GRAVITY = 1450, BOOST = -430, MAX_FALL = 620
export const PLAYER = { x: 0.27, r: 25 }
export type Kind = 'gate' | 'balloon' | 'drone' | 'clock' | 'plane' | 'storm'
export interface Obstacle { id: number; kind: Kind; x: number; y: number; base: number; amp: number; freq: number; phase: number; gap: number; vx: number; w: number; passed: boolean; t: number }
export interface Star { x: number; y: number; big: boolean; taken: boolean; t: number }
export type Shape = { c: [number, number, number] } | { b: [number, number, number, number] }
export type GameEvent = { type: 'boost' | 'pass' | 'hit' | 'out' } | { type: 'star'; x: number; y: number; big: boolean }
export interface World { width: number; t: number; y: number; vy: number; score: number; stars: number; alive: boolean; dist: number; nextAt: number; obstacles: Obstacle[]; pickups: Star[]; events: GameEvent[]; rnd: () => number; id: number; last: Kind | null }

export const rng = (seed: number) => () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
export const createWorld = (width: number, seed = Date.now()): World => ({ width, t: 0, y: H * 0.42, vy: -260, score: 0, stars: 0, alive: true, dist: 0, nextAt: 260, obstacles: [], pickups: [], events: [], rnd: rng(seed), id: 0, last: null })

const lerp = (a: number, b: number, t: number) => a + (b - a) * Math.min(1, Math.max(0, t))
/** 0 at the start, 1 from score 45 */
export const level = (score: number) => Math.min(1, score / 45)
export const speed = (score: number) => lerp(185, 320, level(score))
const spacing = (score: number) => lerp(345, 300, level(score))
const gapSize = (score: number) => lerp(228, 162, level(score))
/** Which obstacles may appear from which score */
const TIERS: [Kind, number][] = [['gate', 0], ['balloon', 0], ['clock', 2], ['drone', 5], ['plane', 9], ['storm', 14]]

function spawn(w: World) {
  const pool = TIERS.filter(([k, from]) => w.score >= from && k !== w.last).map(([k]) => k), kind = pool[Math.floor(w.rnd() * pool.length)], l = level(w.score), r = w.rnd
  const o: Obstacle = { id: ++w.id, kind, x: w.width + 90, y: 0, base: H / 2, amp: 0, freq: 0, phase: r() * 6.28, gap: 0, vx: 0, w: 48, passed: false, t: 0 }
  let sy = H / 2
  if (kind === 'gate') { o.gap = gapSize(w.score); o.base = lerp(170, H - 170, r()); o.amp = w.score > 12 ? 34 * l : 0; o.freq = 1.1; o.w = 26; sy = o.base }
  if (kind === 'balloon') { o.base = lerp(200, H - 230, r()); o.amp = 24 + 36 * l; o.freq = 0.9; o.w = 46 }
  if (kind === 'clock') { o.base = lerp(190, H - 190, r()); o.amp = 40 + 50 * l; o.freq = 1.5; o.w = 48 }
  if (kind === 'drone') { o.base = lerp(230, H - 230, r()); o.amp = 60 + 55 * l; o.freq = 1.7; o.w = 58 }
  if (kind === 'plane') { o.base = r() < 0.5 ? lerp(120, 220, r()) : lerp(H - 230, H - 130, r()); o.vx = -(70 + 50 * l); o.x += 70; o.w = 105 }
  if (kind === 'storm') { o.base = lerp(110, 160, r()); o.freq = 2.6; o.w = 70 }
  if (kind !== 'gate') sy = kind === 'storm' ? H * 0.72 : o.base > H / 2 ? o.base - 165 : o.base + 165
  o.y = o.base; w.obstacles.push(o); w.last = kind
  const n = 1 + Math.floor(r() * 3), big = r() < 0.12
  for (let i = 0; i < (big ? 1 : n); i++) w.pickups.push({ x: o.x + (big ? 0 : (i - (n - 1) / 2) * 44), y: Math.min(H - 70, Math.max(70, sy)), big, taken: false, t: r() * 6 })
}
/** Storm clouds: lightning is on for 0.8 s of every 2.6 s, with a visible warning before it. */
export const stormPhase = (o: Obstacle) => { const p = (o.t + o.phase) % o.freq; return p < 0.8 ? 'strike' : p > o.freq - 0.5 ? 'warn' : 'calm' }
export function shapes(o: Obstacle): Shape[] {
  const { x, y } = o
  switch (o.kind) {
    case 'gate': return [{ b: [x - 13, -400, x + 13, y - o.gap / 2] }, { b: [x - 13, y + o.gap / 2, x + 13, H + 400] }, { c: [x, y - o.gap / 2 - 12, 22] }, { c: [x, y + o.gap / 2 + 12, 22] }]
    case 'balloon': return [{ c: [x, y - 12, 42] }, { b: [x - 15, y + 62, x + 15, y + 88] }]
    case 'clock': return [{ c: [x, y, 43] }, { c: [x - 27, y - 40, 14] }, { c: [x + 27, y - 40, 14] }]
    case 'drone': return [{ b: [x - 54, y - 26, x + 54, y - 8] }, { b: [x - 22, y - 8, x + 22, y + 32] }]
    case 'plane': return [{ b: [x - 92, y - 15, x + 84, y + 15] }, { b: [x + 60, y - 46, x + 86, y] }, { c: [x - 88, y + 1, 14] }]
    case 'storm': { const s: Shape[] = [{ c: [x - 36, y, 34] }, { c: [x + 4, y - 12, 44] }, { c: [x + 44, y, 32] }]; if (stormPhase(o) === 'strike') s.push({ b: [x - 9, y + 20, x + 13, y + 215] }); return s }
  }
}
export function hits(s: Shape, x: number, y: number, r: number) {
  if ('c' in s) return (s.c[0] - x) ** 2 + (s.c[1] - y) ** 2 < (s.c[2] + r) ** 2
  const nx = Math.max(s.b[0], Math.min(x, s.b[2])), ny = Math.max(s.b[1], Math.min(y, s.b[3])); return (nx - x) ** 2 + (ny - y) ** 2 < r * r
}
export function boost(w: World) { if (w.alive) { w.vy = BOOST; w.events.push({ type: 'boost' }) } }
export const playerX = (w: World) => Math.min(260, w.width * PLAYER.x)
export function step(w: World, dt = STEP) {
  if (!w.alive) return
  w.t += dt; w.vy = Math.min(MAX_FALL, w.vy + GRAVITY * dt); w.y += w.vy * dt
  const v = speed(w.score), px = playerX(w), R = PLAYER.r; w.dist += v * dt
  if (w.dist >= w.nextAt) { spawn(w); w.nextAt = w.dist + spacing(w.score) * (0.92 + w.rnd() * 0.22) }
  for (const o of w.obstacles) {
    o.t += dt; o.x -= (v - o.vx) * dt; if (o.amp) o.y = o.base + Math.sin(o.t * o.freq + o.phase) * o.amp
    if (!o.passed && o.x + o.w < px - R) { o.passed = true; w.score++; w.events.push({ type: 'pass' }) }
    if (w.alive && Math.abs(o.x - px) < 170 && shapes(o).some((s) => hits(s, px, w.y, R - 3))) { w.alive = false; w.events.push({ type: 'hit' }) }
  }
  for (const s of w.pickups) {
    s.t += dt; s.x -= v * dt
    if (!s.taken && w.alive && (s.x - px) ** 2 + (s.y - w.y) ** 2 < (R + (s.big ? 26 : 19)) ** 2) { s.taken = true; w.stars += s.big ? 5 : 1; w.events.push({ type: 'star', x: s.x, y: s.y, big: s.big }) }
  }
  if (w.alive && (w.y > H + R || w.y < -R * 1.6)) { w.alive = false; w.events.push({ type: 'out' }) }
  w.obstacles = w.obstacles.filter((o) => o.x > -220); w.pickups = w.pickups.filter((s) => !s.taken && s.x > -40)
}
/**
 * Autopilot with foresight: plays the demo on the homepage and proves in the tests that every stretch can be survived.
 * Every TICK it searches the coming 1.7 seconds of tap / no-tap choices and takes the first step of the best surviving line.
 */
const TICK = 0.09, DEPTH = 19
export function createPilot() {
  let wait = 0
  return (w: World, dt = STEP) => {
    wait -= dt; if (wait > 0 || !w.alive) return
    wait = TICK
    const px = playerX(w), v = speed(w.score), near = w.obstacles.filter((o) => o.x + 115 > px && o.x - px < (v + 130) * TICK * DEPTH + 120), sub = 3, h = TICK / sub, solid: Shape[][] = []
    for (let i = 1; i <= DEPTH * sub; i++) { const t = i * h; solid.push(near.flatMap((o) => { const x = o.x - (v - o.vx) * t; return Math.abs(x - px) < 175 ? shapes({ ...o, x, t: o.t + t, y: o.amp ? o.base + Math.sin((o.t + t) * o.freq + o.phase) * o.amp : o.base }) : [] })) }
    const star = w.pickups.find((s) => s.x > px + 20), goal = star && star.x - px < v * TICK * DEPTH ? star.y : H / 2
    let states: { y: number; vy: number; first: boolean; cost: number }[] = [{ y: w.y, vy: w.vy, first: false, cost: 0 }], best = states[0]
    for (let d = 0; d < DEPTH; d++) {
      const seen = new Map<number, (typeof states)[0]>()
      for (const s of states) for (const tap of [false, true]) {
        let y = s.y, vy = tap ? BOOST : s.vy, ok = true
        for (let i = 0; i < sub && ok; i++) { vy = Math.min(MAX_FALL, vy + GRAVITY * h); y += vy * h; ok = y > 30 && y < H - 30 && !solid[d * sub + i].some((q) => hits(q, px, y, PLAYER.r + 3)) }
        if (!ok) continue
        const n = { y, vy, first: d ? s.first : tap, cost: s.cost + Math.abs(y - goal) / 100 + (tap ? 0.25 : 0) }, k = Math.round(y / 7) * 100 + Math.round(vy / 70), o = seen.get(k)
        if (!o || n.cost < o.cost) seen.set(k, n)
      }
      if (!seen.size) break
      states = [...seen.values()]; best = states.reduce((a, b) => (b.cost < a.cost ? b : a))
    }
    if (best.first) boost(w)
  }
}
