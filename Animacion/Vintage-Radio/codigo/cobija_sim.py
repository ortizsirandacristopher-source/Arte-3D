# Simula la cobija (escena 4b, cuadros 416-480) y la caida sobre el brazo del sillon. Escribe cache_cobija.npz.
# blender -b --factory-startup -P cobija_sim.py
import bpy, bmesh, sys, os, math, time
import numpy as np
from mathutils import Vector, Matrix
DIR = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, DIR)
import cuerpo_v4 as B, animar_v4 as AN, escenas_v4 as G, sillon_v4, sala_v4
[bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; sc = bpy.context.scene; col = sc.collection; PRE = 60; F0, F1 = 416, 480; NC = PRE + F1 - F0 + 1
with bpy.data.libraries.load(os.path.join(DIR, 'mono_v4.blend')) as (a, b): b.objects = ['mono_rig']
arm = b.objects[0]; col.objects.link(arm); A = AN.Actor(arm); esc = [e for e in G.escenas() if e.a == F0][0]; can = esc.hornea(); OR = np.array(sala_v4.SILLON, float)
def malla(n, V, F): me = bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in V], [], F); o = bpy.data.objects.new(n, me); col.objects.link(o); return o
def choque(o, gr=.006, fr=12): m = o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = gr; o.collision.thickness_inner = .03; o.collision.cloth_friction = fr; o.collision.damping = .5; o.collision.use_culling = False; return o
# sillon simplificado
raiz, P = sillon_v4.build_sillon(col); bpy.context.view_layer.update(); keep = []
for o in P:
    if o.name in ('sillon_estructura', 'sillon_cojin', 'sillon_respaldo'):
        if o.data.shape_keys: o.data.shape_keys.key_blocks['hundido'].value = 1
        m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, 7000 / len(o.data.polygons)); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); q = bpy.data.objects.new('ch_' + o.name, me); keep.append(q)
[bpy.data.objects.remove(o) for o in P]
for q in keep: col.objects.link(q); choque(q)
piso = malla('piso', [(-3, -3, .014), (3, -3, .014), (3, 3, .014), (-3, 3, .014)], [(0, 1, 2, 3)]); choque(piso)
# capsulas del mono (radio con ropa), en reposo, unidas a su hueso
def capsula(a, b, ra, rb, n=16):
    a, b = np.array(a, float), np.array(b, float); d = AN.nz(b - a); u = AN.nz(np.cross(d, (.31, .77, .55))); w = np.cross(d, u); V = []; an = [(a, ra, t) for t in np.linspace(-math.pi / 2, 0, 5)] + [(b, rb, t) for t in np.linspace(0, math.pi / 2, 5)]
    for c, r, t in an: V += [c + d * math.sin(t) * r + (u * math.cos(g) + w * math.sin(g)) * max(math.cos(t), .02) * r for g in np.linspace(0, 2 * math.pi, n + 1)[:-1]]
    return V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(an) - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range((len(an) - 1) * n, len(an) * n))]
S = lambda p, s: np.array(p) * (s, 1, 1); CP = []
for l, s in (('.L', 1), ('.R', -1)): CP += [('muslo' + l, *capsula(S(B.CAD, s), S(B.ROD, s), .098, .090)), ('pierna' + l, *capsula(S(B.ROD, s), S(B.TOB, s) + (0, 0, .03), .090, .070)), ('pie' + l, *capsula(S(B.TOB, s) + (0, .01, -.03), S(B.TOB, s) + (0, -.075, -.035), .046, .042)), ('brazo' + l, *capsula(S(B.HOM, s), S(B.COD, s), .068, .054)), ('antebrazo' + l, *capsula(S(B.COD, s), S(B.MUN, s), .049, .040))]
CP += [('cadera', *capsula((-.045, .0, .440), (.045, .0, .440), .135, .135)), ('espalda', *capsula((0, -.020, .555), (0, -.012, .60), .160, .148)), ('pecho', *capsula((-.05, .0, .690), (.05, .0, .690), .120, .120))]
CO = [(h, np.array(V), choque(malla('cap_' + h, V, F), .006, 8)) for h, V, F in CP]
# tela
W_, L_, DX = .86, .74, .0175; nx, ny = int(W_ / DX) + 1, int(L_ / DX) + 1; gx, gy = np.linspace(-W_ / 2, W_ / 2, nx), np.linspace(0, L_, ny); idx = lambda i, j: j * nx + i
pose0 = A.pose({n: v[0] for n, v in can.items()}, F0); T0 = A.t.copy()
def puno(l, sg): return A.p['mano' + l] + A.D['mano' + l] @ ((B.D * .078 + B.N * .030) * (sg, 1, 1))
h0 = {l: puno(l, s) for l, s in (('.L', 1), ('.R', -1))}; ym, zm = (h0['.L'] + h0['.R'])[1:] / 2
V = np.array([(T0[0] + x, ym - y, zm + .012 + .004 * math.sin(x * 40)) for y in gy for x in gx]); F = [(idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)) for j in range(ny - 1) for i in range(nx - 1)]
tela = malla('tela', V, F); g = tela.vertex_groups.new(name='pin'); emp = {}
for l, s in (('.L', 1), ('.R', -1)):
    d = np.hypot(V[:, 0] - h0[l][0], (V[:, 1] - ym) * 1.0); sel = np.nonzero(d < .024)[0].tolist(); g.add(sel, 1, 'ADD'); gh = tela.vertex_groups.new(name='h' + l); gh.add(sel, 1, 'ADD'); e = bpy.data.objects.new('emp' + l, None); col.objects.link(e); e.location = h0[l]; emp[l] = e; bpy.context.view_layer.update(); m = tela.modifiers.new('h' + l, 'HOOK'); m.object = e; m.vertex_group = 'h' + l; m.matrix_inverse = e.matrix_world.inverted()
