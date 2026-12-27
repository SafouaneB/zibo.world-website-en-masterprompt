import { useEffect, useRef, useState } from 'react'
export const asset = (p: string) => import.meta.env.BASE_URL + p
export const reduced = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches
export function useVisible<T extends Element>() {
  const ref = useRef<T>(null), [on, set] = useState(false)
  useEffect(() => { if (!ref.current) return; const io = new IntersectionObserver(([e]) => set(e.isIntersecting), { rootMargin: '80px' }); io.observe(ref.current); return () => io.disconnect() }, [])
  return [ref, on] as const
}
export async function copy(text: string) { try { await navigator.clipboard.writeText(text); return true } catch { const t = document.createElement('textarea'); t.value = text; t.style.position = 'fixed'; t.style.opacity = '0'; document.body.append(t); t.select(); let ok = false; try { ok = document.execCommand('copy') } catch { /* not available */ } t.remove(); return ok } }
/** Uses the phone's share sheet where it exists, otherwise copies. */
export async function share(text: string, url: string): Promise<'shared' | 'copied' | 'cancelled' | 'failed'> {
  if (navigator.share && matchMedia('(pointer: coarse)').matches) { try { await navigator.share(url ? { text, url } : { text }); return 'shared' } catch (e) { if ((e as Error).name === 'AbortError') return 'cancelled' } }
  return (await copy(url ? `${text} ${url}` : text)) ? 'copied' : 'failed'
}
