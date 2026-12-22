# Cuerpo v4 del changuito: UNA malla SDF (torso, brazos en A, manos con dedos separados, piernas, pies con deditos y cola enroscada),
# mismo terciopelo que la cabeza (cara_v4.py), esqueleto con giro de antebrazo y pesos difundidos SOBRE la malla (el brazo no puede jalar la cadera).
# Prueba: blender -b --factory-startup -P cuerpo_v4.py -- carpeta prefijo muestras vista[,vista...]    vista = angulo[:pose[:zoom]]
import bpy, bmesh, math, os, sys, time
import numpy as np
from mathutils import Vector, Matrix
DIR = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, DIR)
import cara_v4 as K
from superficie_sdf import Campo, smin, surface_nets, a_malla_bm
HB = float(os.environ.get('H_CUERPO', 0.0032))
DZ = -.045                                                             # la cabeza baja: cuello corto, mas tierno
HM = 1.17                                                               # tamano de las manos
v3 = lambda *a: np.array(a, float)
def nz(a): return a / np.linalg.norm(a)

# ---------------------------------------------------------------- medidas (lado L; el R es espejo)
HOM, COD, MUN = v3(.142, .004, .742), v3(.292, .014, .612), v3(.418, -.004, .488)           # hombro, codo, muneca (reposo en A)
D = nz(MUN - COD); T = v3(0, -1, 0); T = nz(T - D * (T @ D)); N = np.cross(D, T); N = N if N[2] < 0 else -N     # largo de la mano, hacia el pulgar, palma
CAD, ROD, TOB = v3(.080, .002, .425), v3(.090, -.012, .240), v3(.094, .008, .072)
DEDOS = {}                                                              # nombre -> (base, medio, punta, radio)
for n_, ot, ab, L_, r_ in (('indice', .0250, .26, .060, .0148), ('dedoA', .0005, .02, .064, .0152), ('dedoB', -.0235, -.24, .054, .0142)):
    ot, L_, r_ = ot * HM, L_ * HM * .97, r_ * HM; b = MUN + D * .070 * HM + T * ot; d1 = nz(D + T * ab + N * .10); d2 = nz(D + T * ab * .8 + N * .34); DEDOS[n_] = (b, b + d1 * L_ * .52, b + d1 * L_ * .52 + d2 * L_ * .48, r_)
b = MUN + (D * .026 + T * .026 + N * .006) * HM; d1 = nz(D * .55 + T * .85 + N * .22); d2 = nz(D * .85 + T * .60 + N * .30); DEDOS['pulgar'] = (b, b + d1 * .034 * HM, b + (d1 * .034 + d2 * .026) * HM, .0160 * HM)
COLA = [v3(0, y, z) for y, z in ((.070, .455), (.165, .425), (.262, .440), (.335, .500), (.368, .585), (.350, .668), (.292, .712), (.232, .690), (.226, .634), (.268, .612))]

def curva(P, n):
    """Catmull-Rom que pasa por los puntos."""
    P = [2 * P[0] - P[1]] + list(P) + [2 * P[-1] - P[-2]]; out = []
    for u in np.linspace(0, len(P) - 3 - 1e-6, n):
        i = int(u); t = u - i; a, b, c, d = P[i:i + 4]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out
COLA_C = curva(COLA, 46)

def elip_o(C, c, ejes, r, k):
    """Elipsoide orientado: ejes = 3 vectores unitarios, r = semiejes."""
    sl = C._caja(c, max(r) + 2 * k + 3 * C.h); X, Y, Z = C._P(sl); q = 0
    for e, s in zip(ejes, r): q = q + (((X - c[0]) * e[0] + (Y - c[1]) * e[1] + (Z - c[2]) * e[2]) / s) ** 2
    C._unir(sl, ((np.sqrt(q) - 1) * min(r)).astype(np.float32), k)

