"""HEARTWOOD: one drop on an old wooden chair, and the wood remembers being a tree. It sprouts, blossoms and bears cherries, indoors.
Scene scale: 1 unit = 10 cm. The tree is grown from rules with a fixed seed, so every frame can be rendered on its own."""
from people import *
from rooms import *

SECONDS = 15.8
WIDE, BLOOM, FALL, PICK, END = 2.6, 5.0, 7.4, 10.0, 12.3
YAW = math.radians(-24)
RZ = np.array([[math.cos(YAW), -math.sin(YAW), 0], [math.sin(YAW), math.cos(YAW), 0], [0, 0, 1]])
SEAT, RAIL = 4.5, 9.0
LEAVE, LAND, WAKE = .30, .46, .58              # the drop lets go, lands, and the wood answers
SUN = Vector((.46, .70, -.50)).normalized()
st = {}


def W_(x, y, z):
    """Chair coordinates (seat centre on the floor, back towards +y) to the room."""
    return RZ @ np.array([x, y, z], 'f8')


DROP = W_(0, 2.14, RAIL)


def ss(a, b, t):
    x = np.clip((np.asarray(t, 'f8') - a) / (np.asarray(b) - a), 0, 1)
    return x * x * (3 - 2 * x)


def box(name, m, lo, hi, bevel=.02, seg=4):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name = name
    o.scale = [b - a for a, b in zip(lo, hi)]
    o.location = [(a + b) / 2 for a, b in zip(lo, hi)]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = o.modifiers.new('b', 'BEVEL')
    b.width, b.segments = bevel, seg
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    o.modifiers.new('n', 'WEIGHTED_NORMAL')
    o.data.materials.append(m)
    return o


def grid(name, P, m):
    a, b = P.shape[:2]
    i = np.arange(a * b).reshape(a, b)
    me = bpy.data.meshes.new(name)
    me.from_pydata(P.reshape(-1, 3).tolist(), [], np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4).tolist())
    return add(name, me, m)


def rod(name, pts, rad, m, n=24):
    """A turned or bent piece of wood along points, radius (or two radii for an oval) per point."""
    P = np.asarray(pts, 'f8')
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.array([1., 0, 0]) if abs(T[0, 0]) < .8 else np.array([0, 0, 1.])
    U = ref - (T @ ref)[:, None] * T
    U /= np.linalg.norm(U, axis=1)[:, None]
    V = np.cross(T, U)
    R = np.asarray(rad, 'f8')
    R = np.stack([R, R], 1) if R.ndim == 1 else R
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    Q = P[:, None] + R[:, :1, None] * np.cos(a)[None, :, None] * U[:, None] + R[:, 1:, None] * np.sin(a)[None, :, None] * V[:, None]
    k = len(P)
    f = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(k - 1) for j in range(n)]
    f += [list(range(n))[::-1], [(k - 1) * n + j for j in range(n)]]
    me = bpy.data.meshes.new(name)
    me.from_pydata(Q.reshape(-1, 3).tolist(), [], f)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    return add(name, me, m)


# --- the chair -------------------------------------------------------------------------------------------------------
def chair_wood(name, axis):
    """Worn cherry wood, grain along one axis; darkens where the drop soaks in."""
    m, n = material(name)
    p = n('ShaderNodeTexCoord', 'Object')
    sc = [34., 34., 34.]
    sc[axis] = 1.5
    sw = n('ShaderNodeTexNoise', Vector=p, Scale=.8, Detail=2.)
    q = n('ShaderNodeVectorMath', _set={'operation': 'ADD'}, i0=p, i1=n('ShaderNodeCombineXYZ', X=n.math('MULTIPLY', sw, .25), Y=n.math('MULTIPLY', sw, .25), Z=n.math('MULTIPLY', sw, .2)))
    g = n('ShaderNodeTexNoise', Vector=n('ShaderNodeMapping', Vector=q, Scale=tuple(sc)), Scale=.5, Detail=6., Roughness=.62)
    fine = n('ShaderNodeTexNoise', Vector=n('ShaderNodeMapping', Vector=p, Scale=tuple(s * 5 for s in sc)), Scale=1., Detail=3., Roughness=.7)
    k = n.math('ADD', n.math('MULTIPLY', g, .8), n.math('MULTIPLY', fine, .25))
    col = n.mix(n.ramp(k, .36, .68), (.072, .030, .014, 1), (.270, .135, .064, 1))
    worn = n('ShaderNodeTexNoise', Vector=p, Scale=1.1, Detail=7., Roughness=.65)
    col = n.mix(n.ramp(worn, .52, .74, 0., .45), col, (.34, .215, .125, 1))
    col = n.mix(n.ramp(fine, .66, .74, 0., .6), col, (.05, .02, .01, 1))
    w = n('ShaderNodeVectorMath', 'Value', _set={'operation': 'LENGTH'}, i0=n('ShaderNodeVectorMath', _set={'operation': 'MULTIPLY'}, i0=n('ShaderNodeVectorMath', _set={'operation': 'SUBTRACT'}, i0=n('ShaderNodeNewGeometry'), i1=tuple(DROP)), i1=(1, 1, 1)))
    edge = n.math('ADD', w, n.math('MULTIPLY', n.math('SUBTRACT', k, .5), .35))
    wet = n.math('MULTIPLY', n.ramp(n.math('SUBTRACT', edge, n.value('wet', 0.)), .05, -.03), n.value('damp', 0.))
    col = n.mix(wet, col, n('ShaderNodeMix', 2, _set={'data_type': 'RGBA', 'blend_type': 'MULTIPLY'}, i0=1., i6=col, i7=(.36, .30, .27, 1)))
    ro = n.math('SUBTRACT', n.ramp(worn, .3, .7, .38, .58), n.math('MULTIPLY', wet, .28))
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=col, Roughness=ro, Specular_IOR_Level=.45, Normal=n('ShaderNodeBump', Strength=.30, Distance=.010, Height=k)))
    st.setdefault('wet', []).append(m)
    return m


POST = [(1.72, 1.80, 0), (1.72, 1.86, 2.4), (1.74, 1.84, 4.5), (1.78, 1.98, 6.6), (1.84, 2.26, 8.8)]


def spline(pts, k):
    """Smooth curve through points."""
    from scipy.interpolate import CubicSpline
    P = np.asarray(pts, 'f8')
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    return CubicSpline(s, P)(np.linspace(0, s[-1], k))


def chair():
    vert, across = chair_wood('wood_z', 2), chair_wood('wood_x', 0)
    parts = []
    for sx in (1, -1):
        flip = np.array([sx, 1, 1])
        p = spline(POST, 60) * flip
        z = p[:, 2]
        r = .165 * np.clip(.70 + .10 * z, .7, 1) * (1 - .10 * np.clip((z - 6) / 3, 0, 1))
        r = r * np.where(z > 8.62, np.sqrt(np.clip(1 - ((z - 8.62) / .22) ** 2, .02, 1)), 1)
        parts.append(rod('post', p, r, vert))
        q = np.array([(1.86, -1.78, 0), (1.80, -1.70, 2.2), (1.72, -1.62, 4.3)]) * flip
        z = np.linspace(0, 1, 50)
        ring = .018 * (np.exp(-((z - .80) / .012) ** 2) + np.exp(-((z - .76) / .012) ** 2) + np.exp(-((z - .22) / .014) ** 2))
        parts.append(rod('leg', spline(q, 50), .115 + .075 * np.sin(math.pi * np.clip(z * 1.1, 0, 1)) ** 1.5 + ring, vert))
    # crest rail and two slats, bent for a back
    for zc, h, d, y0 in ((8.68, .32, .100, 2.24), (7.35, .22, .070, 2.06), (6.15, .22, .070, 1.90)):
        u = np.linspace(-1, 1, 60)
        x = u * 1.76
        y = y0 + .0 - .10 * (1 - u * u) * (1 if zc > 8 else 1)
        hh = h * (1 - .12 * u * u)
        k = 40
        a = np.linspace(0, 2 * math.pi, k, endpoint=False)
        e = 2 / 5.                         # a rounded plank
        cy, cz = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e
        lift = .0
        P = np.stack([np.repeat(x[:, None], k, 1), y[:, None] + d * cy[None], zc + lift + hh[:, None] * cz[None]], -1)
        me = bpy.data.meshes.new('slat')
        f = [[i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j] for i in range(59) for j in range(k)]
        me.from_pydata(P.reshape(-1, 3).tolist(), [], f)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        parts.append(add('slat', me, across))
    # seat: saddled slab with a rolled edge
    n = 120
    a = np.linspace(0, 2 * math.pi, 160, endpoint=False)
    e = 2 / 5.5
    cx, cy = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e
    rows = []
    for s, z in [(0., 0.)] + [(s, 0.) for s in np.linspace(.05, .955, 26)] + [(.955 + .045 * math.sin(q), -.055 + .055 * math.cos(q)) for q in np.linspace(.1, math.pi / 2, 7)] + [(1., -.16)] + [(.955 + .045 * math.cos(q), -.16 - .07 * math.sin(q)) for q in np.linspace(.2, math.pi / 2, 6)] + [(.5, -.23), (0., -.23)]:
        x, y = s * cx * (2.10 - .16 * (cy + 1) / 2), s * cy * 2.02
        dip = -.13 * np.exp(-((np.abs(x) - .85) / .75) ** 2 - ((y - .35) / 1.0) ** 2) * (z > -.01)
        rows.append(np.stack([x, y, SEAT + z + dip], -1))
    P = np.array(rows)
    k = 160
    f = [[i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j] for i in range(len(P) - 1) for j in range(k)]
    me = bpy.data.meshes.new('seat')
    me.from_pydata(P.reshape(-1, 3).tolist(), [], f)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    parts.append(add('seat', me, across))
    for a_, b_ in (((-1.82, -1.72, 2.0), (1.82, -1.72, 2.0)), ((-1.72, 1.85, 2.6), (1.72, 1.85, 2.6)), ((-1.80, -1.7, 1.45), (-1.72, 1.82, 1.45)), ((1.80, -1.7, 1.45), (1.72, 1.82, 1.45))):
        u = np.linspace(0, 1, 30)[:, None]
        parts.append(rod('rung', np.array(a_) * (1 - u) + np.array(b_) * u, .065 + .035 * np.sin(math.pi * u[:, 0]), across if a_[0] != b_[0] and abs(a_[0] - b_[0]) > 1 else chair_wood('wood_y', 1)))
    for o in parts:
        o.rotation_euler = (0, 0, YAW)


