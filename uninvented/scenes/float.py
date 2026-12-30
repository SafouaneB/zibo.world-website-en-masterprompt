"""FLOAT: a dial that turns gravity off. Coffee leaves its cup as a ball, breakfast drifts, and one turn back sets it all down.
Scene scale: 1 unit = 10 cm. A marble cafe table by the garden windows; the camera looks along +y."""
from people import *
from rooms import *

SECONDS = 15.6
RISE, BALL, TOUCH, BACK, LAND = 2.4, 4.8, 7.3, 9.5, 11.2
OFF, ON = (.30, 1.0), (9.75, 10.75)             # the two turns of the dial
N = round(SECONDS * FPS)
TURN = int(os.environ.get('TURN', 270))
DIAL, DR, DH = Vector((-.30, -1.15, 0)), .34, .25
CUP, FOOT = Vector((.38, .42, 0)), .075           # the cup stands on its saucer
PLATE = Vector((-1.35, .95, 0))
LEVEL = .43
st = {}


def ease(t):
    return smooth(0, 1, t)


# --- weightlessness --------------------------------------------------------------------------------------------------
class Drift:
    """Rest pose, hover pose, and the moments it lifts and lands. Everything is scaled by the lift, so it lands exactly where it stood."""
    def __init__(self, o, rest, up, turn, lift, land, seed=0, turn0=(0, 0, 0)):
        self.o, self.rest, self.up, self.turn, self.lift, self.land, self.turn0 = o, Vector(rest), Vector(up), Vector(turn), lift, land, Vector(turn0)
        self.f = np.random.default_rng(seed).uniform(0, 6.28, 6)

    def much(self, t):
        a = max(0., t - self.lift)
        k = 1 - math.exp(-.95 * a * a / (a + .55))                          # slow to start, slow to arrive
        q = min(1., max(0., (t - self.land[0]) / (self.land[1] - self.land[0])))
        return k * (1 - ease(q ** 1.25))

    def set(self, t):
        k, f = self.much(t), self.f
        sway = Vector((.05 * math.sin(t * .8 + f[0]), .05 * math.sin(t * .7 + f[1]), .05 * math.sin(t * .9 + f[2])))
        self.o.location = self.rest + (self.up + sway) * k
        w = Vector([1 + .28 * math.sin(t * .6 + q) for q in f[3:]])
        flat = k ** 1.3
        self.o.rotation_euler = [a + b * c * flat for a, b, c in zip(self.turn0, self.turn, w)]


# --- table -----------------------------------------------------------------------------------------------------------
def marble_top():
    m, n = material('marble')
    p = n('ShaderNodeTexCoord', 'Object')
    warp = n('ShaderNodeVectorMath', _set={'operation': 'ADD'}, i0=p, i1=n('ShaderNodeVectorMath', _set={'operation': 'SCALE'}, i0=n('ShaderNodeTexNoise', 1, Vector=p, Scale=.55, Detail=7., Roughness=.62), Scale=2.6))

    def vein(scale, w):
        x = n('ShaderNodeTexNoise', Vector=warp, Scale=scale, Detail=5., Roughness=.55)
        return n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', x, .5)), w, 0.)
    a = n.math('MULTIPLY', vein(.55, .045), n.ramp(n('ShaderNodeTexNoise', Vector=p, Scale=.9, Detail=3.), .38, .62))
    b = n.math('MULTIPLY', vein(1.7, .022), .45)
    cloud = n.math('MULTIPLY', n.ramp(n('ShaderNodeTexNoise', Vector=warp, Scale=.7, Detail=6.), .35, .75), .30)
    k = n.math('ADD', n.math('MAXIMUM', n.math('MULTIPLY', a, .85), b), cloud, True)
    col = n.mix(k, (.66, .645, .62, 1), (.20, .205, .215, 1))
    rough = n.ramp(n('ShaderNodeTexNoise', Vector=p, Scale=2.2, Detail=6., Roughness=.65), .3, .75, .10, .24)
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=col, Roughness=rough, Subsurface_Weight=.06, Subsurface_Radius=(1, .9, .8), Subsurface_Scale=.05, Specular_IOR_Level=.5))
    R = 3.35
    o = add('table', lathe(round_profile([(0, 0), (R, 0), (R, -.22), (0, -.22)], [0, .03, .03, 0], 6), 256), m)
    b = add('edge', lathe(round_profile([(R - .02, -.02), (R + .035, -.02), (R + .035, -.24), (R - .02, -.24)], [0, .015, .015, 0], 4), 256), brushed('brass', '#c49a5a', .26))
    for q in (o, b):
        q.location = (0, .55, 0)


