"""ELSEWHERE: a ring on a desk with another place inside it. Snow outside the window, a warm beach in the ring; a hand goes through and keeps a shell.
Scene scale: 1 unit = 10 cm. The beach is real geometry, FAR below the room; the disc in the ring is a ray portal that carries every ray there."""
from people import *
from rooms import *

SECONDS = 16.0
WIDE, SAND, REACH, KEEP, END = 2.5, 4.9, 7.2, 10.0, 12.0
OPEN, SHUT = (.42, 1.55), (12.55, 13.6)
RING, RI, LIP = Vector((0, .55, 0)), 1.10, .50                 # inner radius; height of the inner lower edge
C = RING + Vector((0, 0, LIP + RI))
FAR = Vector((0, 0, -400))
SUN = Vector((.34, -.66, -.67)).normalized()                   # direction the beach sunlight travels
SHELL_THERE = Vector((.06, 1.50, LIP - .02))                   # beach coordinates, before FAR
SHELL_HERE = Vector((-.42, -.98, 0))
st = {}


def ease(t):
    return smooth(0, 1, t)


def opening(t):
    return ease((t - OPEN[0]) / (OPEN[1] - OPEN[0])) * (1 - ease((t - SHUT[0]) / (SHUT[1] - SHUT[0])))


def grid(name, P, m, smooth_faces=True):
    a, b = P.shape[:2]
    i = np.arange(a * b).reshape(a, b)
    me = bpy.data.meshes.new(name)
    me.from_pydata(P.reshape(-1, 3).tolist(), [], np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4).tolist())
    return add(name, me, m, smooth_faces=smooth_faces)


def box(name, m, lo, hi, bevel=.02):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name = name
    o.scale = [b - a for a, b in zip(lo, hi)]
    o.location = [(a + b) / 2 for a, b in zip(lo, hi)]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    b = o.modifiers.new('b', 'BEVEL')
    b.width, b.segments = bevel, 4
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    o.modifiers.new('n', 'WEIGHTED_NORMAL')
    o.data.materials.append(m)
    return o


