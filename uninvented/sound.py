"""Sound design: effects synthesised with NumPy, plus CC0 field recordings from assets/sound (see assets/CREDITS.md)."""
import subprocess
import wave
from functools import lru_cache
from pathlib import Path
import numpy as np

SR = 48000
rng = np.random.default_rng(11)


def T(d):
    return np.arange(int(d * SR)) / SR


def band(x, lo, hi):
    """Band-pass with soft edges, via FFT."""
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (lo / np.maximum(f, 1)) ** 6) / (1 + (f / hi) ** 6)
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def norm(x, p=.9):
    return x / (np.abs(x).max() + 1e-9) * p


@lru_cache
def recording(name):
    """A field recording as stereo samples, peak-normalised."""
    p = Path(__file__).parent / 'assets' / 'sound' / f'{name}.ogg'
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(p), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'])
    x = np.frombuffer(raw, '<f4').reshape(-1, 2).copy()
    return x / np.abs(x).max() * .9


def looped(name, n):
    """A recording stretched to n samples by overlapping repeats."""
    x = recording(name)
    k = SR // 2
    ramp = np.linspace(0, 1, k)[:, None]
    while len(x) < n:
        y = recording(name)
        x = np.concatenate([x[:-k], x[-k:] * (1 - ramp) + y[:k] * ramp, y[k:]])
    return x[:n]


def drone(m, total):
    """Low, slow chord that swells between start and end; stays under the weather."""
    t = T(total)
    x = np.zeros(len(t))
    for i, (semi, g) in enumerate(((0, 1), (7, .55), (12, .5), (14, .28), (19, .22), (24, .12))):
        f = 440 * 2 ** ((m['key'] + semi - 69) / 12)
        for d in (-.12, .13):
            x += g * np.sin(2 * np.pi * (f + d) * t + i) * (1 + .25 * np.sin(2 * np.pi * (.07 + .023 * i) * t + i))
    env = np.interp(t, [m['start'], m['start'] + 2.2, m['end'] - 1.2, m['end']], [0, 1, 1, 0])
    return norm(x * env, .5)


def whoosh():
    t = T(.7)
    n = rng.standard_normal(len(t))
    k = t / t[-1]
    return norm((band(n, 200, 900) * (1 - k) + band(n, 700, 3500) * k) * np.sin(np.pi * k ** 1.6) ** 2)


def ping(t, f, decay):
    return np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t * decay)


def clink():
    t = T(.35)
    return norm(sum(ping(t, f, 22 + f / 260) / (i + 1) for i, f in enumerate((1450, 2730, 4310, 6120))) + .5 * ping(t, 160, 45))


def smash():
    t = T(1.6)
    x = band(rng.standard_normal(len(t)), 1200, 11000) * np.exp(-t * 26) * 1.3 + ping(t, 95, 26) * .8
    for i in range(46):   # individual pieces ringing and settling
        d = 0 if i < 14 else rng.exponential(.22)
        s = int(min(d, 1.3) * SR)
        q = t[:len(t) - s]
        x[s:] += ping(q, rng.uniform(1700, 7800), rng.uniform(22, 70)) * rng.uniform(.1, .42) * np.exp(-d * 2.2)
    return norm(np.tanh(x * 1.2))


def click():
    t = T(.22)
    x = band(rng.standard_normal(len(t)), 900, 6000) * np.exp(-t * 420) + ping(t, 210, 48) * .8
    s = int(.085 * SR)
    x[s:] += (band(rng.standard_normal(len(t)), 1400, 7000) * np.exp(-t * 520))[:-s] * .6
    return norm(x)


def ratchet():
    x = np.zeros(int(.6 * SR))
    for k in range(11):
        c = click()[:int(.03 * SR)] * (.55 + .45 * (k % 2))
        s = int(k * .047 * SR)
        x[s:s + len(c)] += c
    return norm(x, .8)


def thunder():
    t = T(3.2)
    n = rng.standard_normal(len(t))
    wob = 1 + .7 * band(rng.standard_normal(len(t)), .5, 7) / .02 * .1
    return norm(np.tanh(band(n, 35, 260) / .06 * np.exp(-t * 1.3) * np.clip(wob, .2, 2) + band(n, 900, 6000) * np.exp(-t * 17) * 1.6))


def shimmer():
    t = T(2.4)
    x = np.zeros(len(t))
    for i, m in enumerate((84, 88, 91, 96, 100, 103)):
        s = int(i * .09 * SR)
        x[s:] += ping(t[:len(t) - s], 440 * 2 ** ((m - 69) / 12), 2.6) * .3
    return norm(x, .7)


def rain(d):
    n = int(d * SR)
    x = band(rng.standard_normal(n), 700, 9000) * .5
    q = T(.03)
    for s in rng.integers(0, n - len(q), int(d * 170)):
        x[s:s + len(q)] += np.sin(2 * np.pi * rng.uniform(900, 3800) * q) * np.exp(-q * 260) * rng.uniform(.1, .7)
    return norm(np.tanh(x / (4 * x.std())), .5)


