"""Zero-budget guard. Every production step names its tool here first; anything not listed as free is refused."""
FREE = {
    'blender': ('Blender (bpy)', 'GPL, runs locally'),
    'ffmpeg': ('FFmpeg', 'GPL/LGPL, runs locally'),
    'synth': ('Built-in sound synthesis', 'own code'),
    'pillow': ('Pillow type and compositing', 'open source, runs locally'),
    'archivo': ('Archivo typeface', 'SIL Open Font License'),
    'hanken': ('Hanken Grotesk typeface', 'SIL Open Font License'),
    'cc0': ('Sound recordings, room light and hand model', 'CC0, sources in assets/CREDITS.md'),
    'liquid': ('Water simulation', 'own code, compiled with gcc'),
    'sqlite': ('SQLite', 'public domain, local file'),
    'kokoro': ('Kokoro voice', 'Apache-2.0, runs locally'),
    'flite': ('Flite voice', 'open source, inside FFmpeg'),
    'none': ('No voice', 'captions only'),
    'manual': ('Manual upload', 'free on TikTok, Instagram and YouTube'),
}
BLOCKED = {
    'higgsfield': ('Higgsfield', 'Generation uses credits. The 2 free credits are left untouched; the trial and top-ups are off limits.'),
    'paid-api': ('Paid video, voice or music APIs', 'Needs your explicit permission.'),
    'cloud': ('Cloud hosting or databases', 'Not needed. Everything is local files and SQLite.'),
}


class BudgetError(RuntimeError):
    pass


def require_free(tool, db=None, what=''):
    if tool not in FREE:
        raise BudgetError(f'Refused: "{tool}" is not on the zero-cost list. {BLOCKED.get(tool, ("", ""))[1]}'.strip())
    if db is not None:
        db.execute('INSERT INTO ledger(tool, what, eur) VALUES (?, ?, 0)', (tool, what))
        db.commit()