# --- the ring --------------------------------------------------------------------------------------------------------
def ring():
    metal = brushed('titan', '#8d9096', .26)
    prof = [(RI, .075), (RI, -.075), (RI + .022, -.10), (RI + .085, -.10), (RI + .105, -.08), (RI + .105, .08), (RI + .085, .10), (RI + .022, .10)]
    p = []
    k = len(prof)
    for i in range(k):                       # roll every corner
        q, a, b = Vector(prof[i]), Vector(prof[i - 1]), Vector(prof[(i + 1) % k])
        s, e = q + (a - q).normalized() * .009, q + (b - q).normalized() * .009
        p += [tuple(s * (1 - u) ** 2 + q * 2 * u * (1 - u) + e * u * u) for u in (0, .25, .5, .75, 1)]
    n = 256
    bm = bmesh.new()
    R = [[bm.verts.new((r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n), z)) for r, z in p] for j in range(n)]
    for j in range(n):
        for i in range(len(p)):
            bm.faces.new([R[j][i], R[(j + 1) % n][i], R[(j + 1) % n][(i + 1) % len(p)], R[j][(i + 1) % len(p)]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('ring')
    bm.to_mesh(me)
    o = add('ring', me, metal)
    o.location, o.rotation_euler = C, (math.pi / 2, 0, 0)
    # a line of light set into the front face
    m, nn = material('line')
    nn.out(nn('ShaderNodeEmission', Color=(1., .74, .42, 1), Strength=nn.value('glow', 0.)))
    st['line'] = m
    bpy.ops.mesh.primitive_torus_add(major_radius=RI + .053, minor_radius=.0065, major_segments=256, minor_segments=10)
    q = bpy.context.object
    q.location, q.rotation_euler = C + Vector((0, -.0985, 0)), (math.pi / 2, 0, 0)
    q.data.materials.append(m)
    foot = brushed('foot', '#8d9096', .30)
    bm = lathe(round_profile([(0, 0), (.62, 0), (.62, .075), (0, .075)], [0, .012, .02, 0], 6), 192)
    f = add('foot', bm, foot)
    f.location, f.scale = RING, (1, .30, 1)
    box('stem', foot, RING + Vector((-.20, -.065, .06)), RING + Vector((.20, .065, LIP - .085)), .02)
    # the doorway
    m, nn = material('door')
    g = nn('ShaderNodeNewGeometry')
    there = nn('ShaderNodeVectorMath', _set={'operation': 'ADD'}, i0=g, i1=tuple(FAR))
    portal = nn('ShaderNodeBsdfRayPortal', Color=(1, 1, 1, 1), Position=there)
    w = nn('ShaderNodeVectorMath', _set={'operation': 'SUBTRACT'}, i0=g, i1=tuple(C))
    r = nn('ShaderNodeVectorMath', 'Value', _set={'operation': 'LENGTH'}, i0=w)
    e = nn('ShaderNodeTexNoise', _set={'noise_dimensions': '4D'}, Vector=nn('ShaderNodeVectorMath', _set={'operation': 'NORMALIZE'}, i0=w), W=nn.value('time'), Scale=1.7, Detail=2.)
    d = nn.math('SUBTRACT', nn.math('ADD', r, nn.math('MULTIPLY', nn.math('SUBTRACT', e, .5), nn.value('ragged', .3))), nn.value('radius', 0.))
    inside = nn.ramp(d, .012, -.012)
    rim = nn.math('MULTIPLY', nn.ramp(d, .016, 0.), nn.ramp(d, -.045, 0.))
    s = nn('ShaderNodeMixShader', i0=inside, i1=nn('ShaderNodeBsdfTransparent'), i2=portal)
    nn.out(nn('ShaderNodeAddShader', i0=s, i1=nn('ShaderNodeEmission', Color=(1., .78, .48, 1), Strength=nn.math('MULTIPLY', rim, nn.value('edge', 6.)))))
    st['door'] = m
    me = bpy.data.meshes.new('door')
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=192, radius=RI + .01)
    bm.to_mesh(me)
    q = add('door', me, m, smooth_faces=False)
    q.location, q.rotation_euler = C, (math.pi / 2, 0, 0)
    q.visible_shadow = False
    st['disc'] = q


# --- the room --------------------------------------------------------------------------------------------------------
def room():
    tabletop(wood('desk', (.215, .140, .082, 1), (.500, .370, .245, 1), .42, 11.), -7.5, 7.5, -4.6, 3.4)
    paint, n = material('paint')
    t = n('ShaderNodeTexNoise', Vector=n('ShaderNodeTexCoord', 'Object'), Scale=9., Detail=5.)
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=(.62, .61, .58, 1), Roughness=.42, Normal=n('ShaderNodeBump', Strength=.08, Distance=.02, Height=t)))
    y = 6.2
    dim = mat('plaster', '#6d655c', .8)
    for lo, hi in (((-11, -15, -8), (-10.5, y, 15)), ((10.5, -15, -8), (11, y, 15)), ((-11, -15.5, -8), (11, -15, 15)), ((-11, -15.5, 14.5), (11, y, 15)), ((-11, -15.5, -8.5), (11, y, -8))):
        box('wall', dim, lo, hi, .02)
    X0, X1, Z0, Z1 = -5.2, 5.6, .15, 13.
    for lo, hi in (((-30, y, -8), (X0, y + .5, 20)), ((X1, y, -8), (30, y + .5, 20)), ((X0, y, -8), (X1, y + .5, Z0)), ((X0, y, Z1), (X1, y + .5, 20))):
        box('wall', paint, lo, hi, .03)
    box('sill', paint, (X0 - .3, y - .9, Z0 - .22), (X1 + .3, y + .1, Z0), .05)
    for x in (X0 + .1, -1.75, 1.95, X1 - .1):
        box('bar', paint, (x - .13, y + .12, Z0), (x + .13, y + .38, Z1), .04)
    for z in (Z0 + .15, 4.6, 9.):
        box('bar', paint, (X0, y + .14, z - .11), (X1, y + .36, z + .11), .04)
    snow = mat('snow', '#eef2f8', .8, sss=.3)
    X, Y = np.meshgrid(np.linspace(X0 - 1, X1 + 1, 160), np.linspace(y + .4, y + 1.6, 30), indexing='ij')
    grid('ledge', np.stack([X, Y, Z0 + .16 + .22 * fbm(X * .7, Y * .7, 4, 4) - .1 * (Y - y)], -1), snow)
    # falling snow
    r = np.random.default_rng(12)
    k = 520
    st['flake'] = (r.uniform((-14, 7.6, 0), (14, 26, 16), (k, 3)), r.uniform(.03, .085, k), r.uniform(0, 6.28, (k, 3)), r.uniform(.8, 1.6, k))
    st['flakes'] = Cloudlet('flakes', ball(8, 6), k, mat('flake', '#ffffff', .9, emit=.35))
    # what was on the desk
    green, red, sand_ = bookcloth('green', (.030, .062, .050, 1)), bookcloth('red', (.20, .050, .030, 1)), bookcloth('grey', (.17, .16, .15, 1))
    book(green, 1.55, 2.1, .26, (-2.15, 1.05, 0), 12)
    book(red, 1.40, 1.95, .20, (-2.10, 1.02, .26), 5)
    book(sand_, 1.25, 1.75, .17, (-2.16, 1.10, .46), 19)
    mug(ceramic('mug', (.50, .47, .42, 1), .5, .3), (1.78, .30, 0), .36, .82, -35)
    tea = add('tea', lathe([(0, .70), (.32, .70), (.32, .66), (0, .66)], 64), mat('tea', '#2a1206', .06))
    tea.location = (1.78, .30, 0)
    # a pencil
    pen = lathe(round_profile([(0, 0), (.004, .002), (.035, .13), (.035, 1.55), (0, 1.55)], [0, 0, 0, .004, 0], 3), 6)
    o = add('pencil', pen, mat('pencil', '#26384a', .35), smooth_faces=False)
    o.location, o.rotation_euler = (-1.62, -.55, .031), (math.pi / 2, 0, math.radians(152))
    # loose sheets
    m, n = material('paper')
    q = n('ShaderNodeAttribute', 1, _set={'attribute_name': 'cuv'})
    z = n('ShaderNodeSeparateXYZ', Vector=q)
    line = n.math('MULTIPLY', n.ramp(n.math('ABSOLUTE', n.math('SUBTRACT', n.math('FRACT', n.math('MULTIPLY', z.node.outputs[1], 26.)), .5)), .035, .015), .45)
    fib = n('ShaderNodeTexNoise', Vector=q, Scale=60., Detail=4.)
    base = n('ShaderNodeBsdfPrincipled', Base_Color=n.mix(line, (.74, .72, .67, 1), (.30, .42, .55, 1)), Roughness=.75, Normal=n('ShaderNodeBump', Strength=.05, Distance=.004, Height=fib))
    n.out(n('ShaderNodeMixShader', i0=.25, i1=base, i2=n('ShaderNodeBsdfTranslucent', Color=(.7, .68, .62, 1))))
    st['sheets'] = []
    u, v = np.meshgrid(np.linspace(0, 1, 60), np.linspace(0, 1, 44), indexing='ij')
    for i, (at, turn) in enumerate((((1.62, .42, .012), -84), ((1.90, .30, .024), -98))):
        o = grid('sheet', np.stack([u * 2.1, (v - .5) * 1.48, 0 * u], -1), m)
        o.data.attributes.new('cuv', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.stack([v, u, 0 * u], -1).astype('f4').ravel())
        o.location, o.rotation_euler = at, (0, 0, math.radians(turn))
        st['sheets'].append((o, u, v, i))


