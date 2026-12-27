import { useEffect, useRef } from 'react'
import { useSave } from '../state/store'
import { useVisible } from '../util'
import { find } from '../content/cosmetics'
import { loadSprite } from './sprite'
import { GameView } from './view'
/** The arcade "attract mode": the real game, flown by the autopilot. */
export function Demo({ paused }: { paused?: boolean }) {
  const [box, on] = useVisible<HTMLDivElement>(), c = useRef<HTMLCanvasElement>(null), v = useRef<GameView | null>(null), e = useSave().equipped
  useEffect(() => { const g = new GameView(c.current!); v.current = g; g.start('demo'); return () => g.destroy() }, [])
  useEffect(() => { if (v.current) v.current.active = on && !paused }, [on, paused])
  useEffect(() => { const g = v.current!; g.trail = find('fx', e.fx)?.colors ?? null; return loadSprite(e, (i) => { g.sprite = i }) }, [e])
  return <div ref={box} className="demo" aria-hidden="true"><canvas ref={c} /></div>
}