# --- the dial --------------------------------------------------------------------------------------------------------
def dial():
    """A machined puck. The knurled ring turns against a fixed scale: 1 G, a row of ticks, and 0."""
    root = bpy.data.objects.new('dial', None)
    turn = bpy.data.objects.new('ring', None)
    for o in (root, turn):
        bpy.context.collection.objects.link(o)
    turn.parent = root
    root.location = DIAL
    st['ring'] = turn
    dark, face, gold = brushed('graphite', '#3a3d42', .30), brushed('turned', '#b4b7bb', .30, 'face'), brushed('gold', '#d9aa62', .24)
    kn, bm = 110, bmesh.new()
    rows = [[bm.verts.new(((r - (.009 * d if k % 2 else 0)) * math.cos(math.pi * k / kn), (r - (.009 * d if k % 2 else 0)) * math.sin(math.pi * k / kn), z)) for k in range(kn * 2)]
            for z, r, d in ((.055, DR - .01, 0), (.062, DR, 0), (.076, DR, 1), (.200, DR, 1), (.214, DR, 0), (.222, DR - .008, 0))]
    for a, b in zip(rows, rows[1:]):
        for k in range(kn * 2):
            bm.faces.new([a[k], a[(k + 1) % (kn * 2)], b[(k + 1) % (kn * 2)], b[k]])
    me = bpy.data.meshes.new('knurl')
    bm.to_mesh(me)
    add('knurl', me, dark, smooth_faces=False).parent = turn
    add('top', lathe(round_profile([(0, .10), (DR - .009, .10), (DR - .009, .223), (DR - .03, DH), (DR - .075, DH - .004), (0, DH - .012)], [0, 0, .004, .012, .02, 0], 6), 224), face).parent = turn
    add('base', lathe(round_profile([(0, 0), (DR + .045, 0), (DR + .045, .040), (DR + .02, .050), (0, .050)], [0, .006, .010, .004, 0], 5), 224), gold).parent = root
    # pointer: a lit groove running out to the edge
    m, n = material('pointer')
    n.out(n('ShaderNodeEmission', Color=n.mix(n.value('free'), (1., .80, .52, 1), (.30, .78, 1., 1)), Strength=n.value('glow', 6.)))
    st['pointer'] = m
    bpy.ops.mesh.primitive_cube_add(size=1)
    q = bpy.context.object
    q.scale, q.location, q.parent = (.020, .125, .010), (0, -(DR - .110), DH - .004), turn
    q.data.materials.append(m)
    # the scale on the brass foot
    ink = mat('ink', '#14110c', .5)
    bm = bmesh.new()
    for i in range(11):
        a = math.radians(-90 + 3.8 * i)
        r0, r1, w = DR + .006, DR + (.034 if i % 5 == 0 else .022), .0028
        c, s = math.cos(a), math.sin(a)
        bm.faces.new([bm.verts.new((r * c - v * s, r * s + v * c, .0515)) for r, v in ((r0, -w), (r1, -w), (r1, w), (r0, w))])
    me = bpy.data.meshes.new('ticks')
    bm.to_mesh(me)
    add('ticks', me, ink, smooth_faces=False).parent = root
    font = bpy.data.fonts.load(os.path.join(ASSETS, '..', 'fonts', 'HankenGrotesk-Medium.ttf'))
    dark_ink = mat('engraved', '#17181a', .5)
    for word, r0, size in (('FLOAT', .150, .070),):
        for i, ch in enumerate(word):
            c = bpy.data.curves.new(ch, 'FONT')
            c.body, c.font, c.size, c.align_x, c.align_y, c.extrude = ch, font, size, 'CENTER', 'CENTER', .0006
            o = bpy.data.objects.new(ch, c)
            bpy.context.collection.objects.link(o)
            c.materials.append(dark_ink)
            a = math.radians(90 - (i - 2) * 24)
            o.location, o.rotation_euler, o.parent = (r0 * math.cos(a), r0 * math.sin(a), DH - .0075), (0, 0, a - math.pi / 2), turn


def angle(t):
    """0 = one g, 1 = none."""
    return ease((t - OFF[0]) / (OFF[1] - OFF[0])) * (1 - ease((t - ON[0]) / (ON[1] - ON[0])))


# --- cup and coffee --------------------------------------------------------------------------------------------------
CUP_IN = [(0, .062), (.13, .066), (.20, .085), (.27, .135), (.325, .22), (.36, .33), (.385, .46), (.395, .56)]


