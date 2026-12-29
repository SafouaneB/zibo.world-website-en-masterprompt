"""POCKET SUN: a sun the size of a marble. Open your hand in the rain and the street gets its morning; close it and night returns.
Scene scale: 1 unit = 10 cm. The street runs along +y; a stone wall stands in it for the shots without a hand."""
from people import *
from rooms import city

SECONDS = 15.5
FIST, STREET, STAR, WALL, FLOWER, END = 0., 2.2, 4.8, 6.8, 9.0, 11.2
OPENS, SHUTS, AJAR = (.45, 1.45), (13.75, 14.65), .26      # a loose fist, so light leaks from the first frame
N = round(SECONDS * FPS)
TURN = -132
MR = .135                 # the marble
st = {}

CLOSED = {'thumb': (26, 38, 46, -58), 'index': (76, 98, 58, 0), 'middle': (80, 100, 60, 0), 'ring': (84, 100, 60, 0), 'little': (86, 96, 58, 0)}
OPEN = {'thumb': (-6, 8, 6, -8), 'index': (12, 16, 10, -6), 'middle': (15, 19, 12, -1), 'ring': (19, 23, 14, 4), 'little': (23, 25, 16, 9)}


def opened(t):
    """0 = fist, 1 = open hand."""
    return AJAR + (1 - AJAR) * (smooth(*OPENS, t) if t < STREET else 1 - smooth(*SHUTS, t))


def day(t):
    """0 = wet night, 1 = morning."""
    if t < STREET:
        return .21 * smooth(OPENS[0] + .25, STREET, t)
    if t < STAR:
        return .21 + .79 * smooth(STREET, STREET + 2.1, t)
    return 1. if t < END else 1 - smooth(SHUTS[0] + .15, SHUTS[1] + .1, t)


# --- the street ------------------------------------------------------------------------------------------------------
def street():
    """One panorama, graded twice: wet night and early sun. Morning spreads from the end of the street outwards."""
    w = bpy.context.scene.world
    old = next(x for x in w.node_tree.nodes if x.type == 'TEX_ENVIRONMENT').image
    w.node_tree.nodes.clear()
    n = Nodes(w.node_tree)
    d = n('ShaderNodeTexCoord', 'Generated')
    tex = n('ShaderNodeTexEnvironment', _set={'image': old}, Vector=n('ShaderNodeMapping', Vector=d, Rotation=(0, 0, math.radians(TURN))))
    s = n('ShaderNodeSeparateXYZ', Vector=d)
    x, y, z = s, s.node.outputs[1], s.node.outputs[2]
    off = n('ShaderNodeVectorMath', 'Value', _set={'operation': 'DISTANCE'}, i0=d, i1=(0, .995, .07))
    k = n.ramp(n.math('SUBTRACT', n.math('MULTIPLY', n.value('day'), 2.6), n.math('MULTIPLY', off, .8)), 0., 1.)
    mul = lambda c, f: n('ShaderNodeMix', 2, _set={'data_type': 'RGBA', 'blend_type': 'MULTIPLY'}, i0=1., i6=c, i7=f)
    sky = n.ramp(z, .02, .45)
    night = mul(tex, n.mix(sky, (.060, .080, .135, 1), (.018, .030, .066, 1)))
    dawn = mul(tex, n.mix(n.ramp(z, -.16, .02), (.26, .185, .15, 1), n.mix(sky, (.66, .47, .33, 1), (.27, .32, .46, 1))))
    glow = n.math('ADD', n.math('MULTIPLY', n.math('EXPONENT', n.math('MULTIPLY', off, -3.4)), .12), n.math('MULTIPLY', n.math('EXPONENT', n.math('MULTIPLY', off, -13.)), 7.))
    warm = n('ShaderNodeMix', 2, _set={'data_type': 'RGBA', 'blend_type': 'ADD'}, i0=1., i6=dawn, i7=mul(n('ShaderNodeCombineXYZ', X=glow, Y=glow, Z=glow), (1., .56, .20, 1)))
    bg = n('ShaderNodeBackground', Color=n.mix(k, night, warm), Strength=1.)
    o = w.node_tree.nodes.new('ShaderNodeOutputWorld')
    w.node_tree.links.new(bg, o.inputs[0])
    st['world'] = w.node_tree
    city(70, -46, -9, seed=8, strength=2.6)
    city(60, 10, 46, seed=5, strength=2.6)
    st['lit'] = []
    for m in [q for q in bpy.data.materials if q.name.startswith('window')]:       # each light can fade to nothing, not to a dark spot
        n = Nodes(m.node_tree)
        e = next(q for q in m.node_tree.nodes if q.type == 'EMISSION')
        n.out(n('ShaderNodeMixShader', i0=n.value('on', 1.), i1=n('ShaderNodeBsdfTransparent'), i2=e.outputs[0]))
        st['lit'].append(m.node_tree.nodes['on'])
    l = bpy.data.lights.new('sun', 'SUN')
    l.angle, l.color = math.radians(1.6), (1, .66, .36)
    o = bpy.data.objects.new('sun', l)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = Vector((-.16, -1, -.30)).to_track_quat('-Z', 'Y').to_euler()
    st['sun'] = l


