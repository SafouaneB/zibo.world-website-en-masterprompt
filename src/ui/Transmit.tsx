import { useEffect, useRef, useState } from 'react'
import { site } from '../content/site'
import { track } from '../analytics'
import { copy } from '../util'
type Hot = { snapshot: (f: () => unknown) => void; ready: (f: (d: { idea?: string } | undefined) => void) => void }
/** Sends to site.transmissionEndpoint. Without an endpoint nothing is sent, and the form says so and offers a copy instead. */
export function Transmit() {
  const live = Boolean(site.transmissionEndpoint), ig = site.social.instagram, [st, set] = useState<'idle' | 'busy' | 'ok' | 'fail' | 'copied' | 'nocopy'>('idle'), [err, setErr] = useState(''), [text, setText] = useState('')
  const draft = useRef(''); draft.current = text
  // On claude.ai a new version reloads the page: keep what the visitor was typing.
  useEffect(() => { const h = (window as { claude?: { hot?: Hot } }).claude?.hot; h?.snapshot?.(() => ({ idea: draft.current })); h?.ready?.((d) => { if (d?.idea) setText(d.idea) }) }, [])
  const submit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault(); const f = new FormData(e.currentTarget), idea = text.trim(); if (idea.length < 8) { setErr('ZIBO needs a little more detail: at least 8 characters.'); return } setErr('')
    if (!live) { set((await copy(`Transmission for ZIBO: ${idea}`)) ? 'copied' : 'nocopy'); return }
    if (f.get('website')) return
    set('busy'); try { const r = await fetch(site.transmissionEndpoint, { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify({ suggestion: idea, name: f.get('name') || undefined, email: f.get('email') || undefined }) }); if (!r.ok) throw 0; set('ok'); setText(''); track('transmission_sent') } catch { set('fail') }
  }
  if (st === 'ok') return <div className="form done" role="status"><h3>Transmission received.</h3><p>Further investigation is required.</p><button className="btn dark" onClick={() => set('idle')}>Send another</button></div>
  return <form className="form" onSubmit={submit} noValidate>
    <label htmlFor="idea">Research suggestion</label><textarea id="idea" rows={4} maxLength={500} value={text} onChange={(e) => { setText(e.target.value); if (st !== 'busy') set('idle') }} placeholder="Humans say “five more minutes” and then…" aria-invalid={!!err} aria-describedby="idea-e idea-h" />
    <p id="idea-e" className="err" role="alert">{err}</p>
    {live && <><div className="two"><div><label htmlFor="name">Name, optional</label><input id="name" name="name" autoComplete="name" maxLength={80} /></div><div><label htmlFor="email">Email, optional</label><input id="email" name="email" type="email" autoComplete="email" maxLength={160} /></div></div><input className="trap" name="website" tabIndex={-1} autoComplete="off" aria-hidden="true" /></>}
    <div className="row"><button className="btn" disabled={st === 'busy'}>{live ? (st === 'busy' ? 'Sending…' : 'Send transmission') : 'Copy transmission'}</button>{!live && <a className="btn line" href={ig.url} target="_blank" rel="noopener">Open {ig.handle}</a>}</div>
    <p id="idea-h" className="hint" role="status">{live ? (st === 'fail' ? 'The transmission did not arrive. Nothing was lost: try again in a moment.' : 'Used only to choose future episodes. Name and email are optional and never published or shared. Ask us and we delete them.')
      : st === 'copied' ? <b>Copied. Now paste it in a message to {ig.handle} on Instagram.</b> : st === 'nocopy' ? 'Your browser blocked copying. Select the text and copy it yourself.' : `The direct line to the ship is not connected yet, so this form sends nothing. Copy your idea and message it to ${ig.handle}.`}</p>
  </form>
}
