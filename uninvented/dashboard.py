"""Local dashboard on 127.0.0.1. Standard library only: no accounts, no outside requests."""
import datetime as dt
import html
import json
import re
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse
from . import store
from .audit import audit
from .budget import BLOCKED, FREE
from .edit import caption, FPS

e = lambda s: html.escape(str(s if s is not None else ''), quote=True)
NAMES = {'tiktok': 'TikTok', 'instagram': 'Instagram', 'youtube': 'YouTube Shorts'}
UPLOAD = {'tiktok': 'https://www.tiktok.com/upload', 'instagram': 'https://www.instagram.com/', 'youtube': 'https://studio.youtube.com/'}
TYPES = {'.mp4': 'video/mp4', '.jpg': 'image/jpeg', '.srt': 'text/plain; charset=utf-8', '.txt': 'text/plain; charset=utf-8', '.ttf': 'font/ttf'}
job = {'p': None, 'slug': None}
lock = threading.Lock()

CSS = '''
@font-face{font-family:Archivo;src:url(/font/Archivo-Bold.ttf);font-weight:400 700}
@font-face{font-family:ArchivoX;src:url(/font/Archivo-Black.ttf)}
:root{color-scheme:light dark;--ink:#17181c;--mut:#5d6068;--line:#dcdde1;--bg:#f4f4f6;--card:#fff;--blue:#1f3bff;--ok:#0b7a43;--bad:#c02a1b}
@media(prefers-color-scheme:dark){:root{--ink:#f1f1f3;--mut:#a3a6af;--line:#34363d;--bg:#141518;--card:#1e2024;--blue:#8b9bff;--ok:#5fd398;--bad:#ff8d7f}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:1120px;margin:auto;padding:28px 20px 60px}h1,h2{font-family:ArchivoX;line-height:1.05;margin:0;letter-spacing:-.01em}h1{font-size:30px}h2{font-size:26px}h3{font:600 15px system-ui;margin:0 0 8px}
header{display:flex;flex-wrap:wrap;gap:12px 24px;align-items:center;justify-content:space-between;margin-bottom:24px}nav{display:flex;gap:8px;flex-wrap:wrap}
a{color:var(--blue)}.b{display:inline-flex;align-items:center;min-height:38px;padding:0 14px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink);font:600 14px system-ui;text-decoration:none;cursor:pointer}
.b:hover{border-color:var(--ink)}.p{background:#1f3bff;border-color:#1f3bff;color:#fff}:focus-visible{outline:3px solid var(--blue);outline-offset:2px}
.v{display:grid;grid-template-columns:240px minmax(0,1fr);gap:28px;background:var(--card);border-radius:14px;padding:24px;margin-bottom:20px}
.v video,.v .none{width:100%;aspect-ratio:9/16;border-radius:10px;display:grid;place-items:center;background:#0002;color:var(--mut);text-align:center;padding:0}
.m{color:var(--mut)}.ok{color:var(--ok)}.bad{color:var(--bad)}.row{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}
form.post{display:grid;grid-template-columns:210px minmax(120px,1fr) 90px 90px auto;gap:10px;align-items:end;padding:14px 0;border-top:1px solid var(--line)}form.post h3{grid-column:1/-1;display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin:0}
label{font-size:13px;color:var(--mut);display:block;min-width:0}input{width:100%;min-height:38px;padding:0 10px;margin-top:3px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);font:15px system-ui}
progress{width:100%;height:10px;accent-color:#1f3bff}.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:20px}.c{background:var(--card);border-radius:14px;padding:24px}
.c ul{list-style:none;margin:0;padding:0}.c li{padding:8px 0;border-top:1px solid var(--line)}.c li:first-child{border:0}summary{cursor:pointer;font-weight:600}.link{border:0;background:none;color:var(--blue);padding:0;font:600 14px system-ui;cursor:pointer;text-decoration:underline}
.msg{padding:12px 16px;border-radius:10px;background:var(--card);border:1px solid var(--bad);margin-bottom:20px}
@media(max-width:900px){form.post{grid-template-columns:1fr 1fr}form.post label:nth-of-type(-n+2){grid-column:1/-1}form.post>.b{justify-self:start}}
@media(max-width:640px){.v{grid-template-columns:1fr}.v video,.v .none{max-width:240px}}
'''
JS = '''
document.querySelectorAll('[data-copy]').forEach(b=>b.onclick=async()=>{const o=b.textContent;try{await navigator.clipboard.writeText(b.dataset.copy);b.textContent='Copied'}catch{b.textContent='Copy failed'}setTimeout(()=>b.textContent=o,1500)});
if(document.querySelector('[data-live]')){const go=async()=>{try{const s=await(await fetch('/progress')).json();for(const k in s.frames){const p=document.querySelector('[data-p="'+k+'"]');if(p){p.value=s.frames[k];document.querySelector('[data-n="'+k+'"]').textContent=s.frames[k]}}if(s.key!==document.body.dataset.key&&!document.activeElement.matches('input'))return location.reload()}catch{}setTimeout(go,3000)};setTimeout(go,3000)}
'''