# --- the marble ------------------------------------------------------------------------------------------------------
def marble():
    root = bpy.data.objects.new('marble', None)
    bpy.context.collection.objects.link(root)
    g = add('shell', ball(96, 64), glass('shell', 1.45))
    g.scale = (MR,) * 3
    m, n = material('star')
    p = n('ShaderNodeTexCoord', 'Object')
    t = n.value('time')
    v4 = {'noise_dimensions': '4D'}
    warp = n('ShaderNodeVectorMath', _set={'operation': 'ADD'}, i0=p, i1=n('ShaderNodeVectorMath', _set={'operation': 'SCALE'}, i0=n('ShaderNodeTexNoise', 1, _set=v4, Vector=p, W=t, Scale=2.6, Detail=2.), Scale=.34))
    cell = n('ShaderNodeTexVoronoi', _set={'feature': 'DISTANCE_TO_EDGE', 'voronoi_dimensions': '4D'}, Vector=warp, W=n.math('MULTIPLY', t, 1.6), Scale=9.)
    big = n('ShaderNodeTexNoise', _set=v4, Vector=warp, W=t, Scale=2.1, Detail=5., Roughness=.62)
    fine = n('ShaderNodeTexNoise', _set=v4, Vector=warp, W=n.math('MULTIPLY', t, 2.), Scale=16., Detail=4., Roughness=.6)
    heat = n.math('ADD', n.math('ADD', n.math('MULTIPLY', n.ramp(cell, 0., .22), .30), n.math('MULTIPLY', n.ramp(big, .30, .70), .55)), n.math('MULTIPLY', fine, .30))
    face = n('ShaderNodeLayerWeight', 1, Blend=.5)
    heat = n.math('SUBTRACT', heat, n.math('MULTIPLY', n.math('POWER', face, 2.2), .55))
    col = n.mix(n.ramp(heat, .15, .62), (.50, .045, .001, 1), (1., .31, .015, 1))
    col = n.mix(n.ramp(heat, .55, 1.0), col, (1., .66, .16, 1))
    st['star'] = m
    n.out(n('ShaderNodeEmission', Color=col, Strength=n.math('MULTIPLY', n.value('power', 5.), n.ramp(heat, .05, 1., .35, 2.2))))
    s = add('star', ball(96, 64), m)
    s.scale = (MR * .74,) * 3
    band = add('band', lathe(round_profile([(MR * .985, -.011), (MR + .006, -.011), (MR + .006, .011), (MR * .985, .011)], [0, .003, .003, 0], 4), 160), brushed('gold', '#e0b36a', .34))
    band.rotation_euler = (math.radians(16), math.radians(-12), 0)
    l = bpy.data.lights.new('ember', 'POINT')
    l.color, l.shadow_soft_size = (1, .57, .21), MR * .7
    e = bpy.data.objects.new('ember', l)
    bpy.context.collection.objects.link(e)
    e.visible_camera = e.visible_glossy = e.visible_transmission = False
    for o in (g, s, band, e):
        o.parent = root
        o.visible_shadow = False
    st['marble'], st['ember'] = root, l


# --- rain ------------------------------------------------------------------------------------------------------------
def rain():
    r = np.random.default_rng(4)
    m, n = material('rain')
    n.out(n('ShaderNodeMixShader', i0=.55, i1=n('ShaderNodeBsdfTransparent'), i2=n('ShaderNodeBsdfPrincipled', Base_Color=(.9, .94, 1, 1), Roughness=.12, Transmission_Weight=.55, IOR=1.33, Specular_IOR_Level=1.)))
    c = st['rain'] = Cloudlet('rain', ball(6, 8), 1500, m)
    c.o.visible_shadow = False
    st['drops'] = r.random((1500, 5))