def miembro(C, pts, k, n=22):
    """Brazo/pierna/cola: tubo de radio variable que pasa suave por los puntos; se une al cuerpo UNA vez (sin bultos en codos y rodillas)."""
    P = np.array(curva([np.array(p, float) for p in pts], n)); m = P[:, 3].max() + 2 * k + 3 * C.h
    a = np.maximum(np.floor((P[:, :3].min(0) - m - C.lo) / C.h).astype(int), 0); b = np.minimum(np.ceil((P[:, :3].max(0) + m - C.lo) / C.h).astype(int) + 1, C.n); sl = tuple(slice(int(x), int(y)) for x, y in zip(a, b))
    X, Y, Z = C._P(sl); F = np.full(X.shape, 9, np.float32)
    for p, q in zip(P[:-1].astype(np.float32), P[1:].astype(np.float32)):
        d = q[:3] - p[:3]; t = np.clip(((X - p[0]) * d[0] + (Y - p[1]) * d[1] + (Z - p[2]) * d[2]) / (d @ d), 0, 1)
        F = np.minimum(F, np.sqrt((X - p[0] - t * d[0]) ** 2 + (Y - p[1] - t * d[1]) ** 2 + (Z - p[2] - t * d[2]) ** 2) - p[3] - t * (q[3] - p[3]))
    C._unir(sl, F, k)

def campo_cuerpo(cola=True):
    C = Campo((-.59, -.18, -.012), (.59, .42, .860), HB); S = lambda s, p: np.array((s * p[0], p[1], p[2]))
    # torso de pera: pancita, pecho angosto, cadera; nada de bolas a la vista
    C.elipsoide((0, .006, .458), (.128, .112, .092), .06); C.elipsoide((0, -.020, .552), (.150, .142, .122), .07); C.elipsoide((0, .002, .690), (.108, .092, .098), .09)
    C.cono((0, .006, .750), (0, .012, .860), .060, .0600, .070)
    for s in (1, -1):
        miembro(C, [(*S(s, (.070, .004, .732)), .052), (*S(s, HOM), .0545), (*S(s, COD), .0455), (*S(s, MUN), .0365)], .050)
        e = [S(s, D), S(s, T), S(s, N)]; elip_o(C, S(s, MUN + D * .040 * HM), e, (.046 * HM, .037 * HM, .0245 * HM), .024)
        for n, (b, m, p, r) in DEDOS.items(): C.cadena([(*S(s, b - (m - b) * .5), r), (*S(s, m), r * .97), (*S(s, p), r * .93)], .0065 if n != 'pulgar' else .012)
        miembro(C, [(*S(s, CAD), .084), (*S(s, ROD), .0680), (*S(s, TOB), .0520)], .05)
        fx, fy = math.sin(math.radians(9)), -math.cos(math.radians(9)); F, L = S(s, (fx, fy, 0)), S(s, (-fy, fx, 0)); c = S(s, (.094, .010, 0)); up = v3(0, 0, 1)
        elip_o(C, c + F * .030 + up * .036, (F, L, up), (.070, .046, .036), .035)
        for o, a, r in ((-.0300, .101, .0205), (.0055, .110, .0165), (.0335, .098, .0155)): elip_o(C, c + F * a + L * o + up * r * .98, (F, L, up), (r * 1.55, r, r * .95), .005)
    if not cola: return C
    miembro(C, [(*p, .0310 - .0070 * i / 45) for i, p in enumerate(COLA_C)], .02, 60); C.esfera(tuple(COLA_C[-1]), .0245, .010)
    C.cono((0, .055, .458), tuple(COLA_C[7]), .050, .028, .045)
    return C

# ---------------------------------------------------------------- esqueleto
def huesos():
    H = [('root', (0, 0, .02), (0, 0, .12), None), ('cadera', (0, 0, .42), (0, 0, .52), 'root'), ('espalda', (0, 0, .52), (0, .004, .64), 'cadera'), ('pecho', (0, .004, .64), (0, .008, .775), 'espalda'),
         ('cuello', (0, .008, .775), (0, .012, .835), 'pecho'), ('cabeza', (0, .012, .835), (0, .012, 1.20), 'cuello')]
    for l, s in (('.L', 1), ('.R', -1)):
        S = lambda p: (s * p[0], p[1], p[2]); m = (COD + MUN) / 2
        H += [('clavicula' + l, S((.030, .004, .745)), S(HOM), 'pecho'), ('brazo' + l, S(HOM), S(COD), 'clavicula' + l), ('antebrazo' + l, S(COD), S(MUN), 'brazo' + l), ('mano' + l, S(MUN), S(MUN + D * .070 * HM), 'antebrazo' + l),
              ('giro' + l, S(m), S(MUN), 'antebrazo' + l)]
        for n, (b, me, p, r) in DEDOS.items(): H += [(n + l, S(b), S(me), 'mano' + l), (n + '2' + l, S(me), S(p), n + l)]
        H += [('muslo' + l, S(CAD), S(ROD), 'cadera'), ('pierna' + l, S(ROD), S(TOB), 'muslo' + l), ('pie' + l, S(TOB), S((.108, -.085, .030)), 'pierna' + l), ('ojo' + l, S((K.OJO.x, K.OJO.y, K.OJO.z + DZ)), S((K.OJO.x, K.OJO.y, K.OJO.z + DZ + .05)), 'cabeza')]
    q = [COLA_C[i] for i in (3, 11, 19, 27, 36, 45)]
    for i in range(5): H.append(('cola%d' % (i + 1), tuple(q[i]), tuple(q[i + 1]), 'cadera' if i == 0 else 'cola%d' % i))
    return H
