/**
 * Events worth measuring. No analytics service is connected: until one is, events go nowhere.
 * To connect one, call setAnalytics() after the visitor has given consent where that is required.
 */
export type Event = 'page_view' | 'game_start' | 'game_finish' | 'skin_unlock' | 'social_click' | 'episode_play' | 'transmission_sent'
type Sink = (event: Event, data?: Record<string, string | number>) => void
let sink: Sink | null = null
export const setAnalytics = (s: Sink | null) => { sink = s }
export const track: Sink = (e, d) => sink?.(e, d)
