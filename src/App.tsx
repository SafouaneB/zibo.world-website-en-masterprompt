import { lazy, Suspense, useCallback, useEffect, useState } from 'react'
import { track } from './analytics'
import Community from './pages/Community'
import EarthLogs from './pages/EarthLogs'
import Home from './pages/Home'
import Meet from './pages/Meet'
import Play from './pages/Play'
import Wardrobe from './pages/Wardrobe'
import { routes, useRoute } from './router'
import { Notices } from './ui/bits'
import { Footer, Header } from './ui/Shell'
const Arcade = lazy(() => import('./game/Arcade'))
export default function App() {
  const r = useRoute(), [playing, set] = useState(false), play = useCallback(() => set(true), []), close = useCallback(() => set(false), [])
  useEffect(() => { document.title = routes[r].title; document.querySelector('meta[name=description]')?.setAttribute('content', routes[r].description); track('page_view', { page: r || 'home' }); scrollTo(0, 0) }, [r])
  return <><a className="skip" href="#main" onClick={(e) => { e.preventDefault(); document.getElementById('main')?.focus() }}>Skip to content</a><div inert={playing || undefined}><Header /><main id="main" tabIndex={-1} key={r}>{r === '' ? <Home play={play} playing={playing} /> : r === 'logs' ? <EarthLogs /> : r === 'play' ? <Play play={play} playing={playing} /> : r === 'wardrobe' ? <Wardrobe play={play} /> : r === 'zibo' ? <Meet /> : <Community />}</main><Footer /></div>
    {playing && <Suspense fallback={<div className="arcade wait">Warming up the jetpack…</div>}><Arcade onClose={close} /></Suspense>}<Notices /></>
}