def snowfall(t):
    p, s, f, v = st['flake']
    q = p.copy()
    q[:, 2] = (p[:, 2] - v * 1.7 * t) % 16 - .5
    q[:, 0] += .35 * np.sin(t * .9 + f[:, 0]) - .35 * t
    q[:, 1] += .25 * np.sin(t * .7 + f[:, 1])
    st['flakes'].set(q, np.repeat(s[:, None], 3, 1))


def breeze(t):
    """The sea wind lifts the free ends of the sheets."""
    k = opening(t - .5)
    for o, u, v, i in st['sheets']:
        s = np.clip((u - .30) / .70, 0, 1)
        w = np.sin(7.4 * t - 5.2 * u + 1.7 * i + .8 * v) * .5 + .5 * np.sin(4.7 * t + 2.3 * i - 2.4 * u)
        lift = k * (.40 + .22 * w + .10 * math.sin(2.1 * t + i)) * s ** 1.7 + .05 * s ** 2 * (1 + v)
        x = u * 2.1 - .32 * k * s ** 3
        P = np.stack([x, (v - .5) * 1.48, lift + .035 * k * s * np.sin(9 * v + 6 * t + i)], -1)
        o.data.vertices.foreach_set('co', P.astype('f4').ravel())
        o.data.update()


# --- the beach -------------------------------------------------------------------------------------------------------
def sand_material(name, wet=False):
    m, n = material(name)
    p = n('ShaderNodeTexCoord', 'Object')
    g = n('ShaderNodeTexVoronoi', Vector=p, Scale=170.)
    c = n('ShaderNodeSeparateColor', Color=g.node.outputs[1])
    q = n('ShaderNodeTexNoise', Vector=p, Scale=1.6, Detail=6., Roughness=.6)
    col = n.mix(n.ramp(c, .1, .9), (.50, .345, .195, 1), (.80, .655, .455, 1))
    col = n.mix(n.ramp(c.node.outputs[1], .93, .97), col, (.10, .065, .04, 1))
    col = n.mix(n.ramp(c.node.outputs[2], .95, .98), col, (.90, .84, .74, 1))
    col = n.mix(n.math('MULTIPLY', n.ramp(q, .35, .7), .22), col, (.46, .31, .17, 1))
    ro, sp = .85, .3
    if wet:
        w = n('ShaderNodeAttribute', 2, _set={'attribute_name': 'wet'})
        col = n.mix(w, col, n('ShaderNodeMix', 2, _set={'data_type': 'RGBA', 'blend_type': 'MULTIPLY'}, i0=1., i6=col, i7=(.42, .37, .32, 1)))
        ro, sp = n.ramp(w, .2, 1., .85, .16), n.ramp(w, 0., 1., .3, .6)
    h = n.math('ADD', n.math('SUBTRACT', 1., g), n.math('MULTIPLY', n('ShaderNodeTexNoise', Vector=p, Scale=30., Detail=4.), 1.4))
    st_ = n.ramp(w, .3, 1., .9, .12) if wet else .9
    n.out(n('ShaderNodeBsdfPrincipled', Base_Color=col, Roughness=ro, Specular_IOR_Level=sp, Normal=n('ShaderNodeBump', Strength=st_, Distance=.0045, Height=h)))
    return m


LEVEL = -.52                       # still water, below the lip


def ground(x, y):
    """Height of the sand relative to the lip; y counts from the ring."""
    f = np.clip(y / 2., 0, 1)
    return -.012 - .070 * y * np.clip(y / 5, .25, 1) + f * (.10 * (fbm(x * .55 + 7, y * .55 + 3, 21, 4) - .5) + .035 * (fbm(x * 2.3, y * 2.3, 22, 3) - .5))


def shore(x, t):
    """How far the last thin sheet of water has run up, as a distance from the ring."""
    w = 2 * math.pi * (t - 5.2) / 4.6
    return 6.0 - 1.25 * math.cos(w) - .25 * math.sin(2 * w) + .55 * (fbm(x * .33 + 3, x * 0 + .13 * t, 31, 3) - .5) * 2