def frames(slug):
    d = store.DATA / 'frames' / slug
    return sum(1 for p in d.glob('[0-9]*.png')) if d.exists() else 0


def busy():
    return job['slug'] if job['p'] and job['p'].poll() is None else None


def key(db):
    return '|'.join(r['slug'] + r['status'] for r in db.execute('SELECT slug, status FROM video ORDER BY slug')) + str(busy())


def video_html(db, c):
    s, n = c['slug'], round(c['seconds'] * FPS)
    v = db.execute('SELECT * FROM video WHERE slug=?', (s,)).fetchone()
    base = f"/out/{s}/{c['number']:03d}-{s}"
    done = (store.OUT / s / f"{c['number']:03d}-{s}.mp4").exists()
    stamp = quote(v['updated'] or '')
    film = f'<video controls loop playsinline preload="none" poster="{base}-cover.jpg?{stamp}" src="{base}.mp4?{stamp}"></video>' if done else '<div class="none">Not finished yet</div>'
    rep = json.loads(v['report']) if v['report'] else None
    out = f'<section class="v" aria-labelledby="{s}"><div>{film}</div><div><h2 id="{s}">{e(c["name"])}</h2><div class="m">No. {c["number"]:03d} · {e(c["tagline"])}</div>'
    got = frames(s)
    running = busy() == s or v['status'] == 'rendering'
    if running or 0 < got < n:
        out += f'<p data-live>Rendered <b data-n="{s}">{got}</b> of {n} frames<br><progress data-p="{s}" value="{got}" max="{n}" aria-label="Render progress"></progress></p>'
    if rep and done:
        bad = [k for k, ok in rep['tests'].items() if not ok]
        out += f'<p class="{"bad" if bad else "ok"}">{"Failed: " + e(", ".join(bad)) if bad else "Passed all " + str(len(rep["tests"])) + " upload checks"} <span class="m">· {rep["seconds"]:g} s · {rep["mb"]} MB · {rep["lufs"]} LUFS · voice: {e(rep["voice"])}</span></p>'
    if rep and done and 'brand' in rep:
        miss = [k for k, ok in rep['brand'].items() if not ok]
        out += f'<p class="{"m" if miss else "ok"}">{"Brand standard, missing: " + e("; ".join(miss)) if miss else "Meets the brand standard"}</p>'
    if v['status'] == 'failed':
        out += '<p class="bad">The last run stopped. Finished frames are kept; press the button to continue.</p>'
    out += '<div class="row">'
    if done:
        out += f'<a class="b p" href="{base}.mp4" download>Download video</a><a class="b" href="{base}-cover.jpg" download>Cover</a><a class="b" href="{base}.srt" download>Subtitles</a>'
    if not busy():
        out += f'<form method="post" action="/make"><input type="hidden" name="slug" value="{s}"><button class="b">{"Re-edit" if got >= n else "Continue render" if got else "Render from scratch" if done else "Render"}</button></form>'
    out += '</div>'
    for p in store.PLATFORMS:
        r = db.execute('SELECT * FROM post WHERE slug=? AND platform=?', (s, p)).fetchone()
        state = f'<a href="{e(r["url"])}" target="_blank" rel="noreferrer">Posted</a>' if r['url'] else 'Scheduled' if r['due'] else 'Not scheduled'
        out += f'''<form class="post" method="post" action="/post"><h3>{NAMES[p]} <span class="m">{state}</span><button type="button" class="link" data-copy="{e(caption(c, p))}">Copy caption</button>
{f'<button type="button" class="link" data-copy="{e(c["captions"]["youtube_title"])}">Copy title</button>' if p == 'youtube' else ''}<a href="{UPLOAD[p]}" target="_blank" rel="noreferrer">Open upload page</a></h3>
<input type="hidden" name="slug" value="{s}"><input type="hidden" name="platform" value="{p}">
<label>Post at<input type="datetime-local" name="due" value="{e(r['due'])}"></label><label>Link once posted<input type="url" name="url" placeholder="https://" pattern="https://.*" value="{e(r['url'])}"></label>
<label>Views<input type="number" min="0" name="views" value="{e(r['views'])}"></label><label>Likes<input type="number" min="0" name="likes" value="{e(r['likes'])}"></label><button class="b">Save</button></form>'''
    return out + '</div></section>'


def page(msg=''):
    db = store.connect()
    li = ''.join(f'<li><b class="{"ok" if ok else "m"}">{"Yes" if ok else "No"}</b> · {e(n)}<div class="m">{e(t)}</div></li>' for n, ok, t in audit())
    spent, uses = db.execute('SELECT COALESCE(SUM(eur),0), COUNT(*) FROM ledger').fetchone()
    body = ''.join(video_html(db, c) for c in store.concepts())
    out = f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>UNINVENTED</title><style>{CSS}</style><body data-key="{e(key(db))}"><main>
