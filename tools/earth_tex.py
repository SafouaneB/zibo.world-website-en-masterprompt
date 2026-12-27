import json, sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import zoom, gaussian_filter
W, H = 4096, 2048; g = json.load(open(sys.argv[1])); m = Image.new('L', (W, H)); d = ImageDraw.Draw(m)
fs = g['features'] if 'features' in g else [g]
for f in fs:
    G = f['geometry']; 
    for poly in (G['coordinates'] if G['type'] == 'MultiPolygon' else [G['coordinates']]):
        for i, r in enumerate(poly): d.polygon([((x + 180) / 360 * W, (90 - y) / 180 * H) for x, y in r], fill=0 if i else 255)
rng = np.random.default_rng(4)
def noise(o0, n, p=.55):
    a = np.zeros((H, W), 'f'); 
    for k in range(n): h = o0 * 2 ** k; t = rng.random((h + 1, 2 * h + 1)); t[:, -1] = t[:, 0]; z = zoom(t, (H / (h + 1), W / (2 * h + 1)), order=1 if h > 200 else 3)[:H, :W]; a += p ** k * z
    return (a - a.min()) / (a.max() - a.min())
L = np.asarray(m, 'f') / 255; lat = np.abs(np.linspace(90, -90, H))[:, None]; n = noise(8, 8); n2 = noise(6, 7)
C = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], 'f')
mix = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[..., None]
shelf = np.clip(gaussian_filter(L, 9) * 2.2, 0, 1); sea = mix(C('#0a2f63'), C('#1f7fa8'), shelf * .8 + (n2 - .5) * .3)
dry = np.exp(-((lat - 24) / 9) ** 2) * 1.2 + (n - .55) * 2.2; land = mix(C('#4d8a4a'), C('#c9a86a'), dry); land = mix(land, C('#6f8f5a'), (lat - 48) / 14 + (n2 - .5)); land = mix(land, C('#f1f5f6'), (lat - 64) / 7 + (n - .5) * 2)
land *= (.82 + .36 * n)[..., None]; img = mix(sea, land, L); img = mix(img, C('#eef4f7'), np.where(lat > 78, (lat - 78) / 5, 0) * np.ones((1, W)))
y = np.linspace(0, 1, H)[:, None]; wx = (noise(5, 5) - .5) * 260; ii = np.clip(np.arange(H)[:, None] + wx, 0, H - 1).astype(int); jj = (np.arange(W)[None] + (noise(5, 5) - .5) * 420).astype(int) % W
c = noise(10, 8, .62)[ii, jj]; c = np.clip((c - .50) * 4.2, 0, 1) ** 1.2 * .95
Image.fromarray(np.clip(img, 0, 255).astype('u1')).save(sys.argv[2] + '/earth.png'); Image.fromarray((c * 255).astype('u1')).save(sys.argv[2] + '/clouds.png')