def beach():
    col = bpy.data.collections.new('beach')
    bpy.context.scene.collection.children.link(col)
    st['beach'] = col
    before = set(bpy.data.objects)
    y = np.r_[np.linspace(-.1, 7, 420), np.linspace(7, 16, 120)[1:]]
    Y, U = np.meshgrid(y, np.linspace(-1, 1, 420), indexing='ij')
    X = U * (3 + Y * .75)
    g = grid('sand', np.stack([X, Y, ground(X, Y)], -1), sand_material('sand', True))
    wet = np.clip((Y + .5 * (fbm(X * .4 + 2, Y * 0 + 1, 8, 3) - .5) - 4.35) / .7, 0, 1)
    g.data.attributes.new('wet', 'FLOAT', 'POINT').data.foreach_set('value', wet.astype('f4').ravel())
    # pebbles and bits of shell
    r = np.random.default_rng(5)
    k = 150
    px, py = r.uniform(-2.6, 2.6, k), r.uniform(.35, 5.5, k)
    keep = np.hypot(px - SHELL_THERE.x, py - (SHELL_THERE.y - RING.y)) > .38
    px, py = px[keep], py[keep]
    s = r.uniform(.012, .045, len(px)) * r.choice([.6, 1, 1.5], len(px))
    b = Cloudlet('bits', ball(12, 8, .16, 3), len(px), mat('bits', '#cbb79d', .5))
    b.set(np.stack([px, py, ground(px, py) + s * .25], -1), np.stack([s * r.uniform(.8, 1.5, len(px)), s, s * .55], -1))
    # the sea
    m, n = material('sea')
    a = lambda q: n('ShaderNodeAttribute', 2, _set={'attribute_name': q})
    p = n('ShaderNodeTexCoord', 'Object')
    tm = n.value('time')
    v4 = {'noise_dimensions': '4D'}
    depth, foam = a('depth'), a('foam')
    near = n.math('SUBTRACT', 1., n.math('EXPONENT', n.math('MULTIPLY', depth, -2.6)))
    c = n.mix(near, (.30, .215, .125, 1), n.mix(n.ramp(depth, .2, 4.5), (.045, .33, .31, 1), (.003, .080, .140, 1)))
    warp = n('ShaderNodeVectorMath', _set={'operation': 'ADD'}, i0=p, i1=n('ShaderNodeVectorMath', _set={'operation': 'SCALE'}, i0=n('ShaderNodeTexNoise', 1, _set=v4, Vector=p, W=tm, Scale=.9, Detail=3.), Scale=.75))
    lace = n('ShaderNodeTexVoronoi', _set={'feature': 'DISTANCE_TO_EDGE'}, Vector=warp, Scale=2.1)
    lace2 = n('ShaderNodeTexVoronoi', _set={'feature': 'DISTANCE_TO_EDGE'}, Vector=warp, Scale=6.5)
    bub = n('ShaderNodeTexVoronoi', Vector=p, Scale=34.)
    cell = n.math('MINIMUM', lace, n.math('MULTIPLY', lace2, 1.6))
    f = n.ramp(n.math('SUBTRACT', n.math('MULTIPLY', foam, .62), cell), -.03, .06)
    chop = n('ShaderNodeTexNoise', _set=v4, Vector=n('ShaderNodeMapping', Vector=p, Scale=(.8, 1.7, 1.)), W=n.math('MULTIPLY', tm, .9), Scale=1.3, Detail=6., Roughness=.62)
    nb = n('ShaderNodeBump', Strength=n.ramp(depth, 0., .5, .10, .75), Distance=.16, Height=chop)
    water = n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.045, IOR=1.33, Specular_IOR_Level=.5, Normal=nb)
    white = n('ShaderNodeBsdfPrincipled', Base_Color=(.86, .88, .87, 1), Roughness=.6, Subsurface_Weight=.3, Subsurface_Radius=(1, 1, 1), Subsurface_Scale=.04, Normal=n('ShaderNodeBump', Strength=.6, Distance=.03, Height=n.math('SUBTRACT', 1., bub)))
    body = n('ShaderNodeMixShader', i0=f, i1=water, i2=white)
    n.out(n('ShaderNodeMixShader', i0=n.ramp(a('cover'), 0., .035), i1=n('ShaderNodeBsdfTransparent'), i2=body))
    st['sea_m'] = m
    y = np.r_[np.linspace(4., 9, 200), np.geomspace(9, 420, 330)[1:]]
    Y, U = np.meshgrid(y, np.linspace(-1, 1, 260), indexing='ij')
    X = U * (3 + Y * .75)
    o = grid('sea', np.stack([X, Y, 0 * Y], -1), m)
    for q in ('depth', 'foam', 'cover'):
        o.data.attributes.new(q, 'FLOAT', 'POINT')
    st['sea'] = (o, X, Y, ground(X, np.minimum(Y, 40)), fbm(X * .05 + 9, Y * .03 + 4, 41, 3) - .5)
    # sky
    m, n = material('sky')
    d = n('ShaderNodeVectorMath', _set={'operation': 'NORMALIZE'}, i0=n('ShaderNodeTexCoord', 'Object'))
    z = n('ShaderNodeSeparateXYZ', 2, Vector=d)
    blue = n.mix(n.ramp(z, .0, .22), (.50, .74, .92, 1), (.13, .37, .78, 1))
    blue = n.mix(n.ramp(z, .2, .9), blue, (.07, .20, .52, 1))
    cl = n('ShaderNodeTexNoise', Vector=n('ShaderNodeMapping', Vector=d, Scale=(2.2, 2.2, 7.)), Scale=1.8, Detail=7., Roughness=.55, Distortion=.3)
    k = n.math('MULTIPLY', n.ramp(cl, .52, .70), n.ramp(z, .01, .06))
    sk = n.mix(k, blue, (1.05, 1.0, .95, 1))
    n.out(n('ShaderNodeEmission', Color=sk, Strength=1.05))
    dome = add('dome', ball(96, 64), m)
    dome.scale, dome.location = (450, 450, 330), (0, 0, 0)
    dome.visible_shadow = False
    for o in set(bpy.data.objects) - before:
        base = RING + FAR + Vector((0, 0, LIP))
        o.location = base + (Vector((0, 0, 0)) if o.name == 'dome' else Vector())
        for c_ in list(o.users_collection):
            c_.objects.unlink(o)
        col.objects.link(o)
    l = bpy.data.lights.new('beachsun', 'SUN')
    l.energy, l.angle, l.color = 5.2, math.radians(.8), (1, .90, .74)
    o = bpy.data.objects.new('beachsun', l)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = SUN.to_track_quat('-Z', 'Y').to_euler()
    o.light_linking.receiver_collection = col
    l = bpy.data.lights.new('beachfill', 'SUN')          # light thrown back by a whole beach
    l.energy, l.angle, l.color = .75, math.radians(100), (1, .80, .60)
    o = bpy.data.objects.new('beachfill', l)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = Vector((-.45, .75, -.35)).to_track_quat('-Z', 'Y').to_euler()
    o.light_linking.receiver_collection = col


