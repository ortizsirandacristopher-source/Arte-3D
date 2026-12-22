# Ropa v4: prendas propias (no cascaras recortadas del cuerpo). Playera negra: corte holgado, cuello acanalado, dobladillos con puntada, costuras de sisa y costado, logo en la tela.
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
import cara_v4 as K, cuerpo_v4 as B
from superficie_sdf import smin, surface_nets, a_malla_bm, ruido
DIR = os.path.dirname(os.path.abspath(__file__)); LOGO = os.path.join(DIR, 'assets', 'logo_sierax_oro.jpeg')
EJE = B.nz(B.COD - B.HOM); L_MANGA = .138                                   # largo de manga desde el hombro
suave = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
def lado(V): return np.c_[np.abs(V[:, 0]), V[:, 1:]]
# distancias (positivas = tela) a cada orilla
def s_bajo(V): return V[:, 2] - (.436 + .072 * suave((V[:, 1] + .02) / .12))
def brazo(V):
    """Avance a lo largo del brazo y si el punto es de la manga (cerca del eje del brazo)."""
    q = lado(V) - B.HOM; t = q @ EJE; return t, (np.linalg.norm(q - t[:, None] * EJE, axis=1) < .100) & (lado(V)[:, 0] > .17)
def s_manga(V): t, m = brazo(V); return np.where(m, L_MANGA - t, 1.0)
def s_cuello(V): return np.where(V[:, 2] > .70, (np.sqrt((V[:, 0] / .079) ** 2 + ((V[:, 1] - .009) / .083) ** 2) - 1) * .080, 1.0)      # ovalo corrido hacia la nuca

def corta(bm, fs):
    """Corta la malla por la linea fs=0 (orilla limpia, no escalonada) y quita lo negativo."""
    bm.verts.ensure_lookup_table(); val = dict(zip(bm.verts, fs(np.array([v.co for v in bm.verts])))); cero = set()
    for e in list(bm.edges):
        a, b = e.verts; x, y = val[a], val[b]
        if (x < 0) != (y < 0) and abs(x - y) < .2:
            t = x / (x - y)
            if t < .12: val[a] = 0.; cero.add(a); continue
            if t > .88: val[b] = 0.; cero.add(b); continue
            _, n = bmesh.utils.edge_split(e, a, t); val[n] = 0.; cero.add(n)
    for f in list(bm.faces):
        z = [v for v in f.verts if v in cero]
        if len(z) == 2 and not any(set(e.verts) == set(z) for e in f.edges) and any(val[v] < -1e-9 for v in f.verts): bmesh.utils.face_split(f, z[0], z[1])
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if min(val[v] for v in f.verts) < -1e-9], context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')

def contorno(V, E, s, nivel, eje, centro, filtro, n):
    """Linea s=nivel sobre la malla, ordenada por angulo alrededor de 'eje' y remuestreada a n puntos iguales. Devuelve puntos e indice del vertice cercano."""
    a, b = E[:, 0], E[:, 1]; m = ((s[a] < nivel) != (s[b] < nivel)) & filtro[a] & filtro[b]; a, b = a[m], b[m]; t = ((nivel - s[a]) / (s[b] - s[a]))[:, None]; P = V[a] * (1 - t) + V[b] * t
    e1 = B.nz(np.cross(eje, (0, 1, .01) if abs(eje[1]) < .9 else (1, 0, 0))); e2 = np.cross(eje, e1); q = P - centro; an = np.arctan2(q @ e2, q @ e1); o = np.argsort(an); P, an = P[o], an[o]
    g = np.linspace(-math.pi, math.pi, 181)[:-1]; R = np.array([np.interp(g, an, P[:, k], period=2 * math.pi) for k in range(3)]).T
    for _ in range(3): R = (np.roll(R, 1, 0) + 2 * R + np.roll(R, -1, 0)) / 4
    C = np.r_[R, R[:1]]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; u = np.linspace(0, d[-1], n + 1)[:-1]; return np.array([np.interp(u, d, C[:, k]) for k in range(3)]).T, d[-1]