RAD = dict(cadera=.118, espalda=.128, pecho=.100, cuello=.060, clavicula=.050, brazo=.046, antebrazo=.039, giro=.036, mano=.034, muslo=.070, pierna=.053, pie=.040, cola1=.030, cola2=.027, cola3=.026, cola4=.025, cola5=.024)

def crea_rig(col):
    ad = bpy.data.armatures.new('mono_arm'); arm = bpy.data.objects.new('mono_rig', ad); col.objects.link(arm); bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for n, h, t, p in huesos():
        b = ad.edit_bones.new(n); b.head, b.tail = h, t; b.roll = 0
        if p: b.parent = ad.edit_bones[p]
        if n[:5] in ('root', 'ojo.L', 'ojo.R'): b.use_deform = False
        if n.split('.')[0].rstrip('2') in DEDOS: b.align_roll(Vector((-1 if n.endswith('.L') else 1, 0, -1)))     # eje Z = palma: cerrar dedo = girar en X
    bpy.ops.object.mode_set(mode='OBJECT'); ad.display_type = 'STICK'
    for l in ('.L', '.R'):
        c = arm.pose.bones['giro' + l].constraints.new('COPY_ROTATION'); c.target = arm; c.subtarget = 'mano' + l; c.use_x = c.use_z = False; c.owner_space = c.target_space = 'LOCAL'; c.influence = .6
    for b in arm.pose.bones: b.rotation_mode = 'XYZ'
    return arm

def difunde(W, e, vel, n):
    i = np.r_[e[:, 0], e[:, 1]]; j = np.r_[e[:, 1], e[:, 0]]; q = np.argsort(i, kind='stable'); i, j = i[q], j[q]; deg = np.bincount(i, minlength=len(W)); ini = np.r_[0, np.cumsum(deg)[:-1]]; al = (.5 * vel).astype(np.float32)[:, None]
    for _ in range(n): W = W * (1 - al) + al * (np.add.reduceat(W[j], ini, axis=0) / deg[:, None].astype(np.float32))
    return W

