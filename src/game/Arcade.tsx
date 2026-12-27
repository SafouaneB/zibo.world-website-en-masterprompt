import { useCallback, useEffect, useRef, useState } from 'react'
import { find } from '../content/cosmetics'
import { go } from '../router'
import { finishRun, type RunResult } from '../state/save'
import { get, notify, set, useSave } from '../state/store'
import { track } from '../analytics'
import { share } from '../util'
import { shareUrl, Star } from '../ui/bits'
import { setSound, sfx } from './audio'
import { loadSprite } from './sprite'
import { GameView } from './view'
const Icon = ({ d }: { d: string }) => <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>
export default function Arcade({ onClose }: { onClose: () => void }) {
  const s = useSave(), canvas = useRef<HTMLCanvasElement>(null), view = useRef<GameView | null>(null), again = useRef<HTMLButtonElement>(null), box = useRef<HTMLDivElement>(null)
  const [phase, setPhase] = useState<'ready' | 'run' | 'paused' | 'dead'>('ready'), [score, setScore] = useState(0), [stars, setStars] = useState(0), [res, setRes] = useState<RunResult | null>(null), [note, setNote] = useState(''), ph = useRef(phase); ph.current = phase
  const diedAt = useRef(0)
  useEffect(() => {
    const v = new GameView(canvas.current!, (e, w) => {
      if (e.type === 'boost') sfx.boost()
      if (e.type === 'pass') { setScore(w.score); sfx.pass() }
      if (e.type === 'star') { setStars(w.stars); sfx.star(e.big) }
      if (e.type === 'hit' || e.type === 'out') {
        sfx.hit(); sfx.over(); const r = finishRun(get(), w.score, w.stars); set(r.save); setRes(r.result); setScore(w.score); setStars(w.stars); diedAt.current = performance.now(); setPhase('dead'); track('game_finish', { score: w.score })
        r.result.unlocked.forEach((a, i) => setTimeout(() => { notify(a.name, a.text, a.reward); sfx.unlock() }, 900 + i * 700))
      }
    }); view.current = v; v.start('ready'); setSound(get().sound)
    const e = get().equipped; v.trail = find('fx', e.fx)?.colors ?? null; const off = loadSprite(e, (i) => { v.sprite = i })
    const html = document.documentElement; html.classList.add('locked'); const hide = () => { if (document.hidden) pause(true) }; document.addEventListener('visibilitychange', hide); addEventListener('blur', hide); box.current?.focus()
    return () => { off(); v.destroy(); html.classList.remove('locked'); document.removeEventListener('visibilitychange', hide); removeEventListener('blur', hide) }
  }, [])
  const start = useCallback(() => { const v = view.current!; v.start('run'); v.tap(); setScore(0); setStars(0); setRes(null); setNote(''); setPhase('run'); box.current?.focus(); track('game_start') }, [])
  const pause = useCallback((on: boolean) => { if (on ? ph.current !== 'run' : ph.current !== 'paused') return; view.current?.pause(on); setPhase(on ? 'paused' : 'run'); if (!on) box.current?.focus() }, [])
  const tap = () => { if (ph.current === 'ready') start(); else if (ph.current === 'run') view.current!.tap() }
  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      const onButton = (e.target as HTMLElement).closest?.('button')
      if (e.code === 'Space' || e.code === 'ArrowUp') { if (onButton && ph.current !== 'run') return; e.preventDefault(); if (e.repeat) return; if (ph.current === 'dead') { if (performance.now() - diedAt.current > 500) start() } else if (ph.current === 'paused') pause(false); else tap() }
      else if (e.key === 'p' || e.key === 'P') pause(ph.current === 'run')
      else if (e.key === 'r' || e.key === 'R') { if (ph.current !== 'ready') start() }
      else if (e.key === 'Escape') { if (ph.current === 'run') pause(true); else onClose() }
      else if (e.key === 'Tab') { const f = [...box.current!.querySelectorAll<HTMLElement>('button')], i = f.indexOf(document.activeElement as HTMLElement); e.preventDefault(); f[(i + (e.shiftKey ? -1 : 1) + f.length) % f.length]?.focus() }
    }; addEventListener('keydown', k); return () => removeEventListener('keydown', k)
  }, [])
  useEffect(() => { if (phase === 'dead') { const t = setTimeout(() => again.current?.focus({ preventScroll: true }), 520); return () => clearTimeout(t) } }, [phase])
  const sound = () => { const v = !get().sound; set({ ...get(), sound: v }); setSound(v); if (v) sfx.tick() }
  const doShare = async () => { const r = await share(`I scored ${res!.score} in ZIBO Jump: Escape Earth. Earth is still weird.`, shareUrl()); setNote(r === 'copied' ? 'Score copied. Paste it anywhere.' : r === 'failed' ? 'Your browser blocked sharing. A screenshot also works.' : '') }
  const skin = find('skin', s.equipped.skin)!
  return <div className="arcade" ref={box} tabIndex={-1} role="dialog" aria-modal="true" aria-label="ZIBO Jump: Escape Earth">
    <canvas ref={canvas} onPointerDown={(e) => { if (e.button === 0) { e.preventDefault(); tap() } }} onContextMenu={(e) => e.preventDefault()} />
    <div className="hud"><span className="pill"><Star />{stars}</span><output className="score" aria-label="Score">{phase === 'ready' || phase === 'dead' ? '' : score}</output>
      <span className="ctl"><button onClick={sound} aria-pressed={s.sound}><span className="sr">{s.sound ? 'Mute sound' : 'Turn sound on'}</span><Icon d={s.sound ? 'M4 9v6h4l5 4V5L8 9zM16.5 8.5a5 5 0 010 7M19 6a8.5 8.5 0 010 12' : 'M4 9v6h4l5 4V5L8 9zM17 9.5l5 5M22 9.5l-5 5'} /></button>
        {(phase === 'run' || phase === 'paused') && <button onClick={() => pause(phase === 'run')}><span className="sr">{phase === 'run' ? 'Pause' : 'Resume'}</span><Icon d={phase === 'run' ? 'M8 5v14M16 5v14' : 'M7 4l12 8-12 8z'} /></button>}
        <button onClick={onClose}><span className="sr">Close the game</span><Icon d="M5 5l14 14M19 5L5 19" /></button></span></div>
    {phase === 'ready' && <div className="ready"><h2>Tap to fly</h2><p>Click, tap or press Space for a burst of jetpack. Avoid everything humans have put in the sky.</p></div>}
    {phase === 'paused' && <div className="panel"><h2>Paused</h2><p>ZIBO is taking notes.</p><div className="row"><button className="btn" onClick={() => pause(false)}>Resume</button><button className="btn ghost" onClick={start}>Restart</button><button className="btn ghost" onClick={onClose}>Back to gaming hub</button></div></div>}
    {phase === 'dead' && res && <div className="panel over"><h2>{res.newBest ? 'New personal best' : ['Impact recorded', 'Gravity confirmed', 'Humans: 1, ZIBO: 0'][res.score % 3]}</h2>
      <div className="result"><div><b>{res.score}</b><span>Score</span></div><div><b>{s.best}</b><span>Personal best</span></div><div><b className="st"><Star s={26} />{res.stars + res.bonus}</b><span>Z-Stars{res.bonus ? `, ${res.bonus} for the record` : ' earned'}</span></div></div>
      <p>Flown by {skin.name}. You have {s.stars.toLocaleString('en')} Z-Stars.</p>
      <div className="row"><button ref={again} className="btn" onClick={start}>Play again</button><button className="btn ghost" onClick={() => { onClose(); go('wardrobe') }}>Customize ZIBO</button><button className="btn ghost" onClick={doShare}>Share score</button><button className="btn ghost" onClick={() => { onClose(); go('play') }}>Back to gaming hub</button></div><p role="status" className="note">{note}</p></div>}
  </div>
}
