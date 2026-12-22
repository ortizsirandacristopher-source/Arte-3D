# Mete la escena navidena APROBADA en la pared derecha de la sala y gira la camara hacia ella tras el guino. Toma continua, sin cortina.
#   blender -b video_v5.blend -P cierre_v5.py -> video_v5_cierre.blend  (cuadros 585-750; los 1-584 salen de video_v5.blend)
import bpy, sys, os, math
from mathutils import Vector, Matrix, Euler
from bpy_extras import anim_utils
DIR = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, DIR)
from cuarto import *
D = bpy.data; sc = bpy.context.scene; propios = set(D.objects); E_ = lambda n, v: float(os.environ.get(n, v))
FUERA = ('chim_', 'pared_', 'fg_', 'camara_', 'rama_r-1')
with D.libraries.load(os.path.join(DIR, 'navidad_video.blend')) as (a, b): b.objects = [n for n in a.objects if not n.startswith(FUERA) and n not in ('persona_a', 'persona_b', 'persona_mama', 'persona_nino', 'persona_papa')]
nav = [o for o in D.objects if o not in propios]; col = D.collections.new('navidad'); sc.collection.children.link(col); [col.objects.link(o) for o in b.objects if o]
eje = D.objects.new('navidad_eje', None); col.objects.link(eje); eje.matrix_world = Matrix.Translation(mundo(0, 0, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z') @ Matrix.Scale(ESCN, 4)
for o in b.objects:
    if o and o.parent is None: o.parent = eje; o.matrix_parent_inverse = Matrix.Identity(4)
# corona de pino y regalos en la pared intermedia: instancias de las piezas de la misma escena
import random; rr = random.Random(9); tw = [o for o in b.objects if o and o.name.startswith('guir_0')]; nuevos = []; loc = lambda x, y, z: Vector(((YC - y) / ESCN, (x - X0) / ESCN, (z - ZREP) / ESCN))
def pon(o, L, R, e, nom): q = D.objects.new(nom, o.data); col.objects.link(q); q.parent = eje; q.location = L; q.rotation_euler = R; q.scale = (e,) * 3; nuevos.append(q); return q
ce = loc(2.85, .62, 1.60)
for i in range(96):
    a = 2 * math.pi * i / 96; r = .185 + rr.uniform(-.026, .026); q = pon(rr.choice(tw), ce + Vector((r * math.cos(a), -.030 - rr.uniform(0, .028), r * math.sin(a))), (0, 0, 0), rr.uniform(.20, .29), 'corona_%d' % i); q.rotation_euler = (Matrix.Rotation(-a - math.pi / 2 + rr.uniform(-.55, .55), 3, 'Y') @ Matrix.Rotation(rr.uniform(-.5, .2), 3, 'Z') @ Matrix.Rotation(rr.uniform(0, 6.28), 3, 'X')).to_euler()
def como(pref): return next(o for o in b.objects if o and o.name.startswith(pref) and o.type == 'MESH')
for pref, n, dr in (('bola_t', 0, 0), ('luces_g0_l', 26, .02), ('baya', 22, .012)):
    for i in range(n): a = 2 * math.pi * (i + rr.random() * .5) / n; o = como(pref); q = pon(o, ce + Vector(((.185 + rr.uniform(-.03, .03)) * math.cos(a), -.062, (.185 + rr.uniform(-.03, .03)) * math.sin(a))), (0, 0, 0), o.scale.x, 'corona_' + pref)
for pref, y, z, g in (('regalo_white', .84, .452, .25), ('regalo_badee', .50, .452, -.18)):
    o = next(o for o in b.objects if o and o.name == pref); q = pon(o, loc(2.60, y, z), (0, 0, math.pi / 2 * 0 + g), 1, 'banca_' + pref)
    for h in b.objects:
        if h and h.parent == o: k = D.objects.new(h.name + '_b', h.data); col.objects.link(k); k.parent = q; nuevos.append(k)
# luces de la escena navidena: solo tocan lo suyo (y la pared, el aparador y el piso); las del mono no tocan la repisa
rec = D.collections.new('recibe_navidad'); [rec.objects.link(o) for o in b.objects if o and o.type in ('MESH', 'CURVE') and not o.name.startswith('copo')]
for n in ('muro_derecho', 'aparador', 'aparador_tiradores', 'banca', 'banca_cojin', 'lambrin', 'duela'): rec.objects.link(D.objects[n])
exterior = ('luna', 'farola_luz')
for o in b.objects:
    if o and o.type == 'LIGHT':
        ad = o.data.animation_data
        if o.data.type != 'SUN':
            o.data.energy *= ESCN ** 2
            if ad and ad.action:
                for fc in anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot).fcurves:
                    for k in fc.keyframe_points: k.co.y *= ESCN ** 2
        if o.light_linking.receiver_collection is None: o.light_linking.receiver_collection = rec
        o.visible_camera = False
sin = D.collections.new('sin_navidad'); sin.children.link(col)
for c in sin.collection_children: c.light_linking.link_state = 'EXCLUDE'
for o in propios:
    if o.type == 'LIGHT':
        o.visible_camera = False
        if o.name in ('luz_clave', 'luz_relleno', 'luz_contorno', 'luz_contra'): o.light_linking.receiver_collection = sin
for o in propios:
    if o.type == 'LIGHT' and o.name.startswith('luz_arbotante'): o.data.energy = 4.5
pa = D.collections.new('recibe_pared'); [pa.objects.link(o) for o in nuevos]; [pa.objects.link(D.objects[n]) for n in ('muro_derecho', 'lambrin', 'banca', 'banca_cojin', 'duela', 'arbotantes', 'arbotante_velas')]
ld = D.lights.new('luz_pared', 'AREA'); ld.energy = 17; ld.size = 1.0; ld.color = (1, .76, .50); lo = D.objects.new('luz_pared', ld); col.objects.link(lo); lo.location = (1.15, -.10, 2.55); lo.rotation_euler = (Vector((2.85, .62, 1.05)) - lo.location).to_track_quat('-Z', 'Y').to_euler(); lo.visible_camera = False; lo.light_linking.receiver_collection = pa
# camara
cam = D.objects['cam']; cd = cam.data; sc.frame_set(SALE); p0 = cam.location.copy(); r0 = cam.rotation_euler.copy(); l0, f0, a0 = cd.lens, cd.dof.focus_distance, cd.dof.aperture_fstop
p1 = Vector(mundo(-.00173, -2.4144, .60)); r1 = Euler((1.545785665512085, 0, -math.pi / 2)); l1, f1, a1 = 58, 2.5206 * ESCN, 3.4
for id_ in (cam, cd):
    for fc in anim_utils.action_get_channelbag_for_slot(id_.animation_data.action, id_.animation_data.action_slot).fcurves:
        for k in reversed([k for k in fc.keyframe_points if k.co.x > SALE]): fc.keyframe_points.remove(k, fast=True)
        fc.update()
for f in range(SALE, FIN + 1):
    u = suave((f - SALE) / (LLEGA - SALE)); cam.location = p0.lerp(p1, u); cam.rotation_euler = [r0[i] + (r1[i] - r0[i]) * u for i in range(3)]; cd.lens = l0 + (l1 - l0) * u; cd.dof.focus_distance = f0 + (f1 - f0) * u; cd.dof.aperture_fstop = a0 + (a1 - a0) * u
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cd.keyframe_insert('lens', frame=f); cd.dof.keyframe_insert('focus_distance', frame=f); cd.dof.keyframe_insert('aperture_fstop', frame=f)
c = sc.cycles; c.max_bounces = 12; c.transmission_bounces = 12
sc.frame_end = FIN; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, 'video_v5_cierre.blend'), copy=True); print('GUARDADO', [round(v, 2) for v in p0], [round(v, 2) for v in p1], len(D.objects))