# --- the room --------------------------------------------------------------------------------------------------------
X0, Y1, TOP = -9.5, 8.5, 27.


def room():
    # old boards
    m, n = material('boards')
    p = n('ShaderNodeTexCoord', 'Object')
    r = n('ShaderNodeMapping', Vector=p, Rotation=(0, 0, math.pi / 2))
    b = n.t.nodes.new('ShaderNodeTexBrick')
    b.offset, b.offset_frequency = .37, 2
    n.t.links.new(r, b.inputs['Vector'])
    for k, v in (('Color1', (0, 0, 0, 1)), ('Color2', (1, 1, 1, 1)), ('Mortar', (.5, .5, .5, 1)), ('Scale', 1.), ('Mortar Size', .012), ('Mortar Smooth', .2), ('Brick Width', 17.), ('Row Height', 1.45)):
        b.inputs[k].default_value = v
    tone, gap = b.outputs['Color'], b.outputs['Fac']
    off = n('ShaderNodeVectorMath', _set={'operation': 'ADD'}, i0=p, i1=n('ShaderNodeVectorMath', _set={'operation': 'SCALE'}, i0=tone, Scale=7.3))
    g = n('ShaderNodeRGBToBW', Color=n('ShaderNodeTexImage', _set={'image': picture('grain.jpg')}, Vector=n('ShaderNodeMapping', Vector=off, Scale=(.10, .10, .10), Rotation=(0, 0, math.pi / 2))))
    col = n.mix(n.ramp(g, .15, .85), (.150, .088, .048, 1), (.400, .270, .165, 1))
    col = n.mix(n.math('MULTIPLY', tone, .35), col, (.25, .150, .085, 1))
    scuff = n('ShaderNodeTexNoise', Vector=p, Scale=.9, Detail=8., Roughness=.68)
    col = n.mix(n.ramp(scuff, .5, .75, 0., .35), col, (.50, .39, .28, 1))
    col = n.mix(gap, col, (.018, .011, .007, 1))
    h = n.math('SUBTRACT', n.math('MULTIPLY', g, .12), gap)
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=col, Roughness=n.ramp(scuff, .3, .7, .27, .46), Specular_IOR_Level=.45, Normal=n('ShaderNodeBump', Strength=.5, Distance=.03, Height=h)))
    box('floor', m, (-16, -28, -1), (16, 12, 0), .01)
    # lime plaster
    m, n = material('plaster')
    p = n('ShaderNodeTexCoord', 'Object')
    c = n('ShaderNodeTexNoise', Vector=p, Scale=.22, Detail=9., Roughness=.62)
    f = n('ShaderNodeTexNoise', Vector=p, Scale=3., Detail=8., Roughness=.66)
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=n.mix(n.ramp(c, .35, .68), (.43, .435, .385, 1), (.60, .585, .52, 1)), Roughness=.9, Normal=n('ShaderNodeBump', Strength=.22, Distance=.05, Height=f)))
    paint = mat('paint', '#d9d4c6', .42)
    box('back', m, (X0 - 1, Y1, -1), (16, Y1 + 1, TOP + 1), .02)
    box('right', m, (14, -28, -1), (15, Y1, TOP + 1), .02)
    box('front', m, (X0 - 1, -29, -1), (16, -28, TOP + 1), .02)
    box('ceiling', mat('ceiling', '#dedacd', .9), (X0 - 1, -29, TOP), (16, Y1 + 1, TOP + 1), .02)
    y0, y1, z0, z1 = -3.4, 5.4, .9, 22.5                       # a tall window in the left wall
    for lo, hi in (((X0 - 1, -28, -1), (X0, y0, TOP)), ((X0 - 1, y1, -1), (X0, Y1, TOP)), ((X0 - 1, y0, -1), (X0, y1, z0)), ((X0 - 1, y0, z1), (X0, y1, TOP))):
        box('left', m, lo, hi, .02)
    for y in (y0 + .2, (y0 + y1) / 2, y1 - .2):
        box('bar', paint, (X0 - .65, y - .2, z0), (X0 - .25, y + .2, z1), .05)
    for z in (z0 + .25, 6.6, 12., 17.4, z1 - .2):
        box('bar', paint, (X0 - .6, y0, z - .14), (X0 - .3, y1, z + .14), .04)
    for a, b_ in ((y0 - .75, y0), (y1, y1 + .75)):
        box('case', paint, (X0 - .02, a, 0), (X0 + .16, b_, z1 + .75), .05)
    box('case', paint, (X0 - .02, y0 - .75, z1), (X0 + .22, y1 + .75, z1 + .85), .05)
    box('sill', paint, (X0 - .1, y0 - .3, z0 - .25), (X0 + .55, y1 + .3, z0), .06)
    for o in bpy.data.objects:          # the sun is shaped by its own window frame, so these walls let it pass
        if o.name.split('.')[0] in ('left', 'front', 'ceiling', 'bar', 'case', 'sill'):
            o.visible_shadow = False
    # skirting and a moulded panel
    for lo, hi, bv in (((X0, Y1 - .14, 0), (14, Y1, 1.25), .04), ((X0, Y1 - .20, 1.20), (14, Y1, 1.38), .06)):
        box('skirting', paint, lo, hi, bv)
    for lo, hi in (((-6.9, 2.6), (8.2, 2.85)), ((-6.9, 22.1), (8.2, 22.35)), ((-6.9, 2.6), (-6.65, 22.35)), ((7.95, 2.6), (8.2, 22.35))):
        box('mould', m, (lo[0], Y1 - .12, lo[1]), (hi[0], Y1 + .02, hi[1]), .07)
    # sheer curtain, pulled to the far side of the window
    m, n = material('sheer')
    q = n('ShaderNodeTexCoord', 'Object')
    w = n('ShaderNodeTexNoise', Vector=n('ShaderNodeMapping', Vector=q, Scale=(30., 30., 30.)), Scale=1., Detail=3.)
    cl = n('ShaderNodeMixShader', i0=.55, i1=n('ShaderNodeBsdfDiffuse', Color=(.80, .77, .70, 1)), i2=n('ShaderNodeBsdfTranslucent', Color=(.86, .82, .74, 1)))
    n.out(n('ShaderNodeMixShader', i0=n.ramp(w, .3, .7, .55, .9), i1=n('ShaderNodeBsdfTransparent'), i2=cl))
    u, v = np.meshgrid(np.linspace(0, 1, 260), np.linspace(0, 1, 60), indexing='ij')
    st['curtain'] = (grid('curtain', np.stack([u, v, 0 * u], -1), m), u, v)
    rod('pole', [(X0 + .7, y, 23.6) for y in np.linspace(y0 - 1.2, y1 + 1.4, 12)], [.10] * 12, brushed('brass', '#a5844c', .35))
    # someone lives here
    gr, re_, ye = bookcloth('green', (.045, .085, .070, 1)), bookcloth('red', (.24, .065, .038, 1)), bookcloth('straw', (.42, .33, .19, 1))
    for i, (c_, w_, d_, h_, tt) in enumerate(((gr, 1.7, 2.3, .30, 20), (re_, 1.5, 2.1, .22, 9), (ye, 1.35, 1.9, .18, 31))):
        book(c_, w_, d_, h_, (4.45, 1.1, (0, .30, .52)[i]), tt)


