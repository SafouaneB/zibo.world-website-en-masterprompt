"""python -m unittest uninvented.test_uninvented"""
import sqlite3
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock
import numpy as np
from PIL import Image
from . import __main__ as cli
from . import brand, dashboard, edit, sound, store, voice
from .budget import BudgetError, require_free


class Studio(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p = mock.patch.object(store, 'DATA', Path(self.tmp.name))
        p.start()
        self.addCleanup(p.stop)
        self.db = store.connect()
        self.addCleanup(self.db.close)

    def test_budget_refuses_everything_not_free(self):
        for t in ('higgsfield', 'paid-api', 'cloud', 'anything-new'):
            with self.assertRaises(BudgetError):
                require_free(t, self.db)
        require_free('blender', self.db, 'x')
        self.assertEqual(self.db.execute('SELECT count(*), sum(eur) FROM ledger').fetchone()[:], (1, 0))

    def test_ledger_cannot_hold_a_cost(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO ledger(tool, eur) VALUES ('x', 0.01)")

    def test_concepts_are_consistent(self):
        for c in store.concepts():
            with self.subTest(c['slug']):
                for a, b in zip(c['lines'], c['lines'][1:]):
                    self.assertLessEqual(a['to'], b['at'])
                self.assertLessEqual(c['lines'][-1]['to'], c['seconds'])
                self.assertEqual(sum(bool(l.get('title')) for l in c['lines']), 1)
                for x in c['events'] + c['ambience']:
                    if x.get('file'):
                        self.assertTrue((store.ROOT / 'assets' / 'sound' / f"{x['file']}.ogg").exists())
                        self.assertIn(x['file'] + '.ogg', (store.ROOT / 'assets' / 'CREDITS.md').read_text())
                    else:
                        self.assertIn(x['sound'].removesuffix('_reversed'), {*sound.LIB, 'rain'})
                self.assertRegex(' '.join(c['captions'].values()).lower(), "fictional|doesn't exist")
                if c.get('look') == 'film':
                    self.assertIn('fictional', c['disclosure'].lower())
                self.assertLessEqual(len(c['captions']['youtube_title']), 100)
                self.assertLessEqual(len(edit.caption(c, 'instagram')), 2200)
                src = (store.ROOT / 'scenes' / f"{c['slug']}.py").read_text()
                self.assertIn(f"SECONDS = {c['seconds']}", src)

    def test_brand_standard(self):
        good = {**store.concept('rainjar'), 'reveal': .5, 'shots': [
            {'at': 0, 'kind': 'macro', 'place': 'kitchen', 'human': True}, {'at': 5, 'kind': 'everyday', 'place': 'kitchen'}, {'at': 12, 'kind': 'product', 'place': 'studio'}]}
        self.assertEqual(brand.gaps(brand.plan(good)), [])
        k = [{'at': i * 5, 'kind': 'macro', 'place': 'studio'} for i in range(3)]
        self.assertEqual(brand.gaps(brand.plan({**good, 'reveal': 6, 'seconds': 30, 'shots': k, 'disclosure': ''})), [
            'impossible function within 2 s', 'human interaction', 'macro and everyday shots', 'no three alike in a row', 'studio at most half the film', 'fictional disclosure', '12 to 20 seconds'])
        for c in store.concepts():   # only the first two films may fall short
            self.assertTrue(not brand.gaps(brand.plan(c)) or c.get('predates_standard') and c['number'] <= 2, c['slug'])

    def test_new_film_below_standard_is_not_rendered(self):
        bad = {**store.concept('undo')}
        del bad['predates_standard']
        with mock.patch.object(store, 'concept', return_value=bad), mock.patch.object(cli.subprocess, 'run') as run:
            with self.assertRaisesRegex(RuntimeError, 'BRAND.md'):
                cli.render('undo')
            run.assert_not_called()

    def test_native_frames(self):
        d, p = Path(self.tmp.name), []
        for i, size in enumerate([(1080, 1920), (1080, 1920), (648, 1152)]):
            p.append(d / f'{i}.png')
            Image.new('RGB', size).save(p[-1])
        self.assertTrue(brand.native(p[:2]))
        self.assertFalse(brand.native(p[2:]))
        with self.assertRaises(RuntimeError):
            brand.native(p)

    def test_sound_has_exact_length_and_never_clips(self):
        c = store.concept('undo')
        m = sound.mix(c, [(1.0, np.ones(sound.SR) * .5), (c['seconds'] - .1, np.ones(sound.SR) * .5)])
        self.assertEqual(m.shape, (round(c['seconds'] * sound.SR), 2))
        self.assertLess(np.abs(m).max(), 1)

    def test_voice_lines_never_overlap(self):
        t = np.sin(np.arange(sound.SR * 2) * .05)
        a, b = voice.place([{'at': 1.0}, {'at': 2.0}], [t, t])
        self.assertEqual(a[0], 1.0)
        self.assertGreater(b[0], a[0] + len(a[1]) / sound.SR)

    def test_schedule_and_calendar(self):
        store.set_post(self.db, 'undo', 'tiktok', due='2027-01-05T18:00')
        self.assertIn('2027-01-05T18:00,tiktok,1,UNDO', store.schedule_csv(self.db))
        self.assertIn('DTSTART:20270105T180000', store.schedule_ics(self.db))
        store.set_post(self.db, 'undo', 'tiktok', due='2027-01-05T18:00', url='https://example.com/v')
        self.assertNotIn('VEVENT', store.schedule_ics(self.db))
        with self.assertRaises(ValueError):
            store.set_post(self.db, 'undo', 'tiktok', url='javascript:alert(1)')
        with self.assertRaises(ValueError):
            store.set_post(self.db, 'undo', 'tiktok', due='tomorrow')

    def test_backup_restore(self):
        store.set_post(self.db, 'undo', 'youtube', views='1200')
        f = store.backup(self.db)
        store.set_post(self.db, 'undo', 'youtube', views='1')
        self.db.close()
        store.restore(f)
        db = store.connect()
        self.assertEqual(db.execute("SELECT views FROM post WHERE slug='undo' AND platform='youtube'").fetchone()[0], 1200)
        db.close()

    def test_dashboard_is_local_only(self):
        s = ThreadingHTTPServer(('127.0.0.1', 0), dashboard.Handler)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        u = f'http://127.0.0.1:{s.server_address[1]}'
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def go(path, data=None, **h):
            try:
                r = op.open(urllib.request.Request(u + path, data, h))
            except urllib.error.HTTPError as x:
                r = x
            with r:
                return r.status, r.read().decode(errors='replace')
        self.assertIn('RAIN JAR', go('/')[1])
        self.assertEqual(go('/', Host='evil.example')[0], 403)
        body = b'slug=undo&platform=tiktok&due=2027-01-05T18:00&url=&views=&likes='
        self.assertEqual(go('/post', body)[0], 403)
        self.assertEqual(go('/post', body, Origin='https://evil.example')[0], 403)
        self.assertEqual(go('/post', body, Origin=u)[0], 200)
        self.assertEqual(self.db.execute("SELECT due FROM post WHERE slug='undo' AND platform='tiktok'").fetchone()[0], '2027-01-05T18:00')
        self.assertEqual(go('/post', body.replace(b'2027-01-05T18:00', b'soon'), Origin=u)[0], 400)
        self.assertEqual(go('/out/../store.py')[0], 404)
        self.assertEqual(go('/font/Archivo-Bold.ttf', Range='bytes=0-9')[0], 206)


if __name__ == '__main__':
    unittest.main()
