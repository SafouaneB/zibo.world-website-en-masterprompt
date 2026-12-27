import { describe, expect, it } from 'vitest'
import { award, buy, equip, finishRun, fresh, parse } from './save'
describe('stored progress', () => {
  it('starts fresh on missing or broken data', () => { for (const r of [null, '', '{', '[]', 'null', '5']) expect(parse(r)).toEqual(fresh()) })
  it('repairs invalid values one by one', () => { const s = parse(JSON.stringify({ v: 1, stars: -5, best: 'x', runs: 3.7, owned: ['skin:shadow', 'skin:nope', 4], equipped: { skin: 'golden', hat: 'none' }, achievements: ['rookie', 'rookie', 'fake'], sound: 'yes' })); expect(s).toMatchObject({ stars: 0, best: 0, runs: 3, sound: false, achievements: ['rookie'] }); expect(s.owned).toContain('skin:shadow'); expect(s.owned).not.toContain('skin:nope'); expect(s.equipped.skin).toBe('classic') })
  it('survives a round trip', () => { const s = finishRun(fresh(), 12, 8).save; expect(parse(JSON.stringify(s))).toEqual(s) })
})
describe('shop', () => {
  it('refuses without enough stars', () => { expect(buy({ ...fresh(), stars: 99 }, 'skin', 'streetwear')).toEqual({ ok: false, error: 'stars' }) })
  it('charges, unlocks and equips; never sells twice', () => { const r = buy({ ...fresh(), stars: 100 }, 'skin', 'streetwear'); if (!r.ok) throw 0; expect(r.save.stars).toBe(0); expect(r.save.equipped.skin).toBe('streetwear'); expect(buy({ ...r.save, stars: 500 }, 'skin', 'streetwear')).toEqual({ ok: false, error: 'owned' }) })
  it('rejects unknown items', () => { expect(buy({ ...fresh(), stars: 9e5 }, 'skin', 'hacker')).toEqual({ ok: false, error: 'unknown' }) })
  it('equips only what is owned', () => { const s = fresh(); expect(equip(s, 'skin', 'golden')).toBe(s) })
})
describe('achievements', () => {
  it('pays each reward once', () => { const a = finishRun(fresh(), 10, 3); expect(a.result.unlocked.map((x) => x.id)).toEqual(['first-flight', 'rookie']); expect(a.save.stars).toBe(3 + 10 + 10 + 20); const b = finishRun(a.save, 10, 0); expect(b.result.unlocked).toEqual([]); expect(b.save.stars).toBe(a.save.stars); expect(award(b.save).unlocked).toEqual([]) })
  it('counts three bought skins, not the free one', () => { let s = { ...fresh(), stars: 5000 }; for (const k of ['streetwear', 'scientist', 'space']) { const r = buy(s, 'skin', k); if (!r.ok) throw 0; s = r.save; expect(s.achievements.includes('fashion')).toBe(k === 'space') } })
  it('golden unlocks legend', () => { const r = buy({ ...fresh(), stars: 1500 }, 'skin', 'golden'); if (!r.ok) throw 0; expect(r.unlocked.map((a) => a.id)).toContain('legend') })
})