def pon_pesos(o, V, arm):
    """Cada punto nace del hueso cuya carne lo contiene y luego el peso se DIFUNDE por las aristas: solo viaja por la piel, nunca salta por el aire."""
    import hashlib; ca = os.path.join(DIR, 'cache_pesos_v4.npz'); firma = hashlib.md5(b'c3' + V.tobytes() + repr(huesos()).encode() + repr(sorted(RAD.items())).encode()).hexdigest()
    H = [h for h in huesos() if h[0] not in ('root', 'cabeza') and not h[0].startswith('ojo')]
    if os.path.exists(ca):
        z = np.load(ca)
        if str(z['firma']) == firma: escribe_pesos(o, z['W'], [h[0] for h in H]); return z['W']
    W = np.full((len(V), len(H)), 9.0, np.float32)
    for j, (n, a, b, _) in enumerate(H):
        a, b = np.array(a), np.array(b); ab = b - a; t = np.clip(((V - a) @ ab) / (ab @ ab), 0, 1); base = n.split('.')[0]; r = RAD.get(base) or DEDOS[base.rstrip('2')][3]
        W[:, j] = np.linalg.norm(V - (a + t[:, None] * ab), axis=1) - r
        if n[-2:] == '.L': W[V[:, 0] < 0, j] = 9
        if n[-2:] == '.R': W[V[:, 0] > 0, j] = 9
    nom = [h[0] for h in H]; W[V[:, 2] < .350, nom.index('cadera')] = 9                       # la entrepierna es de los DOS muslos, no de la cadera quieta
    g = W.argmin(1); U = np.c_[np.abs(V[:, 0]), V[:, 1:]]; dl = np.where(U[:, 0] > .3, (U - MUN) @ D, -1)
    def cerca(p, a, b): return 1 - np.clip((np.linalg.norm(U - np.array(p), axis=1) - a) / (b - a), 0, 1)
    # rapidez de difusion: 1 = transicion ancha (axila, ingle); codo y rodilla mas corta; dedos cortisima
    vel = np.clip(1 - .72 * np.maximum(cerca(COD, .05, .10), cerca(ROD, .06, .11)), 0, 1); vel = np.where(dl > .050, .035, np.where(dl > -.03, .16, vel)) * np.where(V[:, 1] > .15, .25, 1)
    ed = np.empty(len(o.data.edges) * 2, np.int32); o.data.edges.foreach_get('vertices', ed); ed = ed.reshape(-1, 2)
    paso = .0075; cel = np.floor((V - V.min(0)) / paso).astype(np.int64); llave = ((cel[:, 0] * 4096 + cel[:, 1]) * 4096 + cel[:, 2]) * 64 + g; _, rac = np.unique(llave, return_inverse=True); nr = rac.max() + 1
    er = np.unique(np.sort(rac[ed], axis=1), axis=0); er = er[er[:, 0] != er[:, 1]]; Wr = np.zeros((nr, len(H)), np.float32); Wr[rac, g] = 1; vr = np.bincount(rac, vel) / np.bincount(rac)
    Wr = difunde(Wr, er, vr, 150); W = difunde(Wr[rac], ed, np.minimum(vel * 2, 1), 45)
    W[W < .012] = 0; W /= W.sum(1, keepdims=True); np.savez(ca, W=W, firma=firma); escribe_pesos(o, W, [h[0] for h in H]); return W

def escribe_pesos(o, W, nombres):
    for j, n in enumerate(nombres):
        g = o.vertex_groups.new(name=n); q = np.round(W[:, j] * 1000).astype(int); s = np.argsort(q, kind='stable'); u, ini = np.unique(q[s], return_index=True); fin = np.r_[ini[1:], len(s)]
        for a, b, x in zip(ini, fin, u):
            if x > 0: g.add(s[a:b].tolist(), x / 1000, 'REPLACE')

def a_hueso(o, arm, h):
    b = arm.data.bones[h]; o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = h; o.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()

def baja_cabeza(P):
    M = Matrix.Translation((0, 0, DZ)); por_malla = [P['cabeza'], P['ceja_L'], P['ceja_R'], P['lengua']] + P['dientes']
    for o in por_malla: o.data.transform(M, shape_keys=True)
    for n in ('ojo_', 'parpado_', 'parpado_inf_'):
        for l in 'LR': P[n + l].location.z += DZ
    bpy.context.view_layer.update()

