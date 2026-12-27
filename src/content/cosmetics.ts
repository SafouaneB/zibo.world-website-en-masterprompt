export type Slot = 'skin' | 'hat' | 'mic' | 'acc' | 'fx'
export type Rarity = 'Common' | 'Rare' | 'Epic' | 'Legendary'
export interface Item { id: string; slot: Slot; name: string; rarity: Rarity; price: number; text: string; /** Preview image in public/art */ art?: string; /** Colours for trail effects */ colors?: string[] }
/** The id of an item matches the node names in models/zibo.glb (see tools/zibo_model.py). Price 0 = owned from the start. */
export const items: Item[] = [
  { id: 'classic', slot: 'skin', name: 'Classic ZIBO', rarity: 'Common', price: 0, text: 'The original explorer outfit. Seven pockets, six of them empty.', art: 'art/skin-classic.webp' },
  { id: 'streetwear', slot: 'skin', name: 'Streetwear ZIBO', rarity: 'Common', price: 100, text: 'A hoodie and clean sneakers. He now says “fit” and does not know why.', art: 'art/skin-streetwear.webp' },
  { id: 'scientist', slot: 'skin', name: 'Scientist ZIBO', rarity: 'Rare', price: 250, text: 'White coat and research glasses. Humans believe anything he says in this.', art: 'art/skin-scientist.webp' },
  { id: 'space', slot: 'skin', name: 'Space Explorer ZIBO', rarity: 'Rare', price: 400, text: 'Pressure suit for long missions. He was already breathing fine.', art: 'art/skin-space.webp' },
  { id: 'shadow', slot: 'skin', name: 'Shadow ZIBO', rarity: 'Epic', price: 750, text: 'For undercover research. The glowing soles are a design flaw.', art: 'art/skin-shadow.webp' },
  { id: 'golden', slot: 'skin', name: 'Golden ZIBO', rarity: 'Legendary', price: 1500, text: 'Ceremonial armour from Z-47. Worn once per century, or on Tuesdays.', art: 'art/skin-golden.webp' },
  { id: 'none', slot: 'hat', name: 'No hat', rarity: 'Common', price: 0, text: 'Antenna only.' },
  { id: 'beanie', slot: 'hat', name: 'Antenna Beanie', rarity: 'Common', price: 60, text: 'Has a hole on top. It took three attempts.', art: 'art/item-hat-beanie.webp' },
  { id: 'explorer', slot: 'hat', name: 'Field Helmet', rarity: 'Rare', price: 140, text: 'Protects against sun and strong opinions.', art: 'art/item-hat-explorer.webp' },
  { id: 'party', slot: 'hat', name: 'Party Cone', rarity: 'Rare', price: 180, text: 'Humans wear this to celebrate being closer to death.', art: 'art/item-hat-party.webp' },
  { id: 'crown', slot: 'hat', name: 'Crown of Z-47', rarity: 'Legendary', price: 900, text: 'He is not royalty. Nobody on Earth has checked.', art: 'art/item-hat-crown.webp' },
  { id: 'classic', slot: 'mic', name: 'Mission Microphone', rarity: 'Common', price: 0, text: 'Standard issue. Records everything, understands little.', art: 'art/item-mic-classic.webp' },
  { id: 'retro', slot: 'mic', name: 'Studio Chrome', rarity: 'Rare', price: 120, text: 'Makes every observation sound historic.', art: 'art/item-mic-retro.webp' },
  { id: 'banana', slot: 'mic', name: 'The Banana', rarity: 'Epic', price: 300, text: 'Interviews improve by forty percent. Then it goes brown.', art: 'art/item-mic-banana.webp' },
  { id: 'gold', slot: 'mic', name: 'Golden Microphone', rarity: 'Legendary', price: 700, text: 'Awarded by ZIBO to ZIBO.', art: 'art/item-mic-gold.webp' },
  { id: 'none', slot: 'acc', name: 'No accessory', rarity: 'Common', price: 0, text: 'Nothing to declare.' },
  { id: 'shades', slot: 'acc', name: 'Observation Shades', rarity: 'Common', price: 80, text: 'So the humans cannot see him judging.', art: 'art/item-acc-shades.webp' },
  { id: 'headphones', slot: 'acc', name: 'Human Noise Filter', rarity: 'Rare', price: 160, text: 'Blocks small talk up to ninety decibels.', art: 'art/item-acc-headphones.webp' },
  { id: 'medal', slot: 'acc', name: 'Participation Medal', rarity: 'Rare', price: 150, text: 'Humans reward each other for being present.', art: 'art/item-acc-medal.webp' },
  { id: 'none', slot: 'fx', name: 'No effect', rarity: 'Common', price: 0, text: 'Plain exhaust.' },
  { id: 'spores', slot: 'fx', name: 'Green Spores', rarity: 'Common', price: 50, text: 'Harmless. Probably.', colors: ['#a3cd94', '#d8f0cc', '#6fae7c'] },
  { id: 'embers', slot: 'fx', name: 'Mission Embers', rarity: 'Rare', price: 150, text: 'The jetpack should not be doing this.', colors: ['#f47c20', '#ffc07a', '#ff5a2a'] },
  { id: 'stardust', slot: 'fx', name: 'Stardust', rarity: 'Epic', price: 350, text: 'Collected from a star that no longer needs it.', colors: ['#ffe9a0', '#ffffff', '#8fd3f2'] },
]
export const slots: { id: Slot; label: string }[] = [{ id: 'skin', label: 'Outfits' }, { id: 'hat', label: 'Hats' }, { id: 'mic', label: 'Microphones' }, { id: 'acc', label: 'Accessories' }, { id: 'fx', label: 'Effects' }]
export const key = (i: { slot: Slot; id: string }) => `${i.slot}:${i.id}`
export const byKey = new Map(items.map((i) => [key(i), i]))
export const find = (slot: Slot, id: string) => byKey.get(`${slot}:${id}`)
