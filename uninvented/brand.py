"""The measurable half of BRAND.md."""
import struct

W, H = 1080, 1920
KINDS = ('macro', 'product', 'everyday')
NATIVE = 'native 1080x1920 frames'


def lengths(c):
    ends = [s['at'] for s in c['shots'][1:]] + [c['seconds']]
    return [b - s['at'] for s, b in zip(c['shots'], ends)]


def plan(c):
    """Check what can be judged before rendering. Returns {rule: passed}."""
    shots, d = c.get('shots') or [], c['seconds']
    kinds = [s['kind'] for s in shots]
    for k in kinds:
        if k not in KINDS:
            raise ValueError(f'{c["slug"]}: unknown shot kind {k!r}; use {", ".join(KINDS)}')
    sizes = lengths(c) if shots else []
    if shots and (shots[0]['at'] != 0 or min(sizes) <= 0):
        raise ValueError(f'{c["slug"]}: shots must start at 0 and be in order')
    studio = sum(n for s, n in zip(shots, sizes) if s['place'] == 'studio')
    return {
        'photorealistic film look': c.get('look') == 'film',
        'impossible function within 2 s': c.get('reveal', 99) <= 2,
        'human interaction': any(s.get('human') for s in shots) or bool(c.get('no_human')),
        'macro and everyday shots': {'macro', 'everyday'} <= set(kinds),
        'no three alike in a row': bool(shots) and not any(len(set(kinds[i:i + 3])) == 1 for i in range(len(kinds) - 2)),
        'studio at most half the film': bool(shots) and studio <= d / 2,
        'short lines, one title': all(len(l['text'].split()) <= 6 for l in c['lines']) and sum(bool(l.get('title')) for l in c['lines']) == 1,
        'fictional disclosure': 'fictional' in c.get('disclosure', '').lower() and all('fictional' in c['captions'][k].lower() for k in ('tiktok', 'instagram', 'youtube')),
        '12 to 20 seconds': 12 <= d <= 20,
        'closing shot of 2 s or more': bool(shots) and sizes[-1] >= 2,
    }


def png_size(path):
    with open(path, 'rb') as f:
        head = f.read(24)
    if head[:8] != b'\x89PNG\r\n\x1a\n' or len(head) < 24:
        raise RuntimeError(f'{path} is not a complete PNG; delete it and render again')
    return struct.unpack('>II', head[16:24])


def native(paths):
    """True if every frame is full size. Refuses a mix, which would make the picture jump in sharpness."""
    sizes = {png_size(p) for p in paths}
    if len(sizes) > 1:
        raise RuntimeError(f'Frames have different sizes: {sorted(sizes)}. Delete the ones you do not want and render again')
    return sizes == {(W, H)}


def gaps(rules):
    return [k for k, ok in rules.items() if not ok]