def drape(t):
    o, u, v = st['curtain']
    z = .12 + 23.3 * (1 - v)
    a = .5 + .5 * v
    y = 3.1 + 3.7 * u + .10 * np.sin(1.3 * t + 3 * u) * v
    x = X0 + .75 + .26 * np.sin(u * 62 + .8 * np.sin(v * 2.2)) * a + .16 * np.sin(u * 23 + 1.) * v + (.35 + .22 * np.sin(1.15 * t + 2.2 * u)) * v ** 2 * (1 - u) ** .7 * (1 - .5 * v ** 6)
    o.data.vertices.foreach_set('co', np.stack([x, y, z], -1).astype('f4').ravel())
    o.data.update()


# --- growing ---------------------------------------------------------------------------------------------------------
K, SIDES, FINE = 26, 10, 48


class Tree:
    """Branches, leaves, blossom and fruit as flat arrays; grow(t) works them all out at once."""

    def __init__(self, seed=4):
        self.r = np.random.default_rng(seed)
        self.path, self.L, self.R, self.t0, self.dur, self.depth = [], [], [], [], [], []
        self.leaf, self.spur = [], []           # (branch, fraction, azimuth, size, delay) ; (branch, fraction, azimuth, bloom time)

    def branch(self, a, d, L, R, t0, dur, depth, up=.05, wander=.16, path=None):
        r = self.r
        if path is None:
            P = [np.asarray(a, 'f8')]
            d = unit(d)
            w = r.normal(0, 1, 3)
            for _ in range(FINE - 1):
                w = w * .86 + r.normal(0, 1, 3) * .5
                e = np.array([0, 0, up])
                p = P[-1]
                for ax, lo, hi in ((0, -6.2, 6.4), (1, -6.0, 6.4), (2, 7.0, 21.)):       # stay inside the room
                    e[ax] += .10 * max(0, lo - p[ax]) - .10 * max(0, p[ax] - hi)
                d = unit(d + w * wander * .25 + e)
                P.append(p + d * L / (FINE - 1))
            path = np.array(P)
        self.path.append(path)
        for k, v in (('L', L), ('R', R), ('t0', t0), ('dur', dur), ('depth', depth)):
            getattr(self, k).append(v)
        return len(self.L) - 1

    SHOOT = ((WAKE, .85, 1.5, 2.6, 4.2, 6.2), (0., .020, .085, .165, .62, 1.))      # the first shoot takes its time

    def front(self, b, t):
        if b == 0:
            return float(np.interp(t, *self.SHOOT))
        x = np.clip((t - self.t0[b]) / self.dur[b], 0, 1)
        return 1 - (1 - x) ** 1.9

    def when(self, b, f):
        """Time at which branch b reaches fraction f of its length."""
        if b == 0:
            return float(np.interp(f, self.SHOOT[1], self.SHOOT[0]))
        return self.t0[b] + self.dur[b] * (1 - (1 - f) ** (1 / 1.9))

    def at(self, b, f):
        P = self.path[b]
        x = np.clip(f, 0, 1) * (FINE - 1)
        i = int(min(x, FINE - 2))
        return P[i] + (P[i + 1] - P[i]) * (x - i), unit(P[i + 1] - P[i])

    def side(self, d, az, lean):
        """A direction leaning `lean` degrees away from d, at azimuth az."""
        x = unit(np.cross(d, [0, 0, 1.] if abs(d[2]) < .95 else [1., 0, 0]))
        y = np.cross(d, x)
        q = math.radians(lean)
        return d * math.cos(q) + (x * math.cos(az) + y * math.sin(az)) * math.sin(q)

    def spread(self, b, clear=.25):
        """Side branches, recursively."""
        r, dep = self.r, self.depth[b]
        if dep >= 3:
            return
        n = (7, 5, 4)[dep]
        az = r.uniform(0, 6.28)
        for i in range(n):
            f = clear + (.97 - clear) * (i + r.uniform(.2, .8)) / n
            p, d = self.at(b, f)
            az += 2.4 + r.normal(0, .25)
            v = self.side(d, az, r.uniform(38, 62))
            v[2] += .12
            L = self.L[b] * (.62, .55, .52)[dep] * r.uniform(.75, 1.15) * (1.15 - .5 * f)
            rad = self.R[b] * (1 - f) ** .6 * .62 + .012
            c = self.branch(p, v, L, rad, self.when(b, f) + r.uniform(0, .15), r.uniform(.8, 1.3) * (1.25, 1.05, .9)[dep], dep + 1, (.035, .02, .0)[dep], .2)
            self.spread(c, .2)
            self.dress(c)

    def dress(self, b):
        """Leaves and flowering spurs."""
        r, dep, L = self.r, self.depth[b], self.L[b]
        n = int(L * (1.6, 2.6, 5.5)[dep - 1]) + (0, 1, 2)[dep - 1]
        for i in range(n):
            f = (i + r.uniform(.3, 1)) / (n + .2) if dep > 1 else r.uniform(.45, 1)
            self.leaf.append((b, min(f, .995), i * 2.4 + r.uniform(-.4, .4), r.uniform(.62, 1.02), r.uniform(.0, .25)))
        for i in range(r.poisson(L * (.9, 1.15, 1.5)[dep - 1])):
            self.spur.append((b, r.uniform(.25, .98), r.uniform(0, 6.28), r.uniform(4.7, 6.7)))


def ribbon(n_u, n_v, width, cup, curl, fold=0., wave=0., notch=0.):
    """A leaf or petal from the origin along +x, face towards +z; returns (n_u*n_v, 3)."""
    u, v = np.meshgrid(np.linspace(0, 1, n_u), np.linspace(-1, 1, n_v), indexing='ij')
    w = width(u)
    x = u - notch * (1 - np.abs(v)) * u ** 6
    y = v * w
    z = cup * (v * v) * w - curl * u * u + wave * np.sin(u * 19 + 2 * np.sign(v)) * np.abs(v) * w
    if fold:
        q = fold * np.abs(v) * w
        y, z = y * math.cos(fold), z + np.sin(fold) * np.abs(v) * w
    return np.stack([x, y, z], -1).reshape(-1, 3), np.stack([u, v, 0 * u], -1).reshape(-1, 3)


def quads(a, b, base=0):
    i = np.arange(a * b).reshape(a, b) + base
    return np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)


class Morph:
    """Many copies of one small mesh, each somewhere between a closed shape and an open one."""

    def __init__(self, name, shut, wide, faces, uv, count, m):
        self.a, self.b, self.n = np.asarray(shut, 'f4'), np.asarray(wide, 'f4'), count
        k = len(self.a)
        f = (np.asarray(faces)[None] + np.arange(count)[:, None, None] * k).reshape(-1, len(faces[0]))
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.zeros((k * count, 3)).tolist(), [], f.tolist())
        self.o = add(name, me, m)
        me.attributes.new('luv', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.tile(np.asarray(uv, 'f4'), (count, 1)).ravel())
        rnd = np.random.default_rng(3).random(count)
        me.attributes.new('one', 'FLOAT', 'POINT').data.foreach_set('value', np.repeat(rnd, k).astype('f4'))
        me.attributes.new('ripe', 'FLOAT', 'POINT')

    def set(self, pos, rot, size, k, ripe=None):
        """pos (n,3), rot (n,3,3), size (n,) or (n,3), k (n,) from closed to open."""
        on = (size if np.ndim(size) == 1 else size.max(1)) > 1e-4
        self.o.hide_render = not on.any()
        if self.o.hide_render:
            return
        s = size[:, None, None] if np.ndim(size) == 1 else size[:, None]
        v = (self.a[None] + (self.b - self.a)[None] * np.asarray(k)[:, None, None]) * s
        P = np.einsum('nij,nkj->nki', rot, v) + pos[:, None]
        P[~on] = (0, 0, -5)
        self.o.data.vertices.foreach_set('co', P.astype('f4').ravel())
        if ripe is not None:
            self.o.data.attributes['ripe'].data.foreach_set('value', np.repeat(ripe, len(self.a)).astype('f4'))
        self.o.data.update()


def frames(x, z):
    """Rotation matrices whose first column is x and third leans to z. Arrays (n,3)."""
    x = x / np.linalg.norm(x, axis=1)[:, None]
    y = np.cross(z, x)
    y /= np.maximum(np.linalg.norm(y, axis=1), 1e-6)[:, None]
    return np.stack([x, y, np.cross(x, y)], -1)


