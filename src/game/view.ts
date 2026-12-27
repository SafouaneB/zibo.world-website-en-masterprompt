/** Canvas renderer and loop for ZIBO Jump. The rules live in engine.ts. */
import { environments, type Environment } from '../content/environments'
import { asset, reduced } from '../util'
import { boost, createPilot, createWorld, H, playerX, speed, step, STEP, stormPhase, type GameEvent, type Obstacle, type World } from './engine'
type C = CanvasRenderingContext2D
type Mode = 'ready' | 'run' | 'paused' | 'dead' | 'demo'
interface P { x: number; y: number; vx: number; vy: number; r: number; life: number; max: number; color: string; grow: number }
const TAU = Math.PI * 2, mix = (a: string, b: string, t: number) => { const n = (s: string, i: number) => parseInt(s.slice(i, i + 2), 16); return `rgb(${[1, 3, 5].map((i) => Math.round(n(a, i) + (n(b, i) - n(a, i)) * t)).join()})` }
const FLAME = ['#fff3c4', '#ffc15a', '#f47c20']
let earth: HTMLImageElement | null = null
export class GameView {
  world: World; mode: Mode = 'ready'; sprite: CanvasImageSource | null = null; trail: string[] | null = null
  private c: C; private raf = 0; private last = 0; private acc = 0; private ps: P[] = []; private pilot = createPilot(); private env: Environment = environments[0]; private shake = 0; private flash = 0; private burn = 0; private t = 0; private deadFor = 0; private smooth = 0; private still = reduced(); private ro: ResizeObserver; private w = 800; private k = 1; private stars: [number, number, number][]; active = true
  constructor(private canvas: HTMLCanvasElement, private on: (e: GameEvent, w: World) => void = () => {}) {
    this.c = canvas.getContext('2d')!; this.world = createWorld(800); this.stars = Array.from({ length: 90 }, () => [Math.random(), Math.random(), Math.random()])
    if (!earth) { earth = new Image(); earth.src = asset('art/earth.webp') }
    this.ro = new ResizeObserver(() => this.size()); this.ro.observe(canvas); this.size(); this.raf = requestAnimationFrame(this.frame)
  }
  private size() { const { clientWidth: w, clientHeight: h } = this.canvas; if (!w || !h) return; const d = Math.min(2, devicePixelRatio || 1); this.canvas.width = Math.round(w * d); this.canvas.height = Math.round(h * d); this.k = (h * d) / H; this.w = Math.max(330, w / h * H); if (w / h * H < 330) this.k = (w * d) / 330; this.world.width = this.w; if ((this.still && this.mode === 'demo') || this.mode === 'paused') this.draw() }
  start(mode: 'ready' | 'run' | 'demo') { this.world = createWorld(this.w); this.mode = mode; this.ps = []; this.acc = 0; this.shake = this.flash = 0; this.smooth = 0; this.pilot = createPilot(); if (mode === 'demo') for (let i = 0; i < 480; i++) { this.pilot(this.world); step(this.world) } this.world.events = [] }
  tap() { if (this.mode === 'run') boost(this.world) }
  pause(v: boolean) { if (v && this.mode === 'run') this.mode = 'paused'; else if (!v && this.mode === 'paused') { this.mode = 'run'; this.acc = 0 } }
  destroy() { cancelAnimationFrame(this.raf); this.ro.disconnect() }
  private frame = (now: number) => {
    this.raf = requestAnimationFrame(this.frame); const dt = Math.min(0.1, (now - this.last) / 1000 || 0); this.last = now
    if (!this.active) return
    if (this.still && this.mode === 'demo') { this.t += dt; if (this.t > 1.5) return; this.draw(); return }
    if (this.mode === 'paused') return
    this.update(dt); this.draw()
  }
  private update(dt: number) {
    const w = this.world; this.t += dt; this.shake = Math.max(0, this.shake - dt * 3); this.flash = Math.max(0, this.flash - dt * 4); this.burn = Math.max(0, this.burn - dt)
    if (this.mode === 'run' || this.mode === 'demo') {
      this.acc += dt; while (this.acc >= STEP) { if (this.mode === 'demo') this.pilot(w); step(w); this.acc -= STEP }
      for (const e of w.events.splice(0)) this.event(e)
      if (this.mode === 'demo' && !w.alive) { this.deadFor += dt; if (this.deadFor > 1.2) { this.deadFor = 0; this.start('demo') } }
    } else if (this.mode === 'ready') { w.y = H * 0.44 + Math.sin(this.t * 2.4) * 14; w.vy = Math.cos(this.t * 2.4) * -60; this.burn = 0.1 }
    if (!w.alive && w.y < H + 200) { w.vy = Math.min(900, w.vy + 1500 * dt); w.y += w.vy * dt }
    this.smooth += (w.score - this.smooth) * Math.min(1, dt * 0.8)
    if (w.alive && (this.burn > 0 || this.trail)) { const x = playerX(w) - 26, y = w.y + 16, hot = this.burn > 0, col = hot && !this.trail ? FLAME : (this.trail ?? FLAME); if (hot || Math.random() < dt * 40) this.emit(x, y, hot ? 2 : 1, col, 130, 2.1, 0.55, 150) }
    const v = this.mode === 'paused' || !w.alive ? 40 : speed(w.score); for (const p of this.ps) { p.life -= dt; p.x += (p.vx - v * 0.5) * dt; p.y += p.vy * dt; p.r += p.grow * dt } this.ps = this.ps.filter((p) => p.life > 0 && p.r > 0)
  }
  private emit(x: number, y: number, n: number, cols: string[], s: number, dir: number | null, life: number, down = 0) { for (let i = 0; i < n && this.ps.length < 260; i++) { const a = dir === null ? Math.random() * TAU : dir + (Math.random() - 0.5) * 0.7, v = s * (0.4 + Math.random() * 0.8), l = life * (0.5 + Math.random() * 0.7); this.ps.push({ x: x + (Math.random() - 0.5) * 8, y: y + (Math.random() - 0.5) * 8, vx: Math.cos(a) * v, vy: Math.sin(a) * v + down * 0.3, r: 3 + Math.random() * 5, life: l, max: l, color: cols[Math.floor(Math.random() * cols.length)], grow: -7 }) } }
  private event(e: GameEvent) {
    const w = this.world, x = playerX(w)
    if (e.type === 'boost') this.burn = 0.17
    if (e.type === 'star') this.emit(e.x, e.y, e.big ? 22 : 9, ['#ffe9a0', '#ffffff', '#f7c948'], 190, null, 0.6)
    if (e.type === 'hit') { this.emit(x, w.y, 34, ['#f47c20', '#ffc15a', '#f5f7fa', '#a3cd94'], 330, null, 0.9); this.shake = this.still ? 0 : 1; this.flash = this.still ? 0 : 1; w.vy = -320 }
    if ((e.type === 'hit' || e.type === 'out') && this.mode === 'run') this.mode = 'dead'
    this.on(e, w)
  }
  // ---------- drawing ----------
  private draw() {
    const { c, w: W, world: w } = this, a = Math.min(1, this.smooth / 50), E = this.env; c.setTransform(this.k, 0, 0, this.k, 0, 0); const vh = this.canvas.height / this.k
    const g = c.createLinearGradient(0, 0, 0, vh);[0, 0.55, 1].forEach((p, i) => g.addColorStop(p, mix(E.from[i], E.to[i], a))); c.fillStyle = g; c.fillRect(0, 0, W, vh)
    if (vh > H) c.translate(0, (vh - H) / 2)
    if (this.shake) c.translate(Math.sin(this.t * 80) * 9 * this.shake, Math.cos(this.t * 67) * 7 * this.shake)
    const d = w.dist
    for (const [x, y, s] of this.stars) { const sx = (((x * (W + 40) - d * 0.03 * (0.4 + s)) % (W + 40)) + W + 40) % (W + 40) - 20; c.globalAlpha = (0.25 + 0.6 * a) * (1 - y * 0.7) * (0.6 + 0.4 * Math.sin(this.t * (1 + s * 2) + s * 9)); c.fillStyle = '#fff'; c.beginPath(); c.arc(sx, y * H * 0.95, 0.7 + s * 1.3, 0, TAU); c.fill() } c.globalAlpha = 1
    if (earth?.complete && earth.naturalWidth) { const s = 1500 - 700 * a, top = H - 135 + 30 * a; c.save(); c.translate(W * 0.55, top + s / 2); c.rotate(-d * 0.00006); c.globalAlpha = 0.9; c.drawImage(earth, -s / 2, -s / 2, s, s); c.restore(); c.globalAlpha = 1 }
    for (let i = 0; i < 7; i++) { const z = 0.12 + (i % 3) * 0.09, span = W + 420, x = (((i * 237 + 90 - d * z) % span) + span) % span - 210, y = 90 + ((i * 173) % 400); this.cloud(x, y, 0.7 + (i % 3) * 0.35, `rgba(255,255,255,${(0.10 + (i % 3) * 0.05) * (1 - a * 0.8)})`) }
    for (const o of w.obstacles) { c.save(); c.translate(o.x, o.y); this[o.kind](o); c.restore() }
    for (const s of w.pickups) this.star(s.x, s.y + Math.sin(s.t * 3) * 4, s.big ? 21 : 13, s.t)
    for (const p of this.ps) { c.globalAlpha = Math.min(1, (p.life / p.max) * 1.4); c.fillStyle = p.color; c.beginPath(); c.arc(p.x, p.y, p.r, 0, TAU); c.fill() } c.globalAlpha = 1
    this.zibo(playerX(w), w.y, w.vy)
    if (this.flash) { c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = `rgba(255,255,255,${this.flash * 0.5})`; c.fillRect(0, 0, this.canvas.width, this.canvas.height) }
  }
  private zibo(x: number, y: number, vy: number) {
    const c = this.c, dead = !this.world.alive; c.save(); c.translate(x, y); c.rotate(dead ? this.t * 5 : Math.max(-0.35, Math.min(0.6, vy / 900)))
    if (this.burn > 0 && !dead) { const l = 34 + Math.random() * 14; for (const [q, w, col] of [[1, 9, '#f47c20'], [0.72, 6, '#ffc15a'], [0.42, 3.5, '#fff6d8']] as const) { c.fillStyle = col; c.beginPath(); c.moveTo(-21, 6); c.quadraticCurveTo(-30 - w, 18 + l * q * 0.5, -24 - l * q * 0.55, 14 + l * q); c.quadraticCurveTo(-14 + w * 0.3, 20 + l * q * 0.4, -9, 12); c.fill() } }
    const S = 168; if (this.sprite) c.drawImage(this.sprite, -S * 0.575, -S * 0.5, S, S); else { c.fillStyle = '#74bd7f'; c.beginPath(); c.arc(0, 0, 26, 0, TAU); c.fill() } c.restore()
  }
  private cloud(x: number, y: number, s: number, col: string) { const c = this.c; c.fillStyle = col; c.beginPath(); for (const [dx, dy, r] of [[-62, 8, 24], [-28, -8, 34], [16, -16, 42], [58, 2, 28], [0, 14, 34]]) { c.moveTo(x + (dx + r) * s, y + dy * s); c.arc(x + dx * s, y + dy * s, r * s, 0, TAU) } c.fill() }
  private star(x: number, y: number, r: number, t: number) {
    const c = this.c; c.save(); c.translate(x, y); const q = this.still ? 1 : Math.abs(Math.cos(t * 2.2)) * 0.75 + 0.25; c.fillStyle = 'rgba(255,226,140,.22)'; c.beginPath(); c.arc(0, 0, r * 1.75, 0, TAU); c.fill(); c.scale(q, 1); this.path5(r); c.fillStyle = '#f7c948'; c.fill(); c.lineWidth = r * 0.16; c.strokeStyle = '#fff0b8'; c.lineJoin = 'round'; c.stroke(); c.restore()
  }
  private path5(r: number) { const c = this.c; c.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + (i * Math.PI) / 5, q = i % 2 ? r * 0.5 : r; c.lineTo(Math.cos(a) * q, Math.sin(a) * q) } c.closePath() }
  private rr(x: number, y: number, w: number, h: number, r: number, fill: string | CanvasGradient) { const c = this.c; c.beginPath(); c.roundRect(x, y, w, h, r); c.fillStyle = fill; c.fill() }
  private gr(x0: number, y0: number, x1: number, y1: number, a: string, b: string) { const g = this.c.createLinearGradient(x0, y0, x1, y1); g.addColorStop(0, a); g.addColorStop(1, b); return g }
  /** Two beacons holding an energy fence; the opening between them is the way through. */
  gate(o: Obstacle) {
    const c = this.c, h = o.gap / 2; for (const s of [-1, 1]) {
      c.save(); c.translate(0, s * (h + 12)); c.scale(1, s); const j = this.still ? 0 : Math.sin(this.t * 30 + o.id) * 1.5
      c.fillStyle = 'rgba(244,124,32,.20)'; c.fillRect(-16, 14, 32, H); c.fillStyle = '#f47c20'; c.fillRect(-7 + j * 0.4, 14, 14, H); c.fillStyle = '#ffe2c0'; c.fillRect(-2.5 + j, 14, 5, H)
      for (let y = 60; y < H; y += 74) { this.rr(-19, y, 38, 13, 5, '#22405f'); this.rr(-19, y, 38, 5, 3, '#3d6288') }
      c.beginPath(); c.arc(0, 0, 22, 0, TAU); c.fillStyle = this.gr(-20, -20, 20, 20, '#f5f7fa', '#8fa3b8'); c.fill(); c.beginPath(); c.arc(0, 0, 11, 0, TAU); c.fillStyle = '#17304f'; c.fill(); c.beginPath(); c.arc(0, 0, 6, 0, TAU); c.fillStyle = Math.sin(this.t * 6 + o.id) > 0 || this.still ? '#a3cd94' : '#4f7f55'; c.fill(); this.rr(-30, -5, 11, 10, 3, '#c1a17d'); this.rr(19, -5, 11, 10, 3, '#c1a17d'); c.restore()
    }
  }
  balloon() {
    const c = this.c; c.strokeStyle = 'rgba(255,255,255,.75)'; c.lineWidth = 1.5; c.beginPath(); c.moveTo(-13, 24); c.lineTo(-9, 62); c.moveTo(13, 24); c.lineTo(9, 62); c.stroke()
    c.beginPath(); c.moveTo(-9, 34); c.bezierCurveTo(-60, 8, -52, -58, 0, -58); c.bezierCurveTo(52, -58, 60, 8, 9, 34); c.closePath(); c.fillStyle = this.gr(-40, -50, 40, 30, '#ffffff', '#b9c8d8'); c.fill(); c.save(); c.clip(); c.fillStyle = '#e2563c'; c.fillRect(-60, -24, 120, 17); c.fillStyle = 'rgba(8,20,38,.13)'; c.beginPath(); c.ellipse(34, -6, 30, 60, 0.2, 0, TAU); c.fill(); c.restore(); this.rr(-6, 31, 12, 7, 2, '#c1a17d')
    this.rr(-15, 60, 30, 28, 5, '#c1a17d'); this.rr(-15, 60, 30, 9, 4, '#dcc3a4'); c.fillStyle = '#17304f'; c.fillRect(-9, 74, 18, 8); c.fillStyle = '#a3cd94'; c.fillRect(-6, 77, 9, 2)
  }
  clock(o: Obstacle) {
    const c = this.c, ring = Math.sin(o.t * 9) > 0.2 && !this.still ? Math.sin(this.t * 60) * 0.07 : 0; c.rotate(ring); c.strokeStyle = '#7d2018'; c.lineWidth = 7; c.lineCap = 'round'; c.beginPath(); c.moveTo(-24, 34); c.lineTo(-33, 50); c.moveTo(24, 34); c.lineTo(33, 50); c.stroke()
    for (const s of [-1, 1]) { c.save(); c.translate(s * 27, -41); c.rotate(s * 0.55); c.beginPath(); c.arc(0, 3, 16, Math.PI, 0); c.closePath(); c.fillStyle = this.gr(-14, -14, 14, 6, '#ffffff', '#8c99a8'); c.fill(); c.restore() } this.rr(-3, -60, 6, 16, 3, '#c9d2dc')
    c.beginPath(); c.arc(0, 0, 43, 0, TAU); c.fillStyle = this.gr(-30, -35, 30, 38, '#f0604a', '#a82a1d'); c.fill(); c.beginPath(); c.arc(0, 0, 33, 0, TAU); c.fillStyle = '#f7f3ea'; c.fill(); c.fillStyle = '#17304f'; for (let i = 0; i < 12; i++) { c.save(); c.rotate((i * TAU) / 12); c.fillRect(-1.2, -30, 2.4, i % 3 ? 4 : 7); c.restore() }
    c.strokeStyle = '#17304f'; c.lineWidth = 4; c.beginPath(); c.moveTo(0, 0); c.lineTo(-11, -13); c.moveTo(0, 0); c.lineTo(2, -23); c.stroke(); c.fillStyle = '#f47c20'; c.beginPath(); c.arc(0, 0, 4, 0, TAU); c.fill()
  }
  drone(o: Obstacle) {
    const c = this.c; c.rotate(Math.cos(o.t * o.freq + o.phase) * 0.10); this.rr(-54, -20, 108, 9, 4, '#33475c'); for (const s of [-1, 1]) { this.rr(s * 48 - 5, -27, 10, 16, 3, '#22303f'); c.fillStyle = 'rgba(255,255,255,.45)'; c.beginPath(); c.ellipse(s * 48, -28, this.still ? 26 : 26 * (0.45 + 0.55 * Math.abs(Math.sin(this.t * 40 + s))), 3.4, 0, 0, TAU); c.fill() }
    this.rr(-20, -26, 40, 20, 9, this.gr(0, -26, 0, -6, '#f5f7fa', '#9fb0c2')); c.fillStyle = '#e2563c'; c.beginPath(); c.arc(0, -16, 4, 0, TAU); c.fill(); this.rr(-22, -5, 44, 37, 3, this.gr(-20, 0, 20, 32, '#d5a56c', '#a5743f')); c.fillStyle = '#ecd2a6'; c.fillRect(-5, -5, 10, 37); c.fillStyle = '#17304f'; c.font = '700 8px Figtree, sans-serif'; c.textAlign = 'center'; c.fillText('FREE', -13, 26)
  }
  plane() {
    const c = this.c; c.fillStyle = '#7d92a8'; c.beginPath(); c.moveTo(-8, -6); c.lineTo(34, -36); c.lineTo(46, -36); c.lineTo(26, -4); c.fill(); c.fillStyle = '#e2563c'; c.beginPath(); c.moveTo(56, -8); c.lineTo(74, -46); c.lineTo(90, -46); c.lineTo(86, -4); c.fill()
    c.beginPath(); c.moveTo(-102, 3); c.bezierCurveTo(-98, -14, -78, -16, -56, -16); c.lineTo(70, -14); c.quadraticCurveTo(94, -10, 96, -4); c.quadraticCurveTo(70, 15, 40, 16); c.lineTo(-70, 16); c.bezierCurveTo(-92, 16, -102, 11, -102, 3); c.fillStyle = this.gr(0, -16, 0, 16, '#ffffff', '#b4c3d2'); c.fill(); c.fillStyle = '#17304f'; for (let x = -58; x < 58; x += 13) { c.beginPath(); c.roundRect(x, -7, 7, 8, 3); c.fill() } c.beginPath(); c.moveTo(-92, -6); c.lineTo(-76, -9); c.lineTo(-76, -1); c.lineTo(-96, -1); c.fill(); c.fillStyle = '#f47c20'; c.fillRect(-90, 6, 150, 3)
    c.fillStyle = '#93a7bb'; c.beginPath(); c.moveTo(-18, 6); c.lineTo(30, 38); c.lineTo(46, 38); c.lineTo(22, 5); c.fill(); this.rr(-6, 17, 26, 12, 6, '#5c7086')
  }
  storm(o: Obstacle) {
    const c = this.c, s = stormPhase(o); if (s === 'strike') { const j = () => (this.still ? 0 : (Math.random() - 0.5) * 16); for (const [w, col] of [[16, 'rgba(255,226,140,.25)'], [6, '#ffe28c'], [2.5, '#ffffff']] as const) { c.strokeStyle = col; c.lineWidth = w; c.lineJoin = 'round'; c.beginPath(); c.moveTo(0, 14); c.lineTo(10 + j(), 70); c.lineTo(-8 + j(), 112); c.lineTo(8 + j(), 165); c.lineTo(0, 215); c.stroke() } }
    this.cloud(4, 0, 0.92, '#2a3850'); this.cloud(0, -7, 0.84, s === 'calm' ? '#5a6d88' : s === 'warn' && Math.sin(this.t * 34) > 0 ? '#c9b26a' : '#71849f')
  }
}
