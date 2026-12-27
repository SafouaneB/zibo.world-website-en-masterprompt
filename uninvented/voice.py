"""Local text-to-speech. 'kokoro' (Apache-2.0 model, runs on the CPU) sounds natural and needs a one-time free
model download; 'flite' ships inside FFmpeg, works offline at once and sounds robotic; 'none' relies on captions."""
import subprocess
import tempfile
import wave
from pathlib import Path
import numpy as np
from .sound import SR

MODELS = Path(__file__).parent / 'data' / 'models'
MODEL, VOICES = MODELS / 'kokoro-v1.0.onnx', MODELS / 'voices-v1.0.bin'


def kokoro_ready():
    try:
        import kokoro_onnx  # noqa: F401
    except ImportError:
        return False
    return MODEL.exists() and VOICES.exists()


def resample(x, sr):
    return np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x)


def place(lines, clips):
    """Trim silence and start each clip on its cue, or just after the previous one if that is still speaking."""
    out, end = [], 0
    for l, x in zip(lines, clips):
        loud = np.flatnonzero(np.abs(x) > .01 * np.abs(x).max())
        x = x[max(0, loud[0] - SR // 50):loud[-1] + SR // 10]
        at = max(l.get('vo_at', l['at']), end)
        end = at + len(x) / SR + .1
        out.append((at, x / np.abs(x).max() * .8))
    return out


def speak(lines, engine='auto', voice='bm_george', speed=1.0):
    """Return (engine used, [(start, samples)])."""
    if engine == 'auto':
        engine = 'kokoro' if kokoro_ready() else 'none'
    lines = [l for l in lines if l.get('vo')]
    if engine == 'none' or not lines:
        return 'none', []
    out = []
    if engine == 'kokoro':
        if not kokoro_ready():
            raise RuntimeError(f'Kokoro is not installed. See "Voice" in uninvented/README.md. Expected {MODEL} and {VOICES}.')
        from kokoro_onnx import Kokoro
        k = Kokoro(str(MODEL), str(VOICES))
        for l in lines:
            x, sr = k.create(l['vo'], voice=voice, speed=speed, lang='en-gb' if voice[0] == 'b' else 'en-us')
            out.append((l['at'], resample(x, sr)))
    elif engine == 'flite':
        with tempfile.TemporaryDirectory() as d:
            for i, l in enumerate(lines):
                txt, w = Path(d, f'{i}.txt'), Path(d, f'{i}.wav')
                txt.write_text(l['vo'])
                subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'flite=textfile={txt}:voice=rms', '-ar', str(SR), '-ac', '1', str(w)], check=True)
                with wave.open(str(w)) as f:
                    out.append((l['at'], np.frombuffer(f.readframes(f.getnframes()), '<i2') / 32768))
    else:
        raise ValueError(f'unknown voice engine {engine}')
    return engine, place(lines, [x for _, x in out])