m = tela.modifiers.new('cloth', 'CLOTH'); c = m.settings; c.quality = 10; c.mass = .22; c.tension_stiffness = c.compression_stiffness = 14; c.shear_stiffness = 6; c.bending_stiffness = 2.6; c.tension_damping = c.compression_damping = 8; c.bending_damping = .8; c.air_damping = 1.6; c.vertex_group_mass = 'pin'; c.pin_stiffness = 6; k = m.collision_settings; k.collision_quality = 5; k.distance_min = .008; k.use_self_collision = True; k.self_distance_min = .008; k.self_friction = 6; m.point_cache.frame_start = 1; m.point_cache.frame_end = NC
# claves de los choques y manos
R0 = {h: A.H[h] for h, _, _ in CO}
for t in range(1, NC + 1):
    i = max(0, t - 1 - PRE); A.pose({n: v[i] for n, v in can.items()}, F0 + i)
    if t <= PRE and t > 1 and t < PRE: continue
    for h, _, o in CO: M = Matrix.Translation(A.p[h]) @ Matrix(A.D[h]).to_4x4() @ Matrix.Translation(-Vector(R0[h])); o.rotation_mode = 'QUATERNION'; l, q, _ = M.decompose(); o.location = l; o.rotation_quaternion = q; o.keyframe_insert('location', frame=t); o.keyframe_insert('rotation_quaternion', frame=t)
    for l, s in (('.L', 1), ('.R', -1)): emp[l].location = puno(l, s); emp[l].keyframe_insert('location', frame=t)
raiz_off = Vector(OR)
for q in keep: q.location = raiz_off
sc.frame_start, sc.frame_end = 1, NC; t0 = time.time(); out = []
for t in range(1, NC + 1):
    sc.frame_set(t); e = tela.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); q = np.empty(len(V) * 3, np.float32); e.vertices.foreach_get('co', q)
    if t > PRE: out.append(q.reshape(-1, 3).copy())
print('DATO cobija seg %.0f' % (time.time() - t0), 'verts', len(V), 'rango z', out[0][:, 2].min().round(3), out[-1][:, 2].max().round(3), 'NaN' if np.isnan(out[-1]).any() else 'ok')
# caida estatica sobre el brazo derecho del sillon
[bpy.data.objects.remove(o) for _, _, o in CO]; bpy.data.objects.remove(tela); W2, L2, n2 = .40, .74, .0165; ax, ay = int(W2 / n2) + 1, int(L2 / n2) + 1; V2 = np.array([(OR[0] - .345 + x, OR[1] - .06 + y + .02 * math.sin(x * 9), .60 + .003 * math.sin(y * 60)) for y in np.linspace(-W2 / 2, W2 / 2, ax) for x in np.linspace(-L2 * .54, L2 * .46, ay)]); F2 = [(j * ay + i, j * ay + i + 1, (j + 1) * ay + i + 1, (j + 1) * ay + i) for j in range(ax - 1) for i in range(ay - 1)]
t2 = malla('tela2', V2, F2); m = t2.modifiers.new('cloth', 'CLOTH'); c = m.settings; c.quality = 8; c.mass = .22; c.tension_stiffness = c.compression_stiffness = 14; c.shear_stiffness = 6; c.bending_stiffness = 2.0; c.air_damping = 2; k = m.collision_settings; k.collision_quality = 4; k.distance_min = .008; k.use_self_collision = True; k.self_distance_min = .008; m.point_cache.frame_start = 1; m.point_cache.frame_end = 90
for t in range(1, 91): sc.frame_set(t); 
e = t2.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); q = np.empty(len(V2) * 3, np.float32); e.vertices.foreach_get('co', q); q = q.reshape(-1, 3)
uv1 = np.array([(x, y) for y in gy for x in gx]); uv2 = np.array([(y, x) for y in np.linspace(-W2 / 2, W2 / 2, ax) for x in np.linspace(0, L2, ay)])
np.savez(os.path.join(DIR, 'cache_cobija.npz'), P=np.array(out), F=np.array(F), uv=uv1, P2=q, F2=np.array(F2), uv2=uv2, dim=(nx, ny, ax, ay), L=L_, L2=L2); print('DATO brazo z', q[:, 2].min().round(3), q[:, 2].max().round(3))
