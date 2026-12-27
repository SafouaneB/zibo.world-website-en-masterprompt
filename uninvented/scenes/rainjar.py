"""No. 002 RAIN JAR: a jar of weather. Turn the lid: drizzle, storm, snow."""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio import *

SECONDS = 13.0
STORM, SNOW, CALM = 3.6, 7.2, 11.2         # lid turns (s); mirrored in concepts/rainjar.json
FLASHES = (4.35, 5.25, 5.42, 6.5)
CZ, TOP, WATER = 1.42, 1.22, .36           # cloud centre, where drops start, water level
R = .56
drops, flakes, rings, st = [], [], [], {}


def build(spp, scale):
    s = studio('#F0A62B', spp, scale)
    s.cycles.max_bounces = 16
    s.cycles.transmission_bounces = 16
    s.cycles.transparent_max_bounces = 8
    glass = mat('glass', '#FFFFFF', 0., glass=1., ior=1.18)   # low IOR: clear view inside, still a bright rim
    b = glass.node_tree.nodes['Principled BSDF']
    # let light through the jar, otherwise the inside renders dark without caustics
    n = glass.node_tree
    lp, tr, mx = n.nodes.new('ShaderNodeLightPath'), n.nodes.new('ShaderNodeBsdfTransparent'), n.nodes.new('ShaderNodeMixShader')
    n.links.new(lp.outputs['Is Shadow Ray'], mx.inputs[0])
    n.links.new(b.outputs[0], mx.inputs[1])
    n.links.new(tr.outputs[0], mx.inputs[2])
    n.links.new(mx.outputs[0], n.nodes['Material Output'].inputs[0])
    jar = round_profile([(0, 0), (.78, 0), (.78, 1.86), (.60, 2.02), (.60, 2.14), (.55, 2.14), (.55, 1.99), (.72, 1.82), (.72, .07), (0, .07)], [0, .14, .22, .05, .02, .02, .05, .2, .1, 0], 8)
    add('jar', lathe(jar), glass)
    st['water'] = add('water', lathe(round_profile([(0, .075), (.712, .075), (.712, WATER), (0, WATER)], [0, .09, .01, 0])), mat('water', '#2F7DE0', .08, coat=.6))
    # a small island with one tree and one house
    isl = add('island', lathe([(0, .2), (.40, .3), (.34, .40), (.2, .455), (0, .475)], 48), mat('grass', '#3FA34D', .9))
    isl.location = (.06, .05, 0)
    add('trunk', lathe([(0, .4), (.022, .4), (.016, .62), (0, .62)], 16), mat('trunk', '#7A4B2A', .8)).location = (.2, .06, 0)
    for z, r in ((.52, .13), (.60, .105), (.68, .075)):
        add('leaf', lathe([(0, z), (r, z), (0, z + .15)], 24), mat('leaf', '#1E6B3A', .8), smooth_faces=False).location = (.2, .06, 0)
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((-.09, -.07, .43), (.09, -.07, .43), (.09, .07, .43), (-.09, .07, .43), (-.09, -.07, .57), (.09, -.07, .57), (.09, .07, .57), (-.09, .07, .57))]
    for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([v[i] for i in f])
    me = bpy.data.meshes.new('house')
    bm.to_mesh(me)
    house = add('house', me, mat('wall', '#FFF6E8', .7), smooth_faces=False)
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((-.115, -.095, .555), (.115, -.095, .555), (.115, .095, .555), (-.115, .095, .555), (-.115, 0, .68), (.115, 0, .68))]
    for f in ((0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)):
        bm.faces.new([v[i] for i in f])
    me = bpy.data.meshes.new('roof')
    bm.to_mesh(me)
    roof = add('roof', me, mat('roof', '#E4412F', .6), smooth_faces=False)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    win = bpy.context.object
    win.scale = (.05, .01, .055)
    win.data.materials.append(mat('window', '#FFC24A', emit=2.5))
    for o, dy in ((house, 0), (roof, 0), (win, 0)):
        o.rotation_euler[2] = math.radians(-14)
        o.location = (-.10, -.04, 0)
    win.location = (-.117, -.108, .505)
    # cloud: overlapping puffs fused with a remesh
    rnd = random.Random(4)
    bm = bmesh.new()
    puffs = [(0, 0, .02, .25), (-.24, .02, -.03, .19), (.25, -.02, -.02, .20), (-.1, -.13, .10, .17), (.12, .1, .13, .18), (.08, -.16, -.02, .17), (-.36, 0, -.07, .12), (.38, .03, -.07, .12), (-.12, .15, 0, .18)]
    for x, y, z, r in puffs:
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=r, matrix=Matrix.Translation((x, y, z)))
    me = bpy.data.meshes.new('cloud')
    bm.to_mesh(me)
    cm = mat('cloud', '#FFFFFF', 1., emit=.12)
    c = add('cloud', me, cm)
    m = c.modifiers.new('r', 'REMESH')
    m.mode, m.voxel_size, m.use_smooth_shade = 'VOXEL', .018, True
    m = c.modifiers.new('s', 'SMOOTH')
    m.iterations, m.factor = 7, .6
    st.update(cloud=c, cm=cm.node_tree.nodes['Principled BSDF'])
    l = bpy.data.lights.new('bolt', 'POINT')
    l.color, l.shadow_soft_size, l.energy = (.75, .85, 1), .12, 0
    lo = bpy.data.objects.new('bolt', l)
    bpy.context.collection.objects.link(lo)
    lo.location = (.05, -.32, 1.12)
    lo.visible_camera = lo.visible_transmission = lo.visible_glossy = False
    st['bolt'] = l
    bm = bmesh.new()   # zig-zag bolt, visible only while flashing
    z = [(0, 0), (-.09, -.2), (-.01, -.19), (-.1, -.44), (.09, -.13), (.01, -.14), (.09, 0)]
    A, B = [bm.verts.new((x, -.012, y)) for x, y in z], [bm.verts.new((x, .012, y)) for x, y in z]
    bm.faces.new(A)
    bm.faces.new(B[::-1])
    for i in range(len(z)):
        j = (i + 1) % len(z)
        bm.faces.new([A[i], B[i], B[j], A[j]])
    me = bpy.data.meshes.new('zig')
    bm.to_mesh(me)
    st['zig'] = add('zig', me, mat('zig', '#FFE23D', emit=5), smooth_faces=False)
    st['zig'].location = (.12, -.22, 1.32)
    # lid: knurled dial
    lid = lathe(round_profile([(0, 2.06), (.66, 2.06), (.66, 2.34), (0, 2.36)], [0, .02, .06, 0]), 144)
    for v in lid.vertices:
        r = math.hypot(v.co.x, v.co.y)
        if r > .6 and 2.09 < v.co.z < 2.30:
            k = 1 + .022 * math.cos(36 * math.atan2(v.co.y, v.co.x))
            v.co.x *= k
            v.co.y *= k
    st['lid'] = add('lid', lid, mat('lid', '#E4412F', .3, coat=.5))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.50, 2.335))
    mark = bpy.context.object
    mark.scale = (.045, .14, .05)
    mark.data.materials.append(mat('mark', '#FFF6E8', .4))
    mark.parent = st['lid']
    dm, fm, rm = mat('drop', '#1F6FE0', .1, coat=.5), mat('flake', '#FFFFFF', .7, emit=.25), mat('ring', '#CFE6FF', .3)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=1)
    unit = bpy.data.meshes.new('unit')
    bm.to_mesh(unit)
    for k in range(110):
        r, a = R * math.sqrt(rnd.random()) * .92, rnd.uniform(0, 6.283)
        o = add('drop', unit.copy(), dm)
        drops.append((o, r * math.cos(a), r * math.sin(a) * .8, rnd.random(), k / 110))
    for k in range(130):
        r, a = R * math.sqrt(rnd.random()), rnd.uniform(0, 6.283)
        o = add('flake', unit.copy(), fm)
        flakes.append((o, r * math.cos(a), r * math.sin(a) * .8, rnd.random(), rnd.uniform(.009, .017)))
    for k in range(16):
        bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=.05, major_segments=40, minor_segments=6)
        o = bpy.context.object
        o.data.materials.append(rm)
        r, a = rnd.uniform(.5, .64), rnd.uniform(3.4, 6.0)
        rings.append((o, r * math.cos(a), r * math.sin(a), rnd.random()))
    st['snowcap'] = add('snowcap', lathe([(0, .3), (.41, .3), (.35, .405), (.205, .462), (0, .482)], 48), mat('snow', '#FFFFFF', .8))
    st['snowcap'].location = (.06, .05, 0)


