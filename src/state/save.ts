/** Player progress: pure functions only, so the economy can be tested without a browser. */
import { achievements, type Achievement } from '../content/achievements'
import { byKey, find, items, key, type Slot } from '../content/cosmetics'

export const VERSION = 1
export type Loadout = Record<Slot, string>
export interface Save { v: number; stars: number; collected: number; best: number; runs: number; owned: string[]; equipped: Loadout; achievements: string[]; sound: boolean }
const free = () => items.filter((i) => i.price === 0).map(key)
export const fresh = (): Save => ({ v: VERSION, stars: 0, collected: 0, best: 0, runs: 0, owned: free(), equipped: { skin: 'classic', hat: 'none', mic: 'classic', acc: 'none', fx: 'none' }, achievements: [], sound: false })

const int = (x: unknown) => (typeof x === 'number' && Number.isFinite(x) ? Math.min(1e7, Math.max(0, Math.floor(x))) : 0)
const list = (x: unknown) => (Array.isArray(x) ? x.filter((k): k is string => typeof k === 'string') : [])
/** Turns whatever was stored into a valid save. Unknown or broken values fall back one by one, never all at once. */
export function parse(raw: string | null): Save {
  const s = fresh(); if (!raw) return s
  let d: Record<string, unknown>
  try { d = JSON.parse(raw) } catch { return s }
  if (!d || typeof d !== 'object' || Array.isArray(d)) return s
  // Future versions: migrate d here, based on d.v, before reading it.
  s.stars = int(d.stars); s.collected = int(d.collected); s.best = int(d.best); s.runs = int(d.runs); s.sound = d.sound === true
  s.owned = [...new Set([...s.owned, ...list(d.owned).filter((k) => byKey.has(k))])]
  s.achievements = [...new Set(list(d.achievements).filter((id) => achievements.some((a) => a.id === id)))]
  const e = (d.equipped ?? {}) as Record<string, unknown>
  for (const slot of Object.keys(s.equipped) as Slot[]) if (typeof e[slot] === 'string' && s.owned.includes(`${slot}:${e[slot]}`)) s.equipped[slot] = e[slot] as string
  return s
}
/** Grants every newly reached achievement exactly once, with its reward. */
export function award(s: Save): { save: Save; unlocked: Achievement[] } {
  const unlocked = achievements.filter((a) => !s.achievements.includes(a.id) && a.done(s))
  if (!unlocked.length) return { save: s, unlocked }
  return { save: { ...s, stars: s.stars + unlocked.reduce((n, a) => n + a.reward, 0), achievements: [...s.achievements, ...unlocked.map((a) => a.id)] }, unlocked }
}
export type BuyError = 'unknown' | 'owned' | 'stars'
export function buy(s: Save, slot: Slot, id: string): { ok: true; save: Save; unlocked: Achievement[] } | { ok: false; error: BuyError } {
  const i = find(slot, id); if (!i) return { ok: false, error: 'unknown' }
  if (s.owned.includes(key(i))) return { ok: false, error: 'owned' }
  if (s.stars < i.price) return { ok: false, error: 'stars' }
  const r = award({ ...s, stars: s.stars - i.price, owned: [...s.owned, key(i)], equipped: { ...s.equipped, [slot]: id } })
  return { ok: true, ...r }
}
export const equip = (s: Save, slot: Slot, id: string): Save => (s.owned.includes(`${slot}:${id}`) ? { ...s, equipped: { ...s.equipped, [slot]: id } } : s)
export const RECORD_BONUS = 10
export interface RunResult { score: number; stars: number; newBest: boolean; bonus: number; unlocked: Achievement[] }
/** A new record pays a bonus from score 5 up, so the very first tap is not a record. */
export function finishRun(s: Save, score: number, stars: number): { save: Save; result: RunResult } {
  score = int(score); stars = int(stars); const newBest = score > s.best, bonus = newBest && score >= 5 ? RECORD_BONUS : 0
  const r = award({ ...s, runs: s.runs + 1, best: Math.max(s.best, score), collected: s.collected + stars, stars: s.stars + stars + bonus })
  return { save: r.save, result: { score, stars, newBest, bonus, unlocked: r.unlocked } }
}