def surf(t):
    o, X, Y, G, big = st['sea']
    s = shore(X, t)
    z = np.full_like(X, LEVEL)
    foam = np.zeros_like(X)
    # swell rolling in: steep in front, foam left behind once it has broken
    for i in range(-3, 9):
        yc = 13 + 24 * i - 8.5 * (t - 4.0) + 26 * big * np.clip(Y / 60, .15, 1)
        far = np.clip(yc / 90, 0, 1)
        h = (1.25 * np.clip((yc - 6) / 22, 0, 1) ** .8) * (1 - .45 * far) * (.75 + .5 * (fbm(X * .06 + 5 * i, X * 0 + .1 * t, 50 + i, 3)))
        q = Y - yc
        w = np.where(q < 0, 1.1 + 1.6 * far, 4.2)
        c = np.exp(-(q / w) ** 2)
        z += h * c
        broke = np.clip((30 - yc) / 14, 0, 1) * np.clip((yc - 5) / 4, 0, 1)
        foam = np.maximum(foam, broke * np.where(q < 0, np.exp(-(q / 1.3) ** 2), np.exp(-(q / 7.) ** 2) * .85))
    z += .05 * np.sin(X * .7 + Y * .5 + 2.2 * t) * np.clip((Y - 8) / 10, 0, 1)
    # the thin sheet that runs up the sand
    d = Y - s
    sheet = G + .010 + .055 * (1 - np.exp(-np.clip(d, 0, None) / .8)) + .030 * np.exp(-((d - .10) / .10) ** 2)
    z = np.where(Y < 13, np.maximum(z, sheet), z)
    depth = np.clip(z - np.where(Y < 40, G, -3.), 0, None)
    cover = np.where(d > 0, np.maximum(depth, .04) * np.clip(d / .05, 0, 1), 0)
    foam = np.maximum(foam, np.exp(-((d - .10) / .16) ** 2) * 1.1)
    foam = np.maximum(foam, np.clip(1 - (d - .1) / 4.5, 0, 1) * (d > 0) * .55)
    o.data.vertices.foreach_set('co', np.stack([X, Y, z], -1).astype('f4').ravel())
    for q, v in (('depth', depth), ('foam', foam), ('cover', cover)):
        o.data.attributes[q].data.foreach_set('value', v.astype('f4').ravel())
    o.data.update()
    st['sea_m'].node_tree.nodes['time'].outputs[0].default_value = t


# --- sand that comes through -----------------------------------------------------------------------------------------
POUR = (1.9, 12.9)
SPOT = Vector((.02, RING.y - .27, 0))          # where it lands


def heap_height(x, y, t):
    k = min(1., max(0., (t - POUR[0]) / (POUR[1] - POUR[0]))) ** (1 / 3)
    a = .60 * k
    r = np.hypot(x / 1.12, y) * (1 + .10 * (fbm(x * 3 + 5, y * 3 + 5, 61, 3) - .5) * 2)
    h = a - r
    return .62 * (np.sqrt(h * h + .0016) + h) / 2 - .012 + .012 * (fbm(x * 9, y * 9, 62, 3) - .5) * (h > 0), a


def pouring():
    m = sand_material('heap')
    R, A = np.meshgrid(np.linspace(0, 1, 130) ** .8 * .74, np.linspace(0, 2 * math.pi, 220), indexing='ij')
    x, y = R * np.cos(A), R * np.sin(A)
    st['heap'] = (grid('heap', np.stack([x, y, 0 * x], -1), m), x, y)
    st['heap'][0].location = SPOT
    # the tongue over the lip
    u, v = np.meshgrid(np.linspace(-1, 1, 90), np.linspace(0, 1, 60), indexing='ij')
    st['tongue'] = (grid('tongue', np.stack([u, v, 0 * u], -1), m), u, v)
    r = np.random.default_rng(9)
    n, k = 14000, 9000
    grain, nn = material('grain')
    c = nn('ShaderNodeSeparateColor', Color=nn('ShaderNodeTexWhiteNoise', 1, Vector=nn('ShaderNodeAttribute', 1, _set={'attribute_name': 'id'})))
    nn.out(nn('ShaderNodeBsdfPrincipled', Base_Color=nn.mix(c, (.42, .28, .15, 1), (.84, .70, .50, 1)), Roughness=.6))
    unit_ = ball(5, 3, .25, 2)
    for name, count in (('stream', n), ('loose', k)):
        q = Cloudlet(name, unit_, count, grain)
        q.o.data.attributes.new('id', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.repeat(np.stack([np.arange(count)] * 3, -1), len(unit_.vertices), 0).astype('f4').ravel())
        st[name] = q
    st['fall'] = (r.uniform(0, 1, n), np.clip(r.normal(0, 1, (n, 4)), -1.9, 1.9), r.uniform(.0020, .0042, n))
    a = r.uniform(0, 6.28, k)
    d = r.exponential(.22, k) + .30
    st['lying'] = (np.stack([d * np.cos(a) * 1.25, d * np.sin(a)], -1), r.uniform(0, 1, k), r.uniform(.0022, .0048, k), d)


