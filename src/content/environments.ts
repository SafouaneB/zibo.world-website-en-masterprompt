export interface Environment { id: string; name: string; text: string; ready: boolean; /** sky colours [top, middle, bottom] at the start and at score 50 */ from: [string, string, string]; to: [string, string, string] }
/** Only environments with ready: true are playable. Add obstacle kinds for a new one in game/engine.ts. */
export const environments: Environment[] = [
  { id: 'atmosphere', name: 'Earth’s atmosphere', text: 'Dusk at the bottom, stars at the top, human inventions everywhere in between.', ready: true, from: ['#16315c', '#4b6f9c', '#f3a66a'], to: ['#040a16', '#0b1f42', '#2a5a8c'] },
  { id: 'station', name: 'Space station', text: 'Someone left the airlock open.', ready: false, from: ['#081426', '#081426', '#081426'], to: ['#081426', '#081426', '#081426'] },
  { id: 'asteroids', name: 'Asteroid field', text: 'Rocks. Many of them.', ready: false, from: ['#081426', '#081426', '#081426'], to: ['#081426', '#081426', '#081426'] },
  { id: 'z47', name: 'Cities of Z-47', text: 'Home, but the traffic is worse.', ready: false, from: ['#081426', '#081426', '#081426'], to: ['#081426', '#081426', '#081426'] },
]
