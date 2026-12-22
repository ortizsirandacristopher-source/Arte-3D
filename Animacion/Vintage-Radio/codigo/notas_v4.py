# Notas olfativas flotando (escena 3), motas doradas y rocio del perfume (escena 4a).
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix, Euler
from comun import *
import cara_v4 as K, sillon_v4, animar_v4 as AN
from sala_v4 import hoja
v3 = AN.v3

def mat_madera(nombre, c1, c2, esc=26, rug=.6):
    """Vetas a lo largo de X local, con anillos en las puntas."""
    k = K.Nodos(nombre); tc = k.N.new('ShaderNodeTexCoord'); mp = k.N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.12, 1, 1); k.L.new(tc.outputs['Object'], mp.inputs[0]); v = mp.outputs[0]; n = k.ruido(esc * 4, 4, v); c = k.mezcla(k.rango(n, .32, .66), c1, c2); k.L.new(c, k.b.inputs['Base Color']); k.b.inputs['Roughness'].default_value = rug
    bp = k.N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .0012; k.L.new(k.ruido(esc * 9, 3, v), bp.inputs['Height']); k.L.new(bp.outputs['Normal'], k.b.inputs['Normal']); return k.m

def m_lavanda():
    r = np.random.default_rng(3); bm = bmesh.new(); L = .150; eje = lambda u: Vector((.012 * math.sin(u * 2.2), .006 * u * u, -L / 2 + L * u)); sillon_v4.tubo(bm, [eje(u) for u in np.linspace(0, .97, 16)], .0014, False); nt = len(bm.faces)
    for i in range(9):                                                       # espiga: anillos de florecitas que se cierran hacia la punta
        u = .46 + .058 * i; q = 7 if i < 7 else 4; ra = .0088 * (1 - .055 * i)
        for j in range(q):
            a = 2 * math.pi * (j / q) + i * .7; M = Matrix.Translation(eje(u) + Vector((math.cos(a) * ra, math.sin(a) * ra, r.uniform(-.0015, .0015)))) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(math.radians(38), 4, 'Y') @ Matrix.Diagonal((.0036, .0036, .0068, 1)); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=7, radius=r.uniform(.9, 1.15), matrix=M)
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=7, radius=1, matrix=Matrix.Translation(eje(.985)) @ Matrix.Diagonal((.004, .004, .007, 1)))
    for i, f in enumerate(bm.faces): f.material_index = 0 if i < nt else 1
    h0 = len(bm.faces); [hoja(bm, eje(.12), a, .5, .045, .0030, .5) for a in (0, 2.7)]; bm.faces.ensure_lookup_table()
    for f in bm.faces[h0:]: f.material_index = 0
    return bm, [K.mat_liso('nota_tallo', (.13, .22, .085), .6), K.mat_liso('nota_lavanda', (.235, .105, .52), .55, Sheen_Weight=.5, Subsurface_Weight=.15, Subsurface_Scale=.004)]
def m_salvia():
    bm = bmesh.new(); [hoja(bm, Vector((0, 0, -.05)), a, b, l, w, c) for a, b, l, w, c in ((0, .15, .110, .0205, .5), (2.2, .55, .078, .0165, .7), (4.1, .50, .070, .0155, .7))]; bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=1, use_grid_fill=True)
    return bm, [K.mat_liso('nota_salvia', (.235, .315, .200), .75, Sheen_Weight=.6, Subsurface_Weight=.2, Subsurface_Scale=.005)]
def m_ciruela():
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=1)
    for v in bm.verts:
        a = math.atan2(v.co.y, v.co.x); z = v.co.z; s = 1 - .075 * math.exp(-(a / .16) ** 2) * (1 - z * z) ** .3; h = .20 * math.exp(-((1 - z) / .10)); v.co = Vector((v.co.x * .0370 * s, v.co.y * .0370 * s, (z - h) * .0410))
    n = len(bm.faces); sillon_v4.tubo(bm, [(0, 0, .030), (.001, 0, .040), (.004, 0, .050), (.009, 0, .057)], .0017, False); m = len(bm.faces); hoja(bm, Vector((.004, 0, .046)), 2.6, .9, .052, .0125, .9); bm.faces.ensure_lookup_table()
    for i, f in enumerate(bm.faces): f.material_index = 0 if i < n else 1 if i < m else 2
    k = K.Nodos('nota_ciruela'); tc = k.N.new('ShaderNodeTexCoord'); c = k.mezcla(k.rango(k.ruido(28, 4, tc.outputs['Object']), .38, .68), (.105, .012, .060), (.20, .085, .22)); k.L.new(c, k.b.inputs['Base Color']); k.b.inputs['Roughness'].default_value = .34; k.b.inputs['Coat Weight'].default_value = .25
    return bm, [k.m, K.mat_liso('nota_rabo', (.12, .06, .025), .7), K.mat_liso('nota_hojita', (.10, .21, .055), .5, Subsurface_Weight=.2, Subsurface_Scale=.004)]