def music(m, total):
    """Small mallet-and-bass loop: I  vi  IV  V in the concept's key."""
    x = np.zeros(int(total * SR))
    beat = 60 / m['bpm']
    prog = [(0, 4, 7), (-3, 0, 4), (5, 9, 12), (7, 11, 14)]
    pat = [0, 1, 2, 1, 0, 2, 1, 2]
    soft = m.get('soft')

    def put(at, y):
        s = int(at * SR)
        if s < len(x):
            y = y[:len(x) - s]
            x[s:s + len(y)] += y
    t, i = m['start'], 0
    while t < m['end'] - .05:
        ch = prog[(i // 8) % 4]
        f = 440 * 2 ** ((m['key'] + 12 + ch[pat[i % 8]] - 69) / 12)
        q = T(.6 if not soft else 1.3)
        put(t, (np.sin(2 * np.pi * f * q) + .35 * np.sin(2 * np.pi * 3.93 * f * q) * np.exp(-q * 22)) * np.exp(-q * (9 if not soft else 3.5)) * .34)
        if i % 4 == 0:
            q = T(.5)
            fb = 440 * 2 ** ((m['key'] - 12 + ch[0] - 69) / 12)
            put(t, np.tanh(1.6 * np.sin(2 * np.pi * fb * q)) * np.exp(-q * 5) * .4)
            if not soft:
                q = T(.25)
                put(t, np.sin(2 * np.pi * (48 * q + 5 * (1 - np.exp(-q * 32)))) * np.exp(-q * 15) * .75)
        if not soft and i % 4 == 2:
            q = T(.12)
            put(t, band(rng.standard_normal(len(q)), 1500, 8000) * np.exp(-q * 42) * .35)
        t += beat / 2
        i += 1
    e, f = int(m['end'] * SR), int(.35 * SR)
    env = np.ones(len(x))
    env[e:] = 0
    env[max(0, e - f):e] = np.linspace(1, 0, e - max(0, e - f))
    return x * env


LIB = dict(whoosh=whoosh, clink=clink, smash=smash, click=click, ratchet=ratchet, thunder=thunder, shimmer=shimmer)


def mix(concept, voice=()):
    """Return stereo float audio. voice: [(start, mono samples at SR)]."""
    d = concept['seconds']
    n = int(d * SR)
    fx, bed = np.zeros((n, 2)), (drone if concept['music'].get('style') == 'drone' else music)(concept['music'], d) * concept['music']['gain'] if concept.get('music') else np.zeros(n)
    for a in concept.get('ambience', []):
        px, py = zip(*a['points'])
        level = np.interp(np.arange(n) / SR, px, py)
        if a.get('file'):
            y = looped(a['file'], n)
            if a.get('to_hz'):
                y = np.stack([band(y[:, c], a.get('from_hz', 30), a['to_hz']) for c in (0, 1)], 1)
            fx += norm(y, .6) * level[:, None]
        else:
            assert a['sound'] == 'rain', f"unknown ambience {a['sound']}"
            bed = bed + rain(d) * level
    for i, e in enumerate(concept['events']):
        if e.get('file'):
            s = int(e['at'] * SR)
            y = recording(e['file'])[:int(min(e.get('for', 99), d - e['at']) * SR)] * e['gain']
            if e.get('reverse'):
                y = y[::-1].copy()
            k = min(len(y), int(e.get('fade', .4) * SR))
            y[-k:] = y[-k:] * np.linspace(1, 0, k)[:, None]
            fx[s:s + len(y)] += y
            continue
        name, rev = e['sound'].removesuffix('_reversed'), e['sound'].endswith('_reversed')
        y = LIB[name]() * e['gain']
        y = y[::-1] if rev else y
        s = int(e['at'] * SR)
        y = y[:n - s]
        pan = .5 + .14 * (-1) ** i
        fx[s:s + len(y), 0] += y * np.sqrt(1 - pan) * 1.4
        fx[s:s + len(y), 1] += y * np.sqrt(pan) * 1.4
    vo = np.zeros(n)
    for at, y in voice:
        s = int(at * SR)
        y = y[:n - s]
        vo[s:s + len(y)] += y
    k = int(.12 * SR)   # duck everything else while the voice speaks
    duck = 1 - .82 * np.clip(np.convolve(np.abs(vo) > .02, np.ones(k) / k, 'same') * 3, 0, 1) if voice else np.ones(n)
    out = (fx * .8 + bed[:, None]) * duck[:, None] + vo[:, None]
    out[:96] *= np.linspace(0, 1, 96)[:, None]
    out[-96:] *= np.linspace(1, 0, 96)[:, None]
    return np.tanh(out * .9)


def save(path, x):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(x.shape[1] if x.ndim > 1 else 1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