def fall(t, centre):
    amount = 1 - smooth(.25, .95, day(t))
    if not (t < STAR or t >= END) or amount < .01:
        st['rain'].o.hide_render = True
        return
    d = st['drops']
    v = 74 + 16 * d[:, 3]
    z = 9 - np.mod(d[:, 2] * 18 + v * (t + 1), 18)
    y = -3.6 + 13 * d[:, 1] ** 1.3
    pos = np.stack([(d[:, 0] - .5) * (3.0 + .8 * (y + 3.6)) - .03 * z, y, z], -1) + np.asarray(centre)
    on = d[:, 4] < amount
    # none falls through the open hand
    under = (np.abs(pos[:, 0] - centre[0]) < 1.1) & (np.abs(pos[:, 1] - centre[1]) < .75) & (pos[:, 2] < centre[2] + .5)
    on &= ~under
    pos = pos[on]
    q = .0034 + .0032 * d[on, 3]
    st['rain'].set(pos, np.stack([q, q, .34 + .16 * d[on, 1]], -1))


# --- the wall --------------------------------------------------------------------------------------------------------
def ground(x, y):
    """Height of the worn top of the wall."""
    x, y = np.asarray(x, 'f8'), np.asarray(y, 'f8')
    h = .055 * (fbm(x * .8 + 20, y * .8 + 20, 3, 5) - .5) + .020 * (fbm(x * 5 + 30, y * 5 + 30, 4, 4) - .5)
    j = np.abs(x + .62 + .05 * np.sin(y * 3.1) + .02 * np.sin(y * 9))        # joint between two stones, where the flowers root
    return h - .16 * np.exp(-(j / .045) ** 2) - .010 * np.exp(-(np.hypot(x, y) / .10) ** 2)


def wall():
    xs = np.concatenate([np.linspace(-9, -1.9, 40)[:-1], np.linspace(-1.9, 1.9, 420), np.linspace(1.9, 9, 40)[1:]])
    ys = np.concatenate([np.linspace(-2.6, 1.45, 440)])
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    Z = ground(X, Y)
    e = np.minimum(Y + 2.6, 1.45 - Y)
    Z -= .10 * np.clip(1 - e / .10, 0, 1) ** 2.4
    P = np.stack([X, Y, Z], -1)
    lo = P.copy()[:, [0, -1]]
    lo[..., 2] = -2.4
    a, b = P.shape[:2]
    V = np.concatenate([lo[:, :1], P, lo[:, 1:]], 1)
    i = np.arange(a * (b + 2)).reshape(a, b + 2)
    me = bpy.data.meshes.new('wall')
    me.from_pydata(V.reshape(-1, 3).tolist(), [], np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4).tolist())
    m, n = material('stone')
    p = n('ShaderNodeTexCoord', 'Object')
    sx = n('ShaderNodeSeparateXYZ', Vector=p)
    big = n('ShaderNodeTexNoise', Vector=p, Scale=1.6, Detail=9., Roughness=.68)
    grit = n('ShaderNodeTexNoise', Vector=p, Scale=42., Detail=6., Roughness=.7)
    pits = n.ramp(n('ShaderNodeTexVoronoi', Vector=p, Scale=30.), .06, .30)
    lichen = n.math('MULTIPLY', n.ramp(n('ShaderNodeTexNoise', Vector=p, Scale=3.4, Detail=8., Roughness=.75), .60, .68), .6)
    col = n.mix(n.ramp(big, .32, .70), (.175, .150, .122, 1), (.40, .355, .295, 1))
    col = n.mix(n.math('MULTIPLY', n.ramp(grit, .35, .7), .5), col, (.13, .11, .092, 1))
    col = n.mix(lichen, col, (.30, .29, .13, 1))
    d = n('ShaderNodeVectorMath', 'Value', _set={'operation': 'LENGTH'}, i0=n('ShaderNodeCombineXYZ', X=sx, Y=sx.node.outputs[1]))
    edge = n.math('ADD', d, n.math('MULTIPLY', n.math('SUBTRACT', big, .5), .55))
    wet = n.ramp(n.math('SUBTRACT', edge, n.value('dry')), -.05, .16)
    pool = n.math('MULTIPLY', wet, n.ramp(big, .56, .44))
    col = n.mix(wet, col, n('ShaderNodeMix', 2, _set={'data_type': 'RGBA', 'blend_type': 'MULTIPLY'}, i0=1., i6=col, i7=(.40, .40, .43, 1)))
    ht = n.math('ADD', n.math('MULTIPLY', grit, .8), n.math('MULTIPLY', pits, .6))
    ht = n.math('MULTIPLY', ht, n.math('SUBTRACT', 1., n.math('MULTIPLY', pool, .97)))
    rough = n.math('SUBTRACT', .86, n.math('ADD', n.math('MULTIPLY', wet, .52), n.math('MULTIPLY', pool, .28)))
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=col, Roughness=rough, Specular_IOR_Level=.5, Normal=n('ShaderNodeBump', Strength=.55, Distance=.014, Height=ht)))
    st['stone'] = m
    o = add('wall', me, m)
    r = np.random.default_rng(8)
    k = 2000
    xy = np.stack([r.uniform(-2.2, 2.2, k), r.uniform(-2.5, 1.4, k)], -1)
    s = .006 + .034 * r.random(k) ** 3.2
    keep = (np.hypot(*xy.T) > MR + .02) & (np.abs(xy[:, 0] + .62) > .1)
    st['bead'] = (xy[keep], s[keep], r.random((keep.sum(), 2)))
    water = glass('water', 1.33)
    c = st['beads'] = Cloudlet('beads', ball(20, 12), int(keep.sum()), water)
    st['ledge'] = [o, c.o]


