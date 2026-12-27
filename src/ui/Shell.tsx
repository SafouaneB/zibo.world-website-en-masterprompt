import { useEffect, useRef, useState, type ReactNode } from 'react'
import { site, socials } from '../content/site'
import { Link, routes, useRoute, type Route } from '../router'
import { reset } from '../state/store'
import { Balance, Mark } from './bits'
const nav = Object.entries(routes) as [Route, (typeof routes)[Route]][]
export function Header() {
  const r = useRoute(), [open, set] = useState(false), [down, setDown] = useState(false), btn = useRef<HTMLButtonElement>(null)
  useEffect(() => { set(false) }, [r])
  useEffect(() => { const f = () => setDown(scrollY > 60); f(); addEventListener('scroll', f, { passive: true }); return () => removeEventListener('scroll', f) }, [])
  useEffect(() => { if (!open) return; const k = (e: KeyboardEvent) => { if (e.key === 'Escape') { set(false); btn.current?.focus() } }; addEventListener('keydown', k); return () => removeEventListener('keydown', k) }, [open])
  return <header className={r || down ? 'top solid' : 'top'}><Link to="" className="brand" aria-label="ZIBO.World home"><Mark /><span>ZIBO<i>.World</i></span></Link>
    <nav id="nav" className={open ? 'open' : ''} aria-label="Main">{nav.map(([k, v]) => <Link key={k} to={k} aria-current={r === k ? 'page' : undefined} onClick={() => set(false)}>{v.nav}</Link>)}</nav>
    <Link to="wardrobe" className="bal"><Balance /></Link>
    <button ref={btn} className="burger" aria-expanded={open} aria-controls="nav" onClick={() => set(!open)}><span className="sr">{open ? 'Close menu' : 'Open menu'}</span><svg width="24" height="24" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.600" strokeLinecap="round">{open ? <path d="M5 5l14 14M19 5L5 19" /> : <path d="M3 7h18M3 13h18M3 19h11" />}</svg></button></header>
}
export function Dialog({ open, onClose, label, children, className }: { open: boolean; onClose: () => void; label: string; children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => { const d = ref.current; if (!d) return; if (open && !d.open) d.showModal(); if (!open && d.open) d.close() }, [open])
  return <dialog ref={ref} className={className} aria-label={label} onClose={onClose} onClick={(e) => { if (e.target === ref.current) onClose() }}>{open && children}</dialog>
}
export function Footer() {
  const [ask, set] = useState(false)
  return <footer><div className="foot"><div><Link to="" className="brand"><Mark s={44} /><span>ZIBO<i>.World</i></span></Link><p>{site.tagline}</p></div>
    <nav aria-label="Footer">{nav.map(([k, v]) => <Link key={k} to={k}>{v.nav}</Link>)}</nav>
    <div className="links">{socials.map((s) => <a key={s.label} href={s.url} target="_blank" rel="noopener">{s.label} {s.handle}</a>)}<button className="text" onClick={() => set(true)}>Reset my progress</button></div></div>
    <p className="small">Your progress is saved in this browser only. It does not move to your other devices, and clearing your browser data removes it. This site sets no tracking cookies.</p>
    <Dialog open={ask} onClose={() => set(false)} label="Reset progress"><h2>Erase the research?</h2><p>This deletes your Z-Stars, highscore, achievements and unlocked items in this browser. It cannot be undone.</p><div className="row"><button className="btn danger" onClick={() => { reset(); set(false) }}>Erase everything</button><button className="btn ghost" onClick={() => set(false)}>Keep my progress</button></div></Dialog></footer>
}