def astilla(l, w, h, sem, roto=.012):
    """Trozo de madera partido: prisma irregular con puntas astilladas."""
    r = np.random.default_rng(sem); bm = bmesh.new(); n = 14; m = 12; an = []; pe = [1 + r.uniform(-.13, .13) for _ in range(m)]; e0, e1 = r.uniform(0, roto, m), r.uniform(0, roto, m)
    for i in range(n + 1):
        u = i / n; f = []
        for j in range(m): a = 2 * math.pi * j / m; q = 1 / max(abs(math.cos(a)), abs(math.sin(a))) ** .72; x = -l / 2 + l * u; x += e0[j] * max(0, 1 - u * 5) - e1[j] * max(0, 1 - (1 - u) * 5); f.append(bm.verts.new((x, math.cos(a) * q * w / 2 * pe[j] * (1 + .05 * math.sin(u * 5 + j)), math.sin(a) * q * h / 2 * pe[(j + 3) % m])))
        an.append(f)
    for a, b in zip(an[:-1], an[1:]): [bm.faces.new((a[j], b[j], b[(j + 1) % m], a[(j + 1) % m])) for j in range(m)]
    bm.faces.new(an[0]); bm.faces.new(an[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm
def m_palosanto(): return astilla(.135, .021, .019, 1), [mat_madera('nota_palosanto', (.50, .285, .120), (.70, .47, .24))]
def m_sandalo(): return astilla(.090, .040, .024, 5, .016), [mat_madera('nota_sandalo', (.42, .17, .075), (.62, .32, .16), 20)]
def m_amberwood():
    r = np.random.default_rng(8); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1); [setattr(v, 'co', Vector((v.co.x * .036, v.co.y * .028, v.co.z * .031)) * r.uniform(.78, 1.12)) for v in bm.verts]; bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.0030, segments=3, affect='EDGES')
    return bm, [K.mat_liso('nota_ambar', (.95, .36, .040), .12, Transmission_Weight=.75, IOR=1.54, Emission_Color=(1, .30, .03, 1), Emission_Strength=.55, Coat_Weight=.5)]

def sale(o, f0, f1, P, giro, ph, esc):
    """P = puntos de control del viaje; crece al salir del frasco, flota y se desvanece encogiendose."""
    X = np.arange(f0, f1 + 1); u = (X - f0) / (f1 - f0); us = [0, .30, .62, 1]; L = AN.pchip(us, P, 1 - (1 - u) ** 1.5); L[:, 2] += .010 * np.sin(u * 7 + ph) * u; L[:, 0] += .008 * np.sin(u * 5 + ph * 2) * u
    s = esc * np.clip((X - f0) / 13, 0, 1) ** .8 * np.clip((f1 - X) / 11, 0, 1); s = np.maximum(s, .001)
    for i in range(3): AN.curva(o, 'location', i, X, L[:, i]); AN.curva(o, 'scale', i, X, s); AN.curva(o, 'rotation_euler', i, X, giro[i] + (.9, .7, 1.3)[i] * math.sin(ph * (i + 1)) * u * 1.6)
    visible(o, f0, f1)
def visible(o, f0, f1):
    fc = AN.curva(o, 'hide_render', 0, [1, f0, f1 + 1], [1, 0, 1]) if f0 > 1 else AN.curva(o, 'hide_render', 0, [f0, f1 + 1], [0, 1]); [setattr(k, 'interpolation', 'CONSTANT') for k in fc.keyframe_points]
    fc = AN.curva(o, 'hide_viewport', 0, [1, f0, f1 + 1], [1, 0, 1]); [setattr(k, 'interpolation', 'CONSTANT') for k in fc.keyframe_points]