def dryness(t):
    """Radius around the marble that has dried."""
    return .10 + .16 * smooth(STAR, WALL, t) if t < WALL else .26 + 1.35 * smooth(WALL + .1, FLOWER + .2, t)


def steam():
    m, n = material('steam')
    p = n('ShaderNodeTexCoord', 'UV')
    s = n('ShaderNodeSeparateXYZ', Vector=p)
    x, y = s, s.node.outputs[1]
    seed = n('ShaderNodeObjectInfo', 'Random')
    q = n('ShaderNodeCombineXYZ', X=n.math('ADD', n.math('MULTIPLY', x, 1.8), n.math('MULTIPLY', seed, 40.)), Y=n.math('SUBTRACT', n.math('MULTIPLY', y, 1.7), n.math('MULTIPLY', n.value('time'), .55)), Z=n.math('MULTIPLY', n.t.nodes['time'].outputs[0], .12))
    w = n.ramp(n('ShaderNodeTexNoise', Vector=q, Scale=1.7, Detail=5., Roughness=.52, Distortion=1.3), .48, .80)
    env = n.math('MULTIPLY', n.math('MULTIPLY', n.ramp(x, 0., .4), n.ramp(x, 1., .6)), n.math('MULTIPLY', n.ramp(y, .0, .10), n.ramp(y, 1., .25)))
    a = n.math('MULTIPLY', n.math('MULTIPLY', w, env), n.value('much'))
    n.out(n('ShaderNodeMixShader', i0=a, i1=n('ShaderNodeBsdfTransparent'), i2=n('ShaderNodeEmission', Color=(1., .74, .50, 1), Strength=.85)))
    st['steam'], st['wisps'] = m, []
    for i, (px, py, w_) in enumerate(((.42, .30, .9), (-.28, .52, 1.0), (.80, .45, .8), (-.05, .75, 1.2), (.15, .22, .6))):
        bpy.ops.mesh.primitive_plane_add(size=1)
        o = bpy.context.object
        o.rotation_euler, o.scale, o.location = (math.pi / 2, 0, .1 * i), (w_, 1.7, 1), (px, py, .83)
        o.data.materials.append(m)
        o.visible_shadow = o.visible_glossy = o.visible_diffuse = o.visible_transmission = False
        st['wisps'].append(o)


# --- daisies in the joint --------------------------------------------------------------------------------------------
DAISY = ((-.60, .10, .74, .205, (.12, -.02), 0.), (-.70, .42, .52, .165, (-.10, .06), .35), (-.57, -.30, .34, .135, (.05, -.10), .7))      # x, y, height, petal length, lean, delay