<header><div><h1>UNINVENTED</h1><div class="m">€{spent:.2f} spent by this studio</div></div><nav><a class="b" href="/schedule.csv">Schedule for spreadsheets</a><a class="b" href="/schedule.ics">Calendar reminders</a><form method="post" action="/backup"><button class="b">Back up now</button></form></nav></header>
{f'<div class="msg" role="status">{e(msg)}</div>' if msg else ''}{body}<div class="two"><div class="c"><h3>What this computer can do</h3><ul>{li}</ul></div>
<div class="c"><h3>Budget guard</h3><p>Every step names its tool before it runs. Tools off this list are refused, and the cost log cannot store anything above €0. {uses} uses logged.</p>
<details><summary>Allowed, free</summary><ul>{''.join(f'<li>{e(a)}<div class="m">{e(b)}</div></li>' for a, b in FREE.values())}</ul></details>
<h3 style="margin-top:18px">Blocked</h3><ul>{''.join(f'<li>{e(a)}<div class="m">{e(b)}</div></li>' for a, b in BLOCKED.values())}</ul></div></div></main><script>{JS}</script></body></html>'''
    db.close()
    return out


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def send(self, code, body=b'', ctype='text/html; charset=utf-8', **h):
        body = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        for k, v in h.items():
            self.send_header(k.replace('_', '-'), v)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def local(self):
        """Refuse other host names and cross-site requests, so no web page can drive this server."""
        port = self.server.server_address[1]
        hosts = {f'127.0.0.1:{port}', f'localhost:{port}'}
        o = self.headers.get('Origin')
        if self.headers.get('Host') not in hosts or (self.command == 'POST' and o not in {'http://' + h for h in hosts}):
            self.close_connection = True
            self.send(403, 'Only available on this computer', Connection='close')
            return False
        return True

    def file(self, root, name):
        p = (root / name).resolve()
        if not p.is_relative_to(root.resolve()) or p.suffix not in TYPES or not p.is_file():
            return self.send(404, 'Not found')
        size = p.stat().st_size
        a, b, code, extra = 0, size - 1, 200, {}
        m = re.fullmatch(r'bytes=(\d*)-(\d*)', self.headers.get('Range', ''))
        if m and any(m.groups()):   # seeking in the video player needs byte ranges
            a = int(m[1]) if m[1] else max(0, size - int(m[2]))
            b = min(int(m[2]), size - 1) if m[1] and m[2] else size - 1
            if a > b:
                return self.send(416, Content_Range=f'bytes */{size}')
            code, extra = 206, {'Content_Range': f'bytes {a}-{b}/{size}'}
        with p.open('rb') as f:
            f.seek(a)
            self.send(code, f.read(b - a + 1), TYPES[p.suffix], Accept_Ranges='bytes', **extra)

    def do_GET(self):
        if not self.local():
            return
        path = urlparse(self.path).path
        if path == '/':
            return self.send(200, page())
        if path.startswith('/out/'):
            return self.file(store.OUT, path[5:])
        if path.startswith('/font/'):
            return self.file(store.ROOT / 'fonts', path[6:])
        if path == '/progress':
            db = store.connect()
            r = json.dumps({'frames': {c['slug']: frames(c['slug']) for c in store.concepts()}, 'key': key(db)})
            db.close()
            return self.send(200, r, 'application/json')
        if path in ('/schedule.csv', '/schedule.ics'):
            db = store.connect()
            body = (store.schedule_csv if path.endswith('csv') else store.schedule_ics)(db)
            db.close()
            return self.send(200, body, 'text/csv; charset=utf-8' if path.endswith('csv') else 'text/calendar; charset=utf-8', Content_Disposition=f'attachment; filename="uninvented-{path[1:]}"')
        self.send(404, 'Not found')

    do_HEAD = do_GET

    def do_POST(self):
        if not self.local():
            return
        n = int(self.headers.get('Content-Length') or 0)
        if n > 20000:
            self.close_connection = True
            return self.send(413, 'Too large', Connection='close')
        q = {k: v[0].strip() for k, v in parse_qs(self.rfile.read(n).decode(), keep_blank_values=True).items()}
        db = store.connect()
        try:
            if self.path == '/post':
                store.set_post(db, q['slug'], q['platform'], q.get('due'), q.get('url'), q.get('views'), q.get('likes'))
            elif self.path == '/backup':
                return self.send(200, page(f'Backup saved: {store.backup(db)}'))
            elif self.path == '/make':
                c = store.concept(q['slug'])
                with lock:
                    if busy():
                        raise ValueError(f'{busy()} is still running. One film at a time keeps this computer usable.')
                    log = (store.DATA / f"{c['slug']}.log").open('w')
                    job.update(slug=c['slug'], p=subprocess.Popen([sys.executable, '-m', 'uninvented', 'make', c['slug']], cwd=store.ROOT.parent, stdout=log, stderr=log))
                    log.close()
            else:
                return self.send(404, 'Not found')
        except (KeyError, ValueError) as x:
            return self.send(400, page(str(x.args[0])))
        finally:
            db.close()
        self.send(303, Location='/')


def serve(port):
    s = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    print(f'UNINVENTED dashboard: http://127.0.0.1:{port}  (Ctrl+C to stop)', flush=True)
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass
