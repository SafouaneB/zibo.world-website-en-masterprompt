"""Rendered frames + type + sound -> finished vertical video, cover, subtitles and a quality check."""
import json
import re
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from . import sound, voice

ROOT = Path(__file__).parent
FPS, W, H = 24, 1080, 1920
SAFE_TOP, SAFE_X = 230, 84      # clear of the TikTok, Reels and Shorts interface


def font(name, size):
    return ImageFont.truetype(str(ROOT / 'fonts' / f'{name}.ttf'), size)


def fit(text, size, width):
    while size > 40:
        f = font('Archivo-Black', size)
        if max(f.getlength(l) for l in text.split('\n')) <= width:
            return f
        size -= 4
    return font('Archivo-Black', size)


def ease(x):
    x = min(1, max(0, x))
    return 1 - (1 - x) ** 4


def overlay(img, concept, t):
    for l in concept['lines']:
        if not l['at'] <= t < l['to']:
            continue
        a = 1 if l['at'] == 0 else ease((t - l['at']) / .3)
        a = min(a, ease((l['to'] - t) / .15))
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        title = l.get('title')
        f = fit(l['text'], 230 if title else 112, W - 2 * SAFE_X)
        lead = int(f.size * 1.02)
        for i, row in enumerate(l['text'].split('\n')):
            d.text((SAFE_X, SAFE_TOP + i * lead + 46 * (1 - a)), row, font=f, fill=(255, 255, 255, int(255 * a)))
        if l.get('sub'):
            y = SAFE_TOP + lead * (l['text'].count('\n') + 1) + 26
            d.text((SAFE_X + 4, y), l['sub'], font=font('Archivo-Bold', 46), fill=(255, 255, 255, int(255 * a)))
            d.text((SAFE_X + 4, y + 60), concept['tagline'], font=font('Archivo-Bold', 46), fill=(255, 255, 255, int(215 * a)))
        img = Image.alpha_composite(img, layer)
    return img


def frame_image(concept, frames, i):
    img = Image.open(frames / f'{i:05d}.png').convert('RGBA').resize((W, H), Image.LANCZOS)
    return overlay(img, concept, i / FPS).convert('RGB')


def srt(concept):
    ts = lambda s: f'{int(s // 3600):02}:{int(s % 3600 // 60):02}:{int(s % 60):02},{round(s % 1 * 1000):03}'
    out = []
    for i, l in enumerate(concept['lines'], 1):
        text = l.get('vo') or ' '.join(filter(None, [l['text'].replace('\n', ' '), l.get('sub')]))
        out.append(f"{i}\n{ts(l['at'])} --> {ts(l['to'])}\n{text}\n")
    return '\n'.join(out)


def caption(concept, platform):
    return concept['captions'][platform] + '\n\n' + ' '.join('#' + h for h in concept['hashtags'])


def package(concept, frames, out, engine='auto', cover_at=None):
    """Write the publish-ready folder and return the quality report."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    n = round(concept['seconds'] * FPS)
    missing = [i for i in range(n) if not (frames / f'{i:05d}.png').exists()]
    if missing:
        raise RuntimeError(f'{len(missing)} of {n} frames are not rendered yet')
    used, vo = voice.speak(concept['lines'], engine)
    if vo and vo[-1][0] + len(vo[-1][1]) / sound.SR > concept['seconds']:
        raise RuntimeError('The voice runs past the end of the film; shorten a "vo" line')
    wav = frames / 'mix.wav'
    sound.save(wav, sound.mix(concept, vo))
    slug = f"{concept['number']:03d}-{concept['slug']}"
    mp4, tmp = out / f'{slug}.mp4', out / f'.{slug}.part.mp4'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', str(wav),
                          '-vf', 'noise=alls=3:allf=t,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-maxrate', '12M', '-bufsize', '24M',
                          '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-af', 'acompressor=threshold=-24dB:ratio=3:attack=4:release=150:makeup=4,loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=-1.5dB:level=false', '-ar', '48000',
                          '-c:a', 'aac', '-b:a', '192k', '-t', str(concept['seconds']), '-movflags', '+faststart', str(tmp)], stdin=subprocess.PIPE)
    try:
        for i in range(n):
            p.stdin.write(frame_image(concept, frames, i).tobytes())
    finally:
        p.stdin.close()
        code = p.wait()
    if code:
        raise RuntimeError(f'ffmpeg failed with code {code}')
    tmp.replace(mp4)
    title = next(l for l in concept['lines'] if l.get('title'))
    frame_image(concept, frames, round((cover_at or (title['at'] + title['to']) / 2) * FPS)).save(out / f'{slug}-cover.jpg', quality=93)
    (out / f'{slug}.srt').write_text(srt(concept))
    for k in ('tiktok', 'instagram', 'youtube'):
        head = concept['captions']['youtube_title'] + '\n\n' if k == 'youtube' else ''
        (out / f'{slug}-{k}.txt').write_text(head + caption(concept, k) + '\n')
    return {**check(mp4, concept), 'voice': used, 'file': str(mp4)}


def check(mp4, concept):
    """Measure the finished file against what the platforms expect."""
    j = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(mp4)]))
    v = next(s for s in j['streams'] if s['codec_type'] == 'video')
    a = next(s for s in j['streams'] if s['codec_type'] == 'audio')
    e = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(mp4), '-af', 'ebur128=peak=true', '-vf', 'blackdetect=d=0.2', '-f', 'null', '-'], capture_output=True, text=True).stderr
    tail = e[e.rfind('Summary:'):]
    lufs, peak = float(re.search(r'I:\s+(-?[\d.]+) LUFS', tail)[1]), float(re.search(r'Peak:\s+(-?[\d.]+) dBFS', tail)[1])
    dur, mb = float(j['format']['duration']), int(j['format']['size']) / 1e6
    tests = {
        '1080x1920 H.264, 4:2:0': (v['width'], v['height'], v['codec_name'], v['pix_fmt']) == (W, H, 'h264', 'yuv420p'),
        'AAC sound, 48 kHz': (a['codec_name'], a['sample_rate']) == ('aac', '48000'),
        'length matches the script': abs(dur - concept['seconds']) < .1,
        'loudness near -14 LUFS': abs(lufs + 14) <= 2,
        'no clipping': peak <= -.5,
        'no black gaps': 'black_start' not in e,
        'under 100 MB': mb < 100,
    }
    return {'ok': all(tests.values()), 'tests': tests, 'seconds': round(dur, 2), 'mb': round(mb, 1), 'lufs': lufs, 'peak_db': peak}