def daisies():
    white, n = material('petal')
    u = n('ShaderNodeAttribute', 1, _set={'attribute_name': 'puv'})
    s = n('ShaderNodeSeparateXYZ', Vector=u)
    x, y = s, s.node.outputs[1]
    rib = n.math('SINE', n.math('MULTIPLY', x, 13.))
    tip = n.math('MULTIPLY', n.ramp(y, .62, 1.), n.ramp(n.math('ADD', s.node.outputs[2], 0.), 0., 1., .1, .75))
    c = n.mix(tip, (.80, .78, .74, 1), (.72, .28, .36, 1))
    n.out(n('ShaderNodeMixShader', i0=.38, i1=n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.55, Sheen_Weight=.15, Normal=n('ShaderNodeBump', Strength=.35, Distance=.004, Height=rib)), i2=n('ShaderNodeBsdfTranslucent', Color=c)))
    yellow = mat('floret', '#e6a70f', .7, sss=.1)
    green, n = material('stem')
    no = n('ShaderNodeTexNoise', Vector=n('ShaderNodeTexCoord', 'Object'), Scale=9., Detail=5.)
    g = n.mix(n.ramp(no, .3, .7), (.050, .125, .022, 1), (.115, .215, .045, 1))
    n.out(n('ShaderNodeMixShader', i0=.25, i1=n('ShaderNodeBsdfPrincipled', Base_Color=g, Roughness=.5), i2=n('ShaderNodeBsdfTranslucent', Color=(.22, .40, .05, 1))))
    st['daisy'] = []
    extra = []
    for k, (px, py, h, L, lean, late) in enumerate(DAISY):
        z0 = float(ground(px, py)) - .02
        r = np.random.default_rng(20 + k)
        # petals: 5 x 9 grid each, two whorls
        cnt = 34
        P = []
        a = np.linspace(0, 2 * math.pi, cnt, endpoint=False) + r.normal(0, .05, cnt)
        ln, wd = L * r.uniform(.88, 1.06, cnt), L * r.uniform(.125, .16, cnt)
        me = bpy.data.meshes.new('petals')
        f = np.array([[i * 5 + j, i * 5 + j + 1, (i + 1) * 5 + j + 1, (i + 1) * 5 + j] for i in range(8) for j in range(4)])
        me.from_pydata(np.zeros((cnt * 45, 3)).tolist(), [], (f[None] + 45 * np.arange(cnt)[:, None, None]).reshape(-1, 4).tolist())
        uv = np.stack(list(np.meshgrid(np.linspace(0, 1, 9), np.linspace(-1, 1, 5), indexing='ij'))[::-1] + [np.zeros((9, 5))], -1).reshape(-1, 3)
        uv = np.repeat(uv[None], cnt, 0)
        uv[..., 2] = r.random(cnt)[:, None]
        o = add('petals', me, white)
        me.attributes.new('puv', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', uv.astype('f4').ravel())
        ss = o.modifiers.new('s', 'SUBSURF')
        ss.levels = ss.render_levels = 1
        # disc of florets on a sunflower spiral
        bm = bmesh.new()
        for i in range(190):
            q, th = math.sqrt((i + .5) / 190), i * 2.39996
            R0 = L * .34
            v = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=R0 * .085)['verts']
            bmesh.ops.translate(bm, verts=v, vec=(R0 * q * math.cos(th), R0 * q * math.sin(th), R0 * .42 * (1 - q * q) + .004))
        dm = bpy.data.meshes.new('disc')
        bm.to_mesh(dm)
        disc = add('disc', dm, yellow)
        cup = add('cup', lathe([(0, -L * .16), (L * .16, -L * .12), (L * .30, -.01), (L * .32, .012), (0, .012)], 32), green)
        stem = bmesh.new()
        base, top = Vector((px, py, z0)), Vector((px + lean[0], py + lean[1], z0 + h))
        pts = [base.lerp(top, u) + Vector((-lean[0] * .45 * math.sin(math.pi * u), 0, 0)) for u in np.linspace(0, 1, 14)]
        rings = [[stem.verts.new(p + Vector((.014 * math.cos(q * math.pi / 5), .014 * math.sin(q * math.pi / 5), 0))) for q in range(10)] for p in pts]
        for p, q in zip(rings, rings[1:]):
            for j in range(10):
                stem.faces.new([p[j], p[(j + 1) % 10], q[(j + 1) % 10], q[j]])
        sm = bpy.data.meshes.new('stem')
        stem.to_mesh(sm)
        extra.append(add('stem', sm, green))
        extra += [disc, cup]
        st['daisy'].append((o, disc, cup, top, a, ln, wd, L, late, uv))
    # spoon leaves and moss along the joint
    r = random.Random(3)
    bm = bmesh.new()
    for _ in range(46):
        y = r.choice((.10, .42, -.30)) + r.gauss(0, .07)
        x = -.62 + r.gauss(0, .02)
        q, L, up = r.uniform(0, 6.28), r.uniform(.14, .30), r.uniform(.25, .9)
        d, sd = Vector((math.cos(q), math.sin(q), 0)), Vector((-math.sin(q), math.cos(q), 0))
        G = []
        for i in range(8):
            u = i / 7
            w = L * (.035 + .20 * max(0, math.sin(math.pi * min(1, max(0, u - .25) / .77))) ** .7) * (1 if u < .99 else .15)
            c = Vector((x, y, float(ground(x, y)) + .03)) + d * L * u * (1 - .25 * up) + Vector((0, 0, L * (up * u - .75 * up * u * u)))
            G.append([bm.verts.new(c + sd * w * k + Vector((0, 0, .15 * w * k * k))) for k in (-1, 0, 1)])
        for p, q_ in zip(G, G[1:]):
            for k in range(2):
                bm.faces.new([p[k], p[k + 1], q_[k + 1], q_[k]])
    lm = bpy.data.meshes.new('leaves')
    bm.to_mesh(lm)
    lv = add('leaves', lm, green)
    s = lv.modifiers.new('s', 'SUBSURF')
    s.levels = s.render_levels = 2
    bm = bmesh.new()
    for _ in range(3600):
        y = r.uniform(-2.55, 1.4)
        x = -.62 - .05 * math.sin(y * 3.1) - .02 * math.sin(y * 9) + r.gauss(0, .032)
        c = Vector((x, y, float(ground(x, y)) + .004))
        q, h = r.uniform(0, 6.28), r.uniform(.025, .070)
        b = Vector((math.cos(q), math.sin(q), 0)) * .006
        bm.faces.new([bm.verts.new(c - b), bm.verts.new(c + b), bm.verts.new(c + Vector((r.gauss(0, .02), r.gauss(0, .02), h)))])
    mm = bpy.data.meshes.new('moss')
    bm.to_mesh(mm)
    st['ledge'] += extra + [lv, add('moss', mm, green, smooth_faces=False)] + [d[0] for d in st['daisy']]


