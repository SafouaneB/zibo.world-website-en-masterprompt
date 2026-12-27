"""python render.py <out dir> <job> [job...]   jobs: skins items faces fly hero heromobile earth"""
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0])
import bpy, numpy as np
O, TEX, jobs = sys.argv[1] + '/', sys.argv[2], sys.argv[3:]
bpy.ops.wm.read_factory_settings(use_empty=True)
from zibo_model import *; from scene import *
import os; ALL = SKINS; SKINS = tuple(k for k in SKINS if k in os.environ.get('ONLY', ','.join(SKINS)).split(','))
def reset(): pose(); PIV['root'].rotation_euler = (0, 0, 0); PIV['root'].location = (0, 0, 0)
def ship(cx=1.9):
    P = lambda n, c, **k: mat('ship_' + n, c, **k); PIV['ship'] = PIV['root']; wall = P('wall', '#1a2b44', rough=.5, metal=.3, bump=.05); trim = P('trim', '#c1a17d', rough=.45, metal=.2); dk = P('dk', '#0d1829', rough=.35, metal=.4); glow = P('gl', '#ff8a2a', emit=5.); scr = P('scr', '#a3cd94', emit=1.6); scr2 = P('scr2', '#4fc3e8', emit=1.3); wh = P('wh', '#e8edf2', rough=.35)
    # wall with one wide porthole; the hole stays transparent so the site's own Earth shows through
    hole = lambda P_, g: (np.linalg.norm(np.maximum(np.abs(P_[:, [0, 2]] - V(cx, 1.62)) - V(1.55, .42), 0), axis=1) - .72 - g)
    w = lambda P_: smax(np.maximum(np.abs(P_[:, 1] - 1.9) - .16, -9), -hole(P_, 0), .06)
    lo, hi = (-5.6, 1.6, -1.2), (6.2, 2.2, 4.2); o = sdf('ship_wall', w, lo, hi, wall, 'root', .04)
    q = [(cx + sx * 1.55 + .75 * math.cos(a), 1.72, 1.62 + sz * .42 + .75 * math.sin(a)) for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in np.radians(np.linspace(a0, a0 + 90, 14))]
    tb('ship_frame', q, .085, trim, 'root', 16, True); tb('ship_frame2', [(cx + (x - cx) * 1.075, 1.70, 1.62 + (z - 1.62) * 1.13) for x, y, z in q], .020, glow, 'root', 8, True)
    for x, z in [(x, z) for x, y, z in q[::4]]: ball('ship_bolt', (x, 1.63, z), .022, dk, 'root', nu=12, nv=8)
    for x in (-3.4, cx - 2.75): tb('ship_rib', [(x, 1.68, -1.1), (x, 1.62, 1.5), (x * .97, 1.4, 4.1)], .13, dk, 'root', 14)
    for k in range(5): tb('ship_pipe', [(-5.4, 1.62, 3.05 + k * .16), (6.0, 1.62, 3.05 + k * .16)], .045, trim if k == 2 else dk, 'root', 10)
    # specimen desk
    sdf('ship_desk', lambda P_: smin(rbox(P_, (0, .95, .30), (4.9, .62, .10), .07), rbox(P_, (0, 1.1, -.30), (4.8, .4, .6), .06), .08), (-5.1, .2, -1.0), (5.1, 1.7, .5), P('desk', '#1d3b57', rough=.35, metal=.1, coat=.3), 'root', .035); tb('ship_dgl', [(-4.8, .325, .30), (4.8, .325, .30)], .018, glow, 'root', 8)
    return P
