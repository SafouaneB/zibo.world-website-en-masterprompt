import { episodes, isLive } from '../content/episodes'
import { items } from '../content/cosmetics'
import { Demo } from '../game/Demo'
import { go, Link } from '../router'
import { equip } from '../state/save'
import { get, set, useSave } from '../state/store'
import { LogCard } from '../ui/Logs'
import { Transmit } from '../ui/Transmit'
import { Socials, Star } from '../ui/bits'
import { asset } from '../util'
export default function Home({ play, playing }: { play: () => void; playing: boolean }) {
  const s = useSave(), logs = [...episodes].sort((a, b) => Number(isLive(b)) - Number(isLive(a)) || a.no - b.no).slice(0, 6)
  return <>
    <section className="hero"><div className="space" aria-hidden="true"><img className="earth" src={asset('art/earth.webp')} alt="" /></div>
      <picture><source media="(max-width: 820px) and (min-height: 481px)" srcSet={asset('art/hero-mobile.webp')} /><img className="ship" src={asset('art/hero.webp')} width={2200} height={1240} fetchPriority="high" alt="ZIBO, a mint-green alien in an explorer vest, stands in his spaceship with a microphone. Behind him, Earth fills the window. On his desk: a dumbbell, a water bottle and an alarm clock, all tagged as evidence." /></picture>
      <div className="say"><h1>Earth is weird.</h1><p>One alien. One planet. Eight billion questions.</p><div className="row"><button className="btn big" onClick={play}>Play ZIBO Jump</button><Link to="logs" className="btn big ghost">Watch Earth Logs</Link></div></div></section>
    <section className="band logs"><div className="head"><h2>Latest Earth Logs</h2><p>Short documentaries about a species that sets an alarm and then hates it.</p><Link to="logs" className="more">See the archive</Link></div><div className="reel" tabIndex={0} role="group" aria-label="Earth Logs, scroll sideways">{logs.map((e) => <LogCard key={e.no} e={e} />)}</div></section>
    <section className="arcadeband"><Demo paused={playing} /><div className="over"><h2>ZIBO Jump: Escape Earth</h2><p>He came to study humans. Now he has to get past everything they put in the sky.</p><div className="row"><button className="btn big" onClick={play}>Play now</button><Link to="play" className="btn big ghost">Gaming hub</Link></div>{s.best > 0 && <p className="best">Your best: {s.best}</p>}</div></section>
    <section className="band beige"><div className="head"><h2>One alien, six outfits</h2><p>Every star you catch in flight goes into his wardrobe. Whatever he wears, he wears in the game.</p></div>
      <div className="lineup">{items.filter((i) => i.slot === 'skin').map((i) => { const own = s.owned.includes(`skin:${i.id}`); return <button key={i.id} aria-label={`${i.name}, ${own ? 'unlocked' : `${i.price} Z-Stars`}. Open the wardrobe.`} onClick={() => { if (own) set(equip(get(), 'skin', i.id)); go('wardrobe') }}><img src={asset(i.art!)} alt="" loading="lazy" width={760} height={1100} /><b>{i.name.replace(' ZIBO', '')}</b><span>{own ? 'Unlocked' : <><Star s={15} />{i.price.toLocaleString('en')}</>}</span></button> })}</div></section>
    <section className="band green"><div className="meet"><img src={asset('art/face-suspicious.webp')} width={560} height={560} alt="ZIBO, looking at you with one eyebrow raised" loading="lazy" /><div><h2>He has questions about you</h2><p className="lead">ZIBO was sent from planet Z-47 to find out whether humanity is an advanced civilization or simply a very confusing species. The report was due some time ago.</p><Link to="zibo" className="btn dark">Read his file</Link></div></div></section>
    <section className="band paper"><div className="duo"><div><h2>What strange human behavior should I investigate next?</h2><p className="lead">You live among them. You have seen things. Report one habit that makes no sense, and it may become an Earth Log.</p></div><Transmit /></div></section>
    <section className="band follow"><h2>New sightings appear on Instagram first</h2><Socials /></section>
  </>
}
