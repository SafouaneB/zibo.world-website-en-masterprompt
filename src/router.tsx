import { useSyncExternalStore, type AnchorHTMLAttributes } from 'react'
export const routes = {
  '': { nav: 'Home', title: 'ZIBO.World — An Alien’s Guide to Humanity', description: 'Meet ZIBO, an alien investigating Earth’s weirdest species. Watch animated Earth Logs, customize your character and play ZIBO Jump.' },
  logs: { nav: 'Earth Logs', title: 'Earth Logs — ZIBO.World', description: 'The archive of ZIBO’s animated documentaries about alarm clocks, gyms, airports and other human behavior.' },
  play: { nav: 'Play', title: 'ZIBO Jump: Escape Earth — ZIBO.World', description: 'Fly ZIBO’s jetpack past weather balloons, delivery drones and alarm clocks in this free one-touch arcade game.' },
  wardrobe: { nav: 'Customize', title: 'ZIBO’s Wardrobe — ZIBO.World', description: 'Dress ZIBO in six outfits, hats, microphones and more. Unlock everything with Z-Stars you earn by playing.' },
  zibo: { nav: 'Meet ZIBO', title: 'Meet ZIBO — ZIBO.World', description: 'Intergalactic researcher from planet Z-47. Current assignment: Earth. Read his file, his origin and his mission.' },
  community: { nav: 'Community', title: 'Send a Transmission — ZIBO.World', description: 'Tell ZIBO which strange human behavior to investigate next, and read his findings so far.' },
} as const
export type Route = keyof typeof routes
export const HASH = import.meta.env.VITE_ROUTER === 'hash'
const valid = (r: string): Route => (r in routes ? (r as Route) : '')
let forced: Route | null = null // set while prerendering
export const force = (r: Route) => { forced = r }
const current = (): Route => forced ?? valid(HASH ? location.hash.slice(1) : location.pathname.slice(import.meta.env.BASE_URL.length).replace(/\/(index\.html)?$/, ''))
const subs = new Set<() => void>()
const emit = () => subs.forEach((f) => f())
if (typeof window !== 'undefined') { addEventListener('hashchange', emit); addEventListener('popstate', emit) }
export const href = (r: Route) => (HASH ? `#${r || 'home'}` : import.meta.env.BASE_URL + (r ? r + '/' : ''))
export function go(r: Route) { if (HASH) location.hash = r || 'home'; else { history.pushState(null, '', href(r)); emit() } scrollTo(0, 0) }
export const useRoute = () => useSyncExternalStore((f) => { subs.add(f); return () => subs.delete(f) }, current, current)
export function Link({ to, onClick, ...p }: { to: Route } & AnchorHTMLAttributes<HTMLAnchorElement>) {
  return <a href={href(to)} {...p} onClick={(e) => { onClick?.(e); if (e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return; e.preventDefault(); go(to) }} />
}
