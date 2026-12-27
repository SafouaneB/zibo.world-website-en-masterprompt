"""What can this machine produce for nothing? Only checks; installs nothing."""
import importlib.metadata as md
import os
import shutil
import subprocess
from . import voice


def audit():
    def v(p):
        try:
            return md.version(p)
        except md.PackageNotFoundError:
            return None
    ff = shutil.which('ffmpeg')
    enc = subprocess.run([ff, '-hide_banner', '-encoders'], capture_output=True, text=True).stdout if ff else ''
    gpu = shutil.which('nvidia-smi') is not None
    free = shutil.disk_usage(os.path.dirname(__file__)).free / 1e9
    return [
        ('3D animation', bool(v('bpy')), f"Blender {v('bpy')} (Python module)" if v('bpy') else 'pip install -r uninvented/requirements.txt'),
        ('Editing and export', 'libx264' in enc, 'FFmpeg with H.264' if 'libx264' in enc else 'Install FFmpeg with libx264'),
        ('Type and compositing', bool(v('pillow')), f"Pillow {v('pillow')}"),
        ('Music and effects', bool(v('numpy')), 'Synthesised here, no licences needed'),
        ('Natural voice', voice.kokoro_ready(), 'Kokoro, local' if voice.kokoro_ready() else 'Model not installed; films run on captions'),
        ('AI video on this machine', gpu, 'NVIDIA GPU found' if gpu else 'No GPU, so local AI video models are not practical'),
        ('Processor', True, f'{os.cpu_count()} cores'),
        ('Free disk', free > 3, f'{free:.0f} GB'),
    ]