def cup():
    glaze = ceramic('glaze', (.78, .765, .73, 1), .0, .10)
    out = [(0, .02), (.15, .02), (.155, 0), (.185, 0), (.19, .035), (.255, .07), (.315, .135), (.365, .22), (.398, .33), (.418, .46), (.424, .565)]
    # smooth the profile through a spline, then roll the lip
    def curve(p, k=60):
        p = np.array(p)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        from scipy.interpolate import PchipInterpolator as P
        u = np.linspace(0, s[-1], k)
        return np.stack([P(s, p[:, 0])(u), P(s, p[:, 1])(u)], -1)
    a, b = curve(out[4:]), curve(CUP_IN)
    lip = [(.4095 + .0145 * math.cos(q), .565 + .012 * math.sin(q)) for q in np.linspace(0, math.pi, 9)[1:-1]]
    prof = out[:4] + [tuple(q) for q in a] + lip + [tuple(q) for q in b[::-1]]
    prof[-1] = (0, prof[-1][1])
    o = add('cup', lathe(prof, 160), glaze)
    h = tube([(float(np.interp(.335 + .165 * math.cos(q), [.17, .22, .33, .50], [.318, .350, .384, .400])) + .215 * math.sin(q) * (1 - .12 * math.cos(q)), 0, .335 + .165 * math.cos(q)) for q in np.linspace(.0, math.pi, 34)], .032)
    me = bpy.data.meshes.new('handle')
    h.to_mesh(me)
    g = add('handle', me, glaze)
    s = g.modifiers.new('s', 'SUBSURF')
    s.levels = s.render_levels = 1
    g.parent = o
    st['inner'] = b
    sr = .74
    sau = add('saucer', lathe(round_profile([(0, .03), (.24, .03), (.25, 0), (.30, 0), (.32, .03), (.60, .085), (sr, .125), (sr - .006, .142), (.60, .108), (.30, .055), (.235, .055), (.225, .068), (0, .068)], [0, .004, .005, .005, .01, .05, .008, .008, .05, .03, .006, .006, 0], 5), 192), glaze)
    sau.location = CUP
    st['cup'] = Drift(o, CUP + Vector((0, 0, FOOT)), (.10, .15, .62), (.40, -.32, .5), 2.55, (11.25, 12.25), 1, (0, 0, math.radians(-38)))
    st['glaze'] = glaze


def limits(zc):
    """Distance from a centre on the axis (height zc above the cup's foot) to the inside of the cup, per polar angle."""
    th = st['theta']
    s = np.linspace(0, 1.3, 260)[None]
    r, z = s * np.sin(th)[:, None], zc + s * np.cos(th)[:, None]
    b = st['inner']
    wall = np.interp(z, b[:, 1], b[:, 0], left=0) - .004
    hit = (z < b[-1, 1]) & ((r > wall) | (z < b[0, 1] + .004))
    k = np.where(hit.any(1), hit.argmax(1), s.size - 1)
    return s[0][k]


def volume(R):
    th = st['theta']
    return 2 * math.pi / 3 * np.trapezoid(R ** 3 * np.sin(th), th)


def coffee():
    st['theta'] = th = np.linspace(0, math.pi, 400)
    m, n = material('coffee')
    d = n('ShaderNodeAttribute', 1, _set={'attribute_name': 'dir'})
    t = n.value('time')
    v4 = {'noise_dimensions': '4D'}
    warp = n('ShaderNodeVectorMath', _set={'operation': 'ADD'}, i0=d, i1=n('ShaderNodeVectorMath', _set={'operation': 'SCALE'}, i0=n('ShaderNodeTexNoise', 1, _set=v4, Vector=d, W=t, Scale=1.5, Detail=2.), Scale=1.5))
    flow = n('ShaderNodeTexNoise', _set=v4, Vector=warp, W=n.math('MULTIPLY', t, .7), Scale=2.0, Detail=5., Roughness=.55, Distortion=.6)
    off = n('ShaderNodeVectorMath', 'Value', _set={'operation': 'DISTANCE'}, i0=d, i1=n('ShaderNodeCombineXYZ', X=n.value('sx'), Y=n.value('sy'), Z=n.value('sz')))
    milk = n.ramp(n.math('ADD', n.math('SUBTRACT', n.value('spread', -1.), off), n.math('MULTIPLY', n.math('SUBTRACT', flow, .5), n.value('swirl', .2))), -.05, .07)
    crema = n.math('MULTIPLY', n.ramp(flow, .47, .60), n.value('crema', .7))
    foam = n('ShaderNodeTexVoronoi', Vector=d, Scale=30.)
    tan = n.mix(n.ramp(flow, .50, .70), (.20, .085, .024, 1), (.44, .235, .085, 1))
    body = n('ShaderNodeBsdfPrincipled', Base_Color=(1, 1, 1, 1), Roughness=.0, IOR=1.34, Transmission_Weight=1.)
    top = n('ShaderNodeBsdfPrincipled', Base_Color=tan, Roughness=.12, IOR=1.34, Subsurface_Weight=.3, Subsurface_Radius=(1, .5, .2), Subsurface_Scale=.06, Normal=n('ShaderNodeBump', Strength=.12, Distance=.004, Height=foam))
    white = n('ShaderNodeBsdfPrincipled', Base_Color=n.mix(n.ramp(flow, .35, .65), (.60, .37, .20, 1), (.86, .76, .62, 1)), Roughness=.07, IOR=1.34, Subsurface_Weight=.5, Subsurface_Radius=(1, .7, .45), Subsurface_Scale=.08)
    s = n('ShaderNodeMixShader', i0=milk, i1=n('ShaderNodeMixShader', i0=crema, i1=body, i2=top), i2=white)
    n.out(s)
    n.out(n('ShaderNodeVolumeAbsorption', Color=(.73, .50, .22, 1), Density=15.), 'Volume')
    me = ball(192, 128)
    o = add('coffee', me, m)
    st['coffee'], st['brew'] = o, m
    v = np.empty(len(me.vertices) * 3, 'f4')
    me.vertices.foreach_get('co', v)
    st['dirs'] = d = v.reshape(-1, 3).astype('f8')
    me.attributes.new('dir', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v)
    st['polar'] = np.arccos(np.clip(d[:, 2], -1, 1))
    zc = .26
    top = np.where(np.cos(th) > 1e-3, (LEVEL - zc) / np.maximum(np.cos(th), 1e-3), 9.)
    st['vol'] = volume(np.minimum(limits(zc), top))
    st['R'] = (3 * st['vol'] / (4 * math.pi)) ** (1 / 3)
    print('ball radius', round(st['R'], 3))


