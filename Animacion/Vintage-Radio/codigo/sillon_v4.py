# Sillon v4: butaca ciruela de una sola estructura tapizada (SDF), cojin con hundimiento (shape key), respaldo con botones, vivos y patas torneadas metidas en la base.
# Origen = piso, centro; frente = -Y. Medidas para el changuito: asiento a 0.33 m.
# Prueba: blender -b mono_v4.blend -P sillon_v4.py -- carpeta prefijo muestras angulo[:s][,...]
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cara_v4 as K, cuerpo_v4 as B
from superficie_sdf import smin, surface_nets, a_malla_bm, ruido
ASIENTO = .335; FONDO = .165                                                # altura del cojin y cara del respaldo (y) a la altura de la espalda
suave = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
INC = math.radians(9)                                                       # inclinacion del respaldo
BOT = [(x, z) for z, xs in ((.515, (-.13, 0, .13)), (.635, (-.065, .065, -.195, .195)), (.755, (-.13, 0, .13)), (.875, (-.065, .065))) for x in xs]

def rbox(X, Y, Z, c, h, r):
    q = [np.abs(P - a) - (b - r) for P, a, b in zip((X, Y, Z), c, h)]
    return np.sqrt(sum(np.maximum(k, 0) ** 2 for k in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r
def rejilla(lo, hi, h): return np.meshgrid(*[np.arange(a, b, h, dtype=np.float32) for a, b in zip(lo, hi)], indexing='ij')
def malla(nombre, F, lo, h, col, mats, it=3): V, Q = surface_nets(F.astype(np.float32), np.array(lo, float), h); return K.obj(nombre, a_malla_bm(V, Q, it), col, mats)
def incl(Y, Z): return (Y - .24) * math.cos(INC) - (Z - .33) * math.sin(INC), (Z - .33) * math.cos(INC) + (Y - .24) * math.sin(INC)      # coordenadas del respaldo: grosor, altura

def mat_terciopelo_cuero():
    k = K.Nodos('sillon_ciruela_v4'); b = k.b; c = k.mezcla(k.rango(k.ruido(7, 4), .3, .7), (.115, .024, .062), (.185, .042, .100)); k.L.new(c, b.inputs['Base Color'])
    k.L.new(k.rango(k.ruido(11, 3), .3, .7, .42, .58), b.inputs['Roughness']); b.inputs['Specular IOR Level'].default_value = .4; b.inputs['Sheen Weight'].default_value = .25; b.inputs['Sheen Tint'].default_value = (1, .62, .85, 1); b.inputs['Sheen Roughness'].default_value = .4
    h = k.mate('ADD', k.mate('MULTIPLY', k.ruido(260, 3), .5), k.mate('MULTIPLY', k.ruido(26, 3), .8)); bp = k.N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .0012; bp.inputs['Strength'].default_value = .7; k.L.new(h, bp.inputs['Height']); k.L.new(bp.outputs['Normal'], b.inputs['Normal']); return k.m

def pon_reposo(o):
    V = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', V); q = o.data.attributes.new('reposo', 'FLOAT_VECTOR', 'POINT'); q.data.foreach_set('vector', V); return V.reshape(-1, 3)

def tubo(bm, R, r, cerrado):
    R = np.array(R, float); n = len(R); an = []; ref = np.array((.123, .456, .881))
    for i in range(n):
        a, b = (R[(i - 1) % n], R[(i + 1) % n]) if cerrado else (R[max(i - 1, 0)], R[min(i + 1, n - 1)]); t = B.nz(b - a); u = B.nz(ref - t * (ref @ t)); ref = u; l = np.cross(t, u); an.append([bm.verts.new(R[i] + (l * math.cos(g) + u * math.sin(g)) * r) for g in np.linspace(0, 2 * math.pi, 9)[:-1]])
    for i in range(n if cerrado else n - 1): [bm.faces.new((an[i][j], an[i][(j + 1) % 8], an[(i + 1) % n][(j + 1) % 8], an[(i + 1) % n][j])) for j in range(8)]

def estructura(X, Y, Z):
    A = np.abs(X); F = rbox(X, Y, Z, (0, .010, .180), (.365, .315, .075), .035)                                        # base
    br = rbox(A, Y, Z, (.330, -.010, .290), (.052, .300, .170), .040); ro = np.sqrt((A - .338) ** 2 + (Z - .462) ** 2) - .066; ro = np.maximum(ro, np.abs(Y + .010) - .285); ro = np.where(ro > -.02, ro, ro)      # brazo con rollo
    ro = smin(np.sqrt((A - .338) ** 2 + (Z - .462) ** 2) - .058, np.zeros_like(A) + 9, .01); ro = np.maximum(ro + .014, np.abs(Y + .010) - .296); ro = np.where(ro > 0, ro, ro) - .014
    F = smin(F, smin(br, ro, .022), .020)
    g, h = incl(Y, Z); hw = .340 - .055 * suave((h - .30) / .34)                                                      # respaldo que se angosta arriba, orilla superior en arco
    q = [np.abs(X) - (hw - .055), np.abs(g) - .012, np.abs(h - .285 + .10 * X ** 2 / .10) - .315]; re = np.sqrt(sum(np.maximum(k, 0) ** 2 for k in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - .055
    return smin(F, re, .025)

def build_sillon(col):
    m = mat_terciopelo_cuero(); mv = K.mat_liso('sillon_vivo_v4', (.075, .014, .040), .45); mw = K.mat_liso('sillon_madera_v4', (.085, .036, .016), .32, Coat_Weight=.4, Coat_Roughness=.2); ml = K.mat_liso('sillon_laton_v4', (.70, .47, .20), .28, Metallic=1.0); P = []
    h = .0048; lo, hi = (-.47, -.37, .06), (.47, .50, 1.05); X, Y, Z = rejilla(lo, hi, h); E = malla('sillon_estructura', estructura(X, Y, Z), lo, h, col, [m]); pon_reposo(E); P.append(E)
    # colchoneta del respaldo con botones
    lo, hi = (-.33, -.02, .34), (.33, .44, 1.03); X, Y, Z = rejilla(lo, hi, h); g, al = incl(Y, Z); hw = .238 - .012 * suave((al - .3) / .3)
    pl = .022 * np.maximum(0, 1 - (np.abs(X) / hw) ** 4) * np.maximum(0, 1 - (np.abs(al - .275) / .285) ** 4); q = [np.abs(X) - (hw - .035), np.abs(g + .078) - (.006 + pl), np.abs(al - .285 + .8 * X ** 2) - .235]; F = np.sqrt(sum(np.maximum(k, 0) ** 2 for k in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - .035
    hun = np.zeros_like(F)
    for x, z in BOT:
        d2 = (X - x) ** 2 + (al - (z - .33)) ** 2; hun = np.maximum(hun, .021 * np.exp(-d2 / .022 ** 2))
        for x2, z2 in BOT:                                                 # pliegues en rombo entre botones vecinos
            if .05 < math.hypot(x - x2, z - z2) < .15 and z2 > z: dx, dz = x2 - x, z2 - z; t = np.clip(((X - x) * dx + (al - z + .33) * dz) / (dx * dx + dz * dz), 0, 1); hun = np.maximum(hun, .0085 * np.exp(-((X - x - t * dx) ** 2 + (al - z + .33 - t * dz) ** 2) / .0085 ** 2))
    r = malla('sillon_respaldo', F + hun * (g < -.05), lo, h, col, [m]); pon_reposo(r); P.append(r)
    dep = bpy.context.evaluated_depsgraph_get(); from mathutils.bvhtree import BVHTree; bv = BVHTree.FromPolygons([v.co for v in r.data.vertices], [tuple(p.vertices) for p in r.data.polygons]); bm = bmesh.new()
    for x, z in BOT:
        q = bv.ray_cast(Vector((x, -.3, z)), Vector((0, 1, 0)))[0]
        if q: M = B.Matrix.Translation(q + Vector((0, -.002, 0))) @ B.Matrix.Rotation(INC, 4, 'X') @ B.Matrix.Diagonal((.0125, .0060, .0125, 1)); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1, matrix=M)
    P.append(K.obj('sillon_botones', bm, col, [mv]))
    # cojin del asiento, con vivo arriba y abajo
    h2 = .0040; lo, hi = (-.30, -.36, .22), (.30, .22, .37); X, Y, Z = rejilla(lo, hi, h2); hx, hy, cy = .262, .245, -.078
    u = np.maximum(0, 1 - (np.abs(X) / hx) ** 3.2) * np.maximum(0, 1 - (np.abs(Y - cy) / hy) ** 3.2); q = [np.abs(X) - (hx - .032), np.abs(Y - cy) - (hy - .032), np.abs(Z - .283) - (.0 + .020 * u ** .6)]; F = np.sqrt(sum(np.maximum(k, 0) ** 2 for k in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - .032
    c = malla('sillon_cojin', F, lo, h2, col, [m]); V = pon_reposo(c); bm = bmesh.new()
    esq = lambda z, e: [(math.copysign(1, math.cos(a)) * (hx - .040 + e) * 1.0 + 0, 0, 0) for a in ()]
    for z in (.2995, .2665):
        R = []
        for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for a in np.linspace(a0, a0 + 90, 14): a = math.radians(a); R.append((sx * (hx - .050) + .0470 * math.cos(a), cy + sy * (hy - .050) + .0470 * math.sin(a), z))
        R = np.array(R); C = np.r_[R, R[:1]]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; uu = np.linspace(0, d[-1], 301)[:-1]; tubo(bm, np.array([np.interp(uu, d, C[:, k]) for k in range(3)]).T, .0052, True)
    viv = K.obj('sillon_vivo_cojin', bm, col, [mv]); P += [c, viv]
    # hundimiento: el peso del mono (gluteos y muslos) baja el cojin
    def hunde(V): d = np.exp(-(np.maximum(np.abs(V[:, 0]) - .10, 0) / .075) ** 2) * suave((.17 - V[:, 1]) / .06 + .4) * suave((V[:, 1] + .335) / .10); return d * suave((V[:, 2] - .262) / .05)
    for o in (c, viv):
        o.shape_key_add(name='Basis'); k = o.shape_key_add(name='hundido', from_mix=False); V = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); V[:, 2] -= .030 * hunde(V); k.data.foreach_set('co', V.reshape(-1))
    # vivos del frente de los brazos: aro que cierra el rollo y baja por el panel
    bv = BVHTree.FromPolygons([v.co for v in E.data.vertices], [tuple(p.vertices) for p in E.data.polygons]); bm = bmesh.new(); bt = bmesh.new()
    for s in (1, -1):
        R = [(s * (.338 + .047 * math.cos(a)), 0, .462 + .047 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 73)[:-1]]; tubo(bm, [tuple((bv.ray_cast(Vector((x, -.6, z)), Vector((0, 1, 0)))[0] or Vector((x, -.31, z))) + Vector((0, -.001, 0))) for x, _, z in R], .0045, True)
        q = bv.ray_cast(Vector((s * .338, -.6, .462)), Vector((0, 1, 0)))[0]; bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1, matrix=B.Matrix.Translation(q) @ B.Matrix.Diagonal((.015, .007, .015, 1)))
    P.append(K.obj('sillon_vivos', bm, col, [mv]))
    # tachuelas de laton al ras de la base
    for x in np.arange(-.325, .3251, .025):
        q = bv.ray_cast(Vector((x, -.6, .128)), Vector((0, 1, 0)))[0]
        if q: bmesh.ops.create_uvsphere(bt, u_segments=12, v_segments=8, radius=1, matrix=B.Matrix.Translation(q) @ B.Matrix.Diagonal((.0062, .0036, .0062, 1)))
    P.append(K.obj('sillon_tachuelas', bt, col, [ml]))
    # patas torneadas: perfil girado; la espiga entra 4 cm en la base
    perf = [(.0, .000), (.0125, .000), (.0145, .004), (.0150, .012), (.0135, .018), (.0175, .034), (.0235, .058), (.0262, .076), (.0225, .090), (.0180, .096), (.0255, .101), (.0265, .107), (.0240, .112), (.0240, .150), (0, .150)]; bm = bmesh.new()
    for x, y in ((-.295, -.235), (.295, -.235), (-.285, .245), (.285, .245)):
        an = [[bm.verts.new((x + r * math.cos(a), y + r * math.sin(a), z)) for a in np.linspace(0, 2 * math.pi, 33)[:-1]] for r, z in perf[1:-1]]
        for a, b in zip(an[:-1], an[1:]): [bm.faces.new((a[j], a[(j + 1) % 32], b[(j + 1) % 32], b[j])) for j in range(32)]
        bm.faces.new(an[0][::-1])
    P.append(K.obj('sillon_patas', bm, col, [mw]))
    raiz = bpy.data.objects.new('sillon', None); col.objects.link(raiz)
    for o in P: o.parent = raiz
    return raiz, P

def sienta(arm, y=-.215, z=.004):
    """Pose sentado en la butaca (coordenadas locales del sillon)."""
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)); B.pose(arm, 'reposo'); arm.location = (0, y, z)
    for l, s in (('.L', 1), ('.R', -1)):
        B.gira(arm, 'muslo' + l, X, -80); B.gira(arm, 'muslo' + l, Z, s * 7); B.gira(arm, 'pierna' + l, X, 58); B.gira(arm, 'pie' + l, X, 12); B.gira(arm, 'brazo' + l, Y, s * 14); B.gira(arm, 'brazo' + l, X, -20); B.gira(arm, 'antebrazo' + l, X, -42); B.gira(arm, 'antebrazo' + l, Z, -s * 20); B.cierra(arm, l, 14, 8)
    B.gira(arm, 'cadera', X, -5); B.gira(arm, 'espalda', X, 3)
    for n, g in (('cola1', 62), ('cola2', 30), ('cola3', 8)): B.gira(arm, n, Z, -g)
    B.gira(arm, 'cola1', Y, -10)

if __name__ == '__main__':
    av = sys.argv[sys.argv.index('--') + 1:]; sc = bpy.context.scene; sc.cycles.samples = int(av[2]); pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'OPTIX'
    col = bpy.data.collections.new('sillon'); sc.collection.children.link(col); raiz, P = build_sillon(col); arm = bpy.data.objects['mono_rig']; mono = [o for o in bpy.data.objects if o.name.startswith(('mono', 'ojo', 'parpado', 'ceja', 'diente', 'lengua', 'playera', 'jogger'))]; sienta(arm)
    for i, v in enumerate(av[3].split(',')):
        v = v.split(':'); s = len(v) > 1 and 's' in v[1]
        for o in mono: o.hide_render = not s
        for n in ('sillon_cojin', 'sillon_vivo_cojin'): bpy.data.objects[n].data.shape_keys.key_blocks['hundido'].value = float(s)
        B.mira(bpy.data.objects['c'], float(v[0]), float(v[2]) if len(v) > 2 else (1.0 if s else 1.25), (0, 0, .60 if s else .50), 14 if 'a' not in v[-1] else 60); sc.render.filepath = os.path.join(av[0], '%s%d.png' % (av[1], i)); bpy.ops.render.render(write_still=True)
