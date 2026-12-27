import { useSyncExternalStore } from 'react'
import { fresh, parse, type Save } from './save'
const KEY = 'zibo.save'
let persistent = true
const read = () => { try { return parse(localStorage.getItem(KEY)) } catch { persistent = false; return fresh() } }
const initial = fresh()
let state: Save = typeof window === 'undefined' ? initial : read()
const subs = new Set<() => void>()
const emit = () => subs.forEach((f) => f())
export const get = () => state
export const canPersist = () => persistent
export function set(s: Save) { if (s === state) return; state = s; try { localStorage.setItem(KEY, JSON.stringify(s)) } catch { persistent = false } emit() }
export const reset = () => set({ ...fresh(), sound: state.sound })
if (typeof window !== 'undefined') window.addEventListener('storage', (e) => { if (e.key === KEY) { state = parse(e.newValue); emit() } })
export const useSave = () => useSyncExternalStore((f) => { subs.add(f); return () => subs.delete(f) }, get, () => initial)

// Notices (achievements, purchases)
export interface Notice { id: number; title: string; text: string; stars?: number }
let notices: Notice[] = [], nid = 0; const nsubs = new Set<() => void>(); const none: Notice[] = []
const nset = (n: Notice[]) => { notices = n; nsubs.forEach((f) => f()) }
export function notify(title: string, text: string, stars?: number) { const id = ++nid; nset([...notices.slice(-2), { id, title, text, stars }]); setTimeout(() => nset(notices.filter((n) => n.id !== id)), 4600) }
export const useNotices = () => useSyncExternalStore((f) => { nsubs.add(f); return () => nsubs.delete(f) }, () => notices, () => none)