POUR = (12.05, 13.15)              # the ball goes home
HOVER = 1.72                       # height of the ball's centre above the cup's foot


def ball_at(t):
    """Height of the coffee's centre above the foot, how free it is (0 flat in the cup, 1 a ball), sideways offset."""
    a = max(0., t - .85)
    up = 1 - math.exp(-.85 * a * a / (a + .55))
    down = ease(min(1., max(0., (t - POUR[0]) / (POUR[1] - POUR[0]))) ** 1.3)
    z = .26 + (HOVER - .26) * up * (1 - down)
    free = smooth(.72, 1.45, t) * (1 - smooth(POUR[1] - .32, POUR[1] + .12, t))
    push = smooth(NUDGE, NUDGE + 1.6, t) * (1 - smooth(10.2, 11.9, t))
    return z, free, Vector((-.20 * push, .02 * push, .03 * push))


NUDGE = 8.12
MEET = 5.95                        # milk touches coffee
MILK_FROM = unit((-.62, -.38, .68))


def set_coffee(t):
    zc, free, off = ball_at(t)
    th, V = st['theta'], st['vol']
    lim = limits(zc) if zc < 1.2 else np.full(len(th), 9.)
    R0 = st['R']
    lv = LEVEL + (.045 * math.exp(-(t - POUR[1]) * 1.6) * math.cos((t - POUR[1]) * 11) * smooth(POUR[1] - .1, POUR[1] + .15, t) if t > POUR[1] - .1 else 0)
    c = np.cos(th)
    if free < 1:
        flat = np.minimum(np.where(c > 1e-3, (max(lv, zc + .02) - zc) / np.maximum(c, 1e-3), 9.), limits(zc))
        base = np.exp((1 - free) * np.log(np.maximum(flat, 1e-3)) + free * math.log(R0))
    else:
        base = np.full(len(th), R0)
    # the column stretches as it leaves the cup, then rings
    a = t - 1.35
    ring = .16 * math.exp(-.75 * a) * math.cos(4.6 * a) if a > 0 else 0.
    b = t - NUDGE
    base = base * (1 + free * ring * (1.5 * c * c - .5))
    lo, hi = .5, 2.5
    for _ in range(40):
        q = (lo + hi) / 2
        lo, hi = (q, hi) if volume(np.minimum(base * q, lim)) < V else (lo, q)
    prof = np.minimum(base * q, lim)
    R = np.interp(st['polar'], th, prof)
    d = st['dirs']
    x, y, z = d.T
    if free > 0:
        w = free * smooth(.6, 1.0, zc)
        k = 1 + w * (.030 * math.sin(4.8 * t) * (x * x - y * y) + .026 * math.sin(4.1 * t + 1) * 2 * x * z + .014 * math.sin(8.6 * t + 2) * (5 * z ** 3 - 3 * z) + .016 * math.sin(7.7 * t) * 3 * x * y * z)
        if t > MEET:                                        # the milk drop lands: a bump that sinks, then a ripple
            m = t - MEET
            g = 1 - d @ MILK_FROM
            k = k + .30 * math.exp(-m * 7) * np.exp(-g / (.030 + .25 * m)) + .05 * math.exp(-m * 1.7) * math.sin(11 * m) * np.cos(np.arccos(np.clip(1 - g, -1, 1)) * 4) * np.exp(-g)
        if b > 0:                                           # a fingertip
            f = np.array(FINGER_AT)
            g = d @ f
            k = k + .10 * math.exp(-1.1 * b) * -math.sin(4.8 * b) * (1.5 * g * g - .5) + .05 * math.exp(-1.6 * b) * math.sin(8.8 * b) * (2.5 * g ** 3 - 1.5 * g)
        R = R * k
        if zc < 1.2:
            R = np.minimum(R, np.interp(st['polar'], th, lim))
    me = st['coffee'].data
    me.vertices.foreach_set('co', (d * R[:, None]).astype('f4').ravel())
    me.update()
    st['coffee'].location = CUP + Vector((0, 0, FOOT + zc)) + off
    v = st['brew'].node_tree.nodes
    v['time'].outputs[0].default_value = t * .16
    m = t - MEET
    v['spread'].outputs[0].default_value = -1. if m < 0 else .12 + 1.15 * (1 - math.exp(-m * .9)) + .05 * m
    v['swirl'].outputs[0].default_value = 0. if m < 0 else .25 + 3.6 * smooth(0, 2.2, m)
    for q, s in zip('xyz', MILK_FROM):
        v['s' + q].outputs[0].default_value = s
    return zc, off