def pour(t):
    o, x, y = st['heap']
    h, a = heap_height(x, y, t)
    o.data.vertices.foreach_set('co', np.stack([x, y, h], -1).astype('f4').ravel())
    o.data.update()
    o.hide_render = t < POUR[0]
    flow = smooth(POUR[0] - .3, POUR[0] + .4, t) * (1 - smooth(SHUT[0], SHUT[0] + .5, t))
    o, u, v = st['tongue']
    w = .24 * (.3 + .7 * flow)
    X = u * w
    th = .034 * flow * np.exp(-(u / .62) ** 4) * (1 + .5 * (fbm(u * 3 + 4, v * 2 + 3 - 1.2 * t, 71, 3) - .5))
    # path: over the flat inner edge, round the front corner, down the face
    Lf, Ld = .16, .06
    s = v * (Lf + Ld)
    base = LIP + (RI - np.sqrt(RI * RI - X * X))
    yy = np.where(s < Lf, .085 - s, -.075 - .03 * np.clip((s - Lf) / Ld, 0, 1))
    zz = np.where(s < Lf, 0., -(s - Lf) * 1.0)
    P = np.stack([X, RING.y + yy - th * .7 * np.clip((s - Lf * .6) / .06, 0, 1), base + zz + th * np.clip(1 - (s - Lf) / Ld, 0, 1) - .004], -1)
    o.data.vertices.foreach_set('co', P.astype('f4').ravel())
    o.data.update()
    o.hide_render = flow < .02
    # grains in the air
    f, r, size = st['fall']
    T = .19
    q = (f + t / T) % 1.
    born = t - q * T
    on = (born > POUR[0] - .1) & (born < SHUT[0] + .35)
    lane = np.digitize(np.abs(r[:, 3]), (.55, 1.15))                    # three rivulets that swell and thin
    x0 = np.array((.012, -.055, .070))[lane] + r[:, 0] * np.array((.034, .022, .018))[lane] + .010 * np.sin(born * 3.1 + lane * 2)
    on &= (f * 7.31) % 1 < .50 + .22 * np.sin(born * 9 + lane * 2.4) + .08 * np.sin(born * 31 + lane)
    p = np.stack([x0 * (1 - .40 * q) + SPOT.x * q + r[:, 2] * .016 * q, RING.y - .11 + (SPOT.y - RING.y + .11) * q + r[:, 1] * (.010 + .030 * q), 0 * q], -1)
    top = LIP - .045 + (RI - np.sqrt(RI * RI - x0 * x0))
    zt = heap_height(p[:, 0] - SPOT.x, p[:, 1] - SPOT.y, t)[0]
    p[:, 2] = top - (top - zt) * (.25 * q + .75 * q * q) + r[:, 2] * .012
    st['stream'].set(p[on], np.repeat(size[on, None], 3, 1))
    xy, when, size, d = st['lying']
    on = (when * .9 < (t - POUR[0]) / (POUR[1] - POUR[0])) & (d < .25 + a * 1.9)
    hz = np.maximum(heap_height(xy[:, 0], xy[:, 1], t)[0], 0) + size * .6
    st['loose'].set(np.c_[xy + np.array(SPOT)[:2], hz][on], np.repeat(size[on, None], 3, 1))


# --- shell and hand --------------------------------------------------------------------------------------------------
def shell():
    """A small whelk: a tube that grows as it winds."""
    nu, nv, turns = 560, 72, 5.6
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 2 * math.pi, nv), indexing='ij')
    a = u * turns * 2 * math.pi
    g = np.exp((u - 1) * turns * math.log(1.62))
    rib = 1 + .035 * np.sin(a * 9) * np.exp(-((v - 1.0) / 1.2) ** 2) + .012 * np.sin(v * 14)
    knob = .10 * np.exp(-((v - .95) / .38) ** 2) * (.5 + .5 * np.cos(a * 4.5)) ** 2
    r = g * (.52 + (.50 + knob) * np.cos(v) * rib)
    z = -g * 1.52 + g * .74 * np.sin(v) * rib - .42 * g * np.clip(-np.sin(v), 0, 1) ** 2
    P = np.stack([r * np.cos(a), r * np.sin(a), z], -1)
    P -= (P.reshape(-1, 3).max(0) + P.reshape(-1, 3).min(0)) / 2
    P *= .50 / np.ptp(P[..., 2])
    m, n = material('shell')
    q = n('ShaderNodeAttribute', 1, _set={'attribute_name': 'suv'})
    s = n('ShaderNodeSeparateXYZ', Vector=q)
    al, ro_ = s, s.node.outputs[1]
    no = n('ShaderNodeTexNoise', Vector=n('ShaderNodeCombineXYZ', X=n.math('MULTIPLY', al, 60.), Y=n.math('MULTIPLY', ro_, 1.4)), Scale=1., Detail=5., Roughness=.65)
    band = n.math('SINE', n.math('ADD', n.math('MULTIPLY', ro_, 7.), n.math('MULTIPLY', no, 3.)))
    c = n.mix(n.ramp(band, -.1, .8), (.80, .66, .50, 1), (.46, .20, .085, 1))
    c = n.mix(n.ramp(no, .5, .75, 0., .6), c, (.88, .80, .69, 1))
    out = n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.34, Coat_Weight=.25, Coat_Roughness=.12, Subsurface_Weight=.12, Subsurface_Radius=(1, .6, .4), Subsurface_Scale=.03, Normal=n('ShaderNodeBump', Strength=.35, Distance=.008, Height=no))
    inn = n('ShaderNodeBsdfPrincipled', Base_Color=(.86, .50, .37, 1), Roughness=.16, Subsurface_Weight=.2, Subsurface_Radius=(1, .5, .4), Subsurface_Scale=.03)
    n.out(n('ShaderNodeMixShader', i0=n('ShaderNodeNewGeometry', 'Backfacing'), i1=out, i2=inn))
    o = grid('shell', P, m)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data)
    o.data.attributes.new('suv', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.stack([u * turns, v, 0 * u], -1).astype('f4').ravel())
    # how it lies on its own: the facet of its hull with the weight lowest above it
    from scipy.spatial import ConvexHull
    Q = P.reshape(-1, 3)
    H = ConvexHull(Q)
    w = Q[H.vertices].mean(0)
    n_, dist = H.equations[:, :3], -(H.equations[:, :3] @ w + H.equations[:, 3])
    best = min(range(len(dist)), key=lambda i: dist[i] + (1 if abs(n_[i, 2]) > .6 else 0))
    R = Vector(n_[best]).rotation_difference(Vector((0, 0, -1))).to_matrix().to_4x4()
    tip = R @ Vector((0, 0, 1))
    R = Matrix.Rotation(math.radians(214) - math.atan2(tip.y, tip.x), 4, 'Z') @ R
    low = min((R @ Vector(p)).z for p in Q)
    st['lie'] = R
    st['up'] = -low
    twin = o.copy()
    st['beach'].objects.link(twin)
    st['shell'], st['shell2'] = o, twin