def bloom(t):
    """Petals fold from a closed bud to a flat star, turning towards the marble."""
    for o, disc, cup, top, a, ln, wd, L, late, uv in st['daisy']:
        k = smooth(FLOWER - .1 + late, FLOWER + 1.55 + late, t)
        v, u = uv[..., 0], uv[..., 1]
        th = np.radians(84 - 78 * k + 5 * np.sin(np.arange(len(a)) * 2.4))[:, None]        # lift at the root
        curl = np.radians(26 - 44 * k)
        ang = th + curl * u
        s = np.linspace(0, 1, 9)
        w = wd[:, None] * np.sin(np.pi * np.clip(.10 + .84 * u, 0, 1)) ** .55
        r0 = L * .27
        rad = r0 + ln[:, None] * u * np.cos(ang)
        z = ln[:, None] * u * np.sin(ang) + .16 * w * v * v - .02 * L * (np.arange(len(a)) % 2)[:, None]
        c, q = np.cos(a)[:, None], np.sin(a)[:, None]
        P = np.stack([rad * c - v * w * q, rad * q + v * w * c, z], -1)
        o.data.vertices.foreach_set('co', P.astype('f4').ravel())
        o.data.update()
        face = Vector((.15, -.35, 1)).lerp(Vector((.95, -.75, .85)), k).normalized()
        m = face.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        m.translation = top
        for x in (o, disc, cup):
            x.matrix_world = m


# --- hand ------------------------------------------------------------------------------------------------------------
def palmlines(m):
    """Creases of the palm, drawn as arcs across the resting hand."""
    a = st['arm']
    t = m.node_tree
    n = Nodes(t)
    kn = [a.h[a.at[f'finger{i}-1.R']] for i in (2, 5)]
    mid = (kn[0] + kn[1]) / 2
    X = unit(kn[0] - kn[1])                # towards the index finger
    Y = unit(mid - (mid @ X) * X)          # towards the fingers
    Lh, Wd = np.linalg.norm(mid), np.linalg.norm(kn[0] - kn[1])
    p = n('ShaderNodeAttribute', 1, _set={'attribute_name': 'rest'})
    dot = lambda v: n('ShaderNodeVectorMath', 'Value', _set={'operation': 'DOT_PRODUCT'}, i0=p, i1=tuple(float(q) for q in v))
    wob = n.math('MULTIPLY', n.math('SUBTRACT', n('ShaderNodeTexNoise', Vector=p, Scale=5., Detail=3.), .5), .06)
    x = n.math('ADD', n.math('DIVIDE', n.math('SUBTRACT', dot(X), float(mid @ X)), float(Wd)), wob)
    y = n.math('ADD', n.math('DIVIDE', dot(Y), float(Lh)), wob)
    out = None
    for cx, cy, r, x0, x1, y0, y1, w in ((.62, .42, .52, -.2, .55, .12, .86, .016), (.30, 1.30, .60, -.55, .42, .5, .9, .015)):
        dx, dy = n.math('SUBTRACT', x, cx), n.math('SUBTRACT', y, cy)
        d = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('SQRT', n.math('ADD', n.math('MULTIPLY', dx, dx), n.math('MULTIPLY', dy, dy))), r))
        k = n.ramp(d, w * 1.5, 0.)
        for q, lo, hi in ((x, x0, x1), (y, y0, y1)):
            k = n.math('MULTIPLY', k, n.math('MULTIPLY', n.ramp(q, lo, lo + .08), n.ramp(q, hi, hi - .08)))
        out = n.math('MAXIMUM', out, k) if out else k
    nm = n('ShaderNodeAttribute', 1, _set={'attribute_name': 'palmside'})
    out = n.math('MULTIPLY', out, n('ShaderNodeSeparateXYZ', Vector=nm))
    me = a.o.data
    nn = np.zeros(len(a.rest) * 3, 'f4')
    me.vertices.foreach_get('normal', nn)
    side = np.clip((nn.reshape(-1, 3) @ a.palm + .1) * 2, 0, 1)
    own = 1 - a.w[:, [a.at[f'finger{i}-{j}.R'] for i in (2, 3, 4, 5) for j in (1, 2, 3)]].sum(1)
    v = np.zeros((len(side), 3), 'f4')
    v[:, 0] = side * np.clip(own * 1.6, 0, 1)
    me.attributes.new('palmside', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v.ravel())
    b = next(q for q in t.nodes if q.type == 'BSDF_PRINCIPLED')
    old = b.inputs['Base Color'].links[0].from_socket
    red = n.mix(n.math('MULTIPLY', out, .5), old, (.42, .17, .12, 1))
    t.links.new(red, b.inputs['Base Color'])
    bump = b.inputs['Normal'].links[0].from_node
    t.links.new(n('ShaderNodeBump', _set={'invert': True}, Strength=.6, Distance=.012, Height=out, Normal=bump.outputs[0]), b.inputs['Normal'])


