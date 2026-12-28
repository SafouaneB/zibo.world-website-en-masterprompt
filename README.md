# ZIBO.World

The website of ZIBO: Earth Logs, the arcade game ZIBO Jump, a 3D wardrobe and a transmission form.
React, TypeScript, Vite and three.js. No server, no accounts, no trackers.

## Run it

Needs Node 22 or newer.

```
npm install
npm run dev        # local site with live reload
npm test           # economy, save data and game engine
npm run build      # production site in dist/, one HTML file per page
npm run preview    # look at dist/ locally
```

## Put it online

`dist/` is a plain static site. Netlify, Vercel, Cloudflare Pages and ordinary web hosting all work.
On Netlify and Vercel you only import this repository: the build settings are in `netlify.toml` and `vercel.json`, and the site address is picked up by itself. Elsewhere: build command `npm run build`, output folder `dist`. You can set these variables before building (or put them in `.env.local`):

| Variable | Example | Without it |
| --- | --- | --- |
| `VITE_SITE_URL` | `https://your-domain.com` | Netlify and Vercel fill it in. Elsewhere: no canonical links, sitemap or absolute share image. Links shared in chat apps show no picture. |
| `VITE_TRANSMISSION_ENDPOINT` | `https://formspree.io/f/...` | The form sends nothing. It says so and lets people copy their idea instead. |

The endpoint must accept a JSON POST (`suggestion`, `name`, `email`) and answer 2xx on receipt. Only then does the visitor see "Transmission received".
Add a privacy notice before you collect names or email addresses.

## Change the content

| What | Where |
| --- | --- |
| Instagram, TikTok, YouTube, business email | `src/content/site.ts` |
| Episodes | `src/content/episodes.ts` |
| Outfits, hats, prices | `src/content/cosmetics.ts` |
| Achievements and rewards | `src/content/achievements.ts` |
| Human Research Lab and quotes | `src/content/findings.ts` |
| Game environments | `src/content/environments.ts` |
| Page titles and descriptions | `src/router.tsx` |

**Publish an episode:** put the mp4 and a jpg poster in `public/media/`, then give the episode the same video fields as Earth Log #001. The "Coming soon" label disappears by itself.

**Only on Instagram so far?** Give the episode `posted: true` and its card links to the profile, or `link: 'https://www.instagram.com/reel/...'` to open that exact reel.

**Add an outfit:** new clothing needs geometry in `tools/zibo_model.py`, then `tools/build_glb.py` and `tools/render.py` (Blender's `bpy`, Python), then `tools/images.py`. Add the entry to `cosmetics.ts` last.

**Analytics:** `src/analytics.ts` lists the events. Nothing is measured until you call `setAnalytics()`. Ask for consent first where the law requires it.

## How it works

- `src/game/engine.ts` holds the rules: fixed time step, seeded, no drawing. `view.ts` draws it.
- `src/state/save.ts` holds the economy as pure functions. `store.ts` keeps it in `localStorage` under `zibo.save`.
- Progress lives in one browser. There is no sync, so scores and Z-Stars can be edited by the visitor. A public leaderboard needs a server that checks runs.
- `npm run build:preview` makes a version in `preview/` that works from any folder, with `#page` links.

## Still missing

- Domain and hosting (test the share image once the domain is live)
- Videos for Earth Logs 002 to 007 and 012 (003, 005 and 012 link to Instagram)
- Transmission endpoint and a privacy notice
- Business email, TikTok and YouTube addresses
- Analytics service
- Second game environment (only Earth's atmosphere is playable)