HOLD = {'thumb': (18, 26, 16), 'index': (38, 40, 22), 'middle': (42, 42, 24), 'ring': (58, 58, 34), 'little': (62, 60, 36)}


def hand():
    a = st['arm'] = Arm('warm', {'knit': True, 'color': (.36, .085, .035, 1)})
    k = lambda x, y, z: (x, y, z)
    st['hold'] = a.grasp((-.30, .76, -.56), (-.42, .34, -.84), {'thumb': k(-.02, -.165, .03), 'index': k(.02, .165, .05), 'middle': k(.15, .13, .03)}, HOLD)
    print('fingertips within', round(a.miss, 3))
    st['held'] = np.empty(len(a.o.data.vertices) * 3, 'f4')
    a.o.data.vertices.foreach_get('co', st['held'])
    st['held_M'] = a.M.copy()
    st['twins'] = []
    for o in a.parts:
        q = o.copy()
        st['beach'].objects.link(q)
        st['twins'].append(q)


TAKE, OUT = 8.55, 9.95                          # fingers close on the shell; the hand is back
SET = (10.0, 10.65)


def hands(t):
    a = st['arm']
    touch, reach, put = t < WIDE and t < 2.2, REACH <= t < KEEP, KEEP <= t < END
    on = touch or reach or put
    a.show(on)
    for q in st['twins']:
        q.hide_render = not reach
    there, here = SHELL_THERE + Vector((0, 0, st['up'])), SHELL_HERE + Vector((0, 0, st['up']))
    s = there
    if touch:
        a.pose({**POINTING, 'index': (18, 24, 14)}, (6, 0))
        g = math.radians(52)
        p = C + Vector((math.cos(g), 0, math.sin(g))) * (RI + .105) + Vector((0, -.03, 0))
        n = Vector((math.cos(g), 0, math.sin(g)))
        away = 1 - smooth(-.25, .34, t) + smooth(.75, 2.0, t) * 2.6
        a.place((-.72, .42, -.55), (-.40, .10, -.90), 'index', p + n * (.30 * away) + Vector((.35, -.25, .10)) * away, .045)
    elif reach:
        k = smooth(REACH - .5, TAKE - .12, t)
        b = smooth(TAKE + .12, OUT + .5, t)
        path = Vector((.55, -2.15, .55)) * (1 - k) + Vector((-.25, -2.3, .55)) * b + Vector((0, 0, .22 * math.sin(math.pi * k)))
        s = there + (path if t > TAKE else Vector())
        pos = there + path
        self_open(a, 1 - smooth(TAKE - .22, TAKE, t))
        M = Matrix.Translation(pos) @ st['hold']
        for o, q in zip(a.parts, st['twins']):
            o.matrix_world = M
            q.matrix_world = Matrix.Translation(FAR) @ M
    elif put:
        k = 1 - ease((t - SET[0] + .35) / (SET[1] - SET[0] + .35))
        b = smooth(SET[1] + .12, END - .1, t)
        s = here + Vector((.10, -.10, .55)) * k
        self_open(a, smooth(SET[1] + .02, SET[1] + .30, t))
        M = Matrix.Translation(here + Vector((.10, -.10, .55)) * k + Vector((.95, -.75, .75)) * b) @ st['hold']
        for o in a.parts:
            o.matrix_world = M
    else:
        s = here if t >= END else there
    m = st['lie'].copy()
    m.translation = s
    st['shell'].matrix_world = m
    st['shell2'].matrix_world = Matrix.Translation(FAR) @ m
    st['shell'].hide_render = t < TAKE
    st['shell2'].hide_render = t >= KEEP


