import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'
import type { Loadout } from '../state/save'
import { asset } from '../util'

let loading: Promise<THREE.Group> | null = null
export const loadModel = () => (loading ??= new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(asset('models/zibo.glb')).then((g) => g.scene, (e) => { loading = null; throw e }))
export type Mouth = 'smirk' | 'flat' | 'smile' | 'open' | 'talk'
/** Shows exactly the parts that belong to a loadout. Node names come from tools/zibo_model.py. */
export function dress(root: THREE.Object3D, l: Loadout, o: { jet?: boolean; mouth?: Mouth } = {}) {
  const m = o.mouth ?? 'smirk'
  root.traverse((n) => {
    const p = n.name
    if (p.startsWith('O_')) n.visible = p.startsWith(`O_${l.skin}_`)
    else if (p.startsWith('mic_')) n.visible = p.startsWith(`mic_${l.mic}_`)
    else if (p.startsWith('hat_')) n.visible = p.startsWith(`hat_${l.hat}_`)
    else if (p.startsWith('acc_')) n.visible = p.startsWith(`acc_${l.acc}_`)
    else if (p.startsWith('jet_')) n.visible = !!o.jet
    else if (p.startsWith('mouth_')) n.visible = p === `mouth_${m}` || p === `mouth_${m}2`
  })
  // Glasses on glasses is a fashion crime on every planet.
  if (l.acc === 'shades') root.traverse((n) => { if (n.name.startsWith('O_scientist_gl')) n.visible = false })
}
const r = THREE.MathUtils.degToRad
/** Angles are written the way the Blender file uses them: x sideways, y depth, z up. */
export const turn = (o: THREE.Object3D | undefined, x: number, y: number, z: number) => o?.rotation.set(r(x), r(z), r(-y), 'YZX')
export const lids = (root: THREE.Object3D, left: number, right: number) => { root.getObjectByName('lidUL')?.rotation.set(r(-left), 0, 0); root.getObjectByName('lidUR')?.rotation.set(r(-right), 0, 0) }
export const gaze = (root: THREE.Object3D, x: number, y: number) => { for (const s of 'LR') root.getObjectByName('gaze' + s)?.rotation.set(r(y), r(x), 0) }
export function light(scene: THREE.Scene, renderer: THREE.WebGLRenderer) {
  const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = 0.42; pm.dispose()
  const add = (c: string, i: number, x: number, y: number, z: number) => { const l = new THREE.DirectionalLight(c, i); l.position.set(x, y, z); scene.add(l); return l }
  add('#ffeedd', 2.3, -2.4, 3.4, 3.2); add('#7fc4ff', 2.6, 2.4, 2.6, -2.6); add('#ff9a4d', 1.2, -2.6, 1.2, -2)
}
export function makeRenderer(canvas?: HTMLCanvasElement) { const g = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true }); g.toneMapping = THREE.ACESFilmicToneMapping; g.toneMappingExposure = 0.92; return g }

const cache = new Map<string, HTMLCanvasElement>()
/** Renders ZIBO in his flying pose with the player's exact loadout. Used as the sprite in ZIBO Jump. */
export async function flyingSprite(l: Loadout, size = 420): Promise<HTMLCanvasElement> {
  const k = [l.skin, l.hat, l.mic, l.acc].join(); const hit = cache.get(k); if (hit) return hit
  const root = (await loadModel()).clone(true), g = makeRenderer(), scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(20.8, 1, 0.1, 30)
  try {
    g.setSize(size, size, false); light(scene, g); scene.add(root); dress(root, l, { jet: true, mouth: 'open' })
    const n = (s: string) => root.getObjectByName(s)
    turn(root, 14, 16, 52); turn(n('P_head'), -14, 0, -18); turn(n('P_body'), 6, 0, 0); turn(n('P_armL'), -16, 0, -8); turn(n('P_armR'), 62, 0, 14); turn(n('P_legL'), 38, 0, 0); turn(n('P_legR'), 62, 0, 0); lids(root, 60, 58)
    cam.position.set(0, 1.15, 7); cam.lookAt(0.08, 1.18, 0); g.render(scene, cam)
    const c = document.createElement('canvas'); c.width = c.height = size; c.getContext('2d')!.drawImage(g.domElement, 0, 0); cache.set(k, c); return c
  } finally { scene.environment?.dispose(); g.dispose(); g.forceContextLoss() }
}