def spin(a, axis):
    """Rotations by angles a about a fixed axis index."""
    c, s, o, e = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a)
    M = {0: [[e, o, o], [o, c, -s], [o, s, c]], 1: [[c, o, s], [o, e, o], [-s, o, c]], 2: [[c, -s, o], [s, c, o], [o, o, e]]}[axis]
    return np.moveaxis(np.array(M), 2, 0)


def leaf_material():
    m, n = material('leaf')
    uv = n('ShaderNodeSeparateXYZ', Vector=n('ShaderNodeAttribute', 1, _set={'attribute_name': 'luv'}))
    u, v = uv, n.math('ABSOLUTE', uv.node.outputs[1])
    one, age = n('ShaderNodeAttribute', 2, _set={'attribute_name': 'one'}), n('ShaderNodeAttribute', 2, _set={'attribute_name': 'ripe'})
    rib = n.ramp(v, .07, .02)
    vein = n.math('FRACT', n.math('SUBTRACT', n.math('MULTIPLY', u, 9.), n.math('MULTIPLY', v, 2.3)))
    vein = n.math('MULTIPLY', n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', vein, .5)), .09, .02), .7)
    line = n.math('MAXIMUM', rib, vein)
    old = n.mix(one, (.050, .125, .016, 1), (.105, .215, .026, 1))
    young = n.mix(one, (.21, .23, .040, 1), (.20, .31, .045, 1))
    c = n.mix(age, young, old)
    c = n.mix(n.math('MULTIPLY', line, .5), c, (.26, .36, .11, 1))
    thru = n.mix(age, (.62, .48, .08, 1), n.mix(one, (.25, .46, .030, 1), (.42, .60, .050, 1)))
    thru = n.mix(n.math('MULTIPLY', line, .45), thru, (.12, .24, .02, 1))
    b = n('ShaderNodeBump', Strength=.45, Distance=.02, Height=n.math('SUBTRACT', 1., line))
    n.out(n('ShaderNodeMixShader', i0=.42, i1=n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.36, Specular_IOR_Level=.45, Normal=b), i2=n('ShaderNodeBsdfTranslucent', Color=thru, Normal=b)))
    return m


def petal_material():
    m, n = material('petal')
    uv = n('ShaderNodeSeparateXYZ', Vector=n('ShaderNodeAttribute', 1, _set={'attribute_name': 'luv'}))
    u, v = uv, uv.node.outputs[1]
    one = n('ShaderNodeAttribute', 2, _set={'attribute_name': 'one'})
    vein = n('ShaderNodeTexNoise', Vector=n('ShaderNodeCombineXYZ', X=n.math('MULTIPLY', u, 2.), Y=n.math('MULTIPLY', v, 9.)), Scale=1., Detail=3.)
    c = n.mix(n.ramp(u, .05, .55), (.86, .42, .48, 1), n.mix(one, (.90, .80, .80, 1), (.90, .68, .71, 1)))
    c = n.mix(n.ramp(vein, .5, .75, 0., .25), c, (.84, .52, .58, 1))
    n.out(n('ShaderNodeMixShader', i0=.45, i1=n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.6, Specular_IOR_Level=.25, Sheen_Weight=.2), i2=n('ShaderNodeBsdfTranslucent', Color=c)))
    return m


def bark_material():
    m, n = material('bark')
    p = n('ShaderNodeTexCoord', 'Object')
    a = n('ShaderNodeAttribute', 2, _set={'attribute_name': 'age'})
    g = n('ShaderNodeTexNoise', Vector=n('ShaderNodeMapping', Vector=p, Scale=(7., 7., 26.)), Scale=1., Detail=7., Roughness=.65)
    l = n('ShaderNodeTexVoronoi', Vector=n('ShaderNodeMapping', Vector=p, Scale=(5., 5., 17.)), Scale=1.)
    c = n.mix(n.ramp(g, .3, .7), (.060, .030, .020, 1), (.215, .125, .085, 1))
    c = n.mix(n.ramp(l, .16, .08, 0., .7), c, (.36, .24, .16, 1))
    c = n.mix(n.ramp(a, .05, .55), n.mix(n.ramp(g, .3, .7), (.20, .24, .045, 1), (.27, .16, .055, 1)), c)
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.55, Normal=n('ShaderNodeBump', Strength=n.ramp(a, .1, .8, .15, .8), Distance=.02, Height=n.math('SUBTRACT', g, n.math('MULTIPLY', n.ramp(l, .16, .08), .3)))))
    return m


def fruit_material():
    m, n = material('fruit')
    ripe, one = (n('ShaderNodeAttribute', 2, _set={'attribute_name': q}) for q in ('ripe', 'one'))
    sp = n('ShaderNodeTexNoise', Vector=n('ShaderNodeAttribute', 1, _set={'attribute_name': 'luv'}), Scale=9., Detail=5.)
    r = n.mix(one, (.33, .006, .012, 1), (.16, .003, .010, 1))
    r = n.mix(n.ramp(sp, .45, .75, 0., .5), r, (.52, .030, .022, 1))
    c = n.mix(n.ramp(ripe, .0, .45), (.25, .36, .06, 1), (.75, .33, .09, 1))
    c = n.mix(n.ramp(ripe, .40, .95), c, r)
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.13, Coat_Weight=.5, Coat_Roughness=.05, Subsurface_Weight=.28, Subsurface_Radius=(1., .16, .10), Subsurface_Scale=.06))
    return m


def sway(p, t):
    """The air from the window moves the far ends more than the trunk."""
    k = np.clip((np.linalg.norm(p[:, :2] - DROP[:2], axis=1) + np.clip(p[:, 2] - RAIL, 0, None) * .6) / 9, 0, 1) ** 1.3
    a = 1.5 * t + p[:, 0] * .35 + p[:, 2] * .2
    return np.stack([.055 * np.sin(a), .040 * np.sin(a * .83 + 1.3), .030 * np.sin(a * 1.21 + 2)], -1) * k[:, None]


HERO = W_(0, 0, 0)