FINGER_AT = unit((.86, -.42, .10))


# --- breakfast -------------------------------------------------------------------------------------------------------
def croissant():
    """A crescent rolled from one triangle: overlapping steps, narrow ends, laminated skin."""
    nu, nv = 520, 120
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 2 * math.pi, nv, endpoint=False), indexing='ij')
    s = u * 2 - 1
    env = np.clip(1 - np.abs(s) ** 1.75, 0, 1) ** .74
    # steps: the roll climbs towards the middle; each fold edge slants round the body
    q = np.abs(s) * 4.1 + .16 * np.sin(v + .6) + .05 * np.sin(3 * v + 2 * s)
    st_, fr = np.floor(q), q - np.floor(q)
    lipz = np.exp(-(fr / .05) ** 2) * 0
    step = .17 * (1 - fr) ** .7
    seam = np.exp(-((1 - fr) / .055) ** 2)
    wr = fbm(s * 14 + 9, v * 1.2 + 3, 5, 4) - .5
    fine = fbm(q * 9 + 4, v * .9 + 5, 6, 5) - .5
    r = .355 * env * (.86 + step - .05 * seam + .12 * wr + .07 * fine) + .006
    a = s * 1.42
    A = .66
    c = np.stack([A * np.sin(a) * 1.18, A * (np.cos(a) - .75), 0 * a], -1)
    out = np.stack([np.sin(a), np.cos(a), 0 * a], -1)
    P = c + (r * np.cos(v))[..., None] * out + (r * np.sin(v) * .86)[..., None] * np.array([0, 0, 1.])
    P[..., 2] = np.where(P[..., 2] < -.20, -.20 + .25 * (P[..., 2] + .20), P[..., 2])          # flat where it was baked
    i = np.arange(nu * nv).reshape(nu, nv)
    me = bpy.data.meshes.new('croissant')
    me.from_pydata(P.reshape(-1, 3).tolist(), [], np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4).tolist())
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    m, n = material('crust')
    w = n('ShaderNodeAttribute', 1, _set={'attribute_name': 'bake'})
    sp = n('ShaderNodeSeparateXYZ', Vector=w)
    ridge, along, round_ = sp, sp.node.outputs[1], sp.node.outputs[2]
    p = n('ShaderNodeTexCoord', 'Object')
    lam = n('ShaderNodeTexNoise', Vector=n('ShaderNodeCombineXYZ', X=n.math('MULTIPLY', along, 34.), Y=n.math('MULTIPLY', round_, 1.6), Z=0.), Scale=1., Detail=6., Roughness=.7)
    blot = n('ShaderNodeTexNoise', Vector=p, Scale=5., Detail=6., Roughness=.65)
    k = n.math('ADD', n.math('ADD', n.math('MULTIPLY', ridge, .62), n.math('MULTIPLY', n.math('SUBTRACT', lam, .5), .75)), n.math('MULTIPLY', n.math('SUBTRACT', blot, .5), .55))
    col = n.mix(n.ramp(k, 0., .42), (.62, .33, .10, 1), (.33, .108, .020, 1))
    col = n.mix(n.ramp(k, .42, .85), col, (.13, .034, .008, 1))
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=col, Roughness=n.ramp(lam, .3, .7, .46, .66), Coat_Weight=.06, Coat_Roughness=.3, Specular_IOR_Level=.32, Subsurface_Weight=.12, Subsurface_Radius=(1, .5, .2), Subsurface_Scale=.05,
            Normal=n('ShaderNodeBump', Strength=1., Distance=.022, Height=n.math('ADD', lam, n.math('MULTIPLY', blot, .4)))))
    o = add('croissant', me, m)
    top = np.clip(np.sin(v), -.6, 1)
    b = np.stack([(1 - fr) ** .6 * .75 + .28 * top - .55 * seam, q, v], -1).reshape(-1, 3)
    me.attributes.new('bake', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', b.astype('f4').ravel())
    pl = add('plate', lathe(round_profile([(0, .03), (.55, .03), (.56, 0), (.62, 0), (.64, .035), (.98, .085), (1.08, .115), (1.074, .132), (.97, .105), (.66, .058), (0, .058)], [0, .004, .005, .005, .02, .05, .008, .008, .05, .03, 0], 5), 192), st['glaze'])
    pl.location = PLATE
    st['croissant'] = Drift(o, PLATE + Vector((0, .02, .058 + .238)), (.22, -.10, 1.05), (.62, .50, .75), 2.7, (11.3, 12.55), 3, (0, 0, math.radians(24)))


def spoon():
    nu, nv = 200, 41
    s, w = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing='ij')
    L = 1.18
    x = s * L
    bowl_ = .118 * np.sqrt(np.clip(1 - ((x - .165) / .165) ** 2, 0, 1)) * (1 - .12 * np.clip((x - .165) / .165, -1, 1))
    neck = .024 + .038 * np.clip((x - .42) / (L - .42), 0, 1) ** 1.3
    tail = np.sqrt(np.clip(1 - np.clip((x - (L - .06)) / .06, 0, 1) ** 2, 0, 1))
    hw = np.maximum(bowl_, neck * np.clip((x - .20) / .12, 0, 1) * tail)
    y = hw * w
    dish = -.060 * np.clip(1 - ((x - .165) / .175) ** 2, 0, 1) * (1 - w ** 2)
    arch = .075 * np.exp(-((x - .42) / .16) ** 2) + .02 * (x / L) ** 2
    P = np.stack([x - L / 2, y, dish + arch + .004 * (1 - w ** 2) * np.clip((x - .4) * 5, 0, 1)], -1).reshape(-1, 3)
    i = np.arange(nu * nv).reshape(nu, nv)
    me = bpy.data.meshes.new('spoon')
    me.from_pydata(P.tolist(), [], np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4).tolist())
    o = add('spoon', me, mat('steel', '#c4c8cf', .15, metal=1.))
    q = o.modifiers.new('t', 'SOLIDIFY')
    q.thickness, q.offset = .016, 1
    b = o.modifiers.new('s', 'SUBSURF')
    b.levels = b.render_levels = 1
    st['spoon'] = Drift(o, CUP + Vector((.02, -.50, .155)), (-.52, -.18, .36), (.45, .50, -.7), 2.5, (11.3, 12.4), 5, (0, 0, math.radians(8)))


