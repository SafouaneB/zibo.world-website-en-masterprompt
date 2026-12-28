"""python -m uninvented audit | render <slug> | package <slug> | make <slug> | brand | dashboard | export | backup | restore <file>"""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from . import brand, store
from .budget import BudgetError, require_free


def render(slug, scale=None):
    db, c = store.connect(), store.concept(slug)
    miss = brand.gaps(brand.plan(c))
    if miss and not c.get('predates_standard'):
        raise RuntimeError(f'{slug} does not meet BRAND.md yet: {"; ".join(miss)}')
    require_free('blender', db, f'render {slug}')
    store.set_video(db, slug, 'rendering')
    out = store.DATA / 'frames' / slug
    r = subprocess.run([sys.executable, str(store.ROOT / 'scenes' / f'{slug}.py'), str(out), *(['--scale', str(scale)] if scale else [])])
    if r.returncode:
        store.set_video(db, slug, 'failed')
        sys.exit(f'Rendering {slug} stopped. Finished frames are kept; run it again to continue.')
    store.set_video(db, slug, 'rendered')
    return c


def package(slug, voice):
    from . import edit
    db, c = store.connect(), store.concept(slug)
    for t in ('pillow', 'hanken' if c.get('look') == 'film' else 'archivo', 'synth', 'cc0', 'ffmpeg'):
        require_free(t, db, f'edit {slug}')
    if voice != 'auto':
        require_free(voice, db, f'voice {slug}')
    rep = edit.package(c, store.DATA / 'frames' / slug, store.OUT / slug, voice)
    rep['file'] = Path(rep['file']).name
    (store.OUT / slug / 'report.json').write_text(json.dumps(rep, indent=1) + '\n')
    store.set_video(db, slug, 'ready' if rep['ok'] else 'check failed', rep)
    print(json.dumps(rep, indent=1))
    return rep['ok']


def main():
    p = argparse.ArgumentParser(prog='python -m uninvented', description=__doc__)
    s = p.add_subparsers(dest='cmd', required=True)
    s.add_parser('audit')
    s.add_parser('brand')
    for n in ('render', 'package', 'make'):
        q = s.add_parser(n)
        q.add_argument('slug')
        if n != 'package':
            q.add_argument('--scale', type=int, help='render size in percent of 1080x1920 (default 100; anything smaller is a draft and fails the brand check)')
        if n != 'render':
            q.add_argument('--voice', default='auto', choices=['auto', 'kokoro', 'flite', 'none'])
    s.add_parser('dashboard').add_argument('--port', type=int, default=8420)
    s.add_parser('export')
    s.add_parser('backup')
    s.add_parser('restore').add_argument('file')
    a = p.parse_args()
    if a.cmd == 'audit':
        from .audit import audit
        for name, ok, note in audit():
            print(f"{'yes' if ok else 'no ':3}  {name:26}{note}")
    if a.cmd == 'brand':
        for c in store.concepts():
            f = store.OUT / c['slug'] / 'report.json'
            rules = (json.loads(f.read_text()).get('brand', {}) if f.exists() else {}) | brand.plan(c)
            miss = brand.gaps(rules) + ([] if brand.NATIVE in rules else [brand.NATIVE + ' (not measured yet)'])
            print(f"No. {c['number']:03d} {c['name']}: " + ('meets the standard' if not miss else 'missing: ' + '; '.join(miss)))
    if a.cmd in ('render', 'make'):
        render(a.slug, a.scale)
    if a.cmd in ('package', 'make'):
        sys.exit(0 if package(a.slug, a.voice) else 1)
    if a.cmd == 'dashboard':
        from .dashboard import serve
        serve(a.port)
    if a.cmd == 'export':
        db = store.connect()
        store.OUT.mkdir(exist_ok=True)
        (store.OUT / 'schedule.csv').write_text(store.schedule_csv(db), newline='')
        (store.OUT / 'schedule.ics').write_text(store.schedule_ics(db), newline='')
        print(f'Wrote schedule.csv and schedule.ics to {store.OUT}')
    if a.cmd == 'backup':
        print(store.backup(store.connect()))
    if a.cmd == 'restore':
        store.restore(a.file)
        print('Restored.')


if __name__ == '__main__':
    try:
        main()
    except (KeyError, BudgetError, RuntimeError, ValueError, OSError) as e:
        sys.exit(str(e.args[0]) if e.args else repr(e))