def plant():
    T = st['tree'] = Tree()
    posts = [W_(s * 1.84, 2.26, 8.78) for s in (1, -1)]
    # the first shoot, where the drop fell
    a = T.branch(DROP - [0, 0, .03], (.04, -.08, 1), 7.5, .125, WAKE, 6.2, 0, .03, .20)
    for i, f in enumerate((.040, .046, .075, .100, .125, .150, .180, .22, .27)):
        T.leaf.append((a, f, i * 2.5 + 4.1, (.50, .54, .62, .66, .70, .66, .62, .7, .7)[i], 0))
    T.spread(a, .30)
    b = T.branch(posts[0], W_(.34, -.05, 1), 10.5, .165, 2.25, 3.0, 0, .035, .20)
    T.spread(b, .22)
    c = T.branch(posts[1], W_(-.42, -.10, 1), 10., .165, 2.40, 3.0, 0, .035, .20)
    T.spread(c, .22)
    for at, d, L, when in ((W_(1.79, 2.0, 7.0), W_(1, -.2, .55), 2.6, 3.0), (W_(-1.78, 1.9, 6.1), W_(-1, .1, .7), 2.2, 3.3), (W_(-1.84, -1.74, 1.1), W_(-.8, -.4, .7), 1.1, 3.8), (W_(1.84, -1.74, .8), W_(.7, -.5, .8), .9, 4.0), (W_(1.73, 1.86, 3.2), W_(1, .3, .5), 1.3, 3.6)):
        e = T.branch(at, d, L, .045, when, 1.6, 2, .02, .25)
        T.dress(e)
        T.spread(e, .25)
    # a low branch towards the light, for the camera to come close to
    P = spline([W_(1.84, 2.26, 8.72), (4.0, .5, 10.0), (5.1, -1.0, 10.75), (5.6, -2.6, 11.05), (5.55, -4.2, 11.0)], FINE)
    h = st['hero'] = T.branch(None, None, float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()), .075, 2.7, 2.1, 1, path=P)
    for i, (f, az) in enumerate(((.62, 1.), (.66, 3.2), (.70, 4.6), (.745, .6), (.78, 1.8), (.82, 3.4), (.86, 4.6), (.90, .9), (.94, 2.4), (.985, 5.0))):
        T.spur.append((h, f, az, 4.72 + .12 * ((i * 7) % 10)))
    for i, f in enumerate((.58, .66, .74, .82, .90, .97)):
        T.leaf.append((h, f, i * 2.4 + .6, .78, .3))
    for f, az, L in ((.40, 2., 2.2), (.52, 5., 1.8)):
        p, d = T.at(h, f)
        q = T.branch(p, T.side(d, az, 50), L, .035, T.when(h, f) + .1, 1.3, 2, .02, .2)
        T.dress(q)
        T.spread(q)
    for k in ('L', 'R', 't0', 'dur', 'depth'):
        setattr(T, k, np.array(getattr(T, k), 'f8'))
    T.path = np.array(T.path)
    B = len(T.L)
    # wood
    i = np.arange(K * SIDES).reshape(K, SIDES)
    f = np.stack([i[:-1], np.roll(i[:-1], -1, 1), np.roll(i[1:], -1, 1), i[1:]], -1).reshape(-1, 4)
    f = (f[None] + np.arange(B)[:, None, None] * K * SIDES).reshape(-1, 4)
    me = bpy.data.meshes.new('wood')
    me.from_pydata(np.zeros((B * K * SIDES, 3)).tolist(), [], f.tolist())
    T.wood = add('wood', me, bark_material())
    me.attributes.new('age', 'FLOAT', 'POINT')
    # leaves: cherry, pointed and toothed
    r = np.random.default_rng(8)
    wl = lambda u: .27 * np.sin(math.pi * np.clip(u, 0, 1) ** .82) ** .85 * (1 - .25 * u) + .004
    shut, uv = ribbon(11, 7, lambda u: wl(u) * .8, 0, -.25, 1.25)
    wide, _ = ribbon(11, 7, wl, .25, .20, .18, .10)
    T.LB = np.array([q[0] for q in T.leaf])
    T.LF = np.array([q[1] for q in T.leaf])
    T.LS = np.array([q[3] for q in T.leaf])
    T.LT = np.array([T.when(q[0], q[1]) + q[4] for q in T.leaf])
    T.LT[:9] = (.74, .80, .95, 1.10, 1.28, 1.50, 1.75, 2.1, 2.5)             # these open while the shoot is still pushing them up
    pos, out = [], []
    for b_, f_, az, _, _ in T.leaf:
        p, d = T.at(b_, f_)
        pos.append(p)
        out.append(T.side(d, az, 62))
    T.LP, out = np.array(pos), np.array(out)
    out[:, 2] += .05
    T.LR0 = frames(out, np.tile([0, 0, 1.], (len(out), 1)) + r.normal(0, .25, out.shape))
    fall = out + np.array([0, 0, -.55])
    T.LR1 = frames(fall, np.tile([0, 0, 1.], (len(out), 1)) + r.normal(0, .35, out.shape))
    T.LQ = r.uniform(0, 6.28, len(out))
    T.leaves = Morph('leaves', shut, wide, quads(11, 7), uv, len(out), leaf_material())
    # flowers: three or four on a spur
    F = []
    for s_, (b_, f_, az, tb) in enumerate(T.spur):
        p, d = T.at(b_, f_)
        o_ = T.side(d, az, 75)
        hero = b_ == h
        for j in range(4 if hero else int(r.integers(2, 5))):
            v = unit(o_ + r.normal(0, .60 if hero else .45, 3) + [0, 0, -.10])
            F.append((p, v, r.uniform(.30, .46), max(tb + r.uniform(0, .5), T.when(b_, f_) + .5), (r.uniform(8.0, 9.2) if hero else r.uniform(7.45, 9.9)), hero, s_))
    T.FP, T.FD = np.array([q[0] for q in F]), np.array([q[1] for q in F])
    T.FL, T.FB, T.FW = (np.array([q[i] for q in F]) for i in (2, 3, 4))
    T.FH, T.FS = np.array([q[5] for q in F]), np.array([q[6] for q in F])
    N = len(F)
    wp = lambda u: .50 * np.sqrt(np.clip(1 - ((u - .57) / .455) ** 2, .006, 1)) * (.30 + .70 * ss(0, .45, u)) + .01
    p1, puv = ribbon(8, 7, wp, .22, -.10, wave=.03, notch=.13)
    p0, _ = ribbon(8, 7, lambda u: wp(u) * .72, .9, -.05)
    ang0 = math.radians(84)
    def five(P, lift, off):
        q = P @ np.array([[math.cos(lift), 0, math.sin(lift)], [0, 1, 0], [-math.sin(lift), 0, math.cos(lift)]])
        q = q + [off, 0, 0]
        return np.concatenate([q @ np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]]) for a in np.arange(5) * 2 * math.pi / 5])
    b0 = p0.copy()
    b0[:, 0] = .5 * (1 - np.cos(p0[:, 0] * math.pi * .95))            # closed: petals bend over each other into a ball
    th = p0[:, 0] * 2.5
    b0 = np.stack([.30 * np.sin(th), p0[:, 1] * 1.05, .34 - .34 * np.cos(th)], -1)
    bud = np.concatenate([b0 @ np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]]) for a in np.arange(5) * 2 * math.pi / 5])
    opened = five(p1, math.radians(9), .03)
    T.petal1 = five(p1, math.radians(9), .03)[:len(p1)]
    fq = np.concatenate([quads(8, 7, k * 56) for k in range(5)])
    pm = petal_material()
    T.flowers = Morph('flowers', bud, opened, fq, np.tile(puv, (5, 1)), N, pm)
    c0 = T.petal1.mean(0)
    T.pc = c0
    T.petals = Morph('petals', T.petal1 - c0, T.petal1 - c0, quads(8, 7), puv, N * 5, pm)
    # stamens
    m, n = material('stamen')
    u = n('ShaderNodeSeparateXYZ', Vector=n('ShaderNodeAttribute', 1, _set={'attribute_name': 'luv'}))
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=n.mix(n.ramp(u, .80, .84), (.90, .80, .76, 1), (.80, .46, .07, 1)), Roughness=.6))
    sv, sf, su = [], [], []
    for k in range(22):
        a, tilt, ln = r.uniform(0, 6.28), r.uniform(.08, .75), r.uniform(.30, .52)
        d = np.array([math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)])
        x = unit(np.cross(d, [0, .3, 1.]))
        y = np.cross(d, x)
        for z_, rr in ((0, .008), (.82, .007), (.84, .026), (.93, .034), (1., .012)):
            for q in range(5):
                sv.append(d * ln * z_ + (x * math.cos(q * 1.2566) + y * math.sin(q * 1.2566)) * rr)
                su.append((z_, 0, 0))
        base = k * 25
        sf += [[base + i * 5 + j, base + i * 5 + (j + 1) % 5, base + i * 5 + 5 + (j + 1) % 5, base + i * 5 + 5 + j] for i in range(4) for j in range(5)]
    sv = np.array(sv)
    T.stamens = Morph('stamens', sv * [.25, .25, .6], sv, sf, su, N, m)
    # stalks, and the green cup under each flower
    a = np.linspace(0, 2 * math.pi, 7, endpoint=False)
    prof = ((0, 1.25), (.3, .95), (.90, 1.), (.96, 2.4), (1.0, 3.2), (1.03, 1.6))
    cv = np.array([(rr * .010 * math.cos(q), rr * .010 * math.sin(q), z_) for z_, rr in prof for q in a])
    cf = [[i * 7 + j, i * 7 + (j + 1) % 7, i * 7 + 7 + (j + 1) % 7, i * 7 + 7 + j] for i in range(len(prof) - 1) for j in range(7)]
    m, n = material('stalk')
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=n.mix(n('ShaderNodeAttribute', 2, _set={'attribute_name': 'one'}), (.16, .24, .045, 1), (.27, .22, .06, 1)), Roughness=.5))
    T.stalks = Morph('stalks', cv, cv, cf, cv, N, m)
    # fruit: two soft lobes and a dimple for the stalk
    nu, nv = 22, 28
    q, a = np.meshgrid(np.linspace(0, math.pi, nu), np.linspace(0, 2 * math.pi, nv), indexing='ij')
    rr = 1 - .30 * np.exp(-(q / .42) ** 2) - .045 * np.exp(-(np.sin(a / 2) / .16) ** 2) * np.sin(q)
    cv = np.stack([rr * np.sin(q) * np.cos(a) * 1.04, rr * np.sin(q) * np.sin(a) * .96, rr * np.cos(q) * .98 - .70], -1).reshape(-1, 3)
    T.fruit = Morph('fruit', cv, cv, quads(nu, nv), cv, N, fruit_material())
    T.CH = (r.random(N) < .42) & (T.FP[:, 2] > 8.5) & (r.random(N) < .62)
    T.CH = np.where(T.FH, r.random(N) < .36, T.CH)
    T.FL = np.where(T.FH, r.uniform(.26, .58, N), T.FL)
    T.CT = T.FW + r.uniform(-.1, .8, N)
    T.CT = np.where(T.FH, 8.3, np.minimum(T.CT, 10.2))
    T.CS = r.uniform(.095, .118, N)
    T.FQ = r.uniform(0, 6.28, (N, 3))
    kept = []                                   # in the close-up no two cherries may push into each other
    for i_ in np.where(T.FH & T.CH)[0]:
        e = T.FP[i_] + unit(T.FD[i_] * .08 + np.array([0, 0, -.92])) * T.FL[i_] * 1.25
        if all(np.linalg.norm(e - q_) > .245 for q_ in kept):
            kept.append(e)
        else:
            T.CH[i_] = False
    # falling petals
    M = N * 5
    T.PT = np.repeat(T.FW, 5) + r.uniform(0, .5, M)
    T.PV = r.uniform(4.6, 7.0, M)
    keep = r.random(M)
    T.PK = (keep < .40) | np.repeat(T.FH, 5)                # the rest is lost to sight among the leaves
    T.PC = (keep < .16) | np.repeat(T.FH, 5)                # fewer while they are in the air: calmer to watch
    T.PX = r.normal(0, 1, (M, 3))
    T.PQ = r.uniform(0, 6.28, (M, 3))
    print('branches', B, 'leaves', len(out), 'flowers', N, flush=True)