def props(P):
    red = P('red', '#d5392c', rough=.3, coat=.6); st = mat('steel', '#c3c9d2', .25, 1.); ink = P('ink', '#1a1d25'); wh = P('wh', '#e8edf2'); tag = P('tag', '#f0c987', rough=.8); blue = P('bottle', '#8fd3f2', rough=.08, alpha=.45, coat=.8); z = .40
    c = np.array((-1.05, .72, z + .20)); disc('p_clk', c, (.1, -1, .05), .165, .06, red, 'root'); n = np.array((.1, -1, .05)); n = n / np.linalg.norm(n); disc('p_clf', c + n * .062, n, .135, .006, wh, 'root'); tb('p_h1', [c + n * .075, c + n * .075 + V(-.05, 0, .055)], .009, ink, 'root', 8); tb('p_h2', [c + n * .075, c + n * .075 + V(.015, 0, .10)], .007, ink, 'root', 8)
    for q in (-1, 1): ball('p_bell', c + V(q * .10, 0, .175), (.066, .066, .05), st, 'root', rot(0, q * 28)); tb('p_leg', [c + V(q * .10, 0, -.12), c + V(q * .14, 0, -.195)], .014, st, 'root', 8)
    b = (-1.52, .85, z); cone('p_bo', b, (b[0], b[1], z + .34), .085, .085, blue, 'root'); cone('p_bo2', (b[0], b[1], z + .34), (b[0], b[1], z + .43), .085, .032, blue, 'root'); cone('p_bc', (b[0], b[1], z + .43), (b[0], b[1], z + .475), .036, .036, red, 'root', 20); tb('p_bl', ring((b[0], b[1], z + .20), .088, (0, 0, 1)), .010, wh, 'root', 8, True)
    for x in (-2.18, -1.86): 
        for dx, r in ((-.03, .105), (.03, .105)): disc('p_dw', (x + dx, .70, z + .105), (1, 0, 0), r, .024, ink, 'root')
    tb('p_db', [(-2.18, .70, z + .105), (-1.86, .70, z + .105)], .022, st, 'root', 10)
    for x, y in ((-1.05, .50), (-1.52, .60), (-2.02, .48)): sdf('p_tag', lambda P_: rbox(P_, (x, y, z + .035), (.10, .010, .045), .006, rot(-18)), (x - .14, y - .06, z - .03), (x + .14, y + .06, z + .10), tag, 'root', .008); tb('p_tl', [(x - .06, y - .022, z + .045), (x + .06, y - .022, z + .045)], .004, ink, 'root', 6); tb('p_tl', [(x - .06, y - .016, z + .025), (x + .02, y - .016, z + .025)], .004, ink, 'root', 6)