def sugar():
    m, n = material('sugar')
    p = n('ShaderNodeTexCoord', 'Object')
    g = n('ShaderNodeTexVoronoi', Vector=p, Scale=48.)
    c = n('ShaderNodeSeparateColor', Color=g.node.outputs[1])
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=n.mix(c, (.80, .78, .75, 1), (.92, .91, .89, 1)), Roughness=n.ramp(c, .2, .9, .10, .6), Subsurface_Weight=.45, Subsurface_Radius=(1, .95, .9), Subsurface_Scale=.05,
            Normal=n('ShaderNodeBump', Strength=.9, Distance=.012, Height=n.math('ADD', g, n.math('MULTIPLY', c, .3)))))
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=.155)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.013, segments=3, affect='EDGES')
    me = bpy.data.meshes.new('cube')
    bm.to_mesh(me)
    me.materials.append(m)
    st['sugar'] = []
    for i, (x, y, z, a, up, tr, lift) in enumerate((
            (.98, -.62, .0785, 20, (.38, .55, 1.15), (1.1, .7, .8), 1.15), (1.16, -.50, .0785, -12, (.40, .30, .62), (-.8, 1.0, .5), 1.35),
            (1.05, -.56, .235, 44, (.06, .95, 1.98), (.9, -1.2, .9), 1.0))):
        o = bpy.data.objects.new('sugar', me)
        bpy.context.collection.objects.link(o)
        st['sugar'].append(Drift(o, (x, y, z), up, tr, lift, (11.25 + (.35 if i == 2 else 0), 12.2 + (.35 if i == 2 else 0)), 10 + i, (0, 0, math.radians(a))))
    r = np.random.default_rng(6)
    k = 190
    a, d = r.uniform(0, 6.28, k), r.uniform(.2, 1.5, k)
    x = PLATE.x + d * np.cos(a)
    y = PLATE.y + .02 + d * np.sin(a) * .9
    on = d < 1.0
    st['crumb'] = (np.stack([x, y, np.where(on, .066 + .03 * d, .008)], -1), r.uniform(.006, .022, k) * r.choice([.6, 1, 1.5], k, p=[.5, .35, .15]), r.random((k, 7)))
    st['crumbs'] = Cloudlet('crumbs', ball(7, 5, .35, 4), k, mat('crumb', '#b8752e', .6, sss=.1))