def flower_pose(T, t):
    """Where every flower or fruit is, and its rotation (third axis = out of the flower)."""
    g = ss(0, .8, t - T.FB + .7)
    hang = ss(0, 1.6, t - T.CT) * T.CH
    d = T.FD * (1 - hang[:, None] * .92) + np.array([0, 0, -1.]) * hang[:, None] * .92
    w = .10 * np.sin(2.1 * t + T.FQ[:, 0]) * (.3 + .7 * hang)
    w2 = .08 * np.sin(1.7 * t + T.FQ[:, 1]) * (.3 + .7 * hang)
    if 'pluck' in st and t > TAKE:          # the twig lets go and bounces
        near = np.exp(-(np.linalg.norm(T.FP - T.FP[st['pluck']], axis=1) / .9) ** 2)
        w += near * .35 * math.sin(17 * (t - TAKE)) * math.exp(-2.4 * (t - TAKE))
    d = d + np.stack([w, w2, 0 * w], -1)
    d /= np.linalg.norm(d, axis=1)[:, None]
    L = T.FL * (.25 + .75 * g) * (1 + .25 * hang)
    base = T.FP + sway(T.FP, t)
    x = np.cross(d, np.tile([.3, .9, .2], (len(d), 1)))
    R = frames(x, d)
    R = np.stack([R[:, :, 0], np.cross(d, R[:, :, 0]), d], -1)
    return base, d, L, g, R


def grow(t):
    T = st['tree']
    # wood
    x = np.clip((t - T.t0) / T.dur, 0, 1)
    fr = 1 - (1 - x) ** 1.9
    fr[0] = T.front(0, t)
    u = np.linspace(0, 1, K)[None] * fr[:, None]
    i = np.minimum((u * (FINE - 1)).astype(int), FINE - 2)
    q = (u * (FINE - 1) - i)[..., None]
    b = np.arange(len(fr))[:, None]
    P = T.path[b, i] * (1 - q) + T.path[b, i + 1] * q
    D = T.path[:, 1:] - T.path[:, :-1]
    D = D[b, i]
    D /= np.linalg.norm(D, axis=-1)[..., None]
    ref = np.array([.31, .95, .05])
    U = np.cross(D, ref)
    U /= np.maximum(np.linalg.norm(U, axis=-1), 1e-6)[..., None]
    V = np.cross(D, U)
    age = np.clip((t - T.t0) / 5.5, 0, 1)
    thick = T.R * (.28 + .72 * ss(0, 1, age * 1.15))
    left = np.clip(fr[:, None] - u, 0, 1)                         # how far behind the growing tip
    rad = thick[:, None] * np.clip(left, 0, 1) ** .62 + .007 * (left > 0)
    flare = 1 + .55 * np.exp(-(u * T.L[:, None] / (T.R[:, None] * 2.2)) ** 2) * np.where(b == 0, 1., .22) * (T.depth[:, None] < 1)
    knots = 1 + .05 * np.sin(u * T.L[:, None] * 9 + b) + .04 * np.sin(u * T.L[:, None] * 23 + 2 * b)
    rad = rad * flare * knots
    a = np.linspace(0, 2 * math.pi, SIDES, endpoint=False)
    Q = P[:, :, None] + rad[..., None, None] * (np.cos(a)[:, None] * U[:, :, None] + np.sin(a)[:, None] * V[:, :, None])
    Q[fr <= 0] = (0, 0, -5)
    Q = Q.reshape(-1, 3)
    Q += sway(Q, t)
    T.wood.data.vertices.foreach_set('co', Q.astype('f4').ravel())
    T.wood.data.attributes['age'].data.foreach_set('value', np.repeat(np.clip(rad / .07, 0, 1) * (.25 + .75 * age[:, None]), SIDES).astype('f4').ravel())
    T.wood.data.update()
    T.wood.hide_render = t < WAKE
    # leaves
    g = ss(0, .85, t - T.LT)
    big = ss(0, 4.5, t - T.LT) * ss(6.8, 10.2, t)                  # blossom first, full leaf later
    big[:9] = ss(0, 1.6, t - T.LT[:9])
    op = ss(.25, 1.5, t - T.LT)
    R = T.LR0 * (1 - op[:, None, None]) + T.LR1 * op[:, None, None]
    flap = (.10 * np.sin(2.6 * t + T.LQ) + .05 * np.sin(5.3 * t + 2 * T.LQ)) * op
    R = R @ spin(flap, 1) @ spin(flap * .8, 0)
    early = T.LT < 2.4
    size = T.LS * g * np.where(early, .45 + .55 * big, .56 + .44 * big)
    LP = T.LP.copy()
    for i in range(9):
        LP[i] = T.at(0, min(T.leaf[i][1], max(0, T.front(0, t) - .0015)))[0]
    T.leaves.set(LP + sway(LP, t), R, size, op, big)
    # flowers
    base, d, L, gf, FR = flower_pose(T, t)
    end = base + d * L[:, None]
    bl = ss(0, 1.0, t - T.FB)
    alive = t < T.FW
    size = np.where(t > T.FB - .7, .20 * (.45 * gf + .55 * ss(-.2, .9, t - T.FB)), 0)
    T.flowers.set(end, FR, size * alive, bl)
    T.stamens.set(end, FR, size * (1 - ss(0, .9, t - T.FW)) * (bl > .1) * .95, bl)
    here = np.where((t < T.FW + .8) | T.CH, 1., 1 - ss(0, 1., t - T.FW - .8)) * (t > T.FB - .7)
    grown = ss(0, 1.9, t - T.CT) * T.CH
    fl = .35 * grown + .0
    gone = np.zeros(len(L), bool)
    if 'pluck' in st and t >= TAKE:
        gone[st['pluck']] = True
    w = np.stack([np.ones_like(L), np.ones_like(L), L], -1) * (here * ~gone)[:, None]
    T.stalks.set(base, FR, w, fl)
    T.fruit.set(end, np.stack([FR[:, :, 0], -FR[:, :, 1], -FR[:, :, 2]], -1), T.CS * (.12 + .88 * grown) * (grown > 0) * ~gone, grown, ss(.5, 2.3, t - T.CT))
    st['ends'] = end
    # petals in the air and on the ground
    n = len(T.PT)
    if t < T.PT.min() - .05:
        T.petals.o.hide_render = True
        return
    which = np.repeat(np.arange(len(L)), 5)
    k5 = np.tile(np.arange(5), len(L)) * 2 * math.pi / 5
    S0 = .20
    b0, d0, L0, _, R0 = flower_pose(T, 0 * T.FW + t) if False else (base, d, L, gf, FR)
    Rk = R0[which] @ spin(k5, 2)
    start = (base + d * L[:, None])[which] + np.einsum('nij,j->ni', Rk, T.pc) * S0
    dt = np.clip(t - T.PT, 0, None)
    fall = T.PV * (dt - .28 * (1 - np.exp(-dt / .28)))
    drift = np.stack([.42 * dt + .30 * np.sin(2.3 * dt + T.PQ[:, 0]) - .30 * np.sin(T.PQ[:, 0]), .10 * dt + .30 * np.sin(1.9 * dt + T.PQ[:, 1]) - .30 * np.sin(T.PQ[:, 1]), 0 * dt], -1) + T.PX * [.16, .16, 0] * dt[:, None]
    p = start + drift - np.stack([0 * fall, 0 * fall, fall], -1)
    # first surface underneath: the seat or the floor. The landing time decides where it stays.
    def ground_at(q):
        c = (q[:, :2] @ RZ[:2, :2])
        on = (np.abs(c[:, 0]) < 1.95) & (np.abs(c[:, 1]) < 1.85)
        return np.where(on & (start[:, 2] > SEAT + .4), SEAT - .04, .0)
    lo, hi = np.zeros(n), np.full(n, 12.)
    for _ in range(18):                # when does it touch down?
        mid = (lo + hi) / 2
        f_ = T.PV * (mid - .28 * (1 - np.exp(-mid / .28)))
        dr = np.stack([.42 * mid + .30 * np.sin(2.3 * mid + T.PQ[:, 0]) - .30 * np.sin(T.PQ[:, 0]), .10 * mid + .30 * np.sin(1.9 * mid + T.PQ[:, 1]) - .30 * np.sin(T.PQ[:, 1])], -1) + T.PX[:, :2] * .16 * mid[:, None]
        z = start[:, 2] - f_
        gd = ground_at(start[:, :2] + dr)
        under = z < gd + .03
        hi, lo = np.where(under, mid, hi), np.where(under, lo, mid)
    down = dt >= hi
    f_ = hi
    dr = np.stack([.42 * f_ + .30 * np.sin(2.3 * f_ + T.PQ[:, 0]) - .30 * np.sin(T.PQ[:, 0]), .10 * f_ + .30 * np.sin(1.9 * f_ + T.PQ[:, 1]) - .30 * np.sin(T.PQ[:, 1])], -1) + T.PX[:, :2] * .16 * f_[:, None]
    rest = np.c_[start[:, :2] + dr, ground_at(start[:, :2] + dr) + .030]
    p = np.where(down[:, None], rest, p)
    tum = np.minimum(dt, hi)
    air = ss(0, .5, dt)
    Rt = Rk @ spin(tum * (2.2 + T.PX[:, 0]) * air, 0) @ spin(tum * (3.0 + T.PX[:, 1]) * air, 1)
    flat = spin(T.PQ[:, 2], 2) @ spin(.16 * T.PX[:, 2], 0) @ spin(.14 * T.PX[:, 1], 1)
    Rt = np.where(down[:, None, None], flat, Rt)
    loose = (t >= np.repeat(T.FW, 5)) & (T.PC if FALL <= t < END else T.PK)
    T.petals.set(p, Rt, S0 * loose, 0 * dt)