def herolight(): world((.03, .06, .13), .7); area('key', (-1.6, -3.4, 2.9), (.6, 0, 1.4), 1.4, 210, (1, .88, .74)); area('earth', (-.6, 3.0, 1.0), (.4, 0, 1.4), 2.6, 420, (.45, .75, 1)); area('or', (3.2, -.4, .5), (.8, 0, 1.2), .8, 60, (1, .5, .2)); area('wall', (-2.8, -1.0, 3.4), (-2.4, 1.8, 1.4), 1.5, 70, (.35, .6, 1)); area('desk', (-1.2, -1.6, 2.6), (-1.6, .8, .4), 1.2, 60, (.8, .95, 1))
if 'earth' in jobs:
    s = setup(1800, 1800, 48); bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=1); e = bpy.context.object; bpy.ops.object.shade_smooth(); e.rotation_euler = (math.radians(24), 0, math.radians(-105))
    m = bpy.data.materials.new('earth'); m.use_nodes = True; n = m.node_tree; b = n.nodes['Principled BSDF']; t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX + '/earth.png'); c = n.nodes.new('ShaderNodeTexImage'); c.image = bpy.data.images.load(TEX + '/clouds.png'); c.image.colorspace_settings.name = 'Non-Color'
    x = n.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs['B'].default_value = (.93, .96, 1, 1); n.links.new(c.outputs[0], x.inputs['Factor']); n.links.new(t.outputs[0], x.inputs['A'])
    lw = n.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .28; y = n.nodes.new('ShaderNodeMix'); y.data_type = 'RGBA'; y.inputs['B'].default_value = (.25, .62, 1, 1); n.links.new(lw.outputs['Facing'], y.inputs['Factor']); n.links.new(x.outputs['Result'], y.inputs['A']); n.links.new(y.outputs['Result'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .55; e.data.materials.append(m)
    world((.05, .1, .2), .25); l = bpy.data.lights.new('sun', 'SUN'); l.energy = 5.6; l.angle = .02; o = bpy.data.objects.new('sun', l); bpy.context.collection.objects.link(o); o.rotation_euler = (math.radians(38), math.radians(-34), 0); cam((0, -8, 0), (0, 0, 0), 130); s.view_settings.look = 'AgX - Punchy'; render(O + 'earth.png'); bpy.data.objects.remove(e); bpy.data.objects.remove(o)
if set(jobs) - {'earth'}: build()
if 'skins' in jobs:
    setup(760, 1100, 40); studio()
    M_ = dict(classic='classic', streetwear='classic', scientist='classic', space='classic', shadow='classic', golden='classic')
    for i, k in [(ALL.index(k), k) for k in SKINS]:
        reset(); show(k); pose(head=(0, 4, (6, -8, 8, -6, -10, 5)[i]), lid=[(42, 34), (30, 26), (62, 60), (55, 52), (18, 16), (32, 22)][i], brow=[((0, 0), (1.5, 0)), ((0, 0), (0, 0)), ((2, 0), (2, 0)), ((1, 0), (1, 0)), ((-1.5, 6), (-1.5, 6)), ((0, 0), (2.5, 0))][i]); PIV['root'].rotation_euler[2] = math.radians((-12, 14, -14, 12, 16, -10)[i])
        if k == 'golden': world((.35, .33, .3), .8)
        cam((0, -6.2, 1.25), (0, 0, 1.12), 92); render(O + f'skin-{k}.png'); world((.05, .09, .16), .8)
if 'items' in jobs:
    setup(420, 420, 32); studio()
    for h in ('beanie', 'explorer', 'party', 'crown'): reset(); show(hat=h); cam((-.9, -4, 2.0), (0, 0, 1.76), 105); render(O + f'item-hat-{h}.png')
    for h in ('shades', 'headphones'): reset(); show(acc=h); cam((-.9, -4, 1.7), (0, 0, 1.63), 105); render(O + f'item-acc-{h}.png')
    reset(); show(acc='medal'); cam((.4, -4, 1.1), (.03, 0, .97), 150); render(O + 'item-acc-medal.png')
    for h in ('classic', 'retro', 'banana', 'gold'): reset(); show(mic=h); cam((-.5, -4, 1.2), (-.13, -.3, 1.0), 170); render(O + f'item-mic-{h}.png')
if 'faces' in jobs:
    setup(560, 560, 36); studio()
    F = dict(neutral=dict(), suspicious=dict(lid=(14, 8), brow=((-1.5, 8), (2.5, -4)), head=(0, 6, -10), gaze=(12, 0)), shocked=dict(lid=(88, 88), brow=((4.5, -6), (4.5, -6))), fascinated=dict(lid=(66, 66), brow=((2.5, -4), (2.5, -4)), head=(-6, -5, 8)), concerned=dict(lid=(52, 48), brow=((1, -14), (1, -14)), head=(4, 6, 6)), done=dict(lid=(4, 4), brow=((-1, 0), (-1, 0)), head=(5, -4, 0)))
    for k, a in F.items(): reset(); show(mouth=dict(shocked='open', fascinated='smile', concerned='flat', done='flat', suspicious='flat').get(k, 'smirk')); pose(**a); cam((-.35, -4.4, 1.62), (0, 0, 1.62), 100); render(O + f'face-{k}.png')
FLY = dict(head=(-14, 0, -18), lid=(60, 58), body=(6, 0, 0), arms=((-16, 0, -8), (62, 0, 14)), legs=((38, 0, 0), (62, 0, 0)))
if 'fly' in jobs:
    setup(1000, 1000, 40); studio()
    for k in SKINS:
        reset(); show(k, jet=True, mouth='open'); pose(**FLY); PIV['root'].rotation_euler = (math.radians(14), math.radians(16), math.radians(52)); cam((0, -7, 1.15), (.08, 0, 1.18), 98 if k != 'x' else 1); bpy.context.scene.render.resolution_percentage = 100 if k == 'classic' else 45; render(O + f'fly-{k}.png')
    bpy.context.scene.render.resolution_percentage = 100
if 'hero' in jobs or 'heromobile' in jobs:
    mob = 'heromobile' in jobs; P = ship(.95 if mob else 1.9); before = set(bpy.data.objects); props(P)
    for o in set(bpy.data.objects) - before: o.location.x += .75 if mob else 1.16
    herolight(); reset(); show(); PIV['root'].location = (0, 0, 0)
    H = bpy.data.objects.new('hero', None); bpy.context.collection.objects.link(H)
    for o in list(PIV['root'].children):
        if o.name.startswith('P_'): o.parent = H
    H.location = (.95 if mob else 1.10, -.75, -.02); H.rotation_euler[2] = math.radians(-16); pose(head=(3, 5, 4), lid=(34, 26), brow=((0, 0), (3, -3)), arms=((0, 0, 0), (-4, 6, 0)))
    if 'hero' in jobs: setup(2200, 1240, 72); cam((-.15, -5.3, 1.66), (-.15, 0, 1.40), 40); render(O + 'hero.png')
    if 'heromobile' in jobs: setup(1080, 1240, 64); cam((.62, -5.2, 1.60), (.62, 0, 1.42), 54); render(O + 'hero-mobile.png')
