export type Category = 'Human Behavior' | 'Technology' | 'Relationships' | 'Fitness' | 'Work' | 'Travel' | 'Food' | 'Social Media' | 'Sports'
export type Face = 'neutral' | 'suspicious' | 'shocked' | 'fascinated' | 'concerned' | 'done'
export interface Episode {
  no: number; title: string; text: string; category: Category
  /** Files in public/media. An episode without video or link is shown as "coming soon". */
  video?: string; poster?: string
  /** Direct link to the published post, if you prefer that over a hosted video. */
  link?: string
  /** Already posted on Instagram: the card then links to the profile until there is a video or a direct link. */
  posted?: boolean
  /** Art for the card while there is no poster. */
  face: Face; color: string
}
/** Add a new episode: copy a line, fill it in, done. Newest numbers are shown first on the homepage once they have a video or link. */
export const episodes: Episode[] = [
  { no: 1, title: 'The Alarm Clock', text: 'Humans invent devices to interrupt their sleep and immediately develop a hatred for them.', category: 'Human Behavior', video: 'media/earth-log-001.mp4', poster: 'media/earth-log-001.jpg', face: 'shocked', color: '#2d4a6d' },
  { no: 2, title: 'The Gym', text: 'Humans pay to lift heavy objects but avoid taking the stairs.', category: 'Fitness', face: 'suspicious', color: '#c1a17d' },
  { no: 3, title: 'Airport Logic', text: 'Humans confiscate water at airports and sell it back at extraordinary prices.', category: 'Travel', posted: true, face: 'done', color: '#7fb4cf' },
  { no: 4, title: 'Human Fuel', text: 'Humans appear to be biologically inactive until administered a brown liquid.', category: 'Food', face: 'fascinated', color: '#8a5a3a' },
  { no: 5, title: 'One Percent Battery', text: 'Humans fear very little. Except this.', category: 'Technology', posted: true, face: 'shocked', color: '#c8452f' },
  { no: 6, title: 'The Football Ritual', text: 'A small ball appears to control the emotional stability of millions of humans.', category: 'Sports', face: 'neutral', color: '#3f8f55' },
  { no: 7, title: 'Human Dating Logic', text: 'They like each other. Neither wants the other to know.', category: 'Relationships', face: 'suspicious', color: '#a83a5c' },
  { no: 12, title: 'The Bathroom Ritual', text: 'A two-minute bathroom visit mysteriously becomes a forty-five-minute smartphone session.', category: 'Social Media', posted: true, face: 'concerned', color: '#5fa9a6' },
]
export const logNo = (n: number) => `Earth Log #${String(n).padStart(3, '0')}`
export const isLive = (e: Episode) => Boolean(e.video || e.link || e.posted)