def crumbs(t):
    p, s, q = st['crumb']
    k = np.array([Drift.much(type('d', (), {'lift': 1.6 + 1.4 * a, 'land': (11.2 + .3 * b, 12.1 + .4 * b)}), t) for a, b in q[:, :2]])[:, None]
    up = np.stack([(q[:, 2] - .5) * .8 + .05 * np.sin(t + 9 * q[:, 5]), (q[:, 3] - .5) * .8, .35 + 1.9 * q[:, 4] ** 1.2 + .04 * np.sin(1.3 * t + 9 * q[:, 6])], -1)
    st['crumbs'].set(p + up * k, np.stack([s, s * .8, s * .55], -1))


def creamer():
    """A small milk jug, and the milk that has left it."""
    jug = Vector((1.55, .75, 0))
    pr = round_profile([(0, 0), (.20, 0), (.27, .10), (.25, .34), (.205, .46), (.225, .56), (.210, .56), (.190, .46), (.235, .33), (.25, .11), (.19, .02), (0, .02)], [0, .03, .10, .10, .06, .006, .006, .06, .10, .10, .03, 0], 6)
    me = lathe(pr, 96)
    for v in me.vertices:          # pull a spout out of the rim
        a = math.atan2(v.co.y, v.co.x)
        k = max(0, math.cos(a - math.pi)) ** 14 * smooth(.38, .56, v.co.z)
        v.co.x, v.co.y, v.co.z = v.co.x * (1 + .38 * k), v.co.y * (1 - .1 * k), v.co.z + .03 * k
    o = add('jug', me, st['glaze'])
    o.rotation_euler[2] = math.radians(20)
    st['jug'] = Drift(o, jug, (.10, .10, .48), (-.30, .42, .6), 2.9, (11.4, 12.6), 8, (0, 0, math.radians(20)))
    m = mat('milk', '#f6f1e6', .08, sss=.6)
    m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Radius'].default_value = (.1, .08, .06)
    st['drops'] = []
    for i, r in enumerate((.075, .050, .034, .090)):
        d = add('milk', ball(64, 40), m)
        st['drops'].append((d, r))


def milk(t):
    """One drop travels to the coffee; the others keep it company."""
    zc, _, off = ball_at(t)
    c = np.array(CUP + Vector((0, 0, FOOT + zc)) + off)
    for i, (o, r) in enumerate(st['drops']):
        on = BALL <= t < 11.2
        if i == 0:
            on = BALL <= t < MEET
            d = st['R'] + r * .75 + .30 * (MEET - t)
            p = c + MILK_FROM * d + np.array([.05, .02, 0]) * (MEET - t)
        else:
            a = (1.75, 2.9, 3.0)[i - 1] + .10 * t
            q = (.74, .60, .80)[i - 1]
            p = c + np.array([q * math.cos(a), .25 + .3 * math.sin(a), (.34, -.42, .10)[i - 1] + .05 * math.sin(.8 * t + i)])
        o.hide_render = not on
        o.location = p
        w = .07 * math.sin((7, 9, 12, 6)[i] * t + i)
        o.scale = (r * (1 + w), r * (1 - .5 * w), r * (1 - .5 * w))


# --- hand ------------------------------------------------------------------------------------------------------------
GRIP = {'thumb': (18, 26, 16), 'index': (34, 40, 24), 'middle': (36, 42, 26), 'ring': (46, 50, 30), 'little': (52, 52, 32)}


def hand():
    a = st['arm'] = Arm('warm', {'knit': True, 'color': (.055, .095, .165, 1)})
    r = DR + .012
    spots = {f: (r * math.cos(math.radians(d)), r * math.sin(math.radians(d)), z) for f, d, z in (('thumb', -80, .15), ('index', 205, .16), ('middle', 174, .15), ('ring', 143, .14))}
    st['hold'] = a.grasp((-.804, .201, -.559), (-.57, .07, -.82), spots, GRIP)
    st['held'] = {'v': np.empty(len(a.o.data.vertices) * 3, 'f4')}
    a.o.data.vertices.foreach_get('co', st['held']['v'])
    print('fingertips within', round(a.miss, 3))


SPIN, AIM = 38, -28                # the hand comes from where the viewer sits