def mat_tela():
    k = K.Nodos('playera_negra_v4'); b = k.b; rep = k.attr('reposo', 'Vector')
    c = k.mezcla(k.rango(k.ruido(30, 3), .3, .7), (.0125, .0125, .0145), (.0185, .0185, .0215))
    cos = k.rango(k.attr('costura'), .0024, .0004); dob = k.rango(k.attr('orilla'), .0150, .0135)
    sp = k.N.new('ShaderNodeSeparateXYZ'); k.L.new(rep, sp.inputs[0]); x, y, z = sp.outputs; T = .088
    cm = k.N.new('ShaderNodeCombineXYZ'); k.L.new(k.mate('ADD', k.mate('DIVIDE', k.mate('SUBTRACT', x, .066), T), .5), cm.inputs[0]); k.L.new(k.mate('ADD', k.mate('DIVIDE', k.mate('SUBTRACT', z, .668), T), .5), cm.inputs[1])
    im = k.N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(LOGO); im.extension = 'CLIP'; k.L.new(cm.outputs[0], im.inputs[0]); bw = k.N.new('ShaderNodeRGBToBW'); k.L.new(im.outputs['Color'], bw.inputs[0])
    lg = k.mate('MULTIPLY', k.rango(bw.outputs[0], .06, .20), k.rango(y, -.02, -.04)); lg = k.mate('MULTIPLY', lg, im.outputs['Alpha'])
    k.L.new(k.mezcla(lg, c, im.outputs['Color']), b.inputs['Base Color']); k.L.new(k.mate('MULTIPLY', lg, .55), b.inputs['Metallic']); k.L.new(k.rango(lg, 0, 1, .86, .38), b.inputs['Roughness'])
    k.L.new(k.rango(lg, 0, 1, .45, 0), b.inputs['Sheen Weight']); b.inputs['Sheen Roughness'].default_value = .5; b.inputs['Sheen Tint'].default_value = (.62, .62, .72, 1); b.inputs['Specular IOR Level'].default_value = .25
    h = k.mate('ADD', k.mate('MULTIPLY', k.ruido(1300, 1), .16), k.mate('MULTIPLY', k.ruido(420, 2), .10)); h = k.mate('ADD', h, k.mate('SUBTRACT', k.mate('MULTIPLY', dob, .55), k.mate('MULTIPLY', cos, .9))); h = k.mate('ADD', h, k.mate('MULTIPLY', lg, .35))
    bp = k.N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .0014; bp.inputs['Strength'].default_value = .8; k.L.new(h, bp.inputs['Height']); k.L.new(bp.outputs['Normal'], b.inputs['Normal']); return k.m

def malla_np(o):
    me = o.data; V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get('vertices', E); N = np.empty(len(V), np.float32); me.vertices.foreach_get('normal', N); return V.reshape(-1, 3), E.reshape(-1, 2), N.reshape(-1, 3)
def cercanos(Vref, Q):
    kd = KDTree(len(Vref)); [kd.insert(p, i) for i, p in enumerate(Vref.tolist())]; kd.balance(); return np.array([kd.find(q)[1] for q in Q.tolist()])
def viste(o, P, W):
    B.escribe_pesos(o, W, P['nom']); o.parent = P['rig']; m = o.modifiers.new('rig', 'ARMATURE'); m.object = P['rig']

