import { describe, expect, it } from 'vitest'
import { boost, createWorld, H, createPilot, hits, playerX, shapes, speed, step, STEP, type Kind, type Obstacle } from './engine'
const run = (seed: number, secs: number, width = 800, dt = STEP) => { const w = createWorld(width, seed), pilot = createPilot(); for (let t = 0; t < secs && w.alive; t += dt) { pilot(w, dt); step(w, dt); w.events.length = 0 } return w }
const ob = (kind: Kind, o: Partial<Obstacle> = {}): Obstacle => ({ id: 1, kind, x: 0, y: 300, base: 300, amp: 0, freq: 2.6, phase: 0, gap: 200, vx: 0, w: 40, passed: false, t: 0, ...o })
describe('physics', () => {
  it('falls without input and ends the run below the screen', () => { const w = createWorld(800, 1); for (let i = 0; i < 1000 && w.alive; i++) step(w); expect(w.alive).toBe(false); expect(w.y).toBeGreaterThan(H) })
  it('ends the run above the screen', () => { const w = createWorld(800, 1); for (let i = 0; i < 400 && w.alive; i++) { boost(w); step(w) } expect(w.alive).toBe(false); expect(w.y).toBeLessThan(0) })
  it('boost is ignored after the run', () => { const w = createWorld(800, 1); w.alive = false; w.vy = 5; boost(w); expect(w.vy).toBe(5) })
  it('gets faster with the score, up to a ceiling', () => { expect(speed(20)).toBeGreaterThan(speed(0)); expect(speed(400)).toBe(speed(45)) })
})
describe('collision', () => {
  it('gate: free in the gap, solid outside', () => { const s = shapes(ob('gate')); expect(s.some((x) => hits(x, 0, 300, 25))).toBe(false); expect(s.some((x) => hits(x, 0, 180, 25))).toBe(true); expect(s.some((x) => hits(x, 0, 430, 25))).toBe(true) })
  it('storm: only dangerous below the cloud while striking', () => { expect(shapes(ob('storm', { t: 0.1 })).some((x) => hits(x, 0, 450, 20))).toBe(true); expect(shapes(ob('storm', { t: 1.4 })).some((x) => hits(x, 0, 450, 20))).toBe(false) })
  it('a hit stops the run', () => { const w = createWorld(800, 1); w.obstacles.push(ob('clock', { x: playerX(w), base: w.y, y: w.y })); step(w); expect(w.alive).toBe(false); expect(w.events.some((e) => e.type === 'hit')).toBe(true) })
})
describe('scoring', () => {
  it('counts every obstacle once', () => { const w = createWorld(800, 1); w.obstacles.push(ob('clock', { x: playerX(w) - 90, base: 20, y: 20 })); for (let i = 0; i < 20; i++) step(w); expect(w.score).toBe(1) })
  it('collects a star once', () => { const w = createWorld(800, 1); w.pickups.push({ x: playerX(w), y: w.y, big: false, taken: false, t: 0 }); step(w); step(w); expect(w.stars).toBe(1); expect(w.pickups.length).toBe(0) })
})
it('is playable: a simple pilot gets far on phone and desktop widths', () => {
  const all = [360, 800, 1100].flatMap((width) => Array.from({ length: 4 }, (_, i) => run(i + 1, 60, width).score)).sort((a, b) => a - b)
  console.log('pilot scores: min', all[0], 'median', all[6], 'max', all[11]); expect(all[6]).toBeGreaterThan(30)
}, 60000)
