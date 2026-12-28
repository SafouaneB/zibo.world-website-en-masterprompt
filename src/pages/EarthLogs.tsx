import { useState } from 'react'
import { episodes, isLive, type Category } from '../content/episodes'
import { LogCard } from '../ui/Logs'
import { Socials } from '../ui/bits'
export default function EarthLogs() {
  const cats = [...new Set(episodes.map((e) => e.category))], [cat, set] = useState<Category | null>(null), list = episodes.filter((e) => !cat || e.category === cat).sort((a, b) => Number(isLive(b)) - Number(isLive(a)) || a.no - b.no)
  return <><section className="band page"><div className="head"><h1>Earth Logs</h1><p>Every recording ZIBO sends home. Some play right here, some are on Instagram, and the rest are still being decoded.</p></div>
    <div className="chips" role="group" aria-label="Filter by subject"><button aria-pressed={!cat} onClick={() => set(null)}>All</button>{cats.map((c) => <button key={c} aria-pressed={cat === c} onClick={() => set(c)}>{c}</button>)}</div>
    <div className="grid">{list.map((e) => <LogCard key={e.no} e={e} />)}</div></section><section className="band follow"><h2>New sightings appear on Instagram first</h2><Socials /></section></>
}
