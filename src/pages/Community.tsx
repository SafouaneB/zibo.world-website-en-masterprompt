import { useState } from 'react'
import { findings } from '../content/findings'
import { site } from '../content/site'
import { share } from '../util'
import { shareUrl, Socials } from '../ui/bits'
import { Transmit } from '../ui/Transmit'
export default function Community() {
  const [said, set] = useState('')
  const send = async (t: string, no: string) => { const r = await share(`Research finding ${no}: ${t} — ZIBO, intergalactic researcher`, shareUrl()); set(r === 'copied' ? no : '') }
  return <><section className="band paper page"><div className="duo"><div><h1>What strange human behavior should I investigate next?</h1><p className="lead">Every Earth Log starts with someone noticing something odd. Be that someone.</p></div><Transmit /></div></section>
    <section className="band"><div className="head"><h2>Human Research Lab</h2><p>Satire, filed as science. Share the ones you recognize.</p></div><div className="finds">{findings.map((f) => <article key={f.no}><span>Finding {f.no}</span><h3>{f.text}</h3><p>{f.verdict}</p><button className="text" onClick={() => send(f.text, f.no)}>{said === f.no ? 'Copied' : 'Share this finding'}</button></article>)}</div></section>
    <section className="band orange"><div className="duo"><div><h2>Working with ZIBO</h2><p className="lead">For brands and studios that can take a joke about their own species.</p></div><div><ul className="biz"><li>Brand collaborations</li><li>Sponsorships</li><li>Creative partnerships</li><li>Animation opportunities</li><li>Licensing inquiries</li></ul><p>{site.businessEmail ? <a href={`mailto:${site.businessEmail}`}>{site.businessEmail}</a> : <>Send a message to <a href={site.social.instagram.url} target="_blank" rel="noopener">{site.social.instagram.handle}</a> on Instagram and start with the word “business”.</>}</p></div></div></section>
    <section className="band follow"><h2>New sightings appear on Instagram first</h2><Socials /></section></>
}
