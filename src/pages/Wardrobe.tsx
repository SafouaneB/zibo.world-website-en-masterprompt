import { lazy, Suspense, useState } from 'react'
import { find, items, key, slots, type Item, type Slot } from '../content/cosmetics'
import { setSound, sfx } from '../game/audio'
import { track } from '../analytics'
import { buy, equip, type Loadout } from '../state/save'
import { canPersist, get, notify, set, useSave } from '../state/store'
import { Star } from '../ui/bits'
import { asset } from '../util'
const Stage = lazy(() => import('../three/Stage'))
export default function Wardrobe({ play }: { play: () => void }) {
  const s = useSave(), [slot, setSlot] = useState<Slot>('skin'), [tryOn, setTry] = useState<Item | null>(null), [st, setSt] = useState<'load' | 'ok' | 'fail'>('load')
  const shown: Loadout = tryOn ? { ...s.equipped, [tryOn.slot]: tryOn.id } : s.equipped, cur = tryOn ?? find(slot, s.equipped[slot])!, owned = s.owned.includes(key(cur)), worn = s.equipped[cur.slot] === cur.id, short = cur.price - s.stars
  const pick = (i: Item) => { if (get().sound) { setSound(true); sfx.tick() } if (s.owned.includes(key(i))) { set(equip(get(), i.slot, i.id)); setTry(null) } else setTry(i) }
  const purchase = () => { const r = buy(get(), cur.slot, cur.id); if (!r.ok) return; set(r.save); setTry(null); if (get().sound) { setSound(true); sfx.unlock() } notify(`${cur.name} unlocked`, 'He is already wearing it.'); r.unlocked.forEach((a, i) => setTimeout(() => notify(a.name, a.text, a.reward), 900 + i * 700)); if (cur.slot === 'skin') track('skin_unlock', { skin: cur.id }) }
  const fx = find('fx', shown.fx)?.colors
  return <section className="wardrobe"><div className="stage"><div className="disc" aria-hidden="true" />
    {fx && <div className="fx" aria-hidden="true">{Array.from({ length: 16 }, (_, i) => <i key={i} style={{ left: `${(i * 37) % 100}%`, background: fx[i % 3], animationDelay: `${-(i * 0.61) % 4}s`, width: 6 + (i % 4) * 3, height: 6 + (i % 4) * 3 }} />)}</div>}
    {st !== 'ok' && <img className="flat" src={asset(find('skin', shown.skin)!.art!)} alt={find('skin', shown.skin)!.name} />}
    {st !== 'fail' && typeof window !== 'undefined' && <Suspense fallback={null}><Stage loadout={shown} onReady={() => setSt('ok')} onError={() => setSt('fail')} /></Suspense>}
    <p className="tip">{st === 'ok' ? 'Drag to turn him around' : st === 'load' ? 'Loading the 3D model…' : 'Your browser cannot show the 3D model, so hats and accessories are not visible here.'}</p></div>
    <div className="closet"><div className="title"><h1>ZIBO’s Wardrobe</h1><span className="pill"><Star />{s.stars.toLocaleString('en')} Z-Stars</span></div>
      <div className="chips" role="group" aria-label="Kind of item">{slots.map((x) => <button key={x.id} aria-pressed={slot === x.id} onClick={() => { setSlot(x.id); setTry(null) }}>{x.label}</button>)}</div>
      <div className={`items ${slot}`}>{items.filter((i) => i.slot === slot).map((i) => { const own = s.owned.includes(key(i)), on = s.equipped[slot] === i.id; return <button key={i.id} className={`item ${i.rarity} ${own ? '' : 'locked'}`} aria-pressed={tryOn ? tryOn.id === i.id : on} onClick={() => pick(i)}>
        <span className="pic">{i.art ? <img src={asset(i.art)} alt="" loading="lazy" /> : i.colors ? <span className="dots">{i.colors.map((c) => <i key={c} style={{ background: c }} />)}</span> : <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true"><circle cx="12" cy="12" r="9" /><path d="M6 18L18 6" /></svg>}</span>{!own && <span className="lock"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2" /><path d="M8 11V8a4 4 0 018 0v3" /></svg></span>}<b>{i.name}</b><span className="state">{on ? 'Wearing' : own ? 'Owned' : <><Star s={15} />{i.price.toLocaleString('en')}</>}</span></button> })}</div>
      <div className={`buy ${tryOn ? 'trying' : ''}`} aria-live="polite"><div><h2>{cur.name}</h2><span className={`rar ${cur.rarity}`}>{cur.rarity}</span><p>{cur.text}</p></div>
        {owned ? <button className="btn" onClick={play}>{worn ? 'Fly in this outfit' : 'Play'}</button> : short > 0 ? <div className="need"><button className="btn" onClick={play}>Earn {short.toLocaleString('en')} more</button><button className="btn ghost" onClick={() => setTry(null)}>Take it off</button></div> : <div className="need"><button className="btn" onClick={purchase}><Star />Unlock for {cur.price.toLocaleString('en')}</button><button className="btn ghost" onClick={() => setTry(null)}>Take it off</button></div>}</div>
      <p className="small">{canPersist() ? 'Z-Stars are earned by playing and cannot be bought. Your wardrobe is saved in this browser only.' : 'Your browser blocks storage, so your progress disappears when you close this page.'}</p></div></section>
}