# --- the dropper, the drop and the hand ------------------------------------------------------------------------------
def dropper():
    amber, n = material('amber')
    g = n('ShaderNodeBsdfPrincipled', Base_Color=(.80, .30, .05, 1), Roughness=.02, IOR=1.5, Transmission_Weight=1.)
    n.out(n('ShaderNodeMixShader', i0=n('ShaderNodeLightPath', 'Is Shadow Ray'), i1=g, i2=n('ShaderNodeBsdfTransparent', Color=(.85, .50, .18, 1))))
    brass = brushed('collar', '#b8935a', .26)
    rubber = mat('rubber', '#1b1a19', .5)
    root = st['dropper'] = bpy.data.objects.new('dropper', None)
    bpy.context.collection.objects.link(root)
    bulb = add('bulb', lathe(round_profile([(0, .50), (.085, .50), (.10, .40), (.105, .12), (.125, .06), (.125, 0), (0, 0)], [0, .06, .05, .05, .02, .01, 0], 6), 64), rubber)
    cap = add('cap', lathe(round_profile([(0, .005), (.150, .005), (.150, -.20), (0, -.20)], [0, .015, .012, 0], 5), 96), brass)
    clear = glass('pipette', 1.47)
    o_, i_ = .046, .034
    tube_ = add('pipette', lathe([(0, -.19), (o_, -.19), (o_, -.80), (.040, -.88), (.022, -.97), (.019, -1.02), (.012, -1.022), (.011, -.97), (.026, -.88), (i_, -.80), (i_, -.19), (0, -.185)], 48), clear)
    liquid, n = material('liquid')
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=(.98, .80, .36, 1), Roughness=.0, IOR=1.34, Transmission_Weight=1.))
    fill = add('fill', lathe([(0, -.46), (.033, -.455), (.033, -.80), (.025, -.88), (.010, -.97), (.010, -1.015), (0, -1.015)], 48), liquid)
    for o in (bulb, cap, tube_, fill):
        o.parent = root
    thin, n = material('filling')              # inside the tube it only tints: nested glass would go black
    g = n('ShaderNodeBsdfPrincipled', Base_Color=(.9, .6, .15, 1), Roughness=.05, Specular_IOR_Level=.6)
    n.out(n('ShaderNodeMixShader', i0=.14, i1=n('ShaderNodeBsdfTransparent', Color=(.98, .74, .30, 1)), i2=g))
    fill.data.materials[0] = thin

    def clear_(name, ior, tint, k):            # part refraction, part straight through: keeps small glass from going black inside
        m, n = material(name)
        n.out(n('ShaderNodeMixShader', i0=k, i1=n('ShaderNodeBsdfTransparent', Color=tint), i2=n('ShaderNodeBsdfPrincipled', Base_Color=tint, Roughness=0., IOR=ior, Transmission_Weight=1.)))
        return m
    tube_.data.materials[0] = clear_('tube', 1.35, (.97, .98, .98, 1), .45)
    bead = clear_('bead', 1.33, (.97, .76, .36, 1), .50)
    st['drop'] = add('drop', ball(48, 32), bead)
    # the bottle it came from, left on the floor
    pr = [(0, 0), (.40, 0), (.40, .85), (.18, 1.05), (.18, 1.22), (.15, 1.22), (.15, 1.03), (.36, .82), (.36, .05), (0, .05)]
    b = add('bottle', lathe(round_profile(pr, [0, .05, .14, .05, .01, .01, .05, .12, .04, 0], 6), 96), amber)
    f = add('inside', lathe([(0, .055), (.352, .055), (.352, .55), (0, .55)], 96), liquid)
    lab = add('label', lathe([(.4015, .16), (.4025, .16), (.4025, .66), (.4015, .66)], 96), mat('label', '#e9e2d2', .7))
    for o in (b, f, lab):
        o.location = BOTTLE
    st['bottle'] = (b, f, lab)


BOTTLE = tuple(W_(-1.25, -1.05, SEAT - .035))
TIP = 1.022
TAKE = 11.05
GIVE = (.72, -1.70, -.50)                        # towards the camera
HOLD = {'thumb': (18, 26, 16), 'index': (38, 40, 22), 'middle': (42, 42, 24), 'ring': (58, 58, 34), 'little': (62, 60, 36)}


def hand():
    look = {'knit': False, 'color': (.33, .40, .44, 1)}
    a = st['arm'] = Arm('light', look)
    k = lambda ang, r, z: (r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang)), z)
    poses = {}
    poses['drip'] = a.grasp((-.80, .15, -.52), (-.45, .10, -.90), {'thumb': k(-70, .105, .26), 'index': k(110, .105, .30), 'middle': k(60, .115, .10)}, HOLD)
    v = np.empty(len(a.o.data.vertices) * 3, 'f4')
    a.o.data.vertices.foreach_get('co', v)
    print('dropper: fingertips within', round(a.miss, 3))
    st['drip'] = (poses['drip'], v.copy())
    c = .100
    M = a.grasp(PICKWAY, PICKPALM, {'thumb': k(-95, c, -.02), 'index': k(85, c, .0), 'middle': k(35, c, -.05)}, HOLD)
    a.o.data.vertices.foreach_get('co', v)
    print('cherry: fingertips within', round(a.miss, 3))
    st['pick'] = (M, v.copy())


PICKWAY, PICKPALM = (-.72, .30, .25), (-.30, .25, .88)