def frame(t):
    storm = smooth(STORM, STORM + .6, t) * (1 - smooth(SNOW - .1, SNOW + .4, t))
    snow = smooth(SNOW + .2, SNOW + .9, t) * (1 - smooth(CALM, CALM + .9, t))
    rain = 1 - smooth(SNOW - .1, SNOW + .3, t) + smooth(CALM + .3, CALM + 1.1, t)
    amount = rain * (.32 + .68 * storm)
    # drop phase must return to its start for a clean loop: whole cycles overall
    speed = 14 * t / SECONDS + 11 * (smooth(STORM, SNOW, t))
    for o, x, y, ph, rank in drops:
        u = (ph + speed) % 1
        on = rank < amount and x * x + y * y < .98 * R * R
        o.hide_render = not on
        o.location = (x, y, TOP + .1 - u * (TOP + .1 - WATER))
        o.scale = (.0085, .0085, .034 + .03 * storm)
    for i, (o, x, y, ph, r) in enumerate(flakes):
        u = (ph + t * .42) % 1
        o.hide_render = i / len(flakes) >= snow
        o.location = (x + .04 * math.sin(6.28 * (u + ph)), y + .03 * math.cos(6.28 * (u * 1.5 + ph)), TOP + .1 - u * (TOP + .1 - WATER))
        o.scale = (r, r, r)
    for o, x, y, ph in rings:
        u = (ph + 14 * t / SECONDS + 5 * smooth(STORM, SNOW, t)) % 1
        o.hide_render = rain < .5
        k = .015 + .055 * u
        o.location = (x, y, WATER + .002)
        o.scale = (k, k, k * (1 - u))
    cap = smooth(SNOW + .4, SNOW + 1.7, t) * (1 - smooth(CALM, CALM + 1.4, t))
    st['snowcap'].hide_render = cap < .02
    st['snowcap'].location.z = -.05 * (1 - cap)
    f = max((math.exp(-(t - x) * 11) if t >= x else 0) for x in FLASHES)
    st['bolt'].energy = 46 * f
    st['zig'].hide_render = f < .3
    g = 1 - .72 * storm
    st['cm'].inputs['Base Color'].default_value = (g, g, min(1, g * 1.12), 1)
    st['cm'].inputs['Emission Strength'].default_value = .12 * (1 - storm) + 1.1 * f
    cy = 2 * math.pi * t / SECONDS
    st['cloud'].location = (.03 * math.sin(2 * cy), 0, CZ + .022 * math.sin(3 * cy))
    st['cloud'].scale = (1 + .05 * storm,) * 3
    turn = smooth(STORM - .55, STORM, t) + smooth(SNOW - .55, SNOW, t) + smooth(CALM - .55, CALM, t)
    st['lid'].rotation_euler[2] = math.radians(-120 * turn)
    # camera: slow orbit; leans to the lid on each turn, moves in on the snow, pulls back for the title.
    # The jar stays below the top third whenever there is type on screen.
    lid = max(smooth(c - 1.0, c - .45, t) * (1 - smooth(c + .1, c + .8, t)) for c in (STORM, SNOW))
    inn = smooth(SNOW + .3, SNOW + 1.3, t) * (1 - smooth(SNOW + 1.7, SNOW + 2.6, t))
    a = .20 * math.sin(cy)
    d = 8.0 - 1.2 * lid - 3.0 * inn
    aim((d * math.sin(a), -d * math.cos(a), 1.9 + 1.2 * lid - .15 * inn), (0, 0, 1.57 + .33 * lid - .57 * inn), 70)


if __name__ == '__main__':
    run(build, frame, SECONDS)
