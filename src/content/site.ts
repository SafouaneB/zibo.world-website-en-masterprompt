/** Everything that identifies the brand online. Edit here, nowhere else. */
export const site = {
  name: 'ZIBO.World',
  tagline: 'Earth is weird. I’m investigating.',
  /** Production address without trailing slash, set through VITE_SITE_URL once the domain is confirmed. */
  url: (import.meta.env.VITE_SITE_URL ?? '') as string,
  social: {
    instagram: { label: 'Instagram', handle: '@ziboonearth', url: 'https://www.instagram.com/ziboonearth' },
    /** Fill in when the accounts exist. null = shown nowhere. */
    tiktok: null as null | { label: string; handle: string; url: string },
    youtube: null as null | { label: string; handle: string; url: string },
  },
  /** URL that accepts a JSON POST and answers 2xx on receipt (Formspree, Basin, your own API). Empty = the form offers copying instead. */
  transmissionEndpoint: (import.meta.env.VITE_TRANSMISSION_ENDPOINT ?? '') as string,
  /** Shown in the business section when filled in. */
  businessEmail: '',
}
export const socials = Object.values(site.social).filter((s) => s !== null)
