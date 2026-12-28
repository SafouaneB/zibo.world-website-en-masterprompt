// Production build: client bundle, then one real HTML file per route with its own title, description and canonical.
import { execSync } from 'node:child_process'
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { loadEnv } from 'vite'
// Netlify and Vercel know the public address: use it unless VITE_SITE_URL is set.
const host = process.env.URL ?? (process.env.VERCEL_PROJECT_PRODUCTION_URL && `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}`)
if (host && !loadEnv('production', process.cwd(), 'VITE_').VITE_SITE_URL) process.env.VITE_SITE_URL = host
const run = (c) => execSync(c, { stdio: 'inherit' })
run('npx tsc --noEmit'); run('npx vite build --outDir dist'); run('npx vite build --ssr src/prerender.tsx --outDir .ssr')
const { render, routes } = await import(new URL('../.ssr/prerender.js', import.meta.url).href)
const site = (loadEnv('production', process.cwd(), 'VITE_').VITE_SITE_URL ?? '').replace(/\/$/, ''), base = process.env.BASE ?? '/'
const esc = (s) => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;'), shell = readFileSync('dist/index.html', 'utf8')
const page = (r, { title, description }, extra = '') => {
  const url = site + base + (r ? `${r}/` : '')
  let h = shell.replace(/<title>[^<]*<\/title>/, () => `<title>${esc(title)}</title>`)
    .replace(/(<meta (?:name="description"|property="og:description") content=")[^"]*/g, (_, a) => a + esc(description))
    .replace(/(<meta property="og:title" content=")[^"]*/, (_, a) => a + esc(title))
  if (site) h = h.replace(/(<meta property="og:image" content=")[^"]*/, (_, a) => `${a}${site}${base}og.jpg`).replace('</head>', () => `<link rel="canonical" href="${url}" />\n<meta property="og:url" content="${url}" />\n</head>`)
  return h.replace('</head>', () => extra + '</head>').replace('<div id="root"></div>', () => `<div id="root">${render(r)}</div>`)
}
for (const [r, m] of Object.entries(routes)) { if (r) mkdirSync(`dist/${r}`, { recursive: true }); writeFileSync(`dist/${r ? r + '/' : ''}index.html`, page(r, m)) }
writeFileSync('dist/404.html', page('', { title: 'Page not found — ZIBO.World', description: routes[''].description }, '<meta name="robots" content="noindex" />\n').replace(/<link rel="canonical"[^>]*>\n<meta property="og:url"[^>]*>\n/, ''))
writeFileSync('dist/robots.txt', `User-agent: *\nAllow: /\n${site ? `Sitemap: ${site}${base}sitemap.xml\n` : ''}`)
if (site) writeFileSync('dist/sitemap.xml', `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${Object.keys(routes).map((r) => `<url><loc>${site}${base}${r ? r + '/' : ''}</loc></url>`).join('\n')}\n</urlset>\n`)
else console.warn('VITE_SITE_URL is not set: no canonical links, absolute share image or sitemap were written.')
rmSync('.ssr', { recursive: true, force: true }); console.log(`Built ${Object.keys(routes).length} pages in dist/`)