def build(cs, can):
    col = bpy.data.collections.new('notas'); cs.children.link(col); me = {}
    for n, f in (('lavanda', m_lavanda), ('salvia', m_salvia), ('ciruela', m_ciruela), ('palosanto', m_palosanto), ('sandalo', m_sandalo), ('amberwood', m_amberwood)): bm, ms = f(); o = K.obj('nota_' + n, bm, col, ms, n != 'amberwood'); me[n] = o.data; bpy.data.objects.remove(o)
    def tapa(f): i = int(f) - 1; return v3(*can['fr'][i]) + AN.eul(can['fre'][i]) @ v3(0, 0, .215)
    # destinos a los lados y arriba de la cabeza (nunca frente a los ojos): x, y, z
    D = [(.360, .10, 1.20), (-.235, .08, 1.19), (.275, .20, 1.345), (-.145, .20, 1.355), (.385, .05, .93), (-.230, .00, .90), (.070, .22, 1.40)]
    plan = [(('lavanda', 'salvia'), 203, 250), (('ciruela', 'palosanto'), 243, 308), (('sandalo', 'amberwood'), 303, 366)]; r = np.random.default_rng(12); esc = dict(lavanda=.98, salvia=1.0, ciruela=.92, palosanto=.92, sandalo=1.0, amberwood=.98)
    for g, (tipos, a, b) in enumerate(plan):
        for i, d in enumerate(D):
            t = tipos[(i + (i > 3)) % 2]; o = bpy.data.objects.new('nota_%s_%d%d' % (t, g, i), me[t]); col.objects.link(o); f0 = a + int(i * 2.6); f1 = min(b + int(i * .8), 360 if g == 2 else 999); p0 = tapa(f0); d = v3(*d) * (1, 1, 1) + r.uniform(-.018, .018, 3) + (0, 0, .02 * (g - 1)); lado = np.sign(d[0] - .04); m1 = v3(.055 + lado * .285, -.03, min(p0[2] + .02, d[2])); d[1] = min(d[1], .06) if d[2] < 1.30 else d[1]; sale(o, f0, f1 if f1 < 360 else 361, [p0 + v3(lado * .02, -.03, -.03), m1, d, d + v3(lado * .02, -.02, .10)], [r.uniform(-.5, .5) + (0 if t in ('lavanda', 'salvia', 'ciruela') else .4), r.uniform(-.7, .7), r.uniform(0, 6.28) if t != 'ciruela' else r.uniform(-1, 1)], r.uniform(0, 6), esc[t])
    # motas doradas
    mo = K.mat_liso('mota_v4', (1, .7, .3), .5, Emission_Color=(1, .62, .22, 1), Emission_Strength=9); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.0021); m0 = K.obj('mota', bm, col, [mo]); md = m0.data; bpy.data.objects.remove(m0)
    for i in range(54): f0 = int(203 + i * 2.6); p0 = tapa(f0); a = r.uniform(0, 6.28); R = r.uniform(.16, .40); d = v3(.05 + R * math.cos(a), .12 + r.uniform(-.1, .2), 1.10 + R * math.sin(a)); o = bpy.data.objects.new('mota_%d' % i, md); col.objects.link(o); sale(o, f0, min(f0 + 52, 361), [p0, p0 * .6 + d * .4 + v3(0, -.16, 0), d * (1, .2, 1), d * (1, .2, 1) + v3(0, 0, .09)], [0, 0, 0], r.uniform(0, 6), r.uniform(.5, 1.25))
    # rocio: gotitas y bruma suave que van de la tapa al cuello
    k = K.Nodos('bruma_v4'); N, L = k.N, k.L; N.remove(k.b); out = [n for n in N if n.type == 'OUTPUT_MATERIAL'][0]; lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; a = k.mate('MULTIPLY', k.mate('POWER', k.mate('SUBTRACT', 1.0, lw.outputs['Facing']), 2.6), .075); em = N.new('ShaderNodeEmission'); em.inputs[0].default_value = (1, .80, .60, 1); em.inputs[1].default_value = .9; tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); L.new(a, mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=1); q = K.obj('bruma', bm, col, [k.m]); mb = q.data; bpy.data.objects.remove(q); mg = K.mat_liso('gotita_v4', (.25, .20, .15), .3, Emission_Color=(1, .84, .66, 1), Emission_Strength=1.3); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1); q = K.obj('gotita', bm, col, [mg]); mgo = q.data; bpy.data.objects.remove(q)
    p0 = tapa(381) + v3(-.004, -.012, .002); cu = v3(-.52, .165, .93)
    for i in range(84):
        b = i < 14; o = bpy.data.objects.new(('bruma_%d' if b else 'gotita_%d') % i, mb if b else mgo); col.objects.link(o); f0 = 380 + int(r.uniform(0, 7)); du = int(r.uniform(13, 22)) if b else int(r.uniform(8, 17)); X = np.arange(f0, f0 + du + 1); u = (X - f0) / du; d = (cu - p0) * r.uniform(.45, 1.0) + r.normal(0, .032, 3) * (.8 if b else 1); s = (.008 + .046 * u ** .6) * np.clip((1 - u) * 3, 0, 1) if b else r.uniform(.0004, .0011) * np.clip((1 - u) * 3, .01, 1); s = np.maximum(s, 1e-4)
        for j in range(3): AN.curva(o, 'location', j, X, p0[j] + d[j] * (1 - (1 - u) ** 2.2) - (j == 2) * .012 * u * u); AN.curva(o, 'scale', j, X, s)
        o.visible_shadow = False; visible(o, f0, f0 + du)