def hand():
    a = st['arm'] = Arm('light', {'knit': True, 'color': (.46, .235, .045, 1)})
    palmlines(a.o.data.materials[0])


def hold(t, side):
    """Put the hand in the frame; returns where the marble lies in the palm."""
    a, k = st['arm'], opened(t)
    lag = {'index': 0., 'middle': .05, 'ring': .10, 'little': .15, 'thumb': -.05}
    c = {}
    for f in OPEN:
        u = min(1, max(0, (k - .15 + lag[f] * 0) / .85)) if f != 'thumb' else min(1, k / .8)
        u = u * u * (3 - 2 * u) if f != 'thumb' else u
        c[f] = tuple(p + (q - p) * min(1, max(0, u * (1 + lag[f]) - lag[f] * (1 - u))) for p, q in zip(CLOSED[f], OPEN[f]))
    a.pose(c, (4 * math.sin(t * 1.3), 1.5 * math.sin(t * .9 + 1)))
    if side:
        d, p, at = (-1, .22, .06), (-.02, -.24, 1), (.95, 0, 0)
    else:
        d, p, at = (-.52, .86, .16), (.10, -.22, 1), (.50, -.62, .55)
    a.place(d, p, None, at)
    M = a.o.matrix_world
    v = np.empty(len(a.o.data.vertices) * 3, 'f4')
    a.o.data.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3) @ np.array(M.to_3x3()).T + np.array(M.translation)
    m0 = np.array(M @ Vector(a.h[a.at['finger3-1.R']] * .72 + a.h[a.at['finger4-1.R']] * .0))
    up = unit(p)
    q4 = st.setdefault('quads', np.array([list(f.vertices)[:3] + [f.vertices[-1]] for f in a.o.data.polygons]))
    own = a.w[:, [a.at[f'finger{i}-{j}.R'] for i in (1, 2, 3, 4, 5) for j in (1, 2, 3) if (i, j) != (1, 1)]].sum(1) < .4        # the palm; a finger passing over must not lift it
    q4 = q4[own[q4].all(1)]
    v = np.concatenate([v[own], v[q4].mean(1)] + [(v[q4[:, i]] + v[q4[:, (i + 1) % 4]]) / 2 for i in range(4)])
    side2 = np.linalg.norm((v - m0) - np.outer((v - m0) @ up, up), axis=1)
    near = (side2 < MR) & (np.abs((v - m0) @ up) < .45)
    h = ((v[near] - m0) @ up + np.sqrt(MR ** 2 - side2[near] ** 2)).max()        # rests on whatever it touches first
    rest = m0 + up * (h - .012)
    tips = np.mean([np.array(M @ Vector(a.tip(f, .06))) for f in ('index', 'middle', 'ring')], 0)
    inside = m0 * .55 + tips * .45 + up * .10
    q = smooth(.05, .55, k)
    return Vector(inside * (1 - q) + rest * q)


def build(spp, scale):
    s = photo_studio(spp, scale, 'urban_street_04.exr', 1., TURN, 0., 1.)
    s.view_settings.exposure = .25
    street()
    marble()
    rain()
    wall()
    steam()
    daisies()
    hand()
    st['cool'] = [softbox('edge', (-3.2, 4.2, 3.4), (0, 0, .2), 1.2, 3., 1, (.55, .72, 1)), softbox('edge2', (3.8, 3.2, 2.6), (0, 0, .2), 1., 2.4, 1, (.62, .76, 1)), softbox('sky', (0, -2.5, 6), (0, 0, 0), 4, 4, 1, (.60, .74, 1))]

    st['front'] = softbox('front', (-2.6, -3.4, 2.6), (0, 0, .2), 1.6, 2.2, 1, (1, .90, .78))


