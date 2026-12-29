"""No. 002 RAIN JAR: a jar of weather on a window seat at night, between a lamp, a few books and the city lights."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from people import *
from rooms import *

SECONDS = 16.5
# cuts in film time; mirrored in concepts/rainjar.json
STRIKE, HERO, DIAL, STORM, GLASS, DIAL2, SNOW, END = 0., 1.6, 4.0, 6.5, 8.8, 10.8, 12.0, 14.0
TURN1, TURN2 = 5.05, 11.05
BOLTS = ((0., 0), (.62, 1), (1.12, 0), (6.75, 1), (7.6, 0), (8.35, 2), (9.35, 2), (10.25, 1))      # time, shape
FLICKER = (1, 0.93, 0.85, 0.3, 0.12, 0.05)
R, WALL, TOP, FLOOR = .62, .045, 1.80, .20           # outer radius, glass, rim and inner floor heights
RI = R - WALL
WATER = .42
st, rng = {}, np.random.default_rng(5)
N = round(SECONDS * FPS)
ROOM, TURN = float(os.environ.get('ROOM', .85)), float(os.environ.get('TURN', 250))


def heights(x, y):
    ridge = fbm(x * 2.6 + 3, y * 2.6 + 1, 3, 7, True)
    hill = np.exp(-(((x + .13) / .30) ** 2 + ((y - .20) / .26) ** 2)) * .62 + np.exp(-(((x - .30) / .16) ** 2 + ((y - .10) / .17) ** 2)) * .30
    h = FLOOR + .05 + hill * (ridge ** 1.7) * 1.75 + .06 * fbm(x * 7, y * 7, 9)
    return np.where(h > .8, .8 + .34 * np.tanh((h - .8) / .34), h)


def landscape():
    m, n = material('rock')
    geo = n('ShaderNodeNewGeometry', 'Normal')
    up = n('ShaderNodeSeparateXYZ', 'Z', Vector=geo)
    pos = n('ShaderNodeTexCoord', 'Object')
    z = n('ShaderNodeSeparateXYZ', 'Z', Vector=pos)
    big, fine = n('ShaderNodeTexNoise', Vector=pos, Scale=16., Detail=8., Roughness=.65), n('ShaderNodeTexNoise', Vector=pos, Scale=90., Detail=6., Roughness=.7)
    strata = n('ShaderNodeTexNoise', Vector=n('ShaderNodeMapping', Vector=pos, Scale=(4, 4, 13), Rotation=(.22, .12, 0)), Scale=1.6, Detail=8., Roughness=.68, Distortion=1.1)
    rock = n.mix(n.ramp(strata, .28, .78), (.055, .057, .062, 1), (.26, .245, .225, 1))
    rock = n.mix(n.ramp(big, .4, .7, 0., .6), rock, (.13, .105, .082, 1))
    moss = n.mix(fine, (.022, .040, .012, 1), (.105, .135, .045, 1))
    mossy = n.math('MULTIPLY', n.ramp(n.math('ADD', up, n.math('MULTIPLY', big, .35)), .82, 1.02), n.math('MULTIPLY', n.ramp(z, .85, .60), n.ramp(z, WATER + .004, WATER + .03)))
    col = n.mix(mossy, rock, moss)
    snow = n.value('snow')
    cover = n.ramp(n.math('ADD', n.math('ADD', n.math('MULTIPLY', up, .75), n.math('MULTIPLY', fine, .35)), snow), 1.28, 1.42)
    cover = n.math('MULTIPLY', cover, n.ramp(z, WATER - .002, WATER + .012))
    col = n.mix(n.ramp(z, WATER + .008, WATER - .012), col, (.020, .026, .026, 1))      # dark, wet lake bed
    col = n.mix(cover, col, (.82, .87, .93, 1))
    wet = n.mix(cover, (.30, .30, .30, 1), (.75, .75, .75, 1))
    wet = n.mix(mossy, wet, (.7, .7, .7, 1))
    bump = n('ShaderNodeBump', Strength=.7, Distance=.012, Height=n.math('ADD', big, n.math('MULTIPLY', fine, .5)))
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=col, Roughness=wet, Normal=bump, Subsurface_Weight=n.math('MULTIPLY', cover, .25), Subsurface_Radius=(.01, .012, .016)))
    st.setdefault('snow', []).append(m)
    k = 340
    g = np.linspace(-RI, RI, k)
    x, y = np.meshgrid(g, g, indexing='ij')
    r = np.hypot(x, y)
    q = np.minimum(1, (RI - .004) / np.maximum(r, 1e-6))
    x, y = x * q, y * q
    z = heights(x, y)
    v = np.stack([x, y, z], -1).reshape(-1, 3)
    keep = r < RI + .006
    f = [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(k - 1) for j in range(k - 1) if keep[i, j] and keep[i + 1, j + 1] and keep[i + 1, j] and keep[i, j + 1]]
    me = bpy.data.meshes.new('land')
    me.from_pydata(v.tolist(), [], f)
    add('land', me, m)
    pines()


def pines():
    """Conifers built needle by needle, then instanced."""
    m, n = material('needle')
    up = n('ShaderNodeSeparateXYZ', 'Z', Vector=n('ShaderNodeNewGeometry', 'Normal'))
    snow = n.value('snow')
    noise = n('ShaderNodeTexNoise', Vector=n('ShaderNodeTexCoord', 'Object'), Scale=60.)
    cover = n.ramp(n.math('ADD', n.math('ADD', n.math('MULTIPLY', n.math('ABSOLUTE', up), .45), n.math('MULTIPLY', noise, .7)), snow), 1.12, 1.35)
    base = n.mix(n('ShaderNodeObjectInfo', 'Random'), (.018, .045, .020, 1), (.050, .090, .032, 1))
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=n.mix(cover, base, (.80, .86, .93, 1)), Roughness=.6))
    st['snow'].append(m)
    bark = mat('bark', '#2b1f17', .9)
    kinds = []
    for s in range(3):
        r = random.Random(s)
        v, f = [], []

        def blade(p, d, L, w):
            d = d.normalized()
            side = d.cross(Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1)))).normalized() * w
            i = len(v)
            v.extend([p - side, p + side, p + d * L])
            f.append((i, i + 1, i + 2))
        for w in range(26):
            h = .10 + .90 * w / 26
            for b in range(8):
                a = r.uniform(0, 6.283)
                L = (.30 * (1 - h) ** .85 + .02) * r.uniform(.75, 1.1)
                d = Vector((math.cos(a), math.sin(a), -.32 + .5 * h))
                for q in range(int(7 + L * 60)):
                    u = (q + .5) / int(7 + L * 60)
                    p = Vector((0, 0, h)) + d * L * u + Vector((0, 0, -.05 * L * u * u))
                    for sgn in (-1, 1):
                        blade(p, d * .7 + sgn * Vector((-d.y, d.x, 0)) * .8 + Vector((0, 0, r.uniform(-.1, .35))), .045 * (1.1 - .5 * u), .0042)
        for q in range(30):
            blade(Vector((0, 0, .95 + .05 * r.random())), Vector((r.uniform(-1, 1), r.uniform(-1, 1), 1.6)), .05, .005)
        me = bpy.data.meshes.new('pine')
        me.from_pydata(v, [], f)
        kinds.append((me, lathe([(0, 0), (.017, 0), (.004, .97), (0, .98)], 8)))
    for me, t in kinds:
        me.materials.append(m)
        t.materials.append(bark)
    r, placed = random.Random(8), []
    while len(placed) < 95:
        a, d = r.uniform(0, 6.283), (RI - .05) * math.sqrt(r.random())
        x, y = d * math.cos(a), d * math.sin(a)
        X = np.array([x, x + .012, x, x - .012]), np.array([y, y, y + .012, y])
        h = heights(*X)
        slope = max(abs(h[1] - h[0]), abs(h[2] - h[0]), abs(h[3] - h[0])) / .012
        if h[0] < WATER + .015 or h[0] > .82 or slope > 1.5 or any((x - p) ** 2 + (y - q) ** 2 < .0009 for p, q in placed):
            continue
        placed.append((x, y))
        s = r.uniform(.09, .17) * (1.15 - .4 * (h[0] - WATER))
        rot = r.uniform(0, 6.28)
        for part in kinds[r.randrange(3)]:
            o = bpy.data.objects.new('pine', part)
            bpy.context.collection.objects.link(o)
            o.location, o.scale, o.rotation_euler = (x, y, h[0] - .006), (s, s, s), (r.uniform(-.04, .04), r.uniform(-.04, .04), rot)


# --- water: the 2-D wave equation, driven by every raindrop that lands ------------------------------------------------
def weather(t):
    """(rain 0..1, storm 0..1, snow 0..1, ground cover 0..1)"""
    storm = 1. if t < HERO else smooth(TURN1 + .3, STORM + .3, t) * (1 - smooth(TURN2 + .2, SNOW, t))
    snow = smooth(TURN2 + .45, SNOW + .1, t)
    rain = (.22 if t >= HERO else 1.) + (.78 * storm if t >= HERO else 0)
    return rain * (1 - smooth(TURN2 + .25, SNOW - .1, t)), storm, snow, smooth(SNOW - .4, END + .1, t)


def simulate():
    k = 180
    g = np.linspace(-RI, RI, k)
    X, Y = np.meshgrid(g, g, indexing='ij')
    inside = np.hypot(X, Y) < RI - .003
    wet = inside & (heights(X, Y) < WATER)
    h, v, out, spray = np.zeros((k, k)), np.zeros((k, k)), [], []
    dx, sub = g[1] - g[0], 6
    dt = 1 / FPS / sub
    c2 = (.55) ** 2
    cells = np.argwhere(wet)
    for f in range(-20, N):
        rain, storm, snow, _ = weather(max(f, 0) / FPS)
        if f >= 0 and f / FPS >= HERO and (f - 1) / FPS < HERO:
            h *= .2
            v *= .2
        for _ in range(sub):
            for i, j in cells[rng.integers(0, len(cells), rng.poisson(5.0 * rain ** 1.5))]:
                a, b = slice(max(i - 3, 0), i + 4), slice(max(j - 3, 0), j + 4)
                d2 = (X[a, b] - X[i, j]) ** 2 + (Y[a, b] - Y[i, j]) ** 2
                v[a, b] -= .55 * np.exp(-d2 / (1.2 * dx) ** 2)
                if f >= 0:
                    for _ in range(3):
                        ang = rng.uniform(0, 6.283)
                        spray.append((f / FPS, X[i, j], Y[i, j], .16 * math.cos(ang), .16 * math.sin(ang), rng.uniform(.35, .75), rng.uniform(.0018, .0042)))
            pad = np.pad(h, 1, mode='edge')
            lap = pad[2:, 1:-1] + pad[:-2, 1:-1] + pad[1:-1, 2:] + pad[1:-1, :-2] - 4 * h
            v += dt * c2 / dx ** 2 * lap
            v *= .9955
            h += dt * v
            h[~wet] = 0
        if f >= 0:
            out.append(h.astype('f4').copy())
    st['wave'], st['spray'] = out, np.array(spray)
    # closed body of water: simulated surface, straight wall, flat bottom
    n = 128
    m, nd = material('water')
    w = nd('ShaderNodeBsdfPrincipled', Base_Color=(.80, .92, .95, 1), Roughness=.0, IOR=1.333, Transmission_Weight=1.)
    nd.out(nd('ShaderNodeMixShader', i0=nd('ShaderNodeLightPath', 'Is Shadow Ray'), i1=w, i2=nd('ShaderNodeBsdfTransparent', Color=(.62, .78, .82, 1))))
    rad = np.linspace(0, 1, 100)[1:] * (RI - .0015)
    ang = np.arange(n * 2) * math.pi / n
    x, y = np.concatenate([[0], np.outer(rad, np.cos(ang)).ravel()]), np.concatenate([[0], np.outer(rad, np.sin(ang)).ravel()])
    q = n * 2
    f = [(0, 1 + i, 1 + (i + 1) % q) for i in range(q)]
    for a in range(len(rad) - 1):
        f += [(1 + a * q + i, 1 + (a + 1) * q + i, 1 + (a + 1) * q + (i + 1) % q, 1 + a * q + (i + 1) % q) for i in range(q)]
    top = 1 + (len(rad) - 1) * q
    base = len(x)
    X2, Y2 = np.concatenate([x, x[top:]]), np.concatenate([y, y[top:]])
    f += [(top + i, base + i, base + (i + 1) % q, top + (i + 1) % q) for i in range(q)] + [tuple(base + i for i in reversed(range(q)))]
    me = bpy.data.meshes.new('water')
    Z = np.full(len(X2), WATER)
    Z[base:] = FLOOR + .003
    me.from_pydata(np.stack([X2, Y2, Z], -1).tolist(), [], f)
    add('water', me, m)
    st['water'] = (me, X2, Y2, Z, base, g)


def set_water(i):
    me, x, y, z, base, g = st['water']
    h = st['wave'][min(i, N - 1)]
    u, v = (x[:base] - g[0]) / (g[1] - g[0]), (y[:base] - g[0]) / (g[1] - g[0])
    a, b = np.clip(u.astype(int), 0, len(g) - 2), np.clip(v.astype(int), 0, len(g) - 2)
    p, q = u - a, v - b
    z[:base] = WATER + np.clip((h[a, b] * (1 - p) + h[a + 1, b] * p) * (1 - q) + (h[a, b + 1] * (1 - p) + h[a + 1, b + 1] * p) * q, -.02, .02)
    me.vertices.foreach_set('co', np.stack([x, y, z], -1).astype('f4').ravel())
    me.update()


# --- sky ---------------------------------------------------------------------------------------------------------------
def st_color(n):
    return n.mix(n.value('dark', 0.), (.985, .988, .992, 1), (.80, .83, .87, 1))


def cloud():
    """Billowing cloud, baked to a voxel grid once per frame (cheap to light) and shaded as a real scattering volume."""
    m, n = material('cloud')
    n.out(n('ShaderNodeVolumePrincipled', Density=n.value('density', 42.), Anisotropy=.25, Color=st_color(n),
            Emission_Color=(.55, .66, .82, 1), Emission_Strength=n.value('lift', 0.)), 'Volume')
    g = bpy.data.node_groups.new('cloud', 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n = Nodes(g)
    p = n('GeometryNodeInputPosition')
    t = n.value('time')
    warp = n('ShaderNodeTexNoise', 'Color', Vector=p, Scale=5., Detail=2.)
    q = n('ShaderNodeVectorMath', _set={'operation': 'ADD'}, i0=p, i1=n('ShaderNodeVectorMath', _set={'operation': 'SCALE'}, i0=warp, Scale=.09))
    noise = n('ShaderNodeTexNoise', _set={'noise_dimensions': '4D'}, Vector=q, W=t, Scale=7., Detail=6., Roughness=.6)
    s = n('ShaderNodeSeparateXYZ', Vector=p)
    r = n('ShaderNodeVectorMath', 'Value', _set={'operation': 'LENGTH'}, i0=n('ShaderNodeCombineXYZ', X=s, Y=s.node.outputs[1]))
    z = s.node.outputs[2]
    fall = n.math('MULTIPLY', n.ramp(r, .565, .36), n.math('MULTIPLY', n.ramp(z, 1.18, 1.46), n.ramp(z, 1.77, 1.60)))
    puffs = 0.
    for scale, w in ((5., .62), (11., .28), (23., .10)):       # inverted cells: round billows on billows
        c = n('ShaderNodeTexVoronoi', _set={'voronoi_dimensions': '4D', 'feature': 'F1'}, Vector=q, W=t, Scale=scale)
        puffs = n.math('ADD', puffs, n.math('MULTIPLY', n.math('SUBTRACT', 1., c), w))
    lump = n.math('ADD', n.math('MULTIPLY', noise, .40), n.math('MULTIPLY', puffs, .60))
    lump = n.math('ADD', lump, n.math('MULTIPLY', n.math('SUBTRACT', fall, 1.), .55))
    v = n('GeometryNodeVolumeCube', Density=n.ramp(lump, .36, .47), Min=(-.57, -.57, 1.18), Max=(.57, .57, 1.77))
    for a, k in (('X', 112), ('Y', 112), ('Z', 64)):
        v.node.inputs['Resolution ' + a].default_value = k
    o = g.nodes.new('NodeGroupOutput')
    g.links.new(n('GeometryNodeSetMaterial', Geometry=v, Material=m), o.inputs[0])
    ob = add('cloud', bpy.data.meshes.new('cloud'), m, smooth_faces=False)
    ob.modifiers.new('g', 'NODES').node_group = g
    st['cloud'], st['cloudtree'] = m, g


def bolt(seed):
    r = random.Random(seed)
    segs, tips = [], []

    def strike(a, b, rad, depth):
        pts = [a, b]
        sway = (b - a).length * .16
        for _ in range(6):
            new = [pts[0]]
            for p, q in zip(pts, pts[1:]):
                new += [(p + q) / 2 + Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .4))) * sway * .5, q]
            pts, sway = new, sway * .54
        segs.append((pts, rad))
        if depth:
            for _ in range(5 if depth == 2 else 2):
                i = r.randrange(6, int(len(pts) * .75))
                e = pts[i] + Vector((r.uniform(-.24, .24), r.uniform(-.16, .16), -r.uniform(.12, .34)))
                if math.hypot(e.x, e.y) < RI - .06:
                    strike(pts[i], e, rad * .42, depth - 1)
    end = {0: (.12, -.14), 1: (-.27, -.32), 2: (.30, -.24)}[seed]
    ez = max(WATER, float(heights(np.array([end[0]]), np.array([end[1]]))[0]))
    strike(Vector((end[0] * .3 + .03, .02, 1.36)), Vector((*end, ez)), .0027, 2)
    bm = bmesh.new()
    for pts, rad in segs:
        rings = []
        for i, p in enumerate(pts):
            w = rad * (1 - .65 * i / len(pts))
            rings.append([bm.verts.new(p + Vector((w * math.cos(c), w * math.sin(c), 0))) for c in (0, 1.57, 3.14, 4.71)])
        for a, b in zip(rings, rings[1:]):
            for k in range(4):
                bm.faces.new([a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]])
    me = bpy.data.meshes.new('bolt')
    bm.to_mesh(me)
    o = add('bolt', me, st['boltmat'])
    o.visible_shadow = o.visible_diffuse = False
    main = segs[0][0]
    return o, [main[len(main) // 5], main[len(main) // 2], main[-6]]


def sky():
    cloud()
    m, n = material('boltmat')
    n.out(n('ShaderNodeEmission', Color=(.72, .82, 1, 1), Strength=n.value('power', 60.)))
    st['boltmat'] = m
    st['bolts'] = [bolt(i) for i in range(3)]
    st['blight'] = []
    for i in range(4):
        l = bpy.data.lights.new('b', 'POINT')
        l.color, l.shadow_soft_size = (.66, .78, 1), .03 if i < 3 else .08
        o = bpy.data.objects.new('b', l)
        bpy.context.collection.objects.link(o)
        o.visible_camera = o.visible_glossy = o.visible_transmission = False
        st['blight'].append(o)
    streak, n = material('streak')
    fres = n('ShaderNodeBsdfPrincipled', Base_Color=(.9, .95, 1, 1), Roughness=.05, IOR=1.33, Specular_IOR_Level=1.)
    n.out(n('ShaderNodeMixShader', i0=.24, i1=n('ShaderNodeBsdfTransparent'), i2=fres))
    drop = glass('drop', 1.333)
    flake, n = material('flake')
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=(.93, .95, .98, 1), Roughness=.7, Subsurface_Weight=.4, Subsurface_Radius=(.006, .006, .007), Emission_Color=(.75, .85, 1, 1), Emission_Strength=.03))
    st['rain'] = Cloudlet('rain', ball(6, 6), 900, streak)
    st['flakes'] = Cloudlet('flakes', ball(6, 5, .38, 3), 1500, flake)
    st['splash'] = Cloudlet('splash', ball(6, 5), 700, drop)
    a = rng.uniform(0, 6.283, 900), (RI - .03) * np.sqrt(rng.random(900)), rng.random(900), rng.uniform(.75, 1.25, 900)
    st['r'] = (a[1] * np.cos(a[0]), a[1] * np.sin(a[0]), a[2], a[3])
    a = rng.uniform(0, 6.283, 1500), (RI - .035) * np.sqrt(rng.random(1500)), rng.random(1500), rng.uniform(.0028, .0075, 1500) * rng.uniform(.6, 1, 1500)
    st['f'] = (a[1] * np.cos(a[0]), a[1] * np.sin(a[0]), a[2], a[3], rng.uniform(0, 6.283, 1500))
    st['fg'] = heights(st['f'][0], st['f'][1])
    st['rg'] = heights(st['r'][0], st['r'][1])


def fall(t):
    rain, storm, snow, _ = weather(t)
    x, y, ph, sp = st['r']
    n = int(900 * rain)
    g = np.maximum(WATER, st['rg'])
    u = (ph + t * 2.6 * sp) % 1
    z = 1.40 - u * (1.40 - g)
    L = .030 + .034 * storm
    ok = (np.arange(900) < n) & (z - L > g)
    st['rain'].set(np.stack([x, y, z], -1)[ok], np.stack([np.full(900, .0014), np.full(900, .0014), L * sp], -1)[ok])
    x, y, ph, s, a = st['f']
    g = np.maximum(WATER, st['fg'])
    u = (ph + (t - TURN2) * .21) % 1
    X, Y = x + .035 * np.sin(a + 5 * u + t * .8), y + .035 * np.cos(a * 1.7 + 4 * u)
    k = np.minimum(1, (RI - .02) / np.hypot(X, Y))
    ok = np.arange(1500) < 1500 * snow
    st['flakes'].set(np.stack([X * k, Y * k, 1.40 - u * (1.40 - g)], -1)[ok], np.stack([s, s, s * .7], -1)[ok])
    q = st['spray']
    q = q[(q[:, 0] <= t) & (q[:, 0] > t - .16)][-700:]
    d = t - q[:, 0] + .008
    z = WATER + q[:, 5] * d - .5 * 9.81 * .9 * d * d
    ok = z > WATER
    st['splash'].set(np.stack([q[:, 1] + q[:, 3] * d, q[:, 2] + q[:, 4] * d, z], -1)[ok], np.repeat(q[:, 6:7], 3, 1)[ok])


def lightning(t):
    f, shape = 0., 0
    for at, s in BOLTS:
        i = int(round((t - at) * FPS))
        if 0 <= i < len(FLICKER):
            f, shape = FLICKER[i], s
    for i, (o, _) in enumerate(st['bolts']):
        o.hide_render = f < .1 or i != shape
    pts = st['bolts'][shape][1]
    for i, o in enumerate(st['blight']):
        o.location = pts[i] + Vector((0, -.03, 0)) if i < 3 else (pts[0].x, pts[0].y, 1.47)
        o.data.energy = f * (6.0 if i < 3 else 16.)
    st['boltmat'].node_tree.nodes['power'].outputs[0].default_value = 190 * f + 4
    return f


# --- product -----------------------------------------------------------------------------------------------------------
def product():
    g = glass()
    body = round_profile([(0, .06), (R, .06), (R, TOP), (RI, TOP), (RI, FLOOR), (0, FLOOR)], [0, .035, .012, .012, .05, 0], 8)
    add('vessel', lathe(body, 192), g)
    steel, dark, black = brushed('steel', '#c9ccd1', .24), brushed('gunmetal', '#4a4d53', .30), brushed('anodised', '#17181b', .38)
    add('foot', lathe(round_profile([(0, 0), (R + .035, 0), (R + .035, .085), (R + .008, .105), (R + .008, .075), (0, .055)], [0, .008, .012, .004, .003, 0], 5), 192), dark)
    m, n = material('ring')
    n.out(n('ShaderNodeEmission', Color=(1., .72, .42, 1), Strength=n.value('glow', .10)))
    st['ring'] = m
    add('ring', lathe([(0, .056), (R + .003, .056), (R + .003, .064), (0, .064)], 192), m)
    # fixed collar with engraved settings, and the dial that stands on it
    add('collar', lathe(round_profile([(0, TOP - .02), (RI - .004, TOP - .02), (RI - .004, TOP + .004), (R + .012, TOP + .004), (R + .012, TOP + .075), (R - .02, TOP + .10), (0, TOP + .10)], [0, .002, .002, .006, .012, .012, 0], 5), 192), black)
    face = TOP + .10
    dial = bpy.data.objects.new('dial', None)
    bpy.context.collection.objects.link(dial)
    st['dial'] = dial
    # knurled grip
    kn = 132
    bm = bmesh.new()
    rows = []
    for z, r, d in ((.006, .392, 0), (.012, .400, 0), (.024, .400, 1), (.205, .400, 1), (.217, .400, 0), (.224, .392, 0)):
        rows.append([bm.verts.new(((r - (.008 * d if k % 2 else 0)) * math.cos(math.pi * k / kn), (r - (.008 * d if k % 2 else 0)) * math.sin(math.pi * k / kn), face + z)) for k in range(kn * 2)])
    for a, b in zip(rows, rows[1:]):
        for k in range(kn * 2):
            j = (k + 1) % (kn * 2)
            bm.faces.new([a[k], a[j], b[j], b[k]])
    me = bpy.data.meshes.new('grip')
    bm.to_mesh(me)
    add('grip', me, dark, smooth_faces=False).parent = dial
    add('gap', lathe([(0, face), (.375, face), (.375, face + .01), (0, face + .01)], 96), mat('gap', '#050505', .6)).parent = dial
    lid = [(0, face + .15), (.391, face + .15), (.391, face + .232), (.372, face + .246), (.10, face + .238), (0, face + .238)]
    add('lid', lathe(round_profile(lid, [0, .002, .006, .012, .05, 0], 6), 256), brushed('turned', '#d3d6da', .20, 'face')).parent = dial
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.325, face + .2445))
    mark = bpy.context.object
    mark.scale = (.007, .062, .006)
    pm, n = material('pointer')
    n.out(n('ShaderNodeEmission', Color=(1., .66, .34, 1), Strength=5.))
    mark.data.materials.append(pm)
    mark.parent = dial
    ink = mat('ink', '#e9e6df', .5, emit=.12)
    font = bpy.data.fonts.load(os.path.join(ASSETS, '..', 'fonts', 'HankenGrotesk-Medium.ttf'))
    for text, deg in (('RAIN', -50), ('STORM', 0), ('SNOW', 50)):
        c = bpy.data.curves.new(text, 'FONT')
        c.body, c.font, c.size, c.align_x, c.align_y, c.space_character, c.extrude = text, font, .062, 'CENTER', 'CENTER', 1.22, .0006
        o = bpy.data.objects.new(text, c)
        bpy.context.collection.objects.link(o)
        c.materials.append(ink)
        a = math.radians(deg - 90)
        o.location, o.rotation_euler = (.508 * math.cos(a), .508 * math.sin(a), face + .0012), (0, 0, a + math.pi / 2)
    for k in range(-14, 15):
        if k % 7:
            a = math.radians(k * 50 / 7 - 90)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(.452 * math.cos(a), .452 * math.sin(a), face + .001))
            o = bpy.context.object
            o.scale, o.rotation_euler = (.022, .0028, .001), (0, 0, a)
            o.data.materials.append(ink)


def condensation():
    """Beads on the outside of the cold glass; a few grow heavy, run down and clear a track."""
    drop = glass('bead', 1.333)
    n, fine = 8000, 16000       # beads everywhere, plus a fine mist where the macro shot looks
    a = -math.pi / 2 + np.r_[rng.uniform(-1.5, 1.5, n), rng.uniform(-.55, .45, fine)]
    z = np.r_[rng.uniform(.14, 1.78, n), rng.uniform(.62, 1.46, fine)]
    s = np.clip(np.r_[rng.lognormal(math.log(.0042), .55, n), rng.lognormal(math.log(.0021), .35, fine)], .0011, .016)
    st['mist'] = np.r_[np.zeros(n, bool), np.ones(fine, bool)]
    n += fine
    keep = np.argsort(-s)
    a, z, s, mist = a[keep], z[keep], s[keep], st['mist'][keep]
    grid, ok = {}, np.zeros(n, bool)      # no two beads overlap
    for i in range(n):
        c = (int(a[i] * R / .034), int(z[i] / .034))
        near = [j for p in (-1, 0, 1) for q in (-1, 0, 1) for j in grid.get((c[0] + p, c[1] + q), ())]
        if all(((a[i] - a[j]) * R) ** 2 + (z[i] - z[j]) ** 2 > (.92 * (s[i] + s[j])) ** 2 for j in near):
            ok[i] = True
            grid.setdefault(c, []).append(i)
    a, z, s, st['mist'] = a[ok], z[ok], s[ok], mist[ok]
    st['c'] = [a, z, s, rng.uniform(.85, 1.2, len(a))]
    st['beads'] = Cloudlet('beads', ball(12, 8), len(a) - int(st['mist'].sum()) + 200, drop)
    st['mistbeads'] = Cloudlet('mist', ball(8, 5), int(st['mist'].sum()), drop)
    st['run'] = [(-1.75, 1.20, 8.7, .20), (-1.52, 1.34, 8.95, .30), (-1.38, 1.12, 9.6, .26), (-1.64, 1.30, 9.9, .34), (-1.20, 1.25, 9.2, .22), (-1.92, 1.30, 9.3, .28), (-1.45, 1.36, 10.1, .4)]
    m, nd = material('frost')
    p = nd('ShaderNodeTexCoord', 'Object')
    grow = nd.value('grow')
    hgt = nd('ShaderNodeSeparateXYZ', 'Z', Vector=p)
    fern = nd('ShaderNodeTexNoise', Vector=nd('ShaderNodeMapping', Vector=p, Scale=(1, 1, .45)), Scale=26., Detail=9., Roughness=.72, Distortion=2.2)
    fine = nd('ShaderNodeTexNoise', Vector=p, Scale=70., Detail=7., Roughness=.75)
    edge = nd.math('MAXIMUM', nd.ramp(hgt, .95, .16), nd.ramp(hgt, 1.45, 1.79))
    k = nd.ramp(nd.math('ADD', nd.math('ADD', edge, nd.math('MULTIPLY', fine, .55)), nd.math('ADD', grow, nd.math('MULTIPLY', fern, .55))), 1.56, 2.10)
    w = nd('ShaderNodeBsdfPrincipled', Base_Color=(.86, .92, .98, 1), Roughness=.55, Normal=nd('ShaderNodeBump', Strength=.6, Distance=.004, Height=fine))
    nd.out(nd('ShaderNodeMixShader', i0=nd.math('MULTIPLY', k, .80), i1=nd('ShaderNodeBsdfTransparent'), i2=w))
    st['frostmat'] = m
    bm = bmesh.new()
    rows = [[bm.verts.new(((R + .0012) * math.cos(2 * math.pi * k / 128), (R + .0012) * math.sin(2 * math.pi * k / 128), z)) for k in range(128)] for z in (.115, .6, 1.1, 1.78)]
    for p, q in zip(rows, rows[1:]):
        for k in range(128):
            bm.faces.new([p[k], p[(k + 1) % 128], q[(k + 1) % 128], q[k]])
    me = bpy.data.meshes.new('frost')
    bm.to_mesh(me)
    st['frost'] = add('frost', me, m)


def beads(t):
    a, z, s, tall = st['c']
    macro = GLASS <= t < DIAL2
    size = s.copy() if macro else s * np.clip(1.25 * np.maximum(smooth_np(1.05, 1.70, z), smooth_np(.62, .20, z)) - .25, 0, .8)
    if not macro:
        size[st['mist']] = 0
    ex = []
    if macro:
        for a0, z0, at, v in st['run']:
            d = max(0, t - at)
            zz = z0 - v * d * (1 + .25 * math.sin(7 * d)) - .10 * d * d
            aa = a0 + .012 * math.sin(9 * zz) + .006 * math.sin(23 * zz)
            tr = a0 + .012 * np.sin(9 * z) + .006 * np.sin(23 * z)
            size[(np.abs(a - tr) * R < .016) & (z > zz) & (z < z0 + .01)] = 0
            ex.append((aa, zz, .0135, 1.55))
            for q in np.arange(zz + .035, z0, .031):      # residue beads left in the track
                j = math.sin(q * 91)
                ex.append((a0 + .012 * math.sin(9 * q) + .006 * math.sin(23 * q) + .004 * j, q, .0028 + .0014 * abs(j), 1.1))
    st['mistbeads'].o.hide_render = not macro
    st['frost'].hide_render = weather(t)[2] < .05
    st['frostmat'].node_tree.nodes['grow'].outputs[0].default_value = .30 * smooth(SNOW, END + 1.2, t)
    if not macro and st.get('still'):       # beads only move in the macro shot
        return
    st['still'] = not macro

    def lay(cloudlet, A, Z, S, T):
        c, q, o = np.cos(A), np.sin(A), np.zeros(len(A))
        rot = np.stack([np.stack([-q, c, o], -1), np.stack([o, o, o + 1], -1), np.stack([c, q, o], -1)], -1)      # local z points out of the glass
        cloudlet.set(np.stack([(R + .0002) * c, (R + .0002) * q, Z], -1), np.stack([S, S * T, S * .52], -1), rot)
    ok = size > .0006
    if macro:
        k = ok & st['mist']
        lay(st['mistbeads'], a[k], z[k], size[k], tall[k])
    ok &= ~st['mist']
    A, Z, S, T = a[ok], z[ok], size[ok], tall[ok]
    if ex:
        e = np.array(ex)
        A, Z, S, T = np.r_[A, e[:, 0]], np.r_[Z, e[:, 1]], np.r_[S, e[:, 2]], np.r_[T, e[:, 3]]
    lay(st['beads'], A, Z, S, T)


def smooth_np(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


# --- the room -----------------------------------------------------------------------------------------------------------
def room():
    """A window seat at night: the city is the panorama behind."""
    tabletop(wood('walnut', *WALNUT, rough=.34), -8, 8, -3.6, 3.4)
    st['shade'], st['bulb'] = lamp((2.05, 2.0, 0), 210, 1.15)
    book(bookcloth('green', (.030, .070, .055, 1)), 2.1, 1.5, .34, (-2.15, 1.75, 0), 12)
    book(bookcloth('rust', (.27, .075, .032, 1)), 1.9, 1.35, .26, (-2.20, 1.70, .34), -6)
    mug(ceramic('cream', (.60, .54, .45, 1), .6), (-1.32, .95, 0), .36, .74, 215)
    city(95, -30, 19)


GRIP = {'thumb': (18, 26, 16), 'index': (34, 40, 24), 'middle': (36, 42, 26), 'ring': (46, 50, 30), 'little': (52, 52, 32)}


def hand():
    a = st['arm'] = Arm('warm', {'knit': True, 'color': (.115, .135, .17, 1)})
    face = TOP + .10
    spots = {f: (.405 * math.cos(math.radians(d)), .405 * math.sin(math.radians(d)), face + z) for f, d, z in (('thumb', -86, .12), ('index', 213, .13), ('middle', 181, .115), ('ring', 149, .105))}
    st['hold'] = a.grasp((-.804, .201, -.559), (-.57, .07, -.82), spots, GRIP)
    print('fingertips within', round(a.miss, 3))


def angle(t):
    """Dial angle in degrees; the pointer sits on RAIN, STORM or SNOW."""
    if t < HERO:
        return 0.
    return -50 + 50 * smooth(TURN1, TURN1 + .8, t) + 50 * smooth(TURN2, TURN2 + .7, t)


def build(spp, scale):
    photo_studio(spp, scale, 'kitchen_2e5a5d3a.exr', ROOM, TURN, .12, 2.4)
    product()
    landscape()
    simulate()
    sky()
    condensation()
    room()
    hand()
    softbox('left', (-3.4, .6, 2.2), (0, 0, .9), .7, 3.6, 40, (.70, .84, 1))
    softbox('top', (.4, .5, 4.6), (0, 0, 1.4), 1.8, 1.2, 26, (.92, .96, 1))
    key = softbox('key', (-2.4, -2.6, 3.4), (0, 0, .7), 1., 1., 190, (.95, .97, 1))      # lights the landscape; kept out of reflections
    key.visible_transmission = key.visible_glossy = False
    st['lamps'] = [(o, o.data.energy) for o in bpy.data.objects if o.type == 'LIGHT' and (o.data.type == 'AREA' or o.name.startswith('bulb'))]
    st['flash'] = []                      # what the lightning throws into the room
    for loc in ((0, -.75, 1.25), (-.8, .3, 1.3), (.8, .3, 1.3)):
        l = bpy.data.lights.new('flash', 'POINT')
        l.color, l.shadow_soft_size = (.62, .76, 1), .12
        o = bpy.data.objects.new('flash', l)
        bpy.context.collection.objects.link(o)
        o.location = loc
        o.visible_camera = o.visible_glossy = o.visible_transmission = False
        st['flash'].append(o)


def frame(t):
    i = min(N - 1, int(round(t * FPS)))
    rain, storm, snow, cover = weather(t)
    set_water(i)
    fall(t)
    beads(t)
    f = lightning(t)
    c = st['cloud'].node_tree.nodes
    st['cloudtree'].nodes['time'].outputs[0].default_value = t * (.10 + .0) + .12 * smooth(TURN1, STORM + 2, t)
    c['density'].outputs[0].default_value = 26 + 40 * storm
    c['dark'].outputs[0].default_value = storm
    dim = 1. if DIAL <= t < STORM or DIAL2 <= t < SNOW else 1 - .72 * storm       # the lamp sinks with the storm so the lightning carries the shot
    for o, power in st['lamps']:
        o.data.energy = power * (dim if o.name.startswith('bulb') else .4 + .6 * dim)
    st['shade'].node_tree.nodes['glow'].outputs[0].default_value = .95 * dim
    for o in st['flash']:
        o.data.energy = 300 * f
    bpy.context.scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = ROOM * dim
    for m in st['snow']:
        m.node_tree.nodes['snow'].outputs[0].default_value = -.02 + 1.07 * cover
    a = angle(t)
    st['dial'].rotation_euler[2] = math.radians(a)
    hands = DIAL <= t < STORM or DIAL2 <= t < SNOW
    st['arm'].show(hands)
    if hands:
        start = -50 if t < STORM else 0
        come = 1 - smooth(DIAL - .2, DIAL + .75, t) if t < STORM else 0
        go = smooth(TURN1 + .95, STORM + .2, t) if t < STORM else 0
        m = Matrix.Translation((.55 * come ** 2.5 + .5 * go ** 2.5, .25 * come ** 2.5 + .3 * go ** 2.5, .75 * come + .75 * go)) @ Matrix.Rotation(math.radians(a - start - 22), 4, 'Z') @ st['hold']      # straight up and down near the dial
        for o in st['arm'].parts:
            o.matrix_world = m
    e = lambda x, y, p, q, s, z: mix(mix(x, y, smooth(p, q, t)), z, 0) if s else mix(x, y, (t - p) / (q - p))
    lin_ = lambda x, y, p, q: mix(x, y, (t - p) / (q - p))
    if t < HERO:        # inside the storm: long lens through the glass at water level
        shoot(lin_((.60, -2.5, .80), (.44, -2.15, .76), STRIKE, HERO), lin_((.0, 0, .80), (.0, 0, .80), STRIKE, HERO), 75, 6.3, (.02, -.25, .7))
    elif t < DIAL:      # the object on its table
        shoot(lin_((-1.7, -8.6, 2.35), (-1.15, -7.6, 2.05), HERO, DIAL), lin_((.22, 0, 1.42), (.16, 0, 1.36), HERO, DIAL), 50, 4, (0, -.5, 1.1))
    elif t < STORM:     # hand on the dial
        shoot(lin_((-1.25, -2.9, 3.25), (-.85, -2.75, 3.15), DIAL, STORM), (.0, -.10, 1.98), 60, 4, (-.05, -.42, 2.02))
    elif t < GLASS:     # low and close as it breaks
        shoot(lin_((1.55, -7.4, 1.25), (1.15, -6.3, 1.2), STORM, GLASS), lin_((-.10, 0, 1.36), (-.04, 0, 1.24), STORM, GLASS), 50, 4, (0, -.4, .9))
    elif t < DIAL2:     # beads on cold glass, storm out of focus behind
        shoot(lin_((-.55, -1.75, 1.10), (-.25, -1.68, 1.02), GLASS, DIAL2), lin_((-.06, -R, 1.10), (.02, -R, 1.0), GLASS, DIAL2), 85, 4, (-.03, -R - .004, 1.05))
    elif t < SNOW:      # from above: storm to snow
        shoot(lin_((-1.5, -5.9, 2.75), (-1.3, -5.5, 2.6), DIAL2, SNOW), (.22, 0, 1.55), 54, 4, (0, -.45, 1.8))
    elif t < END:       # first snow on the peaks
        shoot(lin_((.75, -2.75, 1.05), (.35, -2.35, .92), SNOW, END), lin_((-.02, 0, .86), (-.04, 0, .74), SNOW, END), 78, 6.3, (-.06, -.2, .7))
    else:               # portrait
        shoot(lin_((-.9, -7.6, 1.9), (-.55, -8.3, 2.05), END, SECONDS), lin_((.14, 0, 1.42), (.20, 0, 1.52), END, SECONDS), 50, 4, (0, -.5, 1.1))


if __name__ == '__main__':
    run(build, frame, SECONDS, 16)
