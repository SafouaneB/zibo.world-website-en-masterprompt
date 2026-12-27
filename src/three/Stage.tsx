import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import type { Loadout } from '../state/save'
import { reduced } from '../util'
import { dress, gaze, lids, light, loadModel, makeRenderer } from './model'
/** Interactive 3D ZIBO: drag or arrow keys to turn. He breathes, blinks and watches the pointer. */
export default function Stage({ loadout, onReady, onError }: { loadout: Loadout; onReady: () => void; onError: () => void }) {
  const ref = useRef<HTMLCanvasElement>(null), root = useRef<THREE.Object3D | null>(null), spin = useRef({ y: -0.2, to: -0.2 }), pop = useRef(0), [ready, setReady] = useState(false)
  useEffect(() => {
    const c = ref.current!; let g: THREE.WebGLRenderer, raf = 0, dead = false, visible = true
    try { g = makeRenderer(c) } catch { onError(); return }
    const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(23, 1, 0.1, 40), still = reduced(); light(scene, g)
    const shadow = new THREE.Mesh(new THREE.CircleGeometry(0.62, 48), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec2 u;void main(){u=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec2 u;void main(){float d=length(u);gl_FragColor=vec4(0.03,0.05,0.09,.55*pow(max(0.,1.-d),1.4));}' })); shadow.rotation.x = -Math.PI / 2; shadow.position.y = 0.004; scene.add(shadow)
    const size = () => { const w = c.clientWidth, h = c.clientHeight; if (!w || !h) return; g.setPixelRatio(Math.min(2, devicePixelRatio)); g.setSize(w, h, false); cam.aspect = w / h; const d = Math.max(6.3, 3.9 / Math.min(1, w / h)); cam.position.set(0, 1.35, d); cam.lookAt(0, 1.1, 0); cam.updateProjectionMatrix() }
    const ro = new ResizeObserver(size); ro.observe(c); size(); const io = new IntersectionObserver(([e]) => { visible = e.isIntersecting }); io.observe(c)
    const look = { x: 0, y: 0, tx: 0, ty: 0 }, move = (e: PointerEvent) => { const b = c.getBoundingClientRect(); look.tx = Math.max(-1, Math.min(1, (e.clientX - b.left - b.width / 2) / 500)); look.ty = Math.max(-1, Math.min(1, (e.clientY - b.top - b.height * 0.3) / 500)) }
    if (!still) addEventListener('pointermove', move)
    let blink = 2, last = performance.now()
    const frame = (now: number) => {
      raf = requestAnimationFrame(frame); if (!visible) { last = now; return }
      const dt = Math.min(0.05, (now - last) / 1000), t = now / 1000, z = root.current; last = now
      if (z) {
        const s = spin.current; s.y += (s.to - s.y) * Math.min(1, dt * 10); z.rotation.y = s.y; look.x += (look.tx - look.x) * dt * 5; look.y += (look.ty - look.y) * dt * 5
        const front = Math.max(0, Math.cos(s.y)), head = z.getObjectByName('P_head'), body = z.getObjectByName('P_body'); pop.current = Math.max(0, pop.current - dt * 2.4); const k = Math.sin(pop.current * Math.PI) * 0.06; z.scale.set(1 + k, 1 - k, 1 + k)
        if (!still) { head?.rotation.set(look.y * 0.16 * front, look.x * 0.42 * front, Math.sin(t * 0.9) * 0.025); gaze(z, look.x * 14 * front, look.y * 10 * front); if (body) body.scale.setScalar(1 + Math.sin(t * 1.8) * 0.006); const arm = z.getObjectByName('P_armR'); arm?.rotation.set(Math.sin(t * 1.2) * 0.03, 0, Math.sin(t * 0.9) * 0.02); blink -= dt; if (blink < 0) blink = 2.4 + Math.random() * 3 }
        const b = blink < 0.16 && !still ? Math.sin((blink / 0.16) * Math.PI) : 0; lids(z, 42 - b * 92, 34 - b * 86)
      }
      g.render(scene, cam)
    }
    loadModel().then((m) => { if (dead) return; const z = m.clone(true); root.current = z; scene.add(z); setReady(true); onReady() }, () => { if (!dead) onError() }); raf = requestAnimationFrame(frame)
    let drag: number | null = null
    const down = (e: PointerEvent) => { drag = e.clientX; c.setPointerCapture(e.pointerId) }, dragm = (e: PointerEvent) => { if (drag === null) return; spin.current.to += (e.clientX - drag) * 0.011; drag = e.clientX }, up = () => { drag = null }
    c.addEventListener('pointerdown', down); c.addEventListener('pointermove', dragm); c.addEventListener('pointerup', up); c.addEventListener('pointercancel', up)
    return () => { dead = true; cancelAnimationFrame(raf); ro.disconnect(); io.disconnect(); removeEventListener('pointermove', move); scene.environment?.dispose(); g.dispose(); root.current = null }
  }, [])
  const k = `${loadout.skin},${loadout.hat},${loadout.mic},${loadout.acc}`
  useEffect(() => { if (root.current) { dress(root.current, loadout); pop.current = 1 } }, [k, ready])
  return <canvas ref={ref} className="stage3d" tabIndex={0} role="img" aria-label="ZIBO in 3D. Use the left and right arrow keys to turn him." onKeyDown={(e) => { const d = e.key === 'ArrowLeft' ? -0.4 : e.key === 'ArrowRight' ? 0.4 : 0; if (d) { e.preventDefault(); spin.current.to += d } }} />
}