def hands(t):
    a = st['arm']
    dialling = t < RISE or BACK <= t < LAND
    touching = TOUCH <= t < BACK
    a.show(dialling or touching)
    if dialling:
        k = angle(t)
        a.o.data.vertices.foreach_set('co', st['held']['v'])
        a.o.data.update()
        go = smooth(OFF[1] - .02, OFF[1] + .75, t) if t < RISE else 1 - smooth(BACK - .3, ON[0] - .08, t)
        lift = Vector((1.05, -1.15, .10)) * go
        M = Matrix.Translation(DIAL + lift) @ Matrix.Rotation(math.radians(AIM + SPIN * (k - .5)), 4, 'Z') @ st['hold']
        for o in a.parts:
            o.matrix_world = M
    elif touching:
        a.pose(POINTING, (2 * math.sin(t * 1.5), 0))
        zc, _, off = ball_at(t)
        c = CUP + Vector((0, 0, FOOT + zc))
        f = Vector(FINGER_AT)
        come = 1 - smooth(TOUCH - .5, NUDGE, t)
        go = smooth(NUDGE + .25, BACK + .2, t)
        follow = off * (1 if t < NUDGE + .25 else 0) + (ball_at(NUDGE + .25)[2] if t >= NUDGE + .25 else Vector())
        p = c + f * (st['R'] - .012) + follow + f * (.55 * come + .30 * go) + Vector((0, 0, -.06 * come))
        a.place((-.90, .36, .06), (-.10, .10, -.98), 'index', p, .03)


def build(spp, scale):
    s = photo_studio(spp, scale, 'bush_restaurant.exr', 1.0, TURN, 0, 1.2)
    s.view_settings.exposure = .15
    marble_top()
    st['sun'] = sunlight((-.50, -.72, -.62), 9, (1, .88, .72), panes=(2, 3), pane=(2.6, 2.0), at=(.1, -.2, 0), leaves=70, seed=4)
    dial()
    cup()
    coffee()
    croissant()
    spoon()
    sugar()
    creamer()
    hand()
    softbox('window', (-4.5, 2.5, 4.2), (0, 0, .8), 3, 4, 150, (.86, .94, 1))
    st['fill'] = softbox('fill', (1.8, -4.2, 3.4), (0, 0, .8), 2.4, 2.4, 60, (1, .95, .88))


def frame(t):
    k = angle(t)
    st['ring'].rotation_euler[2] = math.radians(SPIN * k)
    n = st['pointer'].node_tree.nodes
    n['free'].outputs[0].default_value = k
    n['glow'].outputs[0].default_value = 5 + 7 * k
    for q in ('cup', 'croissant', 'spoon', 'jug'):
        st[q].set(t)
    for q in st['sugar']:
        q.set(t)
        q.o.hide_render = TOUCH <= t < BACK    # the hand needs their place
    crumbs(t)
    zc, off = set_coffee(t)
    milk(t)
    hands(t)
    b = CUP + Vector((0, 0, FOOT + zc)) + off
    L = lambda x, y, p, q: mix(x, y, (t - p) / (q - p))
    if t < RISE:           # a turn of the dial, and the coffee gets up
        f = smooth(.8, 1.5, t)
        focus = Vector(mix((DIAL.x, DIAL.y - .2, .2), (CUP.x, CUP.y - .2, .7), f))
        shoot(L((-.95, -4.5, 2.55), (-.70, -4.1, 2.25), 0, RISE), L((.06, 0, .58), (.10, 0, .76), 0, RISE), 50, 7, focus)
    elif t < BALL:         # the whole table lets go
        shoot(L((.45, -7.0, 3.2), (.25, -6.4, 2.9), RISE, BALL), L((-.02, .3, .90), (-.02, .3, 1.02), RISE, BALL), 39, 5.6, (0, .3, .8))
    elif t < TOUCH:        # the coffee from close by, and a drop of milk
        c = CUP + Vector((0, 0, FOOT + HOVER))
        shoot(L((c.x - .75, c.y - 2.45, c.z + .12), (c.x - .25, c.y - 2.25, c.z + .06), BALL, TOUCH), (c.x, c.y, c.z + .06), 66, 7, c + Vector((0, -.2, 0)))
    elif t < BACK:         # a fingertip
        c = CUP + Vector((0, 0, FOOT + HOVER))
        shoot(L((c.x + .15, c.y - 4.3, c.z + .20), (c.x - .15, c.y - 4.1, c.z + .15), TOUCH, BACK), L((c.x + .12, c.y, c.z + .02), (c.x + .02, c.y, c.z + .04), TOUCH, BACK), 54, 7, c + Vector((0, -.2, 0)))
    elif t < LAND:         # and back
        shoot(L((-1.35, -2.75, 2.75), (-1.15, -2.75, 2.55), BACK, LAND), (DIAL.x + .02, DIAL.y, .30), 60, 11, DIAL + Vector((0, -.15, .2)))
    else:                  # everything finds its place
        shoot(L((-.30, -6.5, 3.5), (-.05, -5.4, 3.25), LAND, SECONDS), L((.0, .2, .94), (.05, .2, .80), LAND, SECONDS), 41, 5.6, (.1, 0, .5))


if __name__ == '__main__':
    run(build, frame, SECONDS, 16)