def hands(t):
    a, T = st['arm'], st['tree']
    d = st['dropper']
    drip, pick = t < 2.0, PICK <= t < END
    a.show(drip or pick)
    for o in d.children:
        o.hide_render = not drip
    dr = st['drop']
    dr.hide_render = True
    top = Vector(DROP)
    for m in st['wet']:
        n = m.node_tree.nodes
        n['wet'].outputs[0].default_value = .05 + .33 * smooth(LAND, LAND + 1.3, t)
        n['damp'].outputs[0].default_value = smooth(LAND - .02, LAND + .06, t) * (1 - .8 * smooth(2.6, 6, t))
    tip = top + Vector((0, 0, .62))
    if drip:
        b = smooth(.62, 1.75, t)
        at = tip + Vector((0, 0, TIP)) + Vector((1.9, -.5, 1.5)) * b + Vector((0, 0, .012 * math.sin(5 * t)))
        d.matrix_world = Matrix.Translation(at)
        M, v = st['drip']
        a.o.data.vertices.foreach_set('co', v)
        a.o.data.update()
        for o in a.parts:
            o.matrix_world = Matrix.Translation(at) @ M
        # swell, fall, and soak in
        r0 = .052
        if t < LEAVE:
            g = .62 + .38 * smooth(-.2, LEAVE, t)
            dr.hide_render = False
            dr.scale = (r0 * g, r0 * g, r0 * g * 1.18)
            dr.location = tip - Vector((0, 0, r0 * g * 1.0))
        elif t < LAND:
            x = (t - LEAVE) / (LAND - LEAVE)
            dr.hide_render = False
            dr.scale = (r0 * .96, r0 * .96, r0 * 1.10)
            dr.location = tip + (top + Vector((0, 0, r0)) - tip) * (x * (.35 + .65 * x)) - Vector((0, 0, r0 * (1 - x)))
        elif t < 1.3:
            x = smooth(LAND - .02, LAND + .09, t)
            soak = smooth(LAND + .08, 1.0, t)
            dr.hide_render = False
            dr.scale = (r0 * (1 + .9 * x) * (1 - .25 * soak), r0 * (1 + .9 * x) * (1 - .25 * soak), r0 * (1 - .78 * x) * (1 - .9 * soak) + .0015)
            dr.location = top + Vector((0, 0, .002))
    elif pick:
        p = Vector(st['ends'][st['pluck']])                 # the stalk end, top of the fruit
        if t >= TAKE - 1 / 48 and 'pulled' not in st:
            pass
        c = p + Vector((0, 0, -.7 * T.CS[st['pluck']]))
        k = smooth(PICK - .25, TAKE - .12, t)
        b = smooth(TAKE + .05, END + .45, t)
        path = Vector((1.35, -.45, -1.05)) * (1 - k) + Vector(GIVE) * b
        M, v = st['pick']
        a.o.data.vertices.foreach_set('co', v)
        a.o.data.update()
        for o in a.parts:
            o.matrix_world = Matrix.Translation(c + path) @ M
        for q in st['taken']:
            q.hide_render = t < TAKE
            q.location = c + path
    for q in st['taken']:
        if not pick:
            q.hide_render = True
    # one more falls by itself
    q = st['last']
    q.hide_render = t < END
    if t >= END:
        g, t1 = 32., 12.75
        x, y, _ = W_(.55, -.55, 0)
        z0, zs = 9.4, SEAT - .10 + .105
        tf = math.sqrt(2 * (z0 - zs) / g)
        s = t - t1
        if s < 0:
            z, out = 40., 0.
        elif s < tf:
            z, out = z0 - g * s * s / 2, 0.
        else:
            s -= tf
            z, out, v = zs, 0., g * tf * .34
            total = s
            while v > .25:
                h = 2 * v / g
                if s < h:
                    z = zs + v * s - g * s * s / 2
                    break
                s -= h
                v *= .36
            out = .62 * (1 - math.exp(-total / .45))
        dr_ = W_(-.75, -.45, 0) * out
        q.location = (x + dr_[0], y + dr_[1], z)
        q.rotation_euler = (out * 6.2, .3 + out * 2.5, .4)


def spare():
    """The cherry that is picked, with its stalk, and the one that drops on the seat."""
    T = st['tree']
    cand = np.where(T.FH & T.CH)[0]
    # the fruit nearest to the middle of the close-up
    want = T.at(st['hero'], .86)[0]
    i = st['pluck'] = int(cand[np.argmin(np.linalg.norm(T.FP[cand] - want, axis=1))])
    T.CS[i] = .112
    s = T.CS[i]
    fm = T.fruit.o.data.materials[0].copy()
    for nd in fm.node_tree.nodes:
        if nd.type == 'ATTRIBUTE' and nd.attribute_name in ('ripe', 'one'):
            nd.attribute_name = nd.attribute_name + '_'
    me = bpy.data.meshes.new('cherry')
    me.from_pydata(((T.fruit.a + [0, 0, .70]) * s).tolist(), [], quads(22, 28).tolist())

    def one(name):
        m2 = me.copy()
        k = len(m2.vertices)
        for q, v in (('ripe_', 1.), ('one_', .35)):
            m2.attributes.new(q, 'FLOAT', 'POINT').data.foreach_set('value', np.full(k, v, 'f4'))
        m2.attributes.new('luv', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', T.fruit.a.ravel())
        return add(name, m2, fm)
    st['last'] = one('last')
    c = one('taken')
    L = T.FL[i] * 1.25
    u = np.linspace(0, 1, 14)
    sp = np.stack([.10 * L * u ** 2, .03 * u, .66 * s + L * u], -1)
    k = rod('stalk', sp, .010 + .012 * u ** 6, T.stalks.o.data.materials[0], 8)
    for q in (st['last'],):
        k2 = k.copy()
        bpy.context.collection.objects.link(k2)
        k2.parent = q
        k2.hide_render = False
        st['k2'] = k2
    st['taken'] = [c, k]


def frame(t):
    drape(t)
    st['near'].energy = 55 if PICK <= t < END else 1e-3
    st['petal'].energy = 70 if BLOOM <= t < FALL else 1e-3
    grow(t)
    hands(t)
    st['k2'].hide_render = st['last'].hide_render
    L = lambda x, y, p, q: mix(x, y, (t - p) / (q - p))
    D = tuple(DROP)
    o = lambda x, y, z: (D[0] + x, D[1] + y, D[2] + z)
    if t < WIDE:                 # one drop, and something wakes up
        shoot(L(o(1.5, -5.9, 1.25), o(1.05, -4.7, .90), 0, WIDE), L(o(.16, 0, .86), o(.05, 0, .66), 0, WIDE), 62, 7.1, o(0, 0, .15 + .35 * smooth(.9, 2.4, t)))
    elif t < BLOOM:              # a chair in a room, growing
        shoot(L((1.6, -21.5, 7.4), (1.1, -20.2, 7.9), WIDE, BLOOM), L((-.2, 0, 8.6), (0, 0, 9.8), WIDE, BLOOM), 41, 4., (0, 0, 8))
    elif t < FALL:               # blossom against the window
        h = st['tree'].at(st['hero'], .84)[0]
        shoot(L((h[0] + 4.3, h[1] - 1.5, h[2] - .35), (h[0] + 3.7, h[1] - 1.0, h[2] - .15), BLOOM, FALL), tuple(h + [0, 0, .02]), 62, 8., tuple(h + [.15, 0, 0]))
    elif t < PICK:               # indoors, it snows petals
        shoot(L((-4.6, -13.2, 2.9), (-3.6, -12.6, 3.3), FALL, PICK), L((.5, 0, 8.4), (.4, 0, 8.0), FALL, PICK), 34, 4.5, (0, 0, 7))
    elif t < END:                # one cherry
        h = st['tree'].FP[st['pluck']]
        shoot(L((h[0] + 2.3, h[1] - 4.1, h[2] - .1), (h[0] + 2.1, h[1] - 3.8, h[2] - .15), PICK, END), tuple(h + [.12, 0, -.38]), 62, 8., tuple(h + np.array([0, 0, -.45]) + np.array(GIVE) * smooth(TAKE + .05, END + .45, t)))
    else:                        # a chair again, and a tree
        shoot(L((1.9, -22.6, 7.2), (1.3, -20.8, 7.4), END, SECONDS), L((0, 0, 9.3), (0, 0, 9.3), END, SECONDS), 41, 4., (0, 0, 7))


def build(spp, scale):
    s = photo_studio(spp, scale, os.environ.get('HDRI', 'bush_restaurant.exr'), 1.6, int(os.environ.get('TURN', 197)), .25, 1.2)
    s.view_settings.exposure = float(os.environ.get('EXP', .3))
    c = s.cycles
    c.max_bounces, c.transmission_bounces, c.glossy_bounces, c.transparent_max_bounces = 12, 12, 3, 10
    w = bpy.context.scene.world.cycles_visibility
    w.diffuse = w.glossy = False                          # outdoors is for looking at; its light comes in through 'window'
    room()
    chair()
    plant()
    dropper()
    hand()
    spare()
    sunlight(SUN, 7.5, (1, .83, .62), (3, 4), (3.1, 3.7), .34, (0, 0, 11.5))
    q = softbox('window', (X0 - .1, 1., 11.5), (0, 0, 7), 8.4, 20, 2600, (.82, .91, 1))
    q.rotation_euler = (0, -math.pi / 2, 0)
    h = st['tree'].FP[st['pluck']]
    st['near'] = softbox('near', tuple(h + [-1.6, -3.4, 1.2]), tuple(h + [0, 0, -.4]), 2., 2., 1, (1, .90, .76)).data
    h = st['tree'].at(st['hero'], .84)[0]
    st['petal'] = softbox('petal', tuple(h + [3.2, -3.4, 2.2]), tuple(h), 2.4, 2.4, 1, (1, .93, .86)).data
    softbox('room', (7, -20, 20), (0, 0, 7), 10, 10, 2300, (1, .94, .86))


if __name__ == '__main__':
    run(build, frame, SECONDS, 16)
