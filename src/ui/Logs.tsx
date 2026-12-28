import { useState } from 'react'
import { isLive, logNo, type Episode } from '../content/episodes'
import { site } from '../content/site'
import { track } from '../analytics'
import { asset } from '../util'
export function LogCard({ e }: { e: Episode }) {
  const [play, set] = useState(false), [bad, setBad] = useState(false)
  const link = e.link ?? (e.posted && !e.video ? site.social.instagram.url : undefined)
  return <article className="log" style={{ background: e.color }}>
    {play && !bad ? <video src={asset(e.video!)} poster={e.poster && asset(e.poster)} controls autoPlay playsInline onError={() => setBad(true)} aria-label={`${logNo(e.no)}: ${e.title}`} />
      : <>{e.poster ? <img className="full" src={asset(e.poster)} alt={`Still from ${e.title}`} loading="lazy" /> : <img className="face" src={asset(`art/face-${e.face}.webp`)} alt="" loading="lazy" />}
        {e.video && !bad ? <button className="play" onClick={() => { set(true); track('episode_play', { episode: e.no }) }}><svg width="30" height="30" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 4l14 8-14 8z" /></svg><span className="sr">Play {e.title}</span></button> : link ? <a className="play" href={link} target="_blank" rel="noopener"><svg width="30" height="30" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 4l14 8-14 8z" /></svg><span className="sr">Watch {e.title}{e.link ? '' : ' on Instagram'}</span></a> : null}
        <div className="cap"><span className="no">{logNo(e.no)}{!isLive(e) ? <i>Coming soon</i> : !e.video && !e.link && <i>On Instagram</i>}</span><h3>{e.title}</h3><p>{bad ? 'This recording did not load. Refresh the page to try again.' : e.text}</p></div></>}
  </article>
}