def frame(t):
    d, k = day(t), opened(t)
    hands = t < STAR or t >= END
    st['world'].nodes['day'].outputs[0].default_value = d
    for n in st['lit']:
        n.outputs[0].default_value = 1 - smooth(.1, .75, d)
    st['sun'].energy = 3.4 * smooth(.35, 1, d)
    for o, w in zip(st['cool'], (75, 60, 42)):
        o.data.energy = w * (1 - .7 * d)
    st['front'].data.energy = 0 if hands else 70
    st['star'].node_tree.nodes['time'].outputs[0].default_value = t * .22
    st['steam'].node_tree.nodes['time'].outputs[0].default_value = t
    st['arm'].show(hands)
    for o in st['ledge']:
        o.hide_render = hands
    for o in st['wisps']:
        o.hide_render = hands
    lin_ = lambda x, y, p, q: mix(x, y, (t - p) / (q - p))
    if hands:
        at = hold(t, not STREET <= t < STAR)
        st['ember'].energy = 30 + 130 * (1 - k) ** 3
        st['star'].node_tree.nodes['power'].outputs[0].default_value = 2.8
        fall(t, at if STREET <= t < STAR else (0, 0, .2))
    else:
        at = Vector((0, 0, float(ground(0, 0)) + MR + .004))
        st['ember'].energy = 16 if t < WALL else 15 if t < FLOWER else 26
        st['star'].node_tree.nodes['power'].outputs[0].default_value = 1.7 if t < WALL else 2.3
        r = dryness(t)
        st['stone'].node_tree.nodes['dry'].outputs[0].default_value = r
        st['steam'].node_tree.nodes['much'].outputs[0].default_value = .16 * smooth(STAR, STAR + .8, t) + .5 * smooth(WALL, WALL + .5, t) - .5 * smooth(FLOWER - .3, FLOWER + 1.4, t)
        xy, s, q = st['bead']
        g = s * np.clip((np.hypot(*xy.T) + .3 * (q[:, 0] - .5) - r) / .22, 0, 1) ** .5
        on = g > .002
        h = ground(xy[on, 0], xy[on, 1])
        st['beads'].set(np.stack([xy[on, 0], xy[on, 1], h - .001], -1), np.stack([g[on] * (1 + .25 * q[on, 1]), g[on], g[on] * .62], -1))
        bloom(t)
        fall(t, (0, 0, 0))
    st['marble'].location = at
    st['marble'].rotation_euler = (.1 * t, 0, .25 * t)
    if t < STREET:       # a fist in the rain; light between the fingers, then the hand opens
        shoot(lin_((-.75, -4.1, 1.30), (-.45, -3.7, 1.34), FIST, STREET), lin_((.0, 0, .46), (-.02, 0, .50), FIST, STREET), 44, 4, at)
    elif t < STAR:       # your own hand, and the street beyond it
        shoot(lin_((-.55, -5.2, 1.95), (-.40, -4.7, 1.90), STREET, STAR), lin_((.06, 0, .98), (.04, 0, .96), STREET, STAR), 47, 8, at)
    elif t < WALL:       # the surface of the sun
        shoot(lin_((.42, -1.55, .50), (.20, -1.42, .42), STAR, WALL), lin_((.01, 0, .16), (.0, 0, .15), STAR, WALL), 72, 5.6, at + Vector((.02, -MR, .02)))
    elif t < FLOWER:     # rain drying off the wall around it
        shoot(lin_((.95, -4.6, 1.95), (.70, -4.1, 1.80), WALL, FLOWER), lin_((-.14, 0, .50), (-.16, 0, .47), WALL, FLOWER), 46, 4, (0, -.1, .15))
    elif t < END:        # daisies think it is morning
        shoot(lin_((.62, -1.95, 1.22), (.46, -1.80, 1.20), FLOWER, END), lin_((-.38, .05, .62), (-.38, .05, .60), FLOWER, END), 52, 4, (-.48, .02, .74))
    else:                # the hand closes and the street goes dark, back to the first frame
        shoot(lin_((-.55, -5.4, 1.45), (-.75, -4.1, 1.30), END, SECONDS), lin_((.0, 0, .78), (.0, 0, .46), END, SECONDS), 44, mix((8,), (4,), smooth(*SHUTS, t))[0], at)


if __name__ == '__main__':
    run(build, frame, SECONDS, 16)
