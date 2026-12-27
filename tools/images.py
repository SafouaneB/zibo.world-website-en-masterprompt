"""Rendered PNGs -> WebP in public/art, plus the share image and touch icon.  python images.py <render dir> <public dir>"""
import sys, glob, os
from PIL import Image, ImageDraw, ImageFont
R, P = sys.argv[1], sys.argv[2]; A = P + '/art'; os.makedirs(A, exist_ok=True)
for f in glob.glob(R + '/*.png'):
    n = os.path.basename(f)[:-4]; i = Image.open(f)
    if n == 'earth': i = i.crop(i.getbbox()).resize((1500, 1500), Image.LANCZOS)
    if n == 'fly-classic': i = i.resize((620, 620), Image.LANCZOS)
    i.save(f'{A}/{n}.webp', quality=86 if n.startswith('hero') else 84, method=6)
o = Image.new('RGB', (2200, 1240), '#040a17'); e = Image.open(R + '/earth.png').resize((1700, 1700)); o.paste(e, (930, 330), e); h = Image.open(R + '/hero.png'); o.paste(h, (0, 0), h); o = o.crop((0, 42, 2200, 1197)).resize((1200, 630), Image.LANCZOS)
d = ImageDraw.Draw(o); T = sys.argv[3]
def font(s, w, name='unbounded'): f = ImageFont.truetype(f'{T}/{name}.ttf', s); f.set_variation_by_axes([w]); return f
d.text((56, 150), 'EARTH\nIS WEIRD.', font=font(84, 900), fill='#f5f7fa', spacing=4); d.text((60, 380), 'One alien. One planet.\nEight billion questions.', font=font(30, 600, 'figtree'), fill='#dfe7f0'); d.text((60, 545), 'ZIBO.World', font=font(34, 800), fill='#a3cd94'); o.save(P + '/og.jpg', quality=88)
i = Image.new('RGB', (180, 180), '#f47c20'); z = Image.open(R + '/face-neutral.png').resize((200, 200), Image.LANCZOS); i.paste(z, (-10, 0), z); i.save(P + '/apple-touch-icon.png')