def self_open(a, k):
    """Blend from the closed grip (0) to loosened fingers (1)."""
    if k < 1e-3:
        a.o.data.vertices.foreach_set('co', st['held'])
        a.o.data.update()
        return
    if 'loose_v' not in st:
        h = {f: tuple(c) for f, c in HOLD.items()}
        # reopen from the solved grip: turn every held fingertip a little outwards
        v0 = st['held'].reshape(-1, 3).astype('f8')
        M = st['held_M'].copy()
        out = v0.copy()
        for f, deg in (('thumb', -20), ('index', -20), ('middle', -18)):
            i = FINGER[f]
            j = [a.at[f'finger{i}-{q}.R'] for q in (1, 2, 3)]
            root = (M[j[0]] @ np.r_[a.h[j[0]], 1])[:3]
            tip = a.tip(f, 0, M)
            ax = unit(tip - root)
            nail = M[j[2]][:3, :3] @ a.back(f)
            R = rot(np.cross(ax, nail), -deg)
            w = a.w[:, j].sum(1)[:, None]
            out += w * ((v0 - root) @ R.T + root - v0)
        st['loose_v'] = out
    v = st['held'].reshape(-1, 3) * (1 - k) + st['loose_v'] * k
    a.o.data.vertices.foreach_set('co', v.astype('f4').ravel())
    a.o.data.update()


# --- light -----------------------------------------------------------------------------------------------------------
def spill():
    """What the ring throws into the room: a disc of sunlight, and the soft light of its sky."""
    l = bpy.data.lights.new('beam', 'SPOT')
    l.color, l.shadow_soft_size, l.spot_blend = (1, .86, .64), .30, .06
    o = bpy.data.objects.new('beam', l)
    bpy.context.collection.objects.link(o)
    o.location = C - SUN * 40
    o.rotation_euler = SUN.to_track_quat('-Z', 'Y').to_euler()
    st['beam'] = l
    q = softbox('glow', C + Vector((0, -.13, 0)), C + Vector((0, -3, -.35)), 1.9, 1.9, 1, (.80, .92, 1.))
    q.data.shape = 'ELLIPSE'
    st['glow'] = q.data


def frame(t):
    k = opening(t)
    n = st['door'].node_tree.nodes
    n['radius'].outputs[0].default_value = -.25 + 1.62 * k
    n['ragged'].outputs[0].default_value = .50 * smooth(-.05, .7, -.25 + 1.62 * k) * (1 - k) + .03
    n['time'].outputs[0].default_value = t * 1.6
    n['edge'].outputs[0].default_value = 9. * (k < .995) * (k > .002)
    st['disc'].hide_render = k < .002
    st['line'].node_tree.nodes['glow'].outputs[0].default_value = 7 * smooth(.34, .6, t) * (1 - smooth(SHUT[1] - .1, SHUT[1] + .6, t))
    st['beam'].energy = 170000 * k ** 2 + 1e-3
    st['beam'].spot_size = 2 * math.atan(max(.35, RI * min(1, k * 1.05)) / 40)
    st['glow'].energy = 26 * k ** 2 + 1e-3
    snowfall(t)
    breeze(t)
    surf(t)
    pour(t)
    hands(t)
    L = lambda x, y, p, q: mix(x, y, (t - p) / (q - p))
    if t < WIDE:           # one touch, and somewhere else opens
        shoot(L((-.95, -5.3, 2.35), (-.55, -4.6, 2.1), 0, WIDE), L((.10, .55, 1.72), (.04, .55, 1.66), 0, WIDE), 62, 6.3, C + Vector((0, -.1, 0)))
    elif t < SAND:         # a grey desk, a bright hole
        shoot(L((1.0, -8.4, 2.75), (.45, -7.5, 2.45), WIDE, SAND), L((-.05, .4, 1.78), (-.05, .4, 1.72), WIDE, SAND), 46, 5., C)
    elif t < REACH:        # sand comes over the edge
        shoot(L((-1.45, -2.35, 1.15), (-.95, -2.45, 1.00), SAND, REACH), (.0, .42, .52), 58, 9, (0, .36, .42))
    elif t < KEEP:         # a hand goes through
        shoot(L((-1.65, -5.2, 2.35), (-1.25, -4.9, 2.2), REACH, KEEP), L((.12, .5, 1.42), (.10, .4, 1.35), REACH, KEEP), 56, 8, mix((.1, .9, 1.1), (0, 0, 1.), smooth(TAKE, OUT, t)))
    elif t < END:          # and comes back with something
        shoot(L((-1.55, -3.55, 1.45), (-1.30, -3.45, 1.30), KEEP, END), L((-.30, -.80, .34), (-.36, -.90, .26), KEEP, END), 60, 11, SHELL_HERE + Vector((0, 0, .2)))
    else:                  # winter again
        shoot(L((-1.0, -6.6, 2.9), (-.75, -5.7, 2.45), END, SECONDS), L((-.10, .2, 1.62), (-.16, .1, 1.45), END, SECONDS), 47, 5.6, mix((0, .4, 1.4), SHELL_HERE + Vector((0, 0, .15)), smooth(SHUT[1] - .4, SHUT[1] + .7, t)))


def build(spp, scale):
    s = photo_studio(spp, scale, 'snowy_forest_path.exr', 1.7, int(os.environ.get('TURN', 90)), .35, 1.2)
    s.view_settings.exposure = .15
    c = s.cycles
    c.max_bounces, c.transmission_bounces, c.glossy_bounces, c.transparent_max_bounces = int(os.environ.get('B', 7)), 5, 3, 8
    room()
    ring()
    beach()
    pouring()
    shell()
    hand()
    spill()
    softbox('window', (-2.5, 5.6, 5.4), (0, 0, .5), 5, 6, 330, (.80, .90, 1))
    softbox('low', (-3.4, -4.6, 2.0), SHELL_HERE + Vector((0, 0, .4)), 2.2, 2.2, 45, (1, .94, .88))
    softbox('fill', (3.4, -5.2, 4.6), (0, 0, .8), 3.4, 3.4, 190, (1, .93, .84))


if __name__ == '__main__':
    run(build, frame, SECONDS, 16)