def build_mono(col):
    t0 = time.time(); P = K.build_cabeza(col); baja_cabeza(P); arm = crea_rig(col); C = campo_cuerpo(); V, Q = surface_nets(C.F, C.lo, C.h); bm = a_malla_bm(V, Q, 2); o = K.obj('mono_cuerpo', bm, col, [P['cabeza'].data.materials[0]]); me = o.data
    V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); A = np.abs(V[:, 0]); U = np.c_[A, V[:, 1:]]
    # piel clara: manos, pies y pancita
    d = np.where(A > .30, (U - MUN) @ D - .006, -1); d = np.maximum(d, np.where((V[:, 2] < .16) & (V[:, 1] < .16), .066 - V[:, 2] - .25 * (V[:, 1] + .02), -1))
    d = np.maximum(d, np.where(V[:, 1] < -.03, (1 - np.sqrt((A / .100) ** 2 + ((V[:, 2] - .562) / .118) ** 2)) * .09, -1))
    q = me.attributes.new('d_cara', 'FLOAT', 'POINT'); q.data.foreach_set('value', np.clip(d, -1, 1).astype(np.float32)); q = me.attributes.new('reposo', 'FLOAT_VECTOR', 'POINT'); q.data.foreach_set('vector', V.reshape(-1))
    P['W'] = pon_pesos(o, V, arm); P['V'] = V; P['nom'] = [g.name for g in o.vertex_groups]; o.parent = arm; m = o.modifiers.new('rig', 'ARMATURE'); m.object = arm; m = o.modifiers.new('piel elastica', 'CORRECTIVE_SMOOTH'); m.iterations = 14; m.smooth_type = 'LENGTH_WEIGHTED'; m.use_only_smooth = False; P['cuerpo'] = o; P['rig'] = arm
    cab = P['cabeza']; z = np.empty(len(cab.data.vertices) * 3, np.float32); cab.data.vertices.foreach_get('co', z); z = z.reshape(-1, 3); r = np.hypot(z[:, 0], z[:, 1] - .012)
    f = np.clip((z[:, 2] - .800) / .050, 0, 1); f = np.maximum(f * f * (3 - 2 * f), np.clip((r - .066) / .02, 0, 1)); escribe_pesos(cab, np.c_[1 - f, f], ['cuello', 'cabeza']); cab.parent = arm; m = cab.modifiers.new('rig', 'ARMATURE'); m.object = arm
    for l, s in (('L', 1), ('R', -1)):
        P['ojo_' + l].rotation_euler = (0, 0, s * math.radians(7)); a_hueso(P['ojo_' + l], arm, 'ojo.' + l)
        for n in ('parpado_', 'parpado_inf_', 'ceja_'): a_hueso(P[n + l], arm, 'cabeza')
    for q in [P['lengua']] + P['dientes']: a_hueso(q, arm, 'cabeza')
    print('CUERPO verts', len(V), 'z min %.4f' % V[:, 2].min(), 'segundos %.0f' % (time.time() - t0)); return P

# ---------------------------------------------------------------- poses de prueba (giros en ejes del mundo, en orden de padre a hijo)
def gira(arm, h, eje, g):
    pb = arm.pose.bones[h]; bpy.context.view_layer.update(); M = pb.matrix.copy(); p = M.to_translation(); pb.matrix = Matrix.Translation(p) @ Matrix.Rotation(math.radians(g), 4, eje) @ Matrix.Translation(-p) @ M; bpy.context.view_layer.update()
def cierra(arm, l, g, pulgar=20):
    for n in DEDOS:
        for k in ('', '2'): arm.pose.bones[n + k + l].rotation_euler.x = math.radians(g if n != 'pulgar' else pulgar)
def pose(arm, n):
    for b in arm.pose.bones: b.rotation_euler = (0, 0, 0); b.location = (0, 0, 0)
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)); lados = (('.L', 1), ('.R', -1))
    if n == 'relajado':
        for l, s in lados: gira(arm, 'clavicula' + l, Y, s * 5); gira(arm, 'brazo' + l, Y, s * 27); gira(arm, 'antebrazo' + l, Y, s * 10); gira(arm, 'antebrazo' + l, X, -14); cierra(arm, l, 14, 8)
    if n == 'arriba':
        for l, s in lados: gira(arm, 'clavicula' + l, Y, -s * 24); gira(arm, 'brazo' + l, Y, -s * 62); gira(arm, 'antebrazo' + l, Y, -s * 38)
    if n == 'frente':
        for l, s in lados: gira(arm, 'clavicula' + l, Z, -s * 16); gira(arm, 'brazo' + l, Y, s * 12); gira(arm, 'brazo' + l, X, -38); gira(arm, 'antebrazo' + l, X, -72); gira(arm, 'antebrazo' + l, Z, -s * 22); cierra(arm, l, 38, 25)
    if n == 'sentado':
        for l, s in lados: gira(arm, 'muslo' + l, X, -84); gira(arm, 'pierna' + l, X, 80); gira(arm, 'brazo' + l, Y, s * 20); gira(arm, 'brazo' + l, X, -22); gira(arm, 'antebrazo' + l, X, -40)
        gira(arm, 'cola1', X, 30)
    if n == 'camina':
        for l, s in lados: gira(arm, 'muslo' + l, X, -s * 32); gira(arm, 'pierna' + l, X, 12 if s > 0 else 38); gira(arm, 'brazo' + l, Y, s * 24); gira(arm, 'brazo' + l, X, s * 24); gira(arm, 'antebrazo' + l, X, -20)
    bpy.context.view_layer.update()
