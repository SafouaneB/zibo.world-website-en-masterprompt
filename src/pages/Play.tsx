import { achievements } from '../content/achievements'
import { find } from '../content/cosmetics'
import { environments } from '../content/environments'
import { Demo } from '../game/Demo'
import { Link } from '../router'
import { useSave } from '../state/store'
import { Star } from '../ui/bits'
import { asset } from '../util'
export default function Play({ play, playing }: { play: () => void; playing: boolean }) {
  const s = useSave(), skin = find('skin', s.equipped.skin)!
  return <><section className="arcadeband hub"><Demo paused={playing} /><div className="over"><h1>ZIBO Jump: Escape Earth</h1><p>One button, one jetpack, one very cluttered atmosphere.</p><div className="row"><button className="btn big" onClick={play}>Play</button></div></div></section>
    <section className="band stats"><div className="tiles"><div><span>Personal best</span><b>{s.best}</b></div><div><span>Z-Stars</span><b><Star s={34} />{s.stars.toLocaleString('en')}</b></div><div><span>Runs flown</span><b>{s.runs}</b></div><Link to="wardrobe" className="worn"><span>Now flying<b>{skin.name}</b><u>Change outfit</u></span><img src={asset(skin.art!)} alt="" /></Link></div></section>
    <section className="band paper"><div className="head"><h2>How to stay in the air</h2></div><div className="how"><p><b>Tap for a burst</b>Tap the screen, click, or press Space. Gravity does the rest, and it is very committed.</p><p><b>Pass things</b>Every obstacle you clear is one point. They get faster and stranger as you climb.</p><p><b>Catch Z-Stars</b>Small stars are worth 1, the rare big one 5. A new record from 5 points up pays 10 extra.</p><p><b>Other keys</b>P pauses, R restarts, Escape leaves. Sound is off until you switch it on.</p></div></section>
    <section className="band"><div className="head"><h2>Research milestones</h2><p>Each one pays out once.</p></div><ul className="miles">{achievements.map((a) => { const ok = s.achievements.includes(a.id), p = a.progress?.(s); return <li key={a.id} className={ok ? 'ok' : ''}><div><b>{a.name}</b><span>{a.text}</span></div><em>{ok ? 'Done' : <><Star s={16} />{a.reward}</>}</em>{p && !ok && <progress max={p[1]} value={Math.min(p[0], p[1])} aria-label={`${a.name}: ${p[0]} of ${p[1]}`} />}</li> })}</ul></section>
    <section className="band sky"><div className="head"><h2>Where the escape goes next</h2></div><div className="envs">{environments.map((e) => <div key={e.id} className={`env ${e.id}`}><b>{e.name}</b><span>{e.text}</span><i>{e.ready ? 'Open now' : 'In preparation'}</i></div>)}</div></section></>
}
