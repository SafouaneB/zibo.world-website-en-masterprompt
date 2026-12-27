import type { Save } from '../state/save'
export interface Achievement { id: string; name: string; text: string; reward: number; done: (s: Save) => boolean; progress?: (s: Save) => [number, number] }
const skins = (s: Save) => s.owned.filter((k) => k.startsWith('skin:') && k !== 'skin:classic').length
export const achievements: Achievement[] = [
  { id: 'first-flight', name: 'First Flight', text: 'Complete your first run.', reward: 10, done: (s) => s.runs >= 1 },
  { id: 'rookie', name: 'Research Rookie', text: 'Reach a score of 10.', reward: 20, done: (s) => s.best >= 10, progress: (s) => [s.best, 10] },
  { id: 'above', name: 'Above and Beyond', text: 'Reach a score of 25.', reward: 50, done: (s) => s.best >= 25, progress: (s) => [s.best, 25] },
  { id: 'survivor', name: 'Earth Survivor', text: 'Reach a score of 50.', reward: 100, done: (s) => s.best >= 50, progress: (s) => [s.best, 50] },
  { id: 'collector', name: 'Star Collector', text: 'Collect 100 Z-Stars in flight.', reward: 25, done: (s) => s.collected >= 100, progress: (s) => [s.collected, 100] },
  { id: 'fashion', name: 'Fashion Researcher', text: 'Unlock three skins.', reward: 50, done: (s) => skins(s) >= 3, progress: (s) => [skins(s), 3] },
  { id: 'legend', name: 'Intergalactic Legend', text: 'Unlock Golden ZIBO.', reward: 100, done: (s) => s.owned.includes('skin:golden') },
]
