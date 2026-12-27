"""SQLite state: videos, one post per platform, results and the cost ledger."""
import csv
import datetime as dt
import io
import json
import sqlite3
import tarfile
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / 'data'
OUT = ROOT / 'out'
PLATFORMS = ('tiktok', 'instagram', 'youtube')
SCHEMA = '''
CREATE TABLE IF NOT EXISTS video(slug TEXT PRIMARY KEY, status TEXT NOT NULL DEFAULT 'draft', report TEXT, updated TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS post(slug TEXT NOT NULL REFERENCES video(slug), platform TEXT NOT NULL, due TEXT, url TEXT,
  views INTEGER CHECK(views >= 0), likes INTEGER CHECK(likes >= 0), PRIMARY KEY(slug, platform));
CREATE TABLE IF NOT EXISTS ledger(id INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP, tool TEXT NOT NULL, what TEXT, eur REAL NOT NULL CHECK(eur = 0));
'''


def concepts():
    c = [json.loads(p.read_text()) for p in (ROOT / 'concepts').glob('*.json')]
    return sorted(c, key=lambda x: x['number'])


def concept(slug):
    for c in concepts():
        if c['slug'] == slug:
            return c
    raise KeyError(f'No concept called {slug!r}. Available: {", ".join(c["slug"] for c in concepts())}')


def connect(path=None):
    path = Path(path or DATA / 'uninvented.db')
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=20)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys = ON')
    db.executescript(SCHEMA)
    for c in concepts():
        db.execute('INSERT OR IGNORE INTO video(slug) VALUES (?)', (c['slug'],))
        for p in PLATFORMS:
            db.execute('INSERT OR IGNORE INTO post(slug, platform) VALUES (?, ?)', (c['slug'], p))
        # a finished file that came with the repository counts as ready
        if (OUT / c['slug'] / 'report.json').exists():
            db.execute("UPDATE video SET status='ready', report=? WHERE slug=? AND status='draft'", ((OUT / c['slug'] / 'report.json').read_text(), c['slug']))
    db.commit()
    return db


def set_video(db, slug, status, report=None):
    db.execute('UPDATE video SET status=?, report=COALESCE(?, report), updated=CURRENT_TIMESTAMP WHERE slug=?', (status, json.dumps(report) if report else None, slug))
    db.commit()


def set_post(db, slug, platform, due=None, url=None, views=None, likes=None):
    """Validate and save one post. Empty strings clear a field."""
    if due:
        due = dt.datetime.fromisoformat(due).strftime('%Y-%m-%dT%H:%M')
    if url and not url.startswith('https://'):
        raise ValueError('The link must start with https://')
    num = lambda v: int(v) if v not in (None, '') else None
    n = db.execute('UPDATE post SET due=?, url=?, views=?, likes=? WHERE slug=? AND platform=?', (due or None, url or None, num(views), num(likes), slug, platform)).rowcount
    db.commit()
    if not n:
        raise KeyError(f'No {platform} post for {slug}')


def schedule_csv(db):
    from .edit import caption
    f = io.StringIO()
    w = csv.writer(f)
    w.writerow(['due', 'platform', 'number', 'name', 'video', 'cover', 'title', 'caption', 'link', 'views', 'likes'])
    for r in db.execute('SELECT * FROM post ORDER BY due IS NULL, due, slug, platform'):
        c = concept(r['slug'])
        s = f"{c['slug']}/{c['number']:03d}-{c['slug']}"
        w.writerow([r['due'] or '', r['platform'], c['number'], c['name'], s + '.mp4', s + '-cover.jpg', c['captions']['youtube_title'] if r['platform'] == 'youtube' else '',
                    caption(c, r['platform']), r['url'] or '', r['views'] if r['views'] is not None else '', r['likes'] if r['likes'] is not None else ''])
    return f.getvalue()


def schedule_ics(db):
    esc = lambda s: s.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')
    out = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//UNINVENTED//EN']
    for r in db.execute('SELECT * FROM post WHERE due IS NOT NULL AND url IS NULL ORDER BY due'):
        d = dt.datetime.fromisoformat(r['due'])   # floating local time: fires at that hour wherever you are
        out += ['BEGIN:VEVENT', f"UID:{r['slug']}-{r['platform']}@uninvented.local", f"DTSTAMP:{dt.datetime.now(dt.UTC):%Y%m%dT%H%M%SZ}", f'DTSTART:{d:%Y%m%dT%H%M%S}', 'DURATION:PT15M',
                'SUMMARY:' + esc(f"Post {concept(r['slug'])['name']} on {r['platform']}"), 'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:Post now', 'TRIGGER:PT0M', 'END:VALARM', 'END:VEVENT']
    return '\r\n'.join(out + ['END:VCALENDAR', ''])


def backup(db):
    """Consistent copy of the database plus concepts and finished videos (frames can be rendered again)."""
    d = DATA / 'backups'
    d.mkdir(parents=True, exist_ok=True)
    stamp = f'{dt.datetime.now():%Y%m%d-%H%M%S}'
    snap = d / f'{stamp}.db'
    with sqlite3.connect(snap) as s:
        db.backup(s)
    s.close()
    path = d / f'uninvented-{stamp}.tar.gz'
    with tarfile.open(path, 'w:gz') as t:
        t.add(snap, 'uninvented.db')
        t.add(ROOT / 'concepts', 'concepts')
        if OUT.exists():
            t.add(OUT, 'out')
    snap.unlink()
    return path


def restore(path):
    """Put a backup's database back. The current one is kept next to it."""
    with tarfile.open(path) as t:
        raw = t.extractfile('uninvented.db').read()
    tmp = DATA / 'restore.db'
    DATA.mkdir(exist_ok=True)
    tmp.write_bytes(raw)
    with sqlite3.connect(tmp) as c:
        ok = c.execute('PRAGMA integrity_check').fetchone()[0]
        c.execute('SELECT count(*) FROM post')
    c.close()
    if ok != 'ok':
        raise RuntimeError('The backup is damaged; nothing was changed')
    cur = DATA / 'uninvented.db'
    if cur.exists():
        cur.replace(DATA / f'before-restore-{dt.datetime.now():%Y%m%d-%H%M%S}.db')
    tmp.replace(cur)