def estira(o):
    """Alargamiento de cada arista frente al reposo."""
    e = np.empty(len(o.data.edges) * 2, np.int32); o.data.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', a); a = a.reshape(-1, 3)
    ap = [m for m in o.modifiers if m.type in ('SOLIDIFY', 'MASK')]
    for m in ap: m.show_viewport = False
    m = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); b = np.empty(a.size, np.float32); m.vertices.foreach_get('co', b); b = b.reshape(-1, 3)
    for m in ap: m.show_viewport = True
    L0 = np.linalg.norm(a[e[:, 0]] - a[e[:, 1]], axis=1); L1 = np.linalg.norm(b[e[:, 0]] - b[e[:, 1]], axis=1); ok = L0 > HB * .3
    x = L1[ok] / L0[ok]; i = x.argmax(); return 'max %.2f  p99.9 %.2f  >2x: %d  peor en %s' % (x.max(), np.percentile(x, 99.9), (x > 2).sum(), np.round(a[e[ok][i, 0]], 2))

def escena_prueba(mu, rx=900, ry=1100):
    sc = bpy.context.scene; piv = Vector((0, 0, .66)); cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); cd.lens = 85; sc.camera = cam
    def luz(loc, e, s, c): l = bpy.data.lights.new('l', 'AREA'); l.energy, l.size, l.color = e, s, c; o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (piv - o.location).to_track_quat('-Z', 'Y').to_euler()
    luz((-1.5, -2.4, 2.3), 75, 1.4, (1, .90, .78)); luz((2.0, -1.8, 1.2), 26, 1.8, (1, .86, .76)); luz((-1.5, 1.5, 2.0), 26, .8, (1, .80, .45)); luz((1.6, 1.4, 1.9), 24, .8, (.45, .65, 1))
    bm = bmesh.new(); bmesh.ops.create_grid(bm, size=4); K.obj('piso', bm, sc.collection, [K.mat_liso('piso', (.20, .185, .175), .8)])
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.52, 0.50, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .35
    sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'OPTIX'
    sc.cycles.device = 'GPU'; sc.cycles.samples = mu; sc.cycles.use_denoising = True; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.resolution_x, sc.render.resolution_y = rx, ry; sc.render.use_persistent_data = True; return cam
def mira(cam, ang, zoom=1.0, piv=(0, 0, .655), el=4):
    az, el = math.radians(ang), math.radians(el); piv = Vector(piv); cam.location = piv + 4.05 / zoom * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))); cam.rotation_euler = (piv - cam.location).to_track_quat('-Z', 'Y').to_euler()

if __name__ == '__main__':
    av = sys.argv[sys.argv.index('--') + 1:]; carp, pre, mu, vistas = av[0], av[1], int(av[2]), av[3].split(',')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    col = bpy.data.collections.new('mono'); bpy.context.scene.collection.children.link(col); P = build_mono(col)
    if os.environ.get('ROPA', '1') == '1': import ropa_v4; ropa_v4.build_playera(P, col); ropa_v4.build_jogger(P, col)
    cam = escena_prueba(mu)
    for i, v in enumerate(vistas):
        v = v.split(':'); p = v[1] if len(v) > 1 else 'reposo'; pose(P['rig'], p); print('POSE', p, estira(P['cuerpo']), '| PLAYERA ' + estira(P['playera']) + ' | JOGGER ' + estira(P['jogger']) if 'playera' in P else '')
        if len(v) > 2 and v[2] == 'mano': mira(cam, float(v[0]), 4.2, tuple(P['rig'].pose.bones['mano.L'].tail), 8)
        elif len(v) > 2 and v[2] == 'torso': mira(cam, float(v[0]), 2.5, (0, 0, .64), 6)
        elif len(v) > 2 and v[2] == 'piernas': mira(cam, float(v[0]), 2.3, (0, 0, .28), 6)
        elif len(v) > 2 and v[2] == 'pie': mira(cam, float(v[0]), 3.4, (0, -.03, .10), 22)
        else: mira(cam, float(v[0]), float(v[2]) if len(v) > 2 else 1.0)
        bpy.context.scene.render.filepath = os.path.join(carp, '%s%d.png' % (pre, i)); bpy.ops.render.render(write_still=True)
    if os.environ.get('GUARDA'): pose(P['rig'], os.environ.get('POSE', 'relajado')); mira(cam, 0); bpy.ops.wm.save_as_mainfile(filepath=os.environ['GUARDA'])
