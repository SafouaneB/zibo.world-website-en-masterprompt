import type { Loadout } from '../state/save'
import { asset } from '../util'
const img = (src: string) => new Promise<HTMLImageElement>((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src })
/** Pre-rendered skin first (instant), then the exact loadout from the 3D model once that is ready. */
export function loadSprite(l: Loadout, put: (s: CanvasImageSource) => void) {
  let off = false, live = false
  img(asset(`art/fly-${l.skin}.webp`)).then((i) => { if (!off && !live) put(i) }, () => {})
  if (l.hat !== 'none' || l.mic !== 'classic' || l.acc !== 'none') import('../three/model').then((m) => m.flyingSprite(l)).then((s) => { live = true; if (!off) put(s) }, () => { /* no WebGL: keep the pre-rendered skin */ })
  return () => { off = true }
}
