"""Shared Blender basics: lens, lights, lathe and shape helpers, frame renderer."""
import math, os, struct, sys, time
import bpy, bmesh
from mathutils import Matrix, Vector

FPS = 24
W, H = 1080, 1920


def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1.,)


def smooth(a, b, t):
    x = min(1., max(0., (t - a) / (b - a)))
    return x * x * (3 - 2 * x)


def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def mat(name, color, rough=.4, metal=0., coat=0., emit=0., glass=0., ior=1.45, sss=0.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(color)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Transmission Weight'].default_value = glass
    b.inputs['IOR'].default_value = ior
    b.inputs['Subsurface Weight'].default_value = sss
    if emit:
        b.inputs['Emission Color'].default_value = lin(color)
        b.inputs['Emission Strength'].default_value = emit
    return m


def add(name, mesh, *mats, smooth_faces=True):
    o = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(o)
    for m in mats:
        mesh.materials.append(m)
    if smooth_faces:
        mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    return o


def round_profile(pts, r, seg=6):
    """Round the corners of an (r, z) polyline; r is one radius or one per point."""
    out = []
    for i, p in enumerate(pts):
        rad = r[i] if isinstance(r, (list, tuple)) else r
        if i in (0, len(pts) - 1) or rad <= 0:
            out.append(p)
            continue
        p0, a, b = Vector(p), Vector(pts[i - 1]), Vector(pts[i + 1])
        rr = min(rad, (a - p0).length * .49, (b - p0).length * .49)
        s, e = p0 + (a - p0).normalized() * rr, p0 + (b - p0).normalized() * rr
        for k in range(seg + 1):
            t = k / seg
            out.append(tuple(s * (1 - t) ** 2 + p0 * 2 * t * (1 - t) + e * t * t))
    return out


def lathe(profile, n=96):
    """Closed solid of revolution. The profile starts and ends on the axis (r = 0)."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z)) for k in range(n)])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            f = [a[0], b[j], b[k]] if len(a) == 1 else [a[k], a[j], b[0]] if len(b) == 1 else [a[k], a[j], b[j], b[k]]
            bm.faces.new(f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('lathe')
    bm.to_mesh(me)
    bm.free()
    return me


def tube(pts, rad, n=16):
    """Capped tube along points in the XZ plane, as a bmesh."""
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        t = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        u = Vector((0, 1, 0))
        v = t.cross(u)
        rings.append([bm.verts.new(Vector(p) + rad * (1.35 * u * math.cos(2 * math.pi * k / n) + v * math.sin(2 * math.pi * k / n))) for k in range(n)])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]])
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def area(name, loc, tgt, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA')
    l.energy, l.size, l.color = power, size, col
    o = bpy.data.objects.new(name, l)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def studio(backdrop, spp=8, scale=100):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, H, scale
    s.render.fps = FPS
    s.render.use_persistent_data = True
    s.render.image_settings.file_format = 'PNG'
    c = s.cycles
    c.samples, c.use_denoising, c.use_adaptive_sampling, c.max_bounces = spp, True, True, 6
    c.adaptive_threshold = .03
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 4
    s.view_settings.view_transform = 'Standard'   # keeps the backdrop colour true to the brand palette
    w = bpy.data.worlds.new('w')
    s.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    bg.inputs[0].default_value = (1, 1, 1, 1)
    bg.inputs[1].default_value = .35
    # floor sweeping up into a wall
    prof = [(-14, 0), (5, 0)] + [(5 + 4 * math.sin(a), 4 - 4 * math.cos(a)) for a in [math.pi / 2 * k / 24 for k in range(1, 25)]] + [(9, 26)]
    bm = bmesh.new()
    L = [bm.verts.new((-24, y, z)) for y, z in prof]
    R = [bm.verts.new((24, y, z)) for y, z in prof]
    for i in range(len(prof) - 1):
        bm.faces.new([L[i], R[i], R[i + 1], L[i + 1]])
    me = bpy.data.meshes.new('cyc')
    bm.to_mesh(me)
    bm.free()
    add('cyc', me, mat('backdrop', backdrop, rough=.85))
    area('key', (-3.5, -3.5, 6), (0, 0, .8), 2.2, 330, (1, .96, .9))
    area('fill', (5, -4, 3), (0, 0, .8), 4, 110, (.9, .95, 1))
    area('rim', (2.5, 4.2, 5), (0, 0, 1), 2, 180)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    bpy.context.collection.objects.link(cam)
    s.camera = cam
    return s


def aim(loc, tgt, lens=50, fstop=0):
    c = bpy.context.scene.camera
    c.location = loc
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    c.data.lens = lens
    c.data.sensor_fit, c.data.sensor_height = 'VERTICAL', 36
    c.data.dof.use_dof = fstop > 0
    if fstop:
        c.data.dof.aperture_fstop = fstop
        c.data.dof.focus_distance = (Vector(tgt) - Vector(loc)).length


def run(build, frame, seconds, spp=8):
    """argv: <out dir> [--only f,f,..] [--scale pct] [--spp n]. Skips finished frames, so a stopped render resumes.
    Films are rendered at full size (BRAND.md); a smaller --scale is for drafts in a folder of their own."""
    a = sys.argv[1:]
    out = a[0]
    opt = {a[i][2:]: a[i + 1] for i in range(1, len(a) - 1, 2)}
    os.makedirs(out, exist_ok=True)
    scale = int(opt.get('scale', 100))
    size = (W * scale // 100, H * scale // 100)
    if 'only' not in opt:
        for name in sorted(os.listdir(out)):
            if name[0].isdigit() and name.endswith('.png'):
                with open(os.path.join(out, name), 'rb') as f:
                    got = struct.unpack('>II', f.read(24)[16:])
                if got != size:
                    sys.exit(f'{out} holds frames of {got[0]}x{got[1]}, not {size[0]}x{size[1]}. Move or delete them first.')
    build(int(opt.get('spp', spp)), scale)
    n = round(seconds * FPS)
    for f in ([int(x) for x in opt['only'].split(',')] if 'only' in opt else range(n)):
        p = os.path.join(out, f'{f:05d}.png')
        if os.path.exists(p) and 'only' not in opt:
            continue
        t0 = time.time()
        frame(f / FPS)
        tmp = os.path.join(out, f'tmp_{f:05d}.png')
        bpy.context.scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        os.replace(tmp, p)   # a frame only counts once it is complete
        print(f'FRAME {f + 1}/{n} {time.time() - t0:.1f}s', flush=True)
