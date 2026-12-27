"""ZIBO, built from signed distance fields. Run through build_glb.py / render.py (Blender's bpy)."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix, Euler
from skimage.measure import marching_cubes

# ---------- SDF helpers ----------
V = lambda *a: np.array(a, 'f')
def ell(P, c, r, R=None):
    q = P - V(*c)
    if R is not None: q = q @ np.array(R, 'f')
    r = V(*r); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def cap(P, a, b, ra, rb=None):
    rb = ra if rb is None else rb; a = V(*a); b = V(*b); ba = b - a
    h = np.clip(((P - a) @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(P - a - h[..., None] * ba, axis=-1) - (ra + (rb - ra) * h)
def rbox(P, c, s, r=.01, R=None):
    q = P - V(*c)
    if R is not None: q = q @ np.array(R, 'f')
    q = np.abs(q) - (V(*s) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
def chain(P, pts, rs, k=.03):
    d = None
    for i in range(len(pts) - 1):
        c = cap(P, pts[i], pts[i + 1], rs[i], rs[i + 1]); d = c if d is None else smin(d, c, k)
    return d
def rot(x=0, y=0, z=0): return np.array(Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix(), 'f')

# ---------- materials ----------
MATS = {}
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)
def mat(name, col, rough=.6, metal=0., emit=0., bump=0., scale=60., sss=0., coat=0., alpha=1.):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']; I = b.inputs
    I['Base Color'].default_value = (*lin(col), 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
    if emit: I['Emission Color'].default_value = (*lin(col), 1); I['Emission Strength'].default_value = emit
    if sss: I['Subsurface Weight'].default_value = sss; I['Subsurface Radius'].default_value = (.35, .8, .3); I['Subsurface Scale'].default_value = .05
    if coat: I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .05
    if alpha < 1: I['Alpha'].default_value = alpha
    if bump:
        t = n.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 4
        c = n.nodes.new('ShaderNodeTexCoord'); n.links.new(c.outputs['Object'], t.inputs['Vector'])
        u = n.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .01
        n.links.new(t.outputs['Fac'], u.inputs['Height']); n.links.new(u.outputs['Normal'], I['Normal'])
    MATS[name] = m; return m

def materials():
    return dict(
        skin=mat('skin', '#74bd7f', .5, sss=.18, bump=.05, scale=22), lash=mat('lash', '#0b0f14', .35), brow=mat('brow', '#2f4a34', .7),
        white=mat('eyewhite', '#ece9ea', .08, coat=1), rim=mat('irisrim', '#081a30', .1, coat=1), iris=mat('iris', '#0f4a63', .1, coat=1), pupil=mat('pupil', '#02050c', .05, coat=1),
        spark=mat('spark', '#ffffff', .3, emit=1.6), dark=mat('mouthdark', '#1c2a1e', .6), teeth=mat('teeth', '#e9e6dc', .3),
        foam=mat('foam', '#26272c', .95, bump=.8, scale=160), orange=mat('orange', '#ee6c17', .45, bump=.05), logo=mat('logo', '#f3ece2', .5), black=mat('blackmetal', '#17191f', .35, .4),
        beige=mat('vest', '#b0926d', .85, bump=.22, scale=170), seam=mat('seam', '#8d7252', .9, bump=.2, scale=170), char=mat('charcoal', '#2b2d33', .9, bump=.2, scale=200), olive=mat('olive', '#4b4c33', .9, bump=.22, scale=170),
        cream=mat('cream', '#d9c8aa', .7, bump=.15, scale=80), sole=mat('sole', '#2d6e73', .7), lace=mat('lace', '#7a6a50', .8), steel=mat('steel', '#c3c9d2', .25, 1.),
        hood=mat('hoodie', '#f2efe8', .92, bump=.22, scale=200), hoodin=mat('hoodieaccent', '#f0721c', .85, bump=.2, scale=200), denim=mat('denim', '#2c4a78', .85, bump=.25, scale=220), sneaker=mat('sneaker', '#f4f4f2', .45),
        coat_=mat('labcoat', '#f1f4f7', .75, bump=.12, scale=150), teal=mat('teal', '#1f8c8a', .75, bump=.15, scale=180), trouser=mat('trouser', '#39424f', .9, bump=.2, scale=200), brown=mat('leather', '#6d3f22', .4), lens=mat('lens', '#9fe8ee', .05, alpha=.12),
        suit=mat('suit', '#e9ebee', .6, bump=.12, scale=60), grey=mat('suitgrey', '#7b8794', .5), glow=mat('glowgreen', '#8df09a', .4, emit=1.2),
        sh1=mat('shadow1', '#1a1626', .7, bump=.2, scale=150), sh2=mat('shadow2', '#0f0d17', .85, bump=.2, scale=150), violet=mat('violet', '#8a3dff', .4, emit=1.1),
        gold=mat('gold', '#ffc650', .27, 1.), gold2=mat('gold2', '#e0982e', .32, 1.), goldglow=mat('goldglow', '#ffd76a', .4, emit=1.3),
        beanie=mat('beanie', '#f0721c', .95, bump=.6, scale=90), straw=mat('pith', '#d8c39a', .8, bump=.2, scale=150), pink=mat('pink', '#ff6f91', .5), sky=mat('sky', '#49b6e8', .5), banana=mat('banana', '#ffd23a', .5), stem=mat('stem', '#6b5423', .8), shade=mat('shade', '#07090e', .06, coat=1), red=mat('ribbon', '#d8352c', .6))

# ---------- mesh helpers ----------
PIV = {}
def new_obj(name, v, f, m, parent, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, x)) for x in v], [], [tuple(map(int, x)) for x in f]); me.validate()
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.materials.append(m); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    p = PIV[parent]; o.parent = p; o.matrix_parent_inverse = Matrix.Identity(4)
    if parent != 'root' and not parent.startswith('eye'): o.data.transform(Matrix.Translation(-p.matrix_world.translation))
    return o
def sdf(name, fn, lo, hi, m, parent, res=.009):
    lo = np.array(lo, 'f'); hi = np.array(hi, 'f'); n = np.ceil((hi - lo) / res).astype(int) + 1
    g = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * res for i in range(3)], indexing='ij'), -1).astype('f')
    d = fn(g.reshape(-1, 3)).reshape(n); v, f, _, _ = marching_cubes(d, 0); return new_obj(name, v * res + lo, f[:, ::-1], m, parent)
def tube(pts, r, n=12, closed=False):
    pts = np.array(pts, float); r = np.broadcast_to(np.array(r, float), len(pts)); N = len(pts); t = np.gradient(pts, axis=0) if not closed else np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
    L = np.linalg.norm(t, axis=1); ok = np.where(L > 1e-9)[0]; t = np.array([t[i] if L[i] > 1e-9 else t[ok[np.argmin(abs(ok - i))]] for i in range(N)]); t /= np.linalg.norm(t, axis=1)[:, None]; u = np.cross(t[0], [0, 0, 1.]); u = np.cross(t[0], [1., 0, 0]) if np.linalg.norm(u) < .2 else u; v = []
    for i in range(N):
        u = u - t[i] * (u @ t[i]); u /= np.linalg.norm(u); w = np.cross(t[i], u)
        for j in range(n): a = 2 * math.pi * j / n; v.append(pts[i] + r[i] * (math.cos(a) * u + math.sin(a) * w))
    f = [(i * n + j, i * n + (j + 1) % n, ((i + 1) % N) * n + (j + 1) % n, ((i + 1) % N) * n + j) for i in range(N if closed else N - 1) for j in range(n)]
    if not closed: v += [pts[0], pts[-1]]; f += [(N * n, (j + 1) % n, j) for j in range(n)] + [(N * n + 1, (N - 1) * n + j, (N - 1) * n + (j + 1) % n) for j in range(n)]
    return v, f
def tb(name, pts, r, m, parent, n=12, closed=False): v, f = tube(pts, r, n, closed); return new_obj(name, v, f, m, parent)
def ring(c, r, nrm, n=40):
    M = Vector(nrm).to_track_quat('Z', 'Y').to_matrix(); return [np.array(M @ Vector((r * math.cos(a), r * math.sin(a), 0))) + np.array(c) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
def ball(name, c, r, m, parent, R=None, nu=28, nv=18):
    r = (r,) * 3 if np.isscalar(r) else r; R = np.eye(3) if R is None else R; v = []; f = []
    for i in range(nv + 1):
        for j in range(nu): a = math.pi * i / nv; b = 2 * math.pi * j / nu; v.append(R @ np.array((r[0] * math.sin(a) * math.cos(b), r[1] * math.sin(a) * math.sin(b), r[2] * math.cos(a))) + np.array(c))
    f = [(i * nu + j, (i + 1) * nu + j, (i + 1) * nu + (j + 1) % nu, i * nu + (j + 1) % nu) for i in range(nv) for j in range(nu)]
    return new_obj(name, v, f, m, parent)
def cone(name, a, b, ra, rb, m, parent, n=32): return tb(name, [a, a, b, b], [ra * .9, ra, rb, rb * .9 + .0001], m, parent, n)
def disc(name, c, nrm, r, h, m, parent): c = np.array(c, float); n = np.array(nrm, float); n /= np.linalg.norm(n); return tb(name, [c - n * h, c - n * h * .2, c + n * h, c + n * h * 1.15], [r * .98, r, r * .97, r * .85], m, parent, 40)
def logo(name, c, nrm, r, parent, m, h=.004):
    c = np.array(c, float); n = np.array(nrm, float); n /= np.linalg.norm(n); u = np.cross([0, 0, 1.], n); u /= np.linalg.norm(u); w = np.cross(n, u)
    P = lambda a: c + n * h + r * (math.cos(a) * u + math.sin(a) * w)
    tb(name + 'r', [P(a) for a in np.linspace(math.radians(62), math.radians(388), 40)], r * .13, m, parent, 8); ball(name + 'd', P(math.radians(45)), r * .24, m, parent, nu=16, nv=10)
def cap_mesh(ax, half, s=1., n=40, rings=14):
    ax = Vector(ax).normalized(); M = np.array(ax.to_track_quat('Z', 'Y').to_matrix()); v = [M @ V(0, 0, s)]; f = []
    for i in range(1, rings + 1):
        a = math.radians(half) * i / rings
        for j in range(n): b = 2 * math.pi * j / n; v.append(M @ V(s * math.sin(a) * math.cos(b), s * math.sin(a) * math.sin(b), s * math.cos(a)))
    f = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)] + [(1 + (i - 1) * n + j, 1 + i * n + j, 1 + i * n + (j + 1) % n, 1 + (i - 1) * n + (j + 1) % n) for i in range(1, rings) for j in range(n)]
    return v, f

# ---------- body fields ----------
def d_head(P):
    d = smin(ell(P, (0, .03, 1.62), (.475, .405, .35)), ell(P, (0, -.06, 1.355), (.265, .245, .17)), .22)
    d = smin(d, cap(P, (0, .04, 1.05), (0, .02, 1.28), .092, .088), .06)
    return d
def d_headfull(P):
    c = np.array([(-.02, .03, 1.90), (-.012, .03, 2.01), (.02, .03, 2.10), (.08, .03, 2.155), (.15, .03, 2.165), (.205, .03, 2.14)]); u = np.linspace(0, 5, 17); k = np.arange(6)
    from scipy.interpolate import CubicSpline
    pts = CubicSpline(k, c)(u); rs = CubicSpline(k, [.052, .036, .033, .035, .040, .044])(u); a = None
    for i in range(16): q = cap(P, pts[i], pts[i + 1], rs[i], rs[i + 1]); a = q if a is None else np.minimum(a, q)
    d = smin(d_head(P), a, .10)
    for q in (-1, 1):
        R = rot(0, q * -18, q * 22); e = ell(P, (q * .515, .07, 1.60), (.135, .05, .135), R); e = smax(e, -ell(P, (q * .545, .018, 1.605), (.10, .04, .098), R), .02); d = smin(d, e, .05)
    for q in (-1, 1): d = smin(d, ell(P, (q * .215, -.215, 1.62), (.20, .10, .20), rot(0, q * -12)), .07)  # brow/eye mound
    return d
def surf(fn, x, z, y0=-.8): y = np.linspace(y0, 0, 801); return float(y[int(np.argmax(fn(np.stack([np.full(801, x), y, np.full(801, z)], 1).astype('f')) < 0))])
def surfn(fn, x, z):
    y = surf(fn, x, z); p = V(x, y, z); e = .004; g = np.array([fn((p + e * V(*a))[None])[0] - fn((p - e * V(*a))[None])[0] for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]); return p, g / np.linalg.norm(g)
def d_torso(P, g=0): return smin(smin(ell(P, (0, .015, .98), (.205 + g, .145 + g, .17 + g)), ell(P, (0, .005, .79), (.195 + g, .155 + g, .15 + g)), .08), cap(P, (-.15, .02, 1.055), (.15, .02, 1.055), .062 + g), .06)
# arms: 'L' (-x) holds the microphone, 'R' (+x) hangs
ARM = dict(L=[(-.215, .02, 1.045), (-.345, .03, .83), (-.185, -.245, .875)], R=[(.215, .02, 1.045), (.355, .035, .82), (.395, -.045, .60)])
MA, MB = np.array((-.155, -.315, .80)), np.array((-.105, -.375, 1.10)); MD = (MB - MA) / np.linalg.norm(MB - MA)
def d_arm(P, s):
    a, b, c = ARM[s]; d = chain(P, [a, b, c], [.055, .047, .042], .04)
    if s == 'L':
        h = np.array((-.165, -.29, .885)); d = smin(d, ell(P, h, (.058, .055, .062)), .04); side = np.cross(MD, (0, -1, 0)); side /= np.linalg.norm(side); fw = np.cross(side, MD)
        for k in range(3):
            ce = MA + MD * (.045 + k * .044); r = .045
            pts = [ce + r * (math.cos(t) * side + math.sin(t) * -fw) for t in np.radians([200, 250, 300, 350, 30])] if False else [ce + r * (math.cos(t) * np.array((1., 0, 0)) + math.sin(t) * np.array((0, -1., 0))) for t in np.radians([190, 140, 90, 40, 0])]
            d = smin(d, chain(P, pts, [.023, .0235, .023, .022, .019], .01), .012)
        ce = MA + MD * .155; pts = [ce + .045 * (math.cos(t) * np.array((1., 0, 0)) + math.sin(t) * np.array((0, -1., 0))) for t in np.radians([200, 260, 320, 10])]; d = smin(d, chain(P, pts, [.026, .024, .022, .019], .01), .016)
    else:
        w = np.array((.40, -.055, .575)); d = smin(d, ell(P, w + (.0, -.005, -.02), (.040, .054, .060)), .04)
        for k, (dy, l) in enumerate(((-.045, .098), (-.005, .115), (.035, .098))): b0 = w + (.002, dy * .8, -.055); d = smin(d, chain(P, [b0, b0 + (.006, dy * .35 - .012, -l * .55), b0 + (-.010, dy * .35 - .030, -l)], [.0225, .021, .0185], .01), .014)
        d = smin(d, chain(P, [w + (-.01, -.045, -.005), w + (-.025, -.088, -.045), w + (-.032, -.10, -.085)], [.025, .021, .018], .01), .02)
    return d
LEG = lambda q: [(q * .105, .01, .66), (q * .122, -.005, .40), (q * .130, .015, .13)]
def d_leg(P, q, rs=(.075, .058, .050)): return chain(P, LEG(q), rs, .04)

# ---------- parts ----------
def pivots():
    PIV.clear(); r = bpy.data.objects.new('zibo', None); bpy.context.collection.objects.link(r); PIV['root'] = r
    for n, c in dict(body=(0, 0, .72), head=(0, .03, 1.13), armL=ARM['L'][0], armR=ARM['R'][0], legL=(-.105, .01, .68), legR=(.105, .01, .68)).items():
        o = bpy.data.objects.new('P_' + n, None); bpy.context.collection.objects.link(o); o.parent = r; o.location = c; PIV[n] = o
    bpy.context.view_layer.update()
SX = dict(L=-1, R=1)

def base(M):
    sdf('skin_head', d_headfull, (-.75, -.5, 1.0), (.75, .5, 2.26), M['skin'], 'head', .010)
    for s, q in SX.items():
        sdf('skin_arm' + s, lambda P: d_arm(P, s), (-.46, -.44, .72) if s == 'L' else (.14, -.22, .37), (-.05, .12, 1.12) if s == 'L' else (.48, .12, 1.12), M['skin'], 'arm' + s, .0065)
        sdf('skin_leg' + s, lambda P: d_leg(P, q), (q * .125 - .11, -.1, .06), (q * .125 + .11, .12, .76), M['skin'], 'leg' + s, .010)
        # eyes: unit sphere children inside a scaled, tilted pivot so lids and gaze can rotate
        e = bpy.data.objects.new('eye' + s, None); bpy.context.collection.objects.link(e); e.parent = PIV['head']; e.location = Vector((q * .218, -.262, 1.60)) - PIV['head'].location
        e.rotation_euler = (0, math.radians(q * -13), math.radians(q * 17)); e.scale = (.186, .140, .202); PIV['eye' + s] = e
        ball('eyeball' + s, (0, 0, 0), 1, M['white'], 'eye' + s, nu=48, nv=32)
        g = bpy.data.objects.new('gaze' + s, None); bpy.context.collection.objects.link(g); g.parent = e; PIV['eyegaze' + s] = g; gx = -q * .30
        for nm, half, sc, m in (('rim', 43, 1.006, 'rim'), ('iris', 40, 1.012, 'iris'), ('pupil', 26, 1.018, 'pupil')): new_obj(nm + s, *cap_mesh((gx, -1, 0), half, sc), M[m], 'eyegaze' + s)
        new_obj('spark' + s, *cap_mesh((gx + .22, -1, .36), 7.5, 1.03, 20, 5), M['spark'], 'eyegaze' + s); new_obj('spark2' + s, *cap_mesh((gx - .30, -1, -.34), 3.2, 1.03, 16, 4), M['spark'], 'eyegaze' + s)
        for up in (1, 0):
            l = bpy.data.objects.new(('lidU' if up else 'lidD') + s, None); bpy.context.collection.objects.link(l); l.parent = e; PIV['eyelid%d%s' % (up, s)] = l
            new_obj(('lidskinU' if up else 'lidskinD') + s, *cap_mesh((0, 0, 1 if up else -1), 90, 1.075, 56, 22), M['skin'], 'eyelid%d%s' % (up, s))
            a = np.linspace(math.pi * 1.0, math.pi * 2.0, 40); up and tb(('lash' if up else 'lashD') + s, [(1.085 * math.cos(t), 1.085 * math.sin(t), 0) for t in a], .042 * np.sin(np.linspace(.25, math.pi - .25, 40)) ** .6, M['lash'], 'eyelid%d%s' % (up, s), 10)
        x = np.linspace(.095, .345, 16); u = np.linspace(0, 1, 16); z = 1.842 + .045 * np.sin(u * math.pi * .8 + .3) - .018 * u
        b = bpy.data.objects.new('brow' + s, None); bpy.context.collection.objects.link(b); b.parent = PIV['head']; c = Vector((q * .2, surf(d_headfull, q * .2, 1.875), 1.875)); b.location = c - PIV['head'].location; PIV['brow' + s] = b; bpy.context.view_layer.update()
        tb('browmesh' + s, [(q * xx, surf(d_headfull, q * xx, zz) - .004, zz) for xx, zz in zip(x, z)], .0155 * np.sin(np.linspace(.45, math.pi - .25, 16)) ** .7, M['brow'], 'brow' + s)
        ball('nostril' + s, (q * .034, surf(d_head, q * .034, 1.412) + .004, 1.412), (.0105, .010, .014), M['lash'], 'head', nu=14, nv=10)
    mouth = lambda n, pts, r: tb('mouth_' + n, [(x, surf(d_head, x, z) - .0015, z) for x, z in pts], r, M['dark'], 'head', 10)
    X = np.linspace(-.085, .085, 24); tp = .0065 * np.sin(np.linspace(.3, math.pi - .3, 24)) ** .5
    mouth('smirk', [(x, 1.302 + .020 * (max(0, x + .02) / .1) ** 1.6 - .004 * math.cos(x * 30)) for x in X], tp)
    mouth('flat', [(x * .85, 1.305 + .003 * math.cos(x * 34)) for x in X], tp)
    mouth('smile', [(x * 1.25, 1.292 + 2.6 * x * x) for x in X], tp * 1.1)
    for n, c, r in (('open', (0, 1.297), (.040, .012, .026)), ('talk', (.006, 1.297), (.060, .012, .017))): ball('mouth_' + n, (c[0], surf(d_head, *c) + .004, c[1]), r, M['dark'], 'head')
    x = .0; tb('mouth_talk2', [(xx, surf(d_head, xx, 1.306) - .010, 1.306) for xx in np.linspace(-.036, .046, 10)], .006, M['teeth'], 'head', 8)

def mic(M):
    d = MD; tip = MA + d * -.03
    def handle(n, m1, m2, a=0, b=.20): cone('mic_%s_h' % n, MA + d * -.075, MA + d * .185, .020, .028, m1, 'armL'); cone('mic_%s_b' % n, MA + d * -.085, MA + d * -.03, .023, .024, m2, 'armL')
    top = MA + d * .30; box = MA + d * .228; R = np.array(Vector(d).to_track_quat('Z', 'Y').to_matrix()) @ rot(0, 0, 90 + 12)
    def cube(n, m): sdf('mic_%s_c' % n, lambda P: rbox(P, box, (.068, .068, .052), .013, R), box - .11, box + .11, m, 'armL', .007)
    handle('classic', M['black'], M['steel']); cube('classic', M['orange']); ball('mic_classic_f', top + d * .035, (.088, .088, .093), M['foam'], 'armL')
    for k, ax in enumerate((R[:, 0], R[:, 1], -R[:, 0], -R[:, 1])): logo('mic_classic_l%d' % k, box + ax * .0675, ax, .034, 'armL', M['logo'], .0015)
    handle('retro', M['steel'], M['black']); ball('mic_retro_f', top - d * .01, (.066, .060, .092), M['steel'], 'armL')
    for k in range(-3, 4): tb('mic_retro_r%d' % k, ring(top - d * .01 + d * k * .022, .064 * math.sqrt(1 - (k * .022 / .098) ** 2) + .002, d), .0045, M['black'], 'armL', 8, True)
    t = np.linspace(-.13, .36, 22); sw = np.cross(d, (0, 1, 0)); u = (t + .13) / .49
    tb('mic_banana_f', [MA + d * tt + sw * (.10 * (uu - .42) ** 2 * 2.2) for tt, uu in zip(t, u)], .038 * np.sin(np.linspace(.35, math.pi - .3, 22)) ** .55, M['banana'], 'armL', 7); e = MA + d * .36 + sw * (.10 * .58 ** 2 * 2.2); cone('mic_banana_s', e, e + d * .045 + sw * .012, .012, .010, M['stem'], 'armL', 10)
    handle('gold', M['gold2'], M['gold']); cube('gold', M['gold']); ball('mic_gold_f', top + d * .015, .072, M['gold2'], 'armL'); tb('mic_gold_r', ring(top + d * .015, .074, d), .006, M['goldglow'], 'armL', 8, True)
    for k, ax in enumerate((R[:, 0], R[:, 1])): logo('mic_gold_l%d' % k, box + ax * .0675, ax, .028, 'armL', M['goldglow'], .0015)

def sleeves(n, m, L, g=.022, cuff=None):
    """L: 1 short sleeve, 2 long sleeve"""
    for s, q in SX.items():
        a, b, c = [np.array(x) for x in ARM[s]]
        if L == 1:
            e = a + (b - a) * .62; ax = (b - a) / np.linalg.norm(b - a)
            sdf(f'O_{n}_sl{s}', lambda P: smax(cap(P, a, b, .074, .078), (P - e.astype('f')) @ ax.astype('f'), .012), np.minimum(a, b) - .11, np.maximum(a, b) + .11, m, 'arm' + s, .0085)
        else:
            w = b + (c - b) * .90; pts = [a, b, w]; lo = np.min(pts, 0) - .12; hi = np.max(pts, 0) + .12
            sdf(f'O_{n}_sl{s}', lambda P: chain(P, pts, [.072 + g * .3, .062 + g * .5, .058 + g * .4], .05), lo, hi, m, 'arm' + s, .0085)
            if cuff: ax = (w - b) / np.linalg.norm(w - b); tb(f'O_{n}_cf{s}', [w - ax * .012, w + ax * .0, w + ax * .034, w + ax * .044], [.054 + g * .4, .064 + g * .45, .062 + g * .45, .050 + g * .4], cuff, 'arm' + s, 24)
def shell(n, m, g, open_, zlo, arm=.105, flare=0., res=.0075, k=.012):
    def f(P):
        Q = P.copy(); lowr = np.maximum(0, .80 - P[:, 2]); s = 1 + flare * lowr; Q[:, 0] /= s; Q[:, 1] /= s; Q[:, 2] = np.maximum(P[:, 2], .80) if flare else P[:, 2]
        d = d_torso(Q); d = np.maximum(d - g, -(d - g * .3)); d = smax(d, zlo - P[:, 2], k)
        if open_: d = smax(d, -np.maximum(np.abs(P[:, 0]) - (open_[0] + open_[1] * np.maximum(0, P[:, 2] - .72)), P[:, 1] + .02), k)
        d = smax(d, -(np.linalg.norm((P - V(0, -.02, 1.16)) / V(1.15, 1, 1), axis=-1) - .115), k)
        if arm: 
            for q in (-1, 1): d = smax(d, -cap(P, (q * .22, .02, 1.045), (q * .5, .02, .95), arm * .76), k)
        return d
    return sdf(f'O_{n}_shell', f, (-.36, -.32, zlo - .03), (.36, .32, 1.17), m, 'body', res)
def loop(fn, z, n=56):
    out = []
    for t in np.linspace(0, 2 * math.pi, n, endpoint=False):
        r = np.linspace(.02, .45, 700); d = fn(np.stack([r * math.cos(t), .008 + r * math.sin(t), np.full(700, z)], 1).astype('f')); q = r[int(np.argmax(d > 0))]; out.append((q * math.cos(t), .008 + q * math.sin(t), z))
    return out
OUT = lambda g: (lambda P: d_torso(P) - g)
def patch(n, x, z, w, h, m, m2, g=.036, flap=True, t=.016, btn=None):
    p, nn = surfn(OUT(g), x, z); R = np.array(Vector(-nn).to_track_quat('Y', 'Z').to_matrix()); sdf(n + 'p', lambda P: rbox(P, p, (w, t, h), .010, R), p - .12, p + .12, m, 'body', .006)
    if flap: c = p + R @ np.array((0, -t * .55, h * .72)); sdf(n + 'f', lambda P: rbox(P, c, (w * 1.08, t * .9, h * .36), .008, R), c - .12, c + .12, m2, 'body', .006); btn and ball(n + 'b', c + R @ np.array((0, -t, -h * .12)), .008, btn, 'body', nu=12, nv=8)
def emblem(n, x, z, g, M, m='orange', l='logo', r=.047): p, nn = surfn(OUT(g), x, z); disc(n + 'e', p + nn * .006, nn, r, .009, M[m], 'body'); logo(n + 'l', p + nn * .0165, nn, r * .58, 'body', M[l], .0015)
def pants(n, m, L, g=0, pocket=None, cuff=None):
    """L: z of the hem"""
    sdf(f'O_{n}_hip', lambda P: smax(smin(ell(P, (0, .008, .685), (.188 + g, .150 + g, .10)), smin(cap(P, (-.1, .01, .66), (-.108, .008, .60), .095 + g), cap(P, (.1, .01, .66), (.108, .008, .60), .095 + g), .02), .05), P[:, 2] - .755, .02), (-.28, -.22, .46), (.28, .22, .79), m, 'body')
    for s, q in SX.items():
        a, b, c = LEG(q); sh = L > .3
        sdf(f'O_{n}_leg{s}', lambda P: smax(chain(P, [a, b, c], [.092 + g, (.098 if sh else .080) + g, (.09 if sh else .074) + g], .05), L - P[:, 2], .014), (q * .125 - .14, -.14, L - .04), (q * .125 + .14, .16, .78), m, 'leg' + s)
        if pocket: c0 = np.array((q * .222, .005, .485)); sdf(f'O_{n}_pk{s}', lambda P: np.minimum(rbox(P, c0, (.018, .052, .052), .012), rbox(P, c0 + (q * .006, 0, .040), (.019, .057, .019), .009)), c0 - .09, c0 + .09, pocket, 'leg' + s, .0065)
        if cuff: tb(f'O_{n}_ct{s}', [(c[0], c[1], L - .004), (c[0], c[1], L), (c[0], c[1], L + .035), (c[0], c[1], L + .04)], [.072 + g, .090 + g, .092 + g, .076 + g], cuff, 'leg' + s, 26)
def shoes(n, m, sole, lace, kind='boot', trim=None):
    for s, q in SX.items():
        x = q * .135; up = [(x, .025, .19), (x, .022, .11)] if kind == 'boot' else [(x, .025, .10), (x, .022, .08)]
        def f(P):
            d = smin(cap(P, up[0], up[1], .076 if kind == 'boot' else .070, .080), cap(P, (x, .02, .075), (x + q * .012, -.135, .066), .076, .080), .06)
            if kind == 'boot': d = smax(d, P[:, 2] - .215, .015)
            return smax(d, .028 - P[:, 2], .01)
        sdf(f'O_{n}_sh{s}', f, (x - .12, -.26, 0), (x + .13, .14, .30), m, 'leg' + s, .0075)
        def g_(P): Q = P.copy(); Q[:, 2] = .06; return smax(cap(Q, (x, .025, .06), (x + q * .012, -.137, .06), .086, .090), np.abs(P[:, 2] - .023) - .022, .012)
        sdf(f'O_{n}_so{s}', g_, (x - .12, -.26, -.01), (x + .13, .14, .07), sole, 'leg' + s, .0065)
        if kind == 'boot': tb(f'O_{n}_cu{s}', ring((x, .024, .212), .072, (0, 0, 1)), .017, trim or m, 'leg' + s, 12, True)
        for k in range(4 if kind == 'boot' else 3):
            y = -.112 + .030 * k; zz = np.linspace(.26, .04, 441); pt = [(x + xx, y + .010 * abs(xx) / .04) for xx in np.linspace(-.046, .046, 9)]; tb(f'O_{n}_la{s}{k}', [(a, b, zz[int(np.argmax(f(np.stack([np.full(441, a), np.full(441, b), zz], 1).astype('f')) < 0))] + .002) for a, b in pt], .0075, lace, 'leg' + s, 8)

def outfits(M):
    tee = lambda n, m, L=1: (sdf(f'O_{n}_tee', lambda P: smax(d_torso(P) - .008, -(np.linalg.norm(P - V(0, -.03, 1.185), axis=-1) - .10), .01), (-.30, -.24, .60), (.30, .24, 1.16), m, 'body'), tb(f'O_{n}_nk', [(.098 * math.cos(a), .022 + .098 * math.sin(a), 1.112 + .022 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 36, endpoint=False)], .013, m, 'body', 10, True))
    def collar(n, m, z=0):
        for q in (-1, 1):
            p, nn = surfn(OUT(.044), q * .128, 1.045 + z); B = np.array(Vector(-nn).to_track_quat('Y', 'Z').to_matrix()) @ rot(0, q * -14, 0); B = B.astype('f')
            sdf(f'O_{n}_col{q}', lambda P: smin(smax(rbox(P, p, (.046, .012, .062), .010, B), ((P - p.astype('f')) @ B[:, 0]) * -q * .55 - ((P - p.astype('f')) @ B[:, 2]) * .9 - .046, .012), chain(P, [(q * .150, -.045, 1.095 + z), (q * .150, .04, 1.118 + z), (q * .085, .125, 1.125 + z), (0, .142, 1.125 + z)], [.020, .024, .025, .025]), .03), (-.26, -.28, .88), (.26, .22, 1.22), m, 'body', .0065)
    def vest(n, a, b, zipm, btn, em='orange', lo='logo'):
        shell(n, a, .036, (.040, .13), .665); collar(n, b); W = lambda z: .046 + .13 * max(0, z - .72)
        for q in (-1, 1): tb(f'O_{n}_zip{q}', [(q * W(z), surf(OUT(.032), q * W(z), z), z) for z in np.linspace(.685, .99, 18)], .0085, zipm, 'body', 8); patch(f'O_{n}_pl{q}', q * .128, .755, .054, .040, a, b, btn=btn)
        patch(f'O_{n}_pu', -.125, .925, .044, .036, a, b, btn=btn); emblem(f'O_{n}_em', .130, .905, .036, M, em, lo)
        pass
    # Classic
    tee('classic', M['char']); sleeves('classic', M['char'], 1); vest('classic', M['beige'], M['seam'], M['black'], M['steel']); pants('classic', M['olive'], .345, .012, M['olive']); shoes('classic', M['cream'], M['sole'], M['lace'])
    # Streetwear
    n = 'streetwear'; sdf(f'O_{n}_top', lambda P: smax(smin(d_torso(P) - .034, chain(P, [(-.10, -.07, 1.10), (-.15, .06, 1.12), (0, .17, 1.10), (.15, .06, 1.12), (.10, -.07, 1.10)], [.034, .055, .080, .055, .034], .05), .04), .655 - P[:, 2], .02), (-.34, -.28, .62), (.34, .34, 1.24), M['hood'], 'body')
    sleeves(n, M['hood'], 2, .03, M['hoodin']); tb(f'O_{n}_hem', loop(OUT(.030), .690), .024, M['hoodin'], 'body', 10, True)
    patch(f'O_{n}_pk', 0, .765, .105, .055, M['hood'], M['hood'], .034, False); emblem(f'O_{n}_em', .125, .945, .034, M, r=.047)
    for q in (-1, 1): tb(f'O_{n}_st{q}', [(q * .052, surf(OUT(.034), q * .052, z) - .008, z) for z in np.linspace(1.05, .90 + q * .012, 9)], .0062, M['hoodin'], 'body', 8)
    pants(n, M['denim'], .150, .006, None, M['denim']); shoes(n, M['sneaker'], M['orange'], M['hoodin'], 'low')
    # Scientist
    n = 'scientist'; tee(n, M['teal']); shell(n, M['coat_'], .040, (.030, .26), .43, 0, .75); collar(n, M['coat_']); sleeves(n, M['coat_'], 2, .03, M['coat_']); patch(f'O_{n}_pu', .125, .925, .046, .040, M['coat_'], M['coat_'], .040, False)
    p, nn = surfn(OUT(.040), .125, .97)
    for k, m in enumerate(('orange', 'teal', 'black')): cone(f'O_{n}_pen{k}', p + nn * .012 + V(-.024 + k * .022, 0, -.03), p + nn * .012 + V(-.024 + k * .022, 0, .030), .007, .006, M[m], 'body', 10)
    emblem(f'O_{n}_em', -.125, .935, .040, M, r=.036); pants(n, M['trouser'], .115, .0); shoes(n, M['brown'], M['black'], M['lace'], 'low'); glasses(f'O_{n}_gl', M['steel'], M['lens'])
    # Space Explorer
    n = 'space'; sdf(f'O_{n}_top', lambda P: smin(d_torso(P) - .045, ell(P, (0, .01, .74), (.25, .205, .09)), .05), (-.36, -.30, .58), (.36, .32, 1.20), M['suit'], 'body'); sleeves(n, M['suit'], 2, .05, M['orange'])
    tb(f'O_{n}_ri', ring((0, .025, 1.135), .132, (0, -.12, 1)), .027, M['steel'], 'body', 14, True); tb(f'O_{n}_ri2', ring((0, .025, 1.105), .150, (0, -.12, 1)), .016, M['orange'], 'body', 12, True); tb(f'O_{n}_be', loop(lambda P: smin(d_torso(P) - .045, ell(P, (0, .01, .74), (.25, .205, .09)), .05), .755), .020, M['grey'], 'body', 10, True)
    patch(f'O_{n}_pa', 0, .90, .088, .060, M['grey'], M['grey'], .045, False, .026); p, nn = surfn(OUT(.045), 0, .90)
    for k, m in enumerate(('glow', 'orange', 'glow')): ball(f'O_{n}_lt{k}', p + nn * .028 + V(-.045 + k * .045, 0, .024), .014, M[m], 'body', nu=16, nv=10)
    for k in range(2): tb(f'O_{n}_gr{k}', [p + nn * .027 + V(x, 0, -.012 - .022 * k) for x in (-.055, .055)], .006, M['black'], 'body', 8)
    emblem(f'O_{n}_em', .175, .985, .045, M, r=.036); pants(n, M['suit'], .16, .024, None, M['orange']); shoes(n, M['grey'], M['black'], M['steel'], 'boot', M['orange'])
    # Shadow
    n = 'shadow'; tee(n, M['sh2']); sleeves(n, M['sh2'], 2, .0, M['violet']); vest(n, M['sh1'], M['sh2'], M['violet'], M['violet'], 'sh2', 'violet'); pants(n, M['sh1'], .13, .0, M['sh2']); shoes(n, M['sh2'], M['violet'], M['violet'], 'boot')
    tb(f'O_{n}_sc', [(.135 * math.cos(t), .02 + .125 * math.sin(t), 1.125 + .018 * math.sin(3 * t)) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)], .044, M['sh2'], 'body', 14, True)
    def cape(P): z = P[:, 2]; w = .20 + .20 * (1.1 - z); y = .19 + .26 * np.maximum(0, 1.1 - z) ** 1.4 + .012 * np.sin(P[:, 0] * 34) * (1.1 - z) * 2 - .5 * P[:, 0] ** 2; return smax(smax(np.abs(P[:, 1] - y) - .010, np.abs(P[:, 0]) - w, .015), np.maximum(z - 1.12, .33 - z), .015) * .8
    sdf(f'O_{n}_cape', cape, (-.42, .02, .29), (.42, .48, 1.16), M['sh2'], 'body', .0085)
    # Golden
    n = 'golden'; sdf(f'O_{n}_un', lambda P: d_torso(P) - .008, (-.30, -.24, .60), (.30, .24, 1.16), M['sh2'], 'body'); shell(n, M['gold'], .044, None, .80, .10); sleeves(n, M['sh2'], 2, -.012, M['gold'])
    for k, z in enumerate((.70, .755)): tb(f'O_{n}_ab{k}', loop(OUT(.012), z), .027, M['gold2'] if k else M['gold'], 'body', 10, True)
    tb(f'O_{n}_go', ring((0, .025, 1.118), .130, (0, -.12, 1)), .026, M['gold2'], 'body', 14, True); p, nn = surfn(OUT(.044), 0, .945); disc(f'O_{n}_co', p, nn, .062, .014, M['gold2'], 'body'); disc(f'O_{n}_cg', p + nn * .010, nn, .046, .010, M['goldglow'], 'body'); logo(f'O_{n}_cl', p + nn * .022, nn, .026, 'body', M['gold2'], .001)
    for s, q in SX.items():
        a = np.array(ARM[s][0]); sdf(f'O_{n}_pa{s}', lambda P: smax(np.abs(ell(P, a + (q * .012, 0, .0), (.115, .105, .105))) - .012, a[2] - .045 - P[:, 2], .015), a - .16, a + .16, M['gold'], 'arm' + s, .0075); tb(f'O_{n}_pr{s}', ring(a + (q * .012, 0, -.042), .108, (0, 0, 1)), .010, M['goldglow'], 'arm' + s, 8, True)
        k = np.array(LEG(q)[1]); sdf(f'O_{n}_kn{s}', lambda P: ell(P, k + (0, -.045, .0), (.062, .055, .070)), k - .16, k + .13, M['gold'], 'leg' + s, .009); 
    pants(n, M['sh2'], .14, -.004); sdf(f'O_{n}_hp', lambda P: smax(np.abs(ell(P, (0, .008, .665), (.225, .185, .125))) - .012, np.abs(P[:, 2] - .66) - .055, .015), (-.28, -.24, .58), (.28, .24, .74), M['gold'], 'body'); shoes(n, M['gold'], M['gold2'], M['goldglow'], 'boot', M['gold2'])

def glasses(n, frame, lens):
    for q in (-1, 1):
        c = np.array((q * .226, -.432, 1.595)); nr = np.array((q * .34, -1, .02)); nr /= np.linalg.norm(nr); tb(f'{n}r{q}', ring(c, .186, nr, 48), .0125, frame, 'head', 10, True)
        disc(f'{n}l{q}', c, nr, .178, .003, lens, 'head'); tb(f'{n}t{q}', [c + (q * .176, .06, .03), (q * .475, -.14, 1.64), (q * .485, .02, 1.635)], .0095, frame, 'head', 8)
    tb(f'{n}br', [(x, -.500 + .012 * abs(x) / .05, 1.605 + .016 * math.cos(x * 28)) for x in np.linspace(-.052, .052, 9)], .0105, frame, 'head', 8)

def cosmetics(M):
    dome = lambda g, z0, tilt=0: (lambda P: smax(d_head(P) - g, z0 + tilt * P[:, 1] - P[:, 2], .015))
    # beanie (antenna sticks through)
    sdf('hat_beanie_a', dome(.026, 1.80, -.22), (-.52, -.46, 1.70), (.52, .50, 2.02), M['beanie'], 'head', .010)
    def edge(g, z0, tilt, n=60):
        P = []
        for t in np.linspace(0, 2 * math.pi, n, endpoint=False):
            r = np.linspace(0, .7, 500); x = r * math.cos(t); y = .03 + r * math.sin(t); z = z0 + tilt * y; d = d_head(np.stack([x, y, z], 1).astype('f')) - g; i = int(np.argmax(d > 0)); P.append((x[i], y[i], z[i]))
        return P
    tb('hat_beanie_b', edge(.022, 1.815, -.22), .036, M['hood'], 'head', 12, True)
    # explorer hat
    sdf('hat_explorer_a', lambda P: smax(smin(d_head(P) - .035, ell(P, (0, .03, 1.90), (.33, .30, .155)), .05), 1.81 - .16 * P[:, 1] - P[:, 2], .015), (-.55, -.5, 1.70), (.55, .52, 2.10), M['straw'], 'head', .010)
    br = np.array(edge(.02, 1.82, -.16)); c = br.mean(0); v = []; n = len(br)
    for s, dz in ((.97, .010), (1.0, .020), (1.18, .008), (1.34, -.028), (1.355, -.040), (1.33, -.045), (1.18, -.012), (.97, -.004)): v += [c + (p - c) * (s, s * 1.04, 1) + (0, 0, dz) for p in br]
    new_obj('hat_explorer_b', v, [(i * n + j, i * n + (j + 1) % n, ((i + 1) % 8) * n + (j + 1) % n, ((i + 1) % 8) * n + j) for i in range(8) for j in range(n)], M['straw'], 'head'); tb('hat_explorer_c', edge(.040, 1.852, -.16), .019, M['orange'], 'head', 10, True)
    # party hat, worn at an angle
    a = np.array((-.17, .0, 1.92)); u = np.array((-.36, -.05, 1.)); u /= np.linalg.norm(u); cone('hat_party_a', a, a + u * .34, .135, .006, M['pink'], 'head', 40)
    for k, z in enumerate((.05, .13, .21)): tb(f'hat_party_s{k}', ring(a + u * z, .135 - .129 * z / .34 + .003, u), .010, M['banana' if k % 2 else 'sky'], 'head', 8, True)
    ball('hat_party_p', a + u * .35, .036, M['banana'], 'head')
    # crown
    e = np.array(edge(.018, 1.885, -.06, 72)); v = []; n = 72
    for o_, s in ((0, 1.0), (1, 1.05), (1, 1.10), (0, 1.05)): v += [np.array((p[0] * s, .03 + (p[1] - .03) * s, p[2] + (.10 + .07 * abs(((j / n * 8) % 1) * 2 - 1) if s in (1.05, 1.10) and o_ else 0))) for j, p in enumerate(e)]
    new_obj('hat_crown_a', v, [(i * n + j, ((i + 1) % 4) * n + j, ((i + 1) % 4) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(4) for j in range(n)], M['gold'], 'head', False); tb('hat_crown_b', [(p[0] * 1.05, .03 + (p[1] - .03) * 1.05, p[2] + .016) for p in e], .020, M['gold2'], 'head', 10, True)
    for k in range(8): j = k * 9; p = e[j]; ball(f'hat_crown_g{k}', (p[0] * 1.115, .03 + (p[1] - .03) * 1.115, p[2] + .185), .020, M['glow' if k % 2 else 'goldglow'], 'head', nu=14, nv=10)
    glasses('acc_shades_', M['black'], M['shade'])
    t = np.linspace(math.radians(8), math.radians(172), 40); tb('acc_headphones_a', [(.545 * math.cos(a), .06, 1.60 + .40 * math.sin(a)) for a in t], .021, M['black'], 'head', 12)
    for q in (-1, 1): disc(f'acc_headphones_b{q}', (q * .535, .05, 1.60), (q, 0, 0), .125, .045, M['orange'], 'head'); disc(f'acc_headphones_c{q}', (q * .585, .05, 1.60), (q, 0, 0), .080, .012, M['logo'], 'head')
    for q in (-1, 1): tb(f'acc_medal_r{q}', [(q * .10, surf(OUT(.055), q * .10, 1.06), 1.06), (q * .055, surf(OUT(.060), q * .055, .96), .96), (0, surf(OUT(.066), 0, .865) , .865)], .014, M['red'], 'body', 8)
    p, nn = surfn(OUT(.066), 0, .825); disc('acc_medal_d', p, nn, .055, .010, M['gold'], 'body'); logo('acc_medal_l', p + nn * .012, nn, .030, 'body', M['gold2'], .001)
    # jetpack (used in the game)
    for q in (-1, 1):
        cone(f'jet_t{q}', (q * .095, .29, .74), (q * .095, .27, 1.06), .078, .078, M['suit'], 'body'); ball(f'jet_n{q}', (q * .095, .27, 1.06), (.078, .078, .07), M['orange'], 'body'); cone(f'jet_e{q}', (q * .095, .295, .665), (q * .095, .29, .745), .070, .045, M['grey'], 'body'); tb(f'jet_b{q}', ring((q * .095, .28, .90), .080, (0, 0, 1)), .010, M['orange'], 'body', 8, True)
    sdf('jet_c', lambda P: rbox(P, (0, .225, .92), (.09, .05, .13), .02), (-.12, .15, .76), (.12, .30, 1.08), M['grey'], 'body')

def build():
    M = materials(); pivots(); base(M); mic(M); outfits(M); cosmetics(M); bpy.context.view_layer.update()

SKINS = ('classic', 'streetwear', 'scientist', 'space', 'shadow', 'golden')
def show(skin='classic', mic='classic', hat=None, acc=None, jet=False, mouth='smirk'):
    for o in bpy.data.objects:
        n = o.name; h = False
        if n.startswith('O_'): h = not n.startswith(f'O_{skin}_')
        elif n.startswith('mic_'): h = not n.startswith(f'mic_{mic}_')
        elif n.startswith('hat_'): h = not (hat and n.startswith(f'hat_{hat}_'))
        elif n.startswith('acc_'): h = not (acc and n.startswith(f'acc_{acc}_'))
        elif n.startswith('jet_'): h = not jet
        elif n.startswith('mouth_'): h = n not in (f'mouth_{mouth}', f'mouth_{mouth}2')
        o.hide_render = h
def pose(head=(0, 0, 0), lid=(38, 30), lidd=-62, gaze=(0, 0), brow=((0, 0), (0, 0)), body=(0, 0, 0), arms=((0, 0, 0), (0, 0, 0)), legs=((0, 0, 0), (0, 0, 0))):
    """lid: elevation in degrees of the upper lid edge (90 = fully open); brow: (raise, tilt) per side"""
    r = lambda t: Euler([math.radians(x) for x in t])
    PIV['head'].rotation_euler = r(head); PIV['body'].rotation_euler = r(body)
    for i, s in enumerate('LR'):
        bpy.data.objects['lidU' + s].rotation_euler = r((-lid[i], 0, 0)); bpy.data.objects['lidD' + s].rotation_euler = r((-lidd, 0, 0)); bpy.data.objects['gaze' + s].rotation_euler = r((gaze[1], 0, gaze[0]))
        b = bpy.data.objects['brow' + s]; b.rotation_euler = r((0, brow[i][1] * SX[s], 0)); b.delta_location = (0, -.01 * abs(brow[i][0]) * 0, .01 * brow[i][0]); PIV['arm' + s].rotation_euler = r(arms[i]); PIV['leg' + s].rotation_euler = r(legs[i])
    bpy.context.view_layer.update()