def banda(nombre, R, Nm, dentro, ancho, grueso, canales, col, mat, bvh=None):
    """Tira tejida cerrada que sigue la orilla R: perfil redondeado, con canales de resorte."""
    n = len(R); ph = np.linspace(0, 2 * math.pi, 13)[:-1]; bm = bmesh.new(); an = []; ws = np.linspace(-1, 1, 9); emp = np.zeros((n, 9, 3))
    if bvh:                                                              # la tira se apoya POR FUERA de la piel: donde la tocaria, se levanta
        for i in range(n):
            for a, w in enumerate(ws):
                q = Vector(R[i] + dentro[i] * ((w * .5 + .5) * ancho - .0045)); h_, nn, _, _ = bvh.find_nearest(q); falta = grueso + .0016 - (q - h_).dot(nn)
                if falta > 0: emp[i, a] = np.array(nn) * falta
        for _ in range(14): emp = (np.roll(emp, 1, 0) + 2 * emp + np.roll(emp, -1, 0)) / 4
    for i in range(n):
        c = .5 + .5 * math.cos(2 * math.pi * canales * i / n); fila = []
        for q in ph:
            w = math.copysign(abs(math.cos(q)) ** .6, math.cos(q)); h = math.copysign(abs(math.sin(q)) ** .75, math.sin(q)) * (grueso * (.72 + .28 * c)); u = (w * .5 + .5) * ancho - .0045
            fila.append(bm.verts.new(R[i] + dentro[i] * u + Nm[i] * (h + .0004 + .14 * max(u, 0)) + np.array([np.interp(w, ws, emp[i, :, e]) for e in range(3)]))) 
        an.append(fila)
    for i in range(n):
        a, b = an[i], an[(i + 1) % n]
        for j in range(12): bm.faces.new((a[j], b[j], b[(j + 1) % 12], a[(j + 1) % 12]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return K.obj(nombre, bm, col, [mat])

def puntadas(lineas, col, mat, nombre, alto=.0005):
    bm = bmesh.new()
    for R, Nm, largo in lineas:                                          # una puntada por cada par de puntos
        n = len(R)
        for i in range(0, n - 1, 2):
            a, b = R[i], R[i + 1]; t = B.nz(b - a); nn = B.nz(Nm[i]); l = np.cross(t, nn); f0 = None
            for q, rr in ((0, .25), (.2, 1), (.8, 1), (1, .25)):
                c = a + (b - a) * q + nn * (alto + .0004 * rr); fila = [bm.verts.new(c + (l * math.cos(g) + nn * math.sin(g) * .8) * .00085 * rr) for g in np.linspace(0, 2 * math.pi, 7)[:-1]]
                if f0: [bm.faces.new((f0[j], f0[(j + 1) % 6], fila[(j + 1) % 6], fila[j])) for j in range(6)]
                f0 = fila
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return K.obj(nombre, bm, col, [mat])

def campo_playera(X, Y, Z, Fb):
    A = np.abs(X); el = lambda c, e: K.elip(X, Y, Z, c, e)
    F = smin(el((0, -.014, .500), (.166, .158, .175)), el((0, .000, .690), (.126, .110, .115)), .08)          # cae recta desde la pancita
    ab = EJE; t = np.clip((A - B.HOM[0]) * ab[0] + (Y - B.HOM[1]) * ab[1] + (Z - B.HOM[2]) * ab[2], -.04, .19); mg = np.sqrt((A - B.HOM[0] - t * ab[0]) ** 2 + (Y - B.HOM[1] - t * ab[1]) ** 2 + (Z - B.HOM[2] - t * ab[2]) ** 2) - (.0635 + .035 * np.maximum(t, 0))
    F = smin(F, mg, .035); return smin(F, Fb - .0105, .012)

def build_playera(P, col):
    C = B.campo_cuerpo(cola=False); i0 = [int(round((a - C.lo[k]) / C.h)) for k, a in enumerate((-.31, C.lo[1], .40))]; i1 = [int(round((a - C.lo[k]) / C.h)) for k, a in enumerate((.31, .19, C.lo[2] + (C.n[2] - 1) * C.h))]; sl = tuple(slice(a, b + 1) for a, b in zip(i0, i1))
    Fb = C.F[sl]; X, Y, Z = C._P(sl); lo = C.lo + np.array(i0) * C.h
    F = campo_playera(X, Y, Z, Fb); V, Q = surface_nets(F.astype(np.float32), lo, C.h); bm = a_malla_bm(V, Q, 3)
    for f in (s_bajo, s_manga, s_cuello): corta(bm, f)
    o = K.obj('playera', bm, col, [mat_tela()]); V, E, N = malla_np(o)
    # caida de la tela: pliegues que nacen en la axila, ondas suaves abajo
    U = lado(V); ax = U - np.array((.150, -.002, .640)); r = np.linalg.norm(ax, axis=1); an = np.arctan2(ax[:, 2], np.hypot(ax[:, 0], ax[:, 1]) * np.sign(ax[:, 0] + 1e-6)); giro = np.arctan2(V[:, 0], -V[:, 1]); fr = np.where(V[:, 1] < 0, 1., 1.35)
    d = .0030 * fr * np.exp(-((r - .055) / .050) ** 2) * np.sin(an * 7.5 + fr * 1.3) + .0034 * suave((.575 - V[:, 2]) / .10) * np.sin(giro * 7 + 1.7 * np.sin(giro * 2 + .6)) + .0022 * ruido(*V.T, 13.0, 5)
    d = np.maximum(d, -.0035) * suave(s_cuello(V) / .05); V = V + N * d[:, None].astype(np.float32); o.data.vertices.foreach_set('co', V.reshape(-1)); o.data.update()
    sb, sm, sc = s_bajo(V), s_manga(V), s_cuello(V); U = lado(V); dl = (U - B.HOM) @ EJE; costura = np.minimum(np.where(V[:, 2] > .648, np.abs(U[:, 0] - .143 - .10 * (V[:, 2] - .74)), 1), np.where((U[:, 0] < .175) & (V[:, 2] < .650), np.abs(V[:, 1] - .004), 1)); costura = np.where((U[:, 0] < .09), 1, costura)
    for n, v in (('orilla', np.minimum(sb, sm)), ('costura', costura)): q = o.data.attributes.new(n, 'FLOAT', 'POINT'); q.data.foreach_set('value', v.astype(np.float32))
    q = o.data.attributes.new('reposo', 'FLOAT_VECTOR', 'POINT'); q.data.foreach_set('vector', V.reshape(-1).astype(np.float32))
    # pesos: los del cuerpo debajo, suavizados; el bajo cuelga de la cadera y casi no sigue a los muslos
    j = {n: i for i, n in enumerate(P['nom'])}; W = P['W'][cercanos(P['V'], V)].copy()
    for l in ('.L', '.R'): m = W[:, j['muslo' + l]] * .7; W[:, j['muslo' + l]] -= m; W[:, j['cadera']] += m
    # la boca de la manga es un aro que sigue al brazo entero (peso solo segun el avance t); el estiron se reparte en axila y costado; el pecho (logo) casi no se mueve
    tb, mm = brazo(V); tc, mc = brazo(P['V']); fijo = mm & (tb > L_MANGA - .020); bins = np.linspace(.02, .19, 18)
    for s in (1, -1):
        q = mc & (P['V'][:, 0] * s > 0); k = np.digitize(tc[q], bins); T_ = np.array([P['W'][q][k == b].mean(0) if (k == b).any() else P['W'][q].mean(0) for b in range(len(bins) + 1)]); h = fijo & (V[:, 0] * s > 0); c = np.r_[bins[0] - .005, bins + .005]
        for w in range(W.shape[1]): W[h, w] = np.interp(tb[h], c, T_[:, w])
    # placa del logo (y su espejo): solo sigue al pecho y a la espalda, nunca a los brazos
    dlg = np.hypot(np.abs(V[:, 0]) - .066, V[:, 2] - .668); lg = (dlg < .052) & (V[:, 1] < -.02); tz = suave((V[:, 2] - .56) / .16); W[lg] = 0; W[lg, j['pecho']] = tz[lg]; W[lg, j['espalda']] = 1 - tz[lg]
    bj = s_bajo(V) < .035; Wb = W[bj]; Wb[:, [i for n, i in j.items() if n.split('.')[0] in ('clavicula', 'brazo', 'antebrazo')]] = 0; W[bj] = Wb / np.maximum(Wb.sum(1, keepdims=True), 1e-6)      # dobladillo y cuello siguen al cuerpo que tienen debajo
    vel = np.where(fijo | lg | bj | (s_cuello(V) < .022), 0, 1); paso = .0075; cel = np.floor((V - V.min(0)) / paso).astype(np.int64)      # la axila reparte el estiron en mucha tela; la boca de la manga sigue al brazo
    _, rac = np.unique(((cel[:, 0] * 4096 + cel[:, 1]) * 4096 + cel[:, 2]) * 64 + W.argmax(1), return_inverse=True); cu_ = np.bincount(rac); Wr = np.stack([np.bincount(rac, W[:, q]) / cu_ for q in range(W.shape[1])], 1).astype(np.float32)
    er = np.unique(np.sort(rac[E], axis=1), axis=0); er = er[er[:, 0] != er[:, 1]]; W = B.difunde(B.difunde(Wr, er, np.bincount(rac, vel) / cu_, 800)[rac], E, vel, 30); W[W < .01] = 0; W /= W.sum(1, keepdims=True); viste(o, P, W); m = o.modifiers.new('tela elastica', 'CORRECTIVE_SMOOTH'); m.iterations = 60; m.smooth_type = 'LENGTH_WEIGHTED'; m.use_pin_boundary = True
    m = o.modifiers.new('grosor', 'SOLIDIFY'); m.thickness = .0030; m.offset = -1; P['playera'] = o
    # orillas: cuello acanalado y puntadas
    _, E, N = malla_np(o); todo = np.ones(len(V), bool); arriba = V[:, 2] > .70; up = np.array((0, 0, 1.)); m_rib = K.mat_liso('playera_cuello_v4', (.0125, .0125, .0145), .85, Sheen_Weight=.45, Sheen_Roughness=.5); m_hilo = K.mat_liso('playera_hilo_v4', (.040, .040, .047), .6)
    def linea(s, niv, eje, cen, fil, n): R, L = contorno(V, E, s, niv, eje, cen, fil, n); return R, N[cercanos(V, R)], L
    R, Nm, L = linea(sc, .0015, up, np.array((0, .002, .78)), arriba, 660)
    for _ in range(30): Nm = (np.roll(Nm, 1, 0) + Nm + np.roll(Nm, -1, 0)) / 3
    Nm /= np.linalg.norm(Nm, axis=1)[:, None]; tg = np.roll(R, -1, 0) - np.roll(R, 1, 0); tg /= np.linalg.norm(tg, axis=1)[:, None]; de = np.cross(tg, Nm); de *= np.sign(((np.array((0, .002, 0)) - R * (1, 1, 0)) * de).sum(1))[:, None]
    cu = banda('playera_cuello', R, Nm, de, .0190, .0030, 110, col, m_rib, BVHTree.FromPolygons(P['V'].tolist(), [tuple(q.vertices) for q in P['cuerpo'].data.polygons])); lin = [linea(sc, .0055, up, np.array((0, .002, .78)), arriba, 2 * int(L / .0068))]
    LB = contorno(V, E, sb, .0115, up, np.zeros(3), todo, 10)[1]; lin += [linea(sb, x, up, np.zeros(3), V[:, 2] < .60, 2 * int(LB / .0068)) for x in (.0092, .0122)]
    for s in (1, -1): ej = EJE * (s, 1, 1); ce = B.HOM * (s, 1, 1) + ej * L_MANGA; fi = (V[:, 0] * s > .17) & brazo(V)[1]; lin += [linea(sm, x, ej, ce, fi, 104) for x in (.0092, .0122)]
    pu = puntadas(lin, col, m_hilo, 'playera_puntadas')
    for q in (cu, pu): Vq = malla_np(q)[0]; viste(q, P, W[cercanos(V, Vq)])
    # la piel bien tapada no se dibuja: imposible que atraviese la tela
    Vb = P['V']; tap = (s_bajo(Vb) > .030) & (s_manga(Vb) > .030) & (s_cuello(Vb) > .012) & (Vb[:, 1] < .115 + .5 * np.maximum(Vb[:, 2] - .53, 0)) & (np.abs(Vb[:, 0]) < .30); b = P['cuerpo']; g = b.vertex_groups.new(name='tapado_playera'); g.add(np.nonzero(tap)[0].tolist(), 1, 'REPLACE')
    m = b.modifiers.new('oculta bajo playera', 'MASK'); m.vertex_group = g.name; m.invert_vertex_group = True; print('PLAYERA CUERPO verts', len(V), 'cuello', round(L, 3), 'bajo', round(LB, 3)); return o

# ================================================================ JOGGER SALVIA
Z_PUNO = .108                                                              # donde la pierna entra al puno
SALVIA = ((.235, .300, .190), (.300, .372, .245))
def trilineal(C, F, V):
    q = (V - C.lo) / C.h; i = np.clip(np.floor(q).astype(int), 0, np.array(F.shape) - 2); f = q - i; r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + F[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c] * np.abs(1 - a - f[:, 0]) * np.abs(1 - b - f[:, 1]) * np.abs(1 - c - f[:, 2])
    return r

def mat_jogger():
    k = K.Nodos('jogger_salvia_v4'); b = k.b
    c = k.mezcla(k.rango(k.ruido(24, 3), .3, .7), *SALVIA); c = k.mezcla(k.mate('MULTIPLY', k.rango(k.ruido(900, 1), .45, .70), .35), c, (.40, .46, .35))
    cos = k.rango(k.attr('costura'), .0024, .0004); c = k.mezcla(k.mate('MULTIPLY', cos, .55), c, (.12, .16, .095)); k.L.new(c, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .88; b.inputs['Sheen Weight'].default_value = .5; b.inputs['Sheen Roughness'].default_value = .5; b.inputs['Sheen Tint'].default_value = (.85, .95, .78, 1); b.inputs['Specular IOR Level'].default_value = .2
    h = k.mate('ADD', k.mate('MULTIPLY', k.ruido(1100, 1), .20), k.mate('MULTIPLY', k.ruido(360, 2), .16)); h = k.mate('SUBTRACT', h, k.mate('MULTIPLY', cos, .9))
    bp = k.N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .0014; bp.inputs['Strength'].default_value = .8; k.L.new(h, bp.inputs['Height']); k.L.new(bp.outputs['Normal'], b.inputs['Normal']); return k.m

def tubo(bm, R, Nm, r, cerrado, canales=0):
    """Cordon de radio r por los puntos R (Nm = normal de la tela)."""
    n = len(R); an = []
    for i in range(n):
        a, b = (R[(i - 1) % n], R[(i + 1) % n]) if cerrado else (R[max(i - 1, 0)], R[min(i + 1, n - 1)]); t = B.nz(b - a); nn = B.nz(Nm[i] - t * (Nm[i] @ t)); l = np.cross(t, nn); rr = r * (1 + (.14 * math.cos(2 * math.pi * canales * i / n) if canales else 0))
        an.append([bm.verts.new(R[i] + (l * math.cos(g) + nn * math.sin(g)) * rr) for g in np.linspace(0, 2 * math.pi, 11)[:-1]])
    for i in range(n if cerrado else n - 1): [bm.faces.new((an[i][j], an[i][(j + 1) % 10], an[(i + 1) % n][(j + 1) % 10], an[(i + 1) % n][j])) for j in range(10)]
    if not cerrado: bm.faces.new(an[0]); bm.faces.new(an[-1])

def puno(s, bvh, col, mat):
    """Puno tejido: tira que abraza el tobillo (radio medido sobre la piel), con canales y borde redondeado."""
    n = 288; bm = bmesh.new(); an = []; cx, cy = s * .094, .008; perf = [(.0, .001), (.0, .0040), (.10, .0062), (.14, .0098), (.2, .0118), (.5, .0122), (.8, .0116), (.94, .0098), (1., .0070), (1., .0020)]
    rad = np.zeros((n, len(perf)))
    for i in range(n):
        g = 2 * math.pi * i / n; d = Vector((math.cos(g), math.sin(g), 0))
        for j, (u, _) in enumerate(perf): z = Z_PUNO + .0040 - u * .0345 + .010 * u * max(-d.y, 0); h = bvh.ray_cast(Vector((cx, cy, z)), d); rad[i, j] = (h[3] or .055)
    for _ in range(10): rad = (np.roll(rad, 1, 0) + 2 * rad + np.roll(rad, -1, 0)) / 4
    for i in range(n):
        g = 2 * math.pi * i / n; c = .5 + .5 * math.cos(g * 48); fila = []
        for j, (u, o) in enumerate(perf): z = Z_PUNO + .0040 - u * .0345 + .010 * u * max(-math.sin(g), 0); R = rad[i, j] + o - (.0016 * (1 - c) if .003 < o else 0); fila.append(bm.verts.new((cx + math.cos(g) * R, cy + math.sin(g) * R, z)))
        an.append(fila)
    for i in range(n): a, b = an[i], an[(i + 1) % n]; [bm.faces.new((a[j], b[j], b[j + 1], a[j + 1])) for j in range(len(perf) - 1)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return K.obj('jogger_puno_' + ('L' if s > 0 else 'R'), bm, col, [mat])

def build_jogger(P, col):
    C = B.campo_cuerpo(cola=False); Cc = B.campo_cuerpo(cola=True); k1 = int(round((.60 - C.lo[2]) / C.h)); i0, i1 = [int(round((a - C.lo[0]) / C.h)) for a in (-.30, .30)]; j1 = int(round((.24 - C.lo[1]) / C.h)); sl = (slice(i0, i1 + 1), slice(0, j1), slice(0, k1)); X, Y, Z = C._P(sl); Fb = C.F[sl]; lo = C.lo + np.array((i0, 0, 0)) * C.h
    A = np.abs(X); F = K.elip(X, Y, Z, (0, .000, .430), (.172, .134, .130)); pts = np.array(B.curva([np.array(p, float) for p in ((.083, .004, .420, .094), (.0965, -.008, .250, .0850), (.0985, .002, .160, .0785), (.0965, .006, .126, .0690), (.094, .008, .096, .0580))], 26)); L = np.full(X.shape, 9., np.float32)
    for p, q in zip(pts[:-1], pts[1:]):
        d = q[:3] - p[:3]; t = np.clip(((A - p[0]) * d[0] + (Y - p[1]) * d[1] + (Z - p[2]) * d[2]) / (d @ d), 0, 1); L = np.minimum(L, np.sqrt((A - p[0] - t * d[0]) ** 2 + (Y - p[1] - t * d[1]) ** 2 + (Z - p[2] - t * d[2]) ** 2) - p[3] - t * (q[3] - p[3]))
    F = smin(F, L, .040); F = smin(F, Fb - .0085, .010)
    hem = Z - (.436 + .072 * suave((Y + .02) / .12)); w = suave((hem + .030) / .030); Fp = campo_playera(X, Y, Z, Fb); F = F * (1 - w) + np.maximum(F, Fp + .0062) * w      # donde entra bajo la playera, se pega y no la empuja
    V, Q = surface_nets(F.astype(np.float32), lo, C.h); bm = a_malla_bm(V, Q, 3); s_cola = lambda V: np.where(V[:, 1] > .05, trilineal(Cc, Cc.F, V) - .0025, 1.); s_puno = lambda V: V[:, 2] - Z_PUNO; s_cint = lambda V: .045 - s_bajo(V)
    for f in (s_puno, s_cint, s_cola): corta(bm, f)
    o = K.obj('jogger', bm, col, [mat_jogger()]); V, E, N = malla_np(o); U = lado(V)
    # caida: la tela se amontona sobre el puno, arrugas detras de la rodilla y abanico desde la entrepierna
    an = np.arctan2(U[:, 1] - .004, U[:, 0] - .095); baja = np.exp(-((V[:, 2] - .150) / .032) ** 2); rod = np.exp(-((V[:, 2] - .245) / .035) ** 2) * suave((U[:, 1] + .01) / .05)
    ing = U - np.array((.020, -.09, .335)); ri = np.linalg.norm(ing, axis=1); ai = np.arctan2(ing[:, 2], ing[:, 0])
    d = .0036 * baja * np.sin(V[:, 2] * 235 + 1.5 * np.sin(an * 2 + V[:, 0] * 9) + an) + .0026 * rod * np.sin(V[:, 2] * 210 + 1.2 * np.sin(an * 1.5)) + .0016 * suave(ri / .05) * np.exp(-((ri - .085) / .040) ** 2) * np.sin(ai * 3.2 + 1.1) * (V[:, 1] < 0) + .0022 * ruido(*V.T, 12.0, 8)
    lib = suave((V[:, 2] - Z_PUNO) / .018) * suave((-s_bajo(V) - .002) / .03) * suave(s_cola(V) / .02); d = np.maximum(d, -.0032) * lib; V = V + N * d[:, None].astype(np.float32); o.data.vertices.foreach_set('co', V.reshape(-1)); o.data.update()
    U = lado(V); lat = np.where((U[:, 0] > .10) & (V[:, 2] < .46), np.abs(V[:, 1] - .006), 1); ent = np.where((U[:, 0] < .09) & (V[:, 2] < .345), np.abs(V[:, 1] - .004), 1); cen = np.where((V[:, 2] > .30), np.abs(V[:, 0]), 1)
    bol = np.where((V[:, 1] < .004) & (V[:, 2] < .425) & (V[:, 2] > .335), np.abs(U[:, 0] - (.112 + .52 * (.425 - V[:, 2]))) * .9, 1); costura = np.minimum(np.minimum(lat, ent), np.minimum(cen, bol))
    for n, v in (('orilla', s_puno(V)), ('costura', costura)): q = o.data.attributes.new(n, 'FLOAT', 'POINT'); q.data.foreach_set('value', v.astype(np.float32))
    q = o.data.attributes.new('reposo', 'FLOAT_VECTOR', 'POINT'); q.data.foreach_set('vector', V.reshape(-1).astype(np.float32))
    W = P['W'][cercanos(P['V'], V)].copy(); vel = np.where((V[:, 2] < Z_PUNO + .012) | (s_cola(V) < .006), .0, .12 + .88 * suave((.115 - U[:, 0]) / .05) * suave((V[:, 2] - .20) / .05))
    cel = np.floor((V - V.min(0)) / .0075).astype(np.int64); _, rac = np.unique(((cel[:, 0] * 4096 + cel[:, 1]) * 4096 + cel[:, 2]) * 64 + W.argmax(1), return_inverse=True); cu_ = np.bincount(rac); Wr = np.stack([np.bincount(rac, W[:, q]) / cu_ for q in range(W.shape[1])], 1).astype(np.float32)      # la entrepierna reparte el paso en mucha tela
    er = np.unique(np.sort(rac[E], axis=1), axis=0); er = er[er[:, 0] != er[:, 1]]; W = B.difunde(B.difunde(Wr, er, np.bincount(rac, vel) / cu_, 160)[rac], E, np.minimum(vel * 3, 1) * (vel > 0), 30); W[W < .01] = 0; W /= W.sum(1, keepdims=True); viste(o, P, W)
    m = o.modifiers.new('tela elastica', 'CORRECTIVE_SMOOTH'); m.iterations = 40; m.smooth_type = 'LENGTH_WEIGHTED'; m.use_pin_boundary = True; m = o.modifiers.new('grosor', 'SOLIDIFY'); m.thickness = .0028; m.offset = -1; P['jogger'] = o
    _, E, N = malla_np(o); m_rib = K.mat_liso('jogger_puno_v4', (.215, .275, .172), .88, Sheen_Weight=.45, Sheen_Roughness=.5); m_hilo = K.mat_liso('jogger_hilo_v4', (.42, .48, .36), .6); m_cor = K.mat_liso('jogger_cordon_v4', (.62, .60, .50), .75, Sheen_Weight=.3)
    bvh = BVHTree.FromPolygons(P['V'].tolist(), [tuple(q.vertices) for q in P['cuerpo'].data.polygons]); extra = [puno(s, bvh, col, m_rib) for s in (1, -1)]
    # ojal de la cola
    ej = B.nz(np.array(B.COLA_C[5]) - np.array(B.COLA_C[1])); cc = V[(s_cola(V) < .004)].mean(0); R, LC = contorno(V, E, s_cola(V), .0015, ej, cc, V[:, 1] > .05, 200); Nm = N[cercanos(V, R)]; bm = bmesh.new(); tubo(bm, R, Nm, .0046, True, 66); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); extra.append(K.obj('jogger_ojal', bm, col, [m_rib]))
    # cordon: dos puntas que asoman bajo la playera, apoyadas en la tela
    bt = BVHTree.FromPolygons(V.tolist(), [tuple(q.vertices) for q in o.data.polygons]); bm = bmesh.new()
    for s, la in ((1, .078), (-1, .066)):
        R, Nm = [], []
        for u in np.linspace(0, 1, 40):
            h, nn, _, _ = bt.ray_cast(Vector((s * (.010 + .013 * u + .004 * math.sin(u * 5)), -.5, .462 - la * u)), Vector((0, 1, 0))); R.append(np.array(h) + np.array(nn) * .0034); Nm.append(np.array(nn))
        R, Nm = np.array(R), np.array(Nm)
        for _ in range(4): R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4
        tubo(bm, R, Nm, .0032, False); e = R[-1]; dd = B.nz(R[-1] - R[-4]); tubo(bm, np.array([e - dd * .003, e, e + dd * .004, e + dd * .010, e + dd * .012]), np.array([Nm[-1]] * 5), .0046, False)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); extra.append(K.obj('jogger_cordon', bm, col, [m_cor]))
    # puntadas a los lados de la costura lateral y en la boca del bolsillo
    lin = []
    for s in (1, -1):
        for zs, f in ((np.arange(.135, .425, .0034), lambda z: None),):
            R = [bt.ray_cast(Vector((s * .4, .011, z)), Vector((-s, 0, 0)))[:2] for z in zs]; lin.append((np.array([h for h, _ in R]), np.array([n for _, n in R]), 0))
        R = [bt.ray_cast(Vector((s * (.1075 + .52 * (.425 - z)), -.5, z)), Vector((0, 1, 0)))[:2] for z in np.arange(.342, .425, .0030)]; R = [r for r in R if r[0] is not None]; lin.append((np.array([h for h, _ in R]), np.array([n for _, n in R]), 0))
    extra.append(puntadas(lin, col, m_hilo, 'jogger_puntadas', -.0003))
    for q in extra: Vq = malla_np(q)[0]; viste(q, P, W[cercanos(V, Vq)])
    for q in extra[:2]:                                                       # el puno sigue a la pierna igual que la piel que abraza
        Vq = malla_np(q)[0]; q.vertex_groups.clear(); B.escribe_pesos(q, P['W'][cercanos(P['V'], Vq)], P['nom'])
    Vb = P['V']; tap = (Vb[:, 2] > Z_PUNO - .010) & (s_bajo(Vb) < .040) & (np.abs(Vb[:, 0]) < .25) & ((Vb[:, 1] < .05) | (trilineal(Cc, Cc.F, Vb) - trilineal(C, C.F, Vb) > -.0012)) & ~((np.abs(Vb[:, 0]) > .20) & (Vb[:, 2] > .36))
    b = P['cuerpo']; g = b.vertex_groups.new(name='tapado_jogger'); g.add(np.nonzero(tap)[0].tolist(), 1, 'REPLACE'); m = b.modifiers.new('oculta bajo jogger', 'MASK'); m.vertex_group = g.name; m.invert_vertex_group = True; print('JOGGER CUERPO verts', len(V), 'ojal', round(LC, 3)); return o
