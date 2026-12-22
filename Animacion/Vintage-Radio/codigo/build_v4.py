# Arma video_v4.blend a partir de mono_v4.blend.   blender -b mono_v4.blend -P build_v4.py
import bpy, sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
import animar_v4 as AN, escenas_v4 as G, sala_v4
sc = bpy.context.scene
for o in list(bpy.data.objects):
    if o.name in ('c', 'piso') or o.type == 'LIGHT': bpy.data.objects.remove(o)
sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, 600; sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
with bpy.data.libraries.load(os.path.join(PROY, 'blend', 'vintage_radio.blend')) as (a, b): b.objects = [n for n in a.objects if n.startswith('vintage_radio_') and 'caja' not in n]
cp = coleccion('perfume_vintage_radio'); [cp.objects.link(o) for o in b.objects if o]
ctrl = bpy.data.objects.new('frasco_ctrl', None); ctrl.empty_display_size = .05; cp.objects.link(ctrl); g = bpy.data.objects['vintage_radio_grupo_frasco']; g.parent = ctrl; g.location = (0, 0, 0); ctrl.scale = (AN.ESC,) * 3
bpy.context.view_layer.update(); q = [o.matrix_world @ Vector(v) for o in g.children for v in o.bound_box]; g.location = [-(min(p[i] for p in q) + max(p[i] for p in q)) / 2 / AN.ESC for i in (0, 1)] + [-min(p[2] for p in q) / AN.ESC]
cs = coleccion('sala'); sala = sala_v4.build(cs); sala_v4.luces(cs, G.LUCES)
arm = bpy.data.objects['mono_rig']; can = AN.anima(arm, ctrl, sala['perilla'], G.escenas()); AN.curva(sala['aguja'], 'rotation_euler', 1, np.arange(1, 601), np.radians(can['perilla'][:, 0] * .9))
for n in ('sillon_cojin', 'sillon_vivo_cojin'): AN.curva(bpy.data.objects[n].data.shape_keys, 'key_blocks["hundido"].value', 0, [1, 415, 416, 480, 481], [0, 0, 1, 1, 0])
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); cs.objects.link(cam); sc.camera = cam; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.2; cd.dof.aperture_blades = 0; cd.clip_start = .05
import numpy as np
X = np.arange(1, 601); L = np.zeros((600, 3)); E = np.zeros((600, 3)); FO = np.zeros((600, 2)); ks = sorted(G.CAM)
for a, b in zip(ks[::2], ks[1::2]):
    for f in range(a, b + 1):
        u = (f - a) / (b - a); u = u * u * (3 - 2 * u) * .5 + u * .5; A, B_ = G.CAM[a], G.CAM[b]; m = lambda i: Vector(A[i]).lerp(Vector(B_[i]), u); t = f / 30; p = m(0) + Vector((math.sin(t * 1.1) * .003 + math.sin(t * 2.3) * .0015, 0, math.sin(t * 1.4 + 1) * .0025)); d = m(1) - p; L[f - 1] = p; E[f - 1] = d.to_track_quat('-Z', 'Y').to_euler()[:]; FO[f - 1] = A[2] + (B_[2] - A[2]) * u, (m(3) - p).length
for i in range(3): AN.curva(cam, 'location', i, X, L[:, i]); AN.curva(cam, 'rotation_euler', i, X, E[:, i])
AN.curva(cd, 'lens', 0, X, FO[:, 0]); AN.curva(cd, 'dof.focus_distance', 0, X, FO[:, 1])
for m in ('notas_v4', 'cobija_v4'):
    if os.path.exists(os.path.join(DIR, m + '.py')) and os.environ.get(m, '1') == '1': __import__(m).build(cs, can)
c = sc.cycles; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 8; c.transparent_max_bounces = 48; c.sample_clamp_indirect = 6; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.use_persistent_data = True; sc.render.use_motion_blur = False
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, os.environ.get('SALIDA', 'video_v4.blend')), relative_remap=False); print('GUARDADO')
