# Casa v4: sala modelada pieza por pieza (chimenea de ladrillos reales con arco, repisa, librero, ventana, lambrin, duela, mesa torneada, tapete, lampara, canasta).
# Usa el RADIO aprobado del perfume (escena_generica/lib/radio_v2.py). Camara mira hacia +Y; pared del fondo en y=2.
import bpy, bmesh, math, random, os
import numpy as np
from mathutils import Vector, Matrix
from comun import *
import cara_v4 as K
from sillon_v4 import tubo
from cuarto import *
LIB = os.path.join(PROY, 'escena_generica', 'lib'); T4 = Matrix.Translation; R4 = Matrix.Rotation; tau = 2 * math.pi

# ------------------------------------------------ utilidades
class Masa:
    """Junta muchas piezas en una malla; cada pieza lleva 'tono' (azar 0-1) y 'reposo' (coordenada propia para la veta)."""
    def __init__(s, sem=1): s.V, s.F, s.t, s.u, s.m, s.r = [], [], [], [], [], random.Random(sem)
    def pon(s, V, F, M=Matrix(), mat=0, tono=None, uv=None):
        n = len(s.V); t = s.r.random() if tono is None else tono; of = (s.r.uniform(0, 9), s.r.uniform(0, 9), s.r.uniform(0, 9)); s.V += [tuple(M @ Vector(v)) for v in V]; s.F += [tuple(n + i for i in f) for f in F]; s.t += [t] * len(V); s.u += [(v[0] + of[0], v[1] + of[1], v[2] + of[2]) for v in (uv or V)]; s.m += [mat] * len(F)
    def caja(s, c, d, rot=(0, 0, 0), b=.003, mat=0, tono=None, tosco=0.):
        """Prisma con aristas biseladas (24 vertices) y, si se pide, esquinas irregulares."""
        h = [x / 2 for x in d]; b = min(b, *(x * .45 for x in h)); V = []; ix = {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    j = [s.r.uniform(-tosco, tosco) for _ in range(3)]
                    for e in range(3): p = [sx * (h[0] - b), sy * (h[1] - b), sz * (h[2] - b)]; p[e] += (sx, sy, sz)[e] * b; ix[sx, sy, sz, e] = len(V); V.append([a + q for a, q in zip(p, j)])
        F = []; S_ = (-1, 1)
        for e in range(3):
            o = [i for i in range(3) if i != e]
            for a in S_:
                q = []
                for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1)): k = [0, 0, 0]; k[e] = a; k[o[0]] = u; k[o[1]] = w; q.append(ix[(*k, e)])
                F.append(q)
            for u in S_:                                                      # biseles de arista (paralela a e)
                for w in S_:
                    q = []
                    for a, f in ((-1, o[0]), (1, o[0]), (1, o[1]), (-1, o[1])): k = [0, 0, 0]; k[e] = a; k[o[0]] = u; k[o[1]] = w; q.append(ix[(*k, f)])
                    F.append(q)
        for sx in S_:
            for sy in S_:
                for sz in S_: F.append([ix[sx, sy, sz, e] for e in range(3)])
        s.pon(V, F, T4(c) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X'), mat, tono)
    def torno(s, perf, M=Matrix(), n=40, mat=0, tono=None, onda=None):
        """Perfil (radio, z) girado. onda(ang, i) multiplica el radio."""
        V = [(r * (onda(a, i) if onda else 1) * math.cos(a), r * (onda(a, i) if onda else 1) * math.sin(a), z) for i, (r, z) in enumerate(perf) for a in np.linspace(0, tau, n + 1)[:-1]]; F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(perf) - 1) for j in range(n)]
        if perf[0][0] > 1e-4: F.append(tuple(range(n))[::-1])
        if perf[-1][0] > 1e-4: F.append(tuple(range((len(perf) - 1) * n, len(perf) * n)))
        s.pon(V, F, M, mat, tono)
    def moldura(s, perf, p0, p1, fuera, mat=0, tono=.5):
        """Perfil (salida, z) extruido de p0 a p1."""
        p0, p1, f = Vector(p0), Vector(p1), Vector(fuera); n = len(perf); V = [tuple(p + f * a + Vector((0, 0, z))) for p in (p0, p1) for a, z in perf]; s.pon(V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)] + [tuple(range(n)), tuple(range(n, 2 * n))], mat=mat, tono=tono)
    def obj(s, nombre, col, mats, liso=False, bisel=0):
        me = bpy.data.meshes.new(nombre); me.from_pydata(s.V, [], s.F); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index', s.m); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        q = me.attributes.new('tono', 'FLOAT', 'POINT'); q.data.foreach_set('value', s.t); q = me.attributes.new('reposo', 'FLOAT_VECTOR', 'POINT'); q.data.foreach_set('vector', np.array(s.u, np.float32).reshape(-1)); o = bpy.data.objects.new(nombre, me); col.objects.link(o)
        if liso: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(38))
        return o

def suave_perfil(p, n=5):
    """Redondea un perfil con Catmull-Rom."""
    P = np.array([p[0]] + list(p) + [p[-1]], float); o = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for t in np.linspace(0, 1, n + 1)[:-1]: o.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return [(max(r, 0), z) for r, z in o + [tuple(p[-1])]]

def relieve(k, h, dist, fuerza=1.0): bp = k.N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = dist; bp.inputs['Strength'].default_value = fuerza; k.L.new(h, bp.inputs['Height']); k.L.new(bp.outputs['Normal'], k.b.inputs['Normal'])
def m_madera(nombre, c1, c2, eje='X', rug=.42, brillo=.0, veta=1.0):
    """Madera con veta a lo largo de 'eje', poros, anillos y tono distinto por pieza."""
    k = K.Nodos(nombre); mp = k.N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = {'X': (.07, 1, 1), 'Y': (1, .07, 1), 'Z': (1, 1, .07)}[eje]; k.L.new(k.attr('reposo', 'Vector'), mp.inputs[0]); v = mp.outputs[0]
    a = k.ruido(38 * veta, 5, v); g = k.ruido(9 * veta, 3, v); c = k.mezcla(k.rango(k.mate('ADD', k.mate('MULTIPLY', a, .55), k.mate('MULTIPLY', g, .45)), .36, .64), c1, c2); c = k.mezcla(k.mate('MULTIPLY', k.rango(k.attr('tono'), 0, 1), .45), c, tuple(x * .55 for x in c1)); k.L.new(c, k.b.inputs['Base Color'])
    k.L.new(k.rango(a, .3, .7, rug + .12, rug - .06), k.b.inputs['Roughness']); k.b.inputs['Coat Weight'].default_value = brillo; k.b.inputs['Coat Roughness'].default_value = .22; relieve(k, k.mate('ADD', a, k.mate('MULTIPLY', k.ruido(150 * veta, 3, v), .6)), .0012, .55); return k.m
def m_ladrillo():
    k = K.Nodos('ladrillo_v4'); t = k.attr('tono'); n = k.ruido(22, 5); c = k.mezcla(k.rango(t, 0, 1), (.120, .050, .040), (.235, .110, .080)); c = k.mezcla(k.mate('MULTIPLY', k.rango(n, .45, .72), .55), c, (.062, .032, .032)); c = k.mezcla(k.mate('MULTIPLY', k.rango(k.ruido(70, 4), .60, .75), .35), c, (.40, .27, .20)); k.L.new(c, k.b.inputs['Base Color']); k.b.inputs['Roughness'].default_value = .86
    relieve(k, k.mate('ADD', k.mate('MULTIPLY', n, .9), k.mate('MULTIPLY', k.ruido(140, 4), .7)), .0045, .9); return k.m
def m_piedra(nombre, c1, c2):
    k = K.Nodos(nombre); n = k.ruido(9, 6); c = k.mezcla(k.rango(n, .3, .7), c1, c2); c = k.mezcla(k.mate('MULTIPLY', k.attr('tono'), .3), c, tuple(x * .6 for x in c1)); k.L.new(c, k.b.inputs['Base Color']); k.b.inputs['Roughness'].default_value = .78; relieve(k, k.mate('ADD', n, k.mate('MULTIPLY', k.ruido(90, 4), .35)), .006, .7); return k.m
def m_pintura(nombre, c, rug=.5): k = K.Nodos(nombre); k.L.new(k.mezcla(k.rango(k.ruido(6, 3), .3, .7), tuple(x * .92 for x in c), tuple(min(1, x * 1.06) for x in c)), k.b.inputs['Base Color']); k.b.inputs['Roughness'].default_value = rug; relieve(k, k.ruido(220, 2), .0006, .5); return k.m
def m_tela(nombre, c1, c2, sheen=.5, esc=700): k = K.Nodos(nombre); k.L.new(k.mezcla(k.rango(k.ruido(14, 3), .3, .7), c1, c2), k.b.inputs['Base Color']); k.b.inputs['Roughness'].default_value = .9; k.b.inputs['Sheen Weight'].default_value = sheen; k.b.inputs['Sheen Tint'].default_value = (*[min(1, x * 2.5 + .3) for x in c2], 1); relieve(k, k.ruido(esc, 2), .0012, .6); return k.m
def m_brillo(nombre, c, f): return K.mat_liso(nombre, c, .5, Emission_Color=(*c, 1), Emission_Strength=f)

def m_tapiz():
    """Papel tapiz: ogivas entrelazadas con hoja al centro, tono sobre tono ciruela-lavanda."""
    k = K.Nodos('papel_tapiz_v4'); sp = k.N.new('ShaderNodeSeparateXYZ'); g = k.N.new('ShaderNodeNewGeometry'); k.L.new(g.outputs['Position'], sp.inputs[0]); M = k.mate; x = M('ADD', sp.outputs[0], M('MULTIPLY', sp.outputs[1], 1.0)); z = sp.outputs[2]; a, b = tau / .21, tau / .30
    f = M('ADD', M('COSINE', M('MULTIPLY', x, a)), M('COSINE', M('MULTIPLY', z, b))); li = k.rango(M('ABSOLUTE', f), .05, .13, 1, 0); li2 = k.rango(M('ABSOLUTE', M('SUBTRACT', M('ABSOLUTE', f), .42)), .02, .07, 1, 0); f2 = M('ADD', M('ABSOLUTE', f), M('MULTIPLY', M('SINE', M('MULTIPLY', z, b * 7)), .10)); ho = k.rango(f2, 1.30, 1.42); pa = M('MINIMUM', M('ADD', M('ADD', li, M('MULTIPLY', li2, .5)), ho), 1.0)
    c = k.mezcla(k.rango(k.ruido(4, 3, g.outputs['Position']), .3, .7), (.030, .050, .034), (.040, .064, .043)); c = k.mezcla(M('MULTIPLY', pa, .8), c, (.085, .112, .066)); k.L.new(c, k.b.inputs['Base Color']); k.L.new(k.rango(pa, 0, 1, .82, .48), k.b.inputs['Roughness']); relieve(k, M('MULTIPLY', pa, 1.0), .0006, .6); return k.m

def m_tapete():
    """Tapete redondo tejido: medallon con petalos, anillos y grecas."""
    k = K.Nodos('tapete_v4'); M = k.mate; tc = k.N.new('ShaderNodeTexCoord'); sp = k.N.new('ShaderNodeSeparateXYZ'); k.L.new(tc.outputs['Object'], sp.inputs[0]); x, y = sp.outputs[:2]; r = M('SQRT', M('ADD', M('MULTIPLY', x, x), M('MULTIPLY', y, y))); an = M('ARCTAN2', y, x)
    def anillo(r0, w, s=.006): return k.rango(M('ABSOLUTE', M('SUBTRACT', r, r0)), w, w + s, 1, 0)
    def petalos(n, r0, amp, w): return k.rango(M('ABSOLUTE', M('SUBTRACT', r, M('ADD', r0, M('MULTIPLY', M('ABSOLUTE', M('SINE', M('MULTIPLY', an, n / 2))), amp)))), w, w + .008, 1, 0)
    def puntos(n, r0, w): q = M('MULTIPLY', M('SUBTRACT', M('FRACT', M('ADD', M('MULTIPLY', an, n / tau), 100)), .5), tau * r0 / n); d = M('SQRT', M('ADD', M('MULTIPLY', q, q), M('POWER', M('ABSOLUTE', M('SUBTRACT', r, r0)), 2))); return k.rango(d, w, w + .006, 1, 0)
    c = k.mezcla(k.rango(r, .755, .765), (.115, .042, .110), (.165, .095, .200)); c = k.mezcla(k.rango(r, 1.055, 1.062), c, (.100, .034, .085))
    for q, co in ((petalos(12, .26, .20, .012), (.42, .30, .17)), (petalos(24, .52, .12, .010), (.22, .29, .19)), (petalos(36, .86, .11, .010), (.42, .30, .17)), (M('MAXIMUM', anillo(.76, .010), M('MAXIMUM', anillo(1.058, .012), anillo(1.215, .009))), (.46, .34, .20)), (puntos(24, .70, .020), (.36, .24, .42)), (puntos(48, .815, .012), (.24, .31, .20)), (puntos(56, 1.135, .022), (.38, .26, .44)), (anillo(.17, .014), (.22, .29, .19)), (k.rango(r, .10, .11, 1, 0), (.42, .30, .17))): c = k.mezcla(k.mate('MULTIPLY', q, .88), c, co)
    k.L.new(c, k.b.inputs['Base Color']); k.b.inputs['Roughness'].default_value = .95; k.b.inputs['Sheen Weight'].default_value = .5; relieve(k, M('ADD', M('MULTIPLY', M('SINE', M('MULTIPLY', r, tau / .009)), .5), k.ruido(420, 2, tc.outputs['Object'])), .0022, .7); return k.m

# ------------------------------------------------ piezas
YF = 1.65; AR, AH, AZ = .48, .62, .16; ARR = (AR ** 2 + AZ ** 2) / (2 * AZ); ACZ = AH + AZ - ARR                 # frente de la chimenea y arco
def alto_arco(x, R=ARR): return ACZ + math.sqrt(max(R * R - x * x, 0))
def chimenea(col):
    lad, mor = m_ladrillo(), K.mat_liso('mortero_v4', (.22, .175, .15), .95); ho = K.mat_liso('hollin_v4', (.020, .015, .013), .95); pi = m_piedra('piedra_hogar_v4', (.15, .125, .12), (.235, .205, .19)); m = Masa(3); L, H, P = .205, .062, .012; paso = H + P; X0 = .98
    for i in range(int(2.95 / paso)):
        z = i * paso + H / 2 + .052; of = 0 if i % 2 else (L + P) / 2; x = -X0 - of
        while x < X0:
            a, b = max(x, -X0), min(x + L, X0); x += L + P
            if b - a < .03: continue
            tr = [(a, b)]; zi, zs = z - H / 2, z + H / 2
            if zi < AH: tr = [(p, q) for p, q in ((a, min(b, -AR)), (max(a, AR), b)) if q - p > .03]
            elif zi < alto_arco(0, ARR + .156):                                       # ladrillo cortado al sesgo siguiendo el trasdos del arco
                w0, w1 = [math.sqrt(max((ARR + .160) ** 2 - (q - ACZ) ** 2, 0)) for q in (zi, zs)]; tr = []
                for sg, u, v in ((1, max(a, 0), b), (-1, max(-b, 0), -a)):
                    if v - u < .012: continue
                    b0, b1 = max(u, w0), max(u, w1)
                    if v - b1 < .012: continue
                    k = len(m.V); s = m.r.uniform(-.004, .005); m.caja((0, YF + .05 - s, z), (1, .10, H), (0, 0, 0), .0045)
                    for i in range(k, len(m.V)):
                        x_, y_, z_ = m.V[i]; t = (z_ - zi) / H; ini = min(b0 + (b1 - b0) * t, v - .004); m.V[i] = (sg * (v - (.5 - x_) * (v - ini) if x_ < 0 else v - (.5 - x_) * min(1, v - ini)), y_, z_)
            for p, q in tr: s = m.r.uniform(-.004, .005); m.caja(((p + q) / 2, YF + .05 - s, z), (q - p, .10, H), (m.r.uniform(-.008, .008), m.r.uniform(-.006, .006), 0), .0045, tosco=.0018)
        for s in (1, -1):                                                        # costados
            for j in range(2): m.caja((s * (X0 - .05), YF + .165 + j * .2 + (0 if i % 2 else .05), z), (.10, .185, H), (0, 0, 0), .0045, tosco=.0018)
    n = 17; am = math.asin(AR / ARR) + .012
    for i in range(n):                                                          # arco de dovelas; la clave es de piedra
        a = -am + (2 * am) * (i + .5) / n; an = 2 * am / n * ARR; k_ = i == n // 2; al = .150 if not k_ else .185; c = (math.sin(a) * (ARR + al / 2 + .002), YF + .045 - (.022 if k_ else .008), ACZ + math.cos(a) * (ARR + al / 2 + .002)); m.caja(c, (an - .010 + (.02 if k_ else 0), .12, al), (0, a, 0), .005, 1 if k_ else 0, tosco=.0015)
    m.obj('chimenea_ladrillos', col, [lad, pi])
    b = Masa(1); y0, y1 = YF + .012, 2.0
    for s in (1, -1): b.caja((s * (X0 + AR) / 2, (y0 + y1) / 2, AH / 2), (X0 - AR - .014, y1 - y0, AH), b=.001)
    for i in range(48): x = -X0 + (i + .5) * 2 * X0 / 48; z0 = alto_arco(x) if abs(x) < AR else AH; b.caja((x, (y0 + y1) / 2, (z0 + 2.98) / 2), (2 * X0 / 48 + .0005, y1 - y0, 2.98 - z0), b=.0005)
    b.obj('chimenea_mortero', col, [mor])
    f = Masa(2)                                                                  # interior: ladrillo refractario tiznado
    for i in range(12):
        z = i * .074 + .10
        for j in range(6): f.caja((-.52 + j * .21 + (.05 if i % 2 else -.05), 1.985, z), (.198, .03, .062), b=.004)
        for s in (1, -1):
            for j in range(2): f.caja((s * (AR + .012), 1.76 + j * .17 + (.03 if i % 2 else 0), z), (.03, .158, .062), b=.004)
    f.obj('chimenea_interior', col, [ho])
    h = Masa(5); xs = [-1.10, -.70, -.22, .25, .73, 1.10]                        # losas del hogar
    for a, c in zip(xs[:-1], xs[1:]): h.caja(((a + c) / 2, 1.445, .026), (c - a - .008, .43, .052), b=.009, tosco=.003)
    h.caja((0, 1.83, .03), (1.0, .36, .05), b=.004, tono=1); h.obj('chimenea_hogar', col, [pi])
    # parrilla de hierro y morillos
    fe = K.mat_liso('hierro_v4', (.028, .026, .026), .45, Metallic=.9); la = K.mat_liso('laton_v4', (.72, .49, .20), .24, Metallic=1.0); g = bmesh.new()
    for i in range(9): x = -.32 + i * .08; tubo(g, [(x, 1.70, .20), (x, 1.70, .115), (x, 1.72, .10), (x, 1.90, .10)], .007, False)
    for y, z in ((1.71, .10), (1.89, .10), (1.70, .185)): tubo(g, [(-.36, y, z), (.36, y, z)], .008, False)
    for s in (1, -1): tubo(g, [(s * .30, 1.72, .10), (s * .30, 1.70, .05)], .009, False)
    K.obj('parrilla', g, col, [fe]); q = Masa(4)
    for s in (1, -1): q.torno(suave_perfil([(0.0, 0), (.040, .0), (.036, .018), (.014, .035), (.012, .09), (.022, .115), (.012, .14), (.011, .20), (.020, .215), (.030, .245), (.020, .276), (.004, .285), (0, .286)]), T4((s * .40, 1.625, .052)), 32)
    q.obj('morillos', col, [la], True); lenos(col, [((-.27, 1.76, .165), (.25, 1.80, .165), .048), ((-.22, 1.87, .165), (.29, 1.84, .170), .044), ((-.24, 1.79, .245), (.22, 1.86, .255), .043), ((-.10, 1.82, .315), (.27, 1.80, .270), .036)], 'leno_fuego', True)
    br = K.Nodos('brasas_v4'); n_ = br.ruido(60, 4); br.b.inputs['Base Color'].default_value = (.03, .015, .01, 1); br.L.new(br.mezcla(br.rango(n_, .45, .7), (.9, .06, .004), (1, .38, .05)), br.b.inputs['Emission Color']); br.L.new(br.rango(n_, .42, .68, 0, 7), br.b.inputs['Emission Strength']); e = Masa(6)
    for i in range(70): e.caja((e.r.uniform(-.34, .34), e.r.uniform(1.70, 1.92), .062 + e.r.uniform(0, .02)), [e.r.uniform(.02, .05) for _ in range(3)], [e.r.uniform(0, 3) for _ in range(3)], .006)
    e.obj('brasas', col, [br.m])

def lenos(col, L, nombre, quemado=False):
    co, ma = K.Nodos(nombre + '_corteza'), K.Nodos(nombre + '_corte'); n = co.ruido(26, 6); c = co.mezcla(co.rango(n, .35, .65), (.030, .018, .012), (.150, .092, .055)); co.L.new(c, co.b.inputs['Base Color']); co.b.inputs['Roughness'].default_value = .95; relieve(co, n, .010, 1)
    M = ma.mate; sp = ma.N.new('ShaderNodeSeparateXYZ'); ma.L.new(ma.attr('disco', 'Vector'), sp.inputs[0]); r = M('ADD', sp.outputs[0], M('MULTIPLY', ma.ruido(12, 2), .010)); c = ma.mezcla(ma.rango(M('SINE', M('MULTIPLY', r, tau / .0055)), -.6, .9), (.46, .27, .12), (.66, .44, .23)); c = ma.mezcla(ma.rango(sp.outputs[0], .034, .042), c, (.10, .05, .03)); ma.L.new(c, ma.b.inputs['Base Color']); ma.b.inputs['Roughness'].default_value = .85
    m = Masa(9); D = []
    for a, b, r in L:
        a, b = Vector(a), Vector(b); d = b - a; q = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4(); ph = [m.r.uniform(0, 6) for _ in range(3)]; on = lambda g, i, ph=ph: 1 + .05 * math.sin(3 * g + ph[0]) + .035 * math.sin(7 * g + ph[1] + i * .4) + .02 * math.sin(i * 1.3 + ph[2]); l = d.length; k = len(m.V); m.torno([(r, l * i / 12) for i in range(13)], T4(a) @ q, 26, 0, onda=on); m.m[-2:] = [1, 1]; D += [(0, 0, 0)] * (len(m.V) - k)
        for z, i in ((-.0005, 0), (l + .0005, 12)): k = len(m.V); pf = [(r * .985 * t, z) for t in (1, .6, .3, .02)]; m.torno(pf, T4(a) @ q, 26, 1, onda=lambda g, _, i=i: on(g, i)); D += [(t * r * .985, 0, 0) for t in (1, .6, .3, .02) for _ in range(26)]
    o = m.obj(nombre, col, [co.m, ma.m], True); q = o.data.attributes.new('disco', 'FLOAT_VECTOR', 'POINT'); q.data.foreach_set('vector', np.array(D, np.float32).reshape(-1)); return o

def libro(m, x, y, z, w, h, d, incl=0, mats=4, r=None):
    """Libro parado (lomo al frente): pastas, lomo redondeado, paginas y filetes dorados."""
    r = r or m.r; c = r.randrange(mats); t = r.random(); B_ = T4((x, y, z)) @ R4(incl, 4, 'Y'); n = 7; V = []; F = []; ar = [(-w / 2 + w * i / (n - 1), -.35 * w * math.cos(math.pi * (i / (n - 1) - .5)) * .5) for i in range(n)]
    pe = [(w / 2, d), (w / 2, 0)] ; per = [(a, b) for a, b in ar]; per = [(-w / 2, d)] + per + [(w / 2, d)]
    for zz in (0, .003, h - .003, h): s_ = .985 if zz in (0, h) else 1; V += [(a * s_, b, zz) for a, b in per]
    k = len(per); F = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(3) for j in range(k - 1)] + [tuple(range(k)), tuple(range(3 * k, 4 * k))]; m.pon(V, F, B_, c, t); pa = [(-w / 2 + .003, .006), (w / 2 - .003, .006), (w / 2 - .003, d - .005), (-w / 2 + .003, d - .005)]; m.pon([(a, b, zz) for zz in (.004, h + .0006) for a, b in pa], [(4, 5, 6, 7)], B_, mats, .5)
    for q in ([.12, .16, .84, .88] if r.random() < .75 else [.2, .8]): V = [(a * 1.004, b - .0006, h * q + e) for e in (-.0012, .0012) for a, b in ar]; m.pon(V, [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)], B_, mats + 1, .5)
    if r.random() < .6: V = [(a * .72, b - .0007, h * q) for q in (.60, .70) for a, b in ar]; m.pon(V, [(j, j + 1, n + j + 1, n + j) for j in range(n - 1)], B_, mats + 1, .5)
def mats_libros():
    def cu(n, c1, c2): k = K.Nodos(n); k.L.new(k.mezcla(k.attr('tono'), c1, c2), k.b.inputs['Base Color']); k.b.inputs['Roughness'].default_value = .55; relieve(k, k.ruido(300, 3), .0008, .6); return k.m
    return [cu('libro_ciruela', (.110, .025, .070), (.190, .060, .120)), cu('libro_salvia', (.120, .165, .100), (.235, .290, .190)), cu('libro_lavanda', (.200, .145, .320), (.330, .260, .460)), cu('libro_cuero', (.110, .045, .018), (.330, .165, .070)), cu('libro_crema', (.42, .33, .22), (.58, .49, .36)), K.mat_liso('libro_paginas', (.70, .61, .46), .9), K.mat_liso('libro_oro', (.72, .50, .20), .3, Metallic=1.0)]

def hojas_guia(bm, P, dens, largo, ancho, sem, hoja):
    r = random.Random(sem)
    for a, b in zip(P[:-1], P[1:]):
        for _ in range(dens): p = Vector(a).lerp(Vector(b), r.random()); hoja(bm, p, r.uniform(0, tau), r.uniform(.6, 1.9), largo * r.uniform(.7, 1.2), ancho * r.uniform(.8, 1.15), r.uniform(.2, .9))

def repisa(col, hoja):
    ro = m_madera('roble_repisa_v4', (.135, .058, .024), (.265, .130, .058), 'X', .46, .15); m = Masa(11); z0 = 1.500
    m.caja((0, 1.545, z0 + .062), (2.30, .43, .075), b=.010, tosco=.002); m.caja((0, 1.558, z0 + .016), (2.20, .39, .022), b=.006); m.moldura([(0, -.075), (.012, -.072), (.016, -.050), (.040, -.028), (.052, -.006), (.066, .0), (.066, .008), (0, .008)], (-1.02, 1.655, z0), (1.02, 1.655, z0), (0, -1, 0))
    for s in (1, -1):                                                           # mensulas con voluta
        pf = [(0, 0), (.0, -.27), (.035, -.262), (.052, -.235), (.046, -.205), (.050, -.165), (.085, -.120), (.150, -.075), (.205, -.050), (.215, -.020), (.215, 0)]; V = [(s * .80 + e, 1.655 - a, z0 + b) for e in (-.05, .05) for a, b in pf]; n = len(pf); m.pon(V, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], tono=.4); m.caja((s * .80, 1.60, z0 - .14), (.055, .10, .20), b=.012, tono=.2)
    o = m.obj('repisa_roble', col, [ro]); ZR = z0 + .1
    la = bpy.data.materials['laton_v4']; ce = K.Nodos('cera_v4'); ce.b.inputs['Base Color'].default_value = (.90, .80, .62, 1); ce.b.inputs['Roughness'].default_value = .45; ce.b.inputs['Subsurface Weight'].default_value = .5; ce.b.inputs['Subsurface Scale'].default_value = .02; ll = m_brillo('llama_v4', (1, .52, .16), 16); me = K.mat_liso('pabilo_v4', (.02, .015, .01), .9); v = Masa(12)
    for x, y, h, tipo in ((-.90, 1.50, .15, 1), (-.80, 1.56, .10, 0), (.50, 1.52, .17, 1), (.60, 1.47, .115, 1), (.41, 1.47, .085, 0)):
        zb = ZR
        if tipo: v.torno(suave_perfil([(0, 0), (.040, 0), (.042, .005), (.030, .012), (.011, .020), (.009, .045), (.015, .055), (.009, .065), (.010, .078), (.026, .086), (.028, .092), (.012, .093), (0, .093)], 4), T4((x, y, zb)), 36, 0); zb += .088
        r = .0125 if tipo else .032; v.torno([(0, 0), (r, 0), (r, h - .004), (r * .93, h), (r * .72, h - .004), (0, h - .006)], T4((x, y, zb)), 28, 1, onda=lambda g, i, q=x: 1 + .025 * math.sin(3 * g + q * 40)); v.torno([(.0010, h - .006), (.0009, h + .008)], T4((x, y, zb)), 8, 2); v.torno(suave_perfil([(0, 0), (.0052, .006), (.0062, .013), (.0040, .024), (.0012, .034), (0, .036)], 3), T4((x, y, zb + h + .003)), 16, 3)
    v.obj('velas', col, [la, ce.m, me, ll], True)
    r = random.Random(7); L = Masa(13); x = -.62
    for i in range(6): w = r.uniform(.024, .042); libro(L, x, 1.44, ZR, w, r.uniform(.17, .235), .15, 0 if i < 5 else .22, 5, r); x += w + .0015 + (.028 if i == 4 else 0)
    L.obj('libros_repisa', col, mats_libros())
    # reloj antiguo de repisa
    c = Masa(14); cx, cy = 0.02, 1.52; V = []; n = 26; ar = [(-.105, 0), (-.105, .105)] + [(-.105 * math.cos(a), .105 + .085 * math.sin(a)) for a in np.linspace(0, math.pi, n)[1:-1]] + [(.105, .105), (.105, 0)]; k = len(ar); V = [(cx + a, cy + e, ZR + .018 + b) for e in (-.055, .055) for a, b in ar]; c.pon(V, [tuple(range(k)), tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], mat=0, tono=.3); c.caja((cx, cy, ZR + .009), (.25, .135, .018), b=.005, tono=.2); Mr = T4((cx, cy - .056, ZR + .122)) @ R4(math.pi / 2, 4, 'X')
    c.torno([(.069, 0), (.074, .004), (.072, .010), (.064, .011), (.062, .004)], Mr, 64, 1); c.torno([(.0, .0055), (.064, .0055)], Mr, 64, 2)
    for i in range(12): a = i * tau / 12; q = .012 if i % 3 == 0 else .007; c.caja((cx + math.sin(a) * .051, cy - .0622, ZR + .122 + math.cos(a) * .051), (.0028 if i % 3 else .0042, .001, q), (0, a, 0), .0003, 3)
    for a, l, w in ((math.radians(310), .030, .0045), (math.radians(60), .046, .0032)): c.caja((cx + math.sin(a) * l * .42, cy - .0632, ZR + .122 + math.cos(a) * l * .42), (w, .001, l), (0, a, 0), .0003, 3)
    c.torno([(0, 0), (.005, 0), (.004, .004), (0, .005)], Mr @ T4((0, 0, .0065)), 16, 1); c.obj('reloj_repisa', col, [ro, la, K.mat_liso('reloj_cara', (.78, .70, .54), .5), me], True)
    # guia de hojas de olivo y salvia con foquitos
    P = [Vector((-1.12 + 2.24 * i / 80, 1.325 + .012 * math.sin(i * .9), z0 + .040 - .115 * 4 * ((i / 80 * 4) % 1) * (1 - (i / 80 * 4) % 1))) for i in range(81)]; bm = bmesh.new(); hojas_guia(bm, P, 7, .058, .0088, 3, hoja); K.obj('guia_hojas', bm, col, [m_hoja('hoja_guia_v4', (.075, .125, .060), (.175, .235, .140))]); bm = bmesh.new(); tubo(bm, P, .0032, False); K.obj('guia_cable', bm, col, [K.mat_liso('cable_v4', (.03, .035, .025), .7)]); f = Masa(3)
    for i in range(2, 80, 4): p = P[i]; f.torno(suave_perfil([(0, 0), (.0075, .004), (.0100, .013), (.0072, .023), (0, .028)], 3), T4((p.x, p.y - .012, p.z - .030)), 14)
    f.obj('guia_focos', col, [m_brillo('foquito_v4', (1, .56, .20), 20)], True); return ZR
def m_hoja(n, c1, c2): k = K.Nodos(n); g = k.N.new('ShaderNodeNewGeometry'); k.L.new(k.mezcla(k.rango(k.ruido(9, 2, g.outputs['Position']), .35, .65), c1, c2), k.b.inputs['Base Color']); k.b.inputs['Roughness'].default_value = .5; k.b.inputs['Subsurface Weight'].default_value = .15; k.b.inputs['Subsurface Scale'].default_value = .01; return k.m

def muros(col):
    ta, sa = m_tapiz(), m_pintura('salvia_lambrin_v4', (.175, .215, .150), .42); m = Masa(21); m.caja((.2, 2.05, 1.5), (7, .1, 3), b=.001); m.caja((-2.6, -.6, 1.5), (.1, 8.8, 3), b=.001); m.caja((.2, -5.0, 1.5), (7, .1, 3), b=.001); m.obj('muros', col, [ta])
    _, ya, za = mundo(-.39, 0, .18); _, yb, zb = mundo(.59, 0, 1.30); m = Masa(27); xw = PARED_X + .05                 # pared derecha con el hueco de la ventana navidena
    for y0, y1, z0, z1 in ((ya, 2.05, 0, 3), (-5.0, yb, 0, 3), (yb, ya, 0, za), (yb, ya, zb, 3)): m.caja((xw, (y0 + y1) / 2, (z0 + z1) / 2), (.1, y1 - y0, z1 - z0), b=.0005)
    m.obj('muro_derecho', col, [ta]); K_ = Masa(22); K_.caja((.2, -1.45, 3.0), (7, 7.2, .05), b=.001); K_.obj('techo', col, [m_pintura('techo_v4', (.46, .39, .34), .8)])
    l = Masa(23); H = .92
    def tramo(p0, p1, f):
        """Lambrin: base, cajones con bisel, zoclo y guardasilla."""
        p0, p1, f = Vector(p0), Vector(p1), Vector(f); d = (p1 - p0).normalized(); L = (p1 - p0).length; rz = math.atan2(d.y, d.x); n = max(1, round(L / .46)); w = L / n; l.caja(tuple((p0 + p1) / 2 + f * .006 + Vector((0, 0, H / 2))), (L, .012, H), (0, 0, rz), .001, tono=.5)
        for i in range(n):
            c = p0 + d * (w * (i + .5)) + f * .012
            for q, e in ((-1, 0), (1, 0)): l.caja(tuple(c + d * q * (w / 2 - .035) + f * .006 + Vector((0, 0, H / 2 + .03))), (.07, .014, H - .12), (0, 0, rz), .004, tono=.5)
            for z, h in ((.185, .07), (H - .075, .07)): l.caja(tuple(c + f * .006 + Vector((0, 0, z))), (w - .13, .014, h), (0, 0, rz), .004, tono=.5)
            l.caja(tuple(c + f * .004 + Vector((0, 0, (H + .10) / 2))), (w - .20, .016, H - .40), (0, 0, rz), .012, tono=.6)
        l.moldura([(0, 0), (.028, 0), (.028, .095), (.022, .108), (.026, .118), (.014, .132), (0, .140)], tuple(p0), tuple(p1), tuple(f)); l.moldura([(0, -.050), (.012, -.046), (.018, -.030), (.030, -.018), (.040, -.010), (.042, .004), (.030, .012), (0, .014)], tuple(p0 + Vector((0, 0, H))), tuple(p1 + Vector((0, 0, H))), tuple(f)); l.moldura([(0, -.13), (.014, -.125), (.020, -.095), (.060, -.050), (.085, -.030), (.098, -.005), (.10, 0), (0, 0)], tuple(p0 + Vector((0, 0, 2.975))), tuple(p1 + Vector((0, 0, 2.975))), tuple(f))
    tramo((-2.55, 2.0, 0), (-.98, 2.0, 0), (0, -1, 0)); tramo((.98, 2.0, 0), (2.85, 2.0, 0), (0, -1, 0)); tramo((2.85, 2.0, 0), (2.85, -4.95, 0), (-1, 0, 0)); tramo((-2.55, -4.95, 0), (-2.55, 2.0, 0), (1, 0, 0)); l.obj('lambrin', col, [sa]); v = Masa(24); [v.caja((x, -1.5, 2.90), (.13, 7.0, .17), b=.012, tosco=.004) for x in (-1.75, -.45, .85, 2.15)]; v.obj('vigas', col, [m_madera('viga_v4', (.060, .028, .014), (.125, .062, .030), 'Y', .7)])
    # duela: tablas largas con junta
    d = Masa(25); y = -2.2
    x = -2.6
    while x < 2.9:
        y = -4.7 - d.r.uniform(0, .9)
        while y < 2.0: L = d.r.uniform(.8, 1.5); d.caja((x + .057, y + L / 2, -.012 + d.r.uniform(-.0006, .0006)), (.1125, L - .0022, .024), b=.0022); y += L
        x += .115
    d.obj('duela', col, [m_madera('duela_v4', (.120, .050, .022), (.265, .125, .058), 'Y', .36, .25)])

def ventana(col):
    """Ventana de guillotina con noche azul, nieve en el marco y cortinas con pliegues."""
    X, W, Z0, Z1 = 1.62, .78, 1.02, 2.38; ma = m_pintura('marco_ventana_v4', (.50, .43, .34), .4); m = Masa(31); y = 1.985; [m.caja((X + s * (W / 2 + .035), y, (Z0 + Z1) / 2), (.07, .06, Z1 - Z0 + .1), b=.008) for s in (1, -1)]; m.caja((X, y, Z1 + .045), (W + .2, .075, .09), b=.01); m.caja((X, y - .035, Z0 - .03), (W + .24, .13, .035), b=.01); m.caja((X, y, Z0 - .075), (W + .14, .05, .06), b=.008)
    for i in range(1, 3): m.caja((X - W / 2 + W * i / 3, y + .005, (Z0 + Z1) / 2), (.018, .03, Z1 - Z0), b=.004)
    for i in range(1, 5): m.caja((X, y + .005, Z0 + (Z1 - Z0) * i / 5), (W, .032, .018 if i != 3 else .034), b=.004)
    m.obj('ventana_marco', col, [ma]); k = K.Nodos('noche_v4'); g = k.N.new('ShaderNodeNewGeometry'); sp = k.N.new('ShaderNodeSeparateXYZ'); k.L.new(g.outputs['Position'], sp.inputs[0]); c = k.mezcla(k.rango(sp.outputs[2], Z0, Z1), (.16, .13, .22), (.030, .045, .130)); c = k.mezcla(k.rango(k.ruido(5, 3, g.outputs['Position']), .5, .7, 0, .5), c, (.02, .03, .06)); k.L.new(c, k.b.inputs['Emission Color']); k.b.inputs['Emission Strength'].default_value = .9; k.b.inputs['Base Color'].default_value = (0, 0, 0, 1); k.b.inputs['Roughness'].default_value = .08; b = Masa(1); b.caja((X, 2.0, (Z0 + Z1) / 2), (W, .004, Z1 - Z0), b=.0005); b.obj('ventana_noche', col, [k.m]); n = Masa(32)
    for i in range(46): r = n.r.uniform(.003, .0085); n.torno([(0, 0), (r, 0), (0, .0004)], T4((X + n.r.uniform(-.38, .38), 1.996, n.r.uniform(Z0 + .02, Z1 - .02))) @ R4(math.pi / 2, 4, 'X'), 12)
    n.obj('ventana_nieve', col, [m_brillo('nieve_luz_v4', (.75, .82, 1), 1.6)]); la = bpy.data.materials['laton_v4']; t = m_tela('cortina_v4', (.085, .006, .008), (.150, .012, .014), .7); zr = Z1 + .16; bm = bmesh.new(); tubo(bm, [(X - .72, 1.88, zr), (X + .72, 1.88, zr)], .011, False); K.obj('cortinero', bm, col, [la])
    for s in (1, -1):
        nu, nv = 150, 46; V = []
        for j in range(nv):
            v = j / (nv - 1); z = zr - .012 - v * (zr - .03); re = 1 - .42 * math.exp(-((z - 1.15) / .30) ** 2)
            for i in range(nu): u = i / (nu - 1); a = u * tau * 7; x = X + s * (.66 - (u * .34) * re - .0); V.append((x + .010 * math.sin(a * 2 + v * 3), 1.88 - .030 * math.sin(a + .5 * math.sin(v * 5 + s)) * (.55 + .45 * v) * (1 if re > .8 else .8), z))
        q = Masa(33); q.pon(V, [(j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i) for j in range(nv - 1) for i in range(nu - 1)]); o = q.obj('cortina_' + ('d' if s > 0 else 'i'), col, [t], True); g = o.modifiers.new('g', 'SOLIDIFY'); g.thickness = .004; bm = bmesh.new(); xc = X + s * .58; tubo(bm, [(xc + .10 * math.cos(a), 1.88 + .055 * math.sin(a), 1.15 + .012 * math.sin(a * 2)) for a in np.linspace(0, tau, 40)[:-1]], .008, True); K.obj('alzapano', bm, col, [la]); f = Masa(34); [f.torno([(0, 0), (.020, .002), (.019, .010), (.015, .010), (.0, .010)], T4((X + s * (.33 + .055 * i), 1.88, zr)) @ R4(math.pi / 2, 4, 'Y'), 20) for i in range(7)]; f.obj('argollas', col, [la], True)

def librero(col, hoja):
    ro = m_madera('nogal_librero_v4', (.075, .034, .016), (.165, .080, .038), 'Z', .45, .15); X0, X1, Y0, Y1, H = -2.02, -1.06, 1.70, 1.975, 2.30; m = Masa(41); w = X1 - X0; cx = (X0 + X1) / 2; [m.caja((x, (Y0 + Y1) / 2, H / 2), (.030, Y1 - Y0, H), b=.004) for x in (X0, X1)]; m.caja((cx, Y1 - .006, H / 2), (w, .012, H), b=.001, tono=.9); Z = [.10, .52, .90, 1.27, 1.62, 1.95, H - .02]
    for z in Z: m.caja((cx, (Y0 + Y1) / 2, z), (w - .03, Y1 - Y0 - .012, .026), b=.004)
    m.moldura([(0, 0), (.03, 0), (.03, .07), (.018, .085), (0, .09)], (X0 - .015, Y0, 0), (X1 + .015, Y0, 0), (0, -1, 0)); m.moldura([(0, -.05), (.012, -.045), (.022, -.02), (.05, .01), (.055, .03), (0, .03)], (X0 - .015, Y0, H), (X1 + .015, Y0, H), (0, -1, 0)); m.obj('librero', col, [ro]); L = Masa(42); r = random.Random(16); ad = []
    for i, z in enumerate(Z[:-1]):
        alto = Z[i + 1] - z - .05; x = X0 + .03; fin = X1 - .03; hueco = r.choice((.18, .24, .30)); hx = r.uniform(X0 + .15, X1 - .15 - hueco)
        while x < fin - .03:
            if hx < x < hx + hueco * .8: ad.append((hx + hueco / 2, z + .013, i)); x = hx + hueco; continue
            w_ = r.uniform(.020, .048); h = min(alto, r.uniform(.72, 1.0) * alto); inc = 0
            if x + w_ > fin: break
            libro(L, x + w_ / 2, Y0 + .035 + r.uniform(0, .015), z + .0135, w_, h, .16, inc, 5, r); x += w_ + .0012
    L.obj('libros_librero', col, mats_libros()); la = bpy.data.materials['laton_v4']; ba = m_pintura('barro_lavanda_v4', (.31, .23, .40), .35); bs = m_pintura('barro_salvia_v4', (.27, .33, .23), .4); a = Masa(43)
    for j, (x, z, i) in enumerate(ad):
        if j % 3 == 0: a.torno(suave_perfil([(0, 0), (.034, 0), (.050, .03), (.058, .08), (.040, .13), (.020, .155), (.024, .175), (.018, .172), (0, .12)]), T4((x, 1.82, z)), 40, 0)
        elif j % 3 == 1: a.torno(suave_perfil([(0, 0), (.045, 0), (.045, .008), (.012, .016), (.010, .05), (.052, .075), (.070, .12), (.052, .165), (.012, .185), (.006, .20), (0, .205)]), T4((x, 1.82, z)), 40, 2)
        else: a.caja((x, 1.80, z + .04), (.15, .11, .08), b=.006, mat=1); a.caja((x, 1.80, z + .088), (.158, .118, .016), b=.005, mat=1); a.torno([(0, 0), (.008, 0), (.006, .010), (0, .012)], T4((x, 1.80, z + .096)), 16, 2)
    a.obj('adornos_librero', col, [ba, bs, la], True)

def mesas(col, MESITA):
    no = m_madera('nogal_mesa_v4', (.095, .038, .017), (.205, .092, .040), 'X', .42, .22); la = bpy.data.materials['laton_v4']; m = Masa(51); X, Y = .82, .58; W, D = .90, .50; q = Masa(50); q.caja((X, Y, .706), (W, D, .028), b=.007, tono=.35); q.obj('mesa_tapa', col, [no], True); m.caja((X, Y, .684), (W - .03, D - .03, .018), b=.005); [m.caja((X, Y + s * (D / 2 - .055), .62), (W - .12, .02, .11), b=.004) for s in (1, -1)]; [m.caja((X + s * (W / 2 - .055), Y, .62), (.02, D - .12, .11), b=.004) for s in (1, -1)]; m.caja((X, Y - D / 2 + .043, .62), (.34, .012, .082), b=.005, tono=.8); pf = suave_perfil([(.010, 0), (.014, .004), (.018, .03), (.013, .055), (.015, .075), (.021, .16), (.026, .30), (.029, .40), (.021, .455), (.017, .47), (.028, .488), (.030, .50), (.020, .515), (.024, .53)], 4)
    for a in (1, -1):
        for b in (1, -1): p = (X + a * (W / 2 - .055), Y + b * (D / 2 - .055)); m.torno(pf, T4((*p, 0)), 36); m.caja((*p, .605), (.052, .052, .155), b=.004)
    m.torno([(0, 0), (.006, 0), (.006, .010), (.013, .016), (.012, .024), (0, .027)], T4((X, Y - D / 2 + .038, .62)) @ R4(math.pi / 2, 4, 'X'), 24, 1); m.obj('mesa_patas', col, [no, la], True)
    x, y, z = MESITA; t = Masa(52); t.torno([(0, z - .026), (.155, z - .026), (.163, z - .020), (.166, z - .010), (.163, z - .002), (.158, z), (0, z)], T4((x, y, 0)), 72); t.obj('mesita_tapa', col, [no], True); t = Masa(55); t.torno(suave_perfil([(.020, .10), (.030, .115), (.034, .15), (.020, .19), (.017, .24), (.028, .29), (.030, .31), (.018, .33), (.040, .372), (.045, .375)], 4), T4((x, y, 0)), 36); bm = bmesh.new()
    for i in range(3): a = i * tau / 3 + .5; tubo(bm, [(x + math.cos(a) * r, y + math.sin(a) * r, q) for r, q in ((.015, .13), (.05, .145), (.085, .125), (.115, .07), (.14, .022), (.165, .012))], .012, False)
    K.obj('mesita_patas', bm, col, [no]); t.obj('mesita_pie', col, [no], True)
    # taza de chocolate en la mesita y carpeta tejida bajo el frasco
    c = Masa(53); c.torno(suave_perfil([(0, 0), (.024, 0), (.031, .006), (.036, .030), (.037, .062), (.0355, .066), (.0335, .060), (.031, .012), (0, .008)], 4), T4((x + .092, y + .055, z)), 44, 0); c.torno([(0, .052), (.0335, .052)], T4((x + .092, y + .055, z)), 32, 1); c.obj('taza', col, [m_pintura('taza_v4', (.33, .26, .43), .25), K.mat_liso('chocolate_v4', (.10, .040, .018), .3)], True); bm = bmesh.new(); tubo(bm, [(x + .125 + .022 * math.sin(a), y + .055, z + .036 + .019 * math.cos(a)) for a in np.linspace(0, math.pi, 14)], .0045, False); K.obj('taza_asa', bm, col, [bpy.data.materials['taza_v4']])
    k = Masa(54); k.torno([(0, 0), (.060, .0004), (.070, .0004), (.076, 0)], T4((.875, .47, .7203)), 120, 0, onda=lambda a, i: 1 + (.045 * abs(math.sin(a * 9)) if i > 1 else 0)); k.obj('carpetita', col, [m_tela('carpetita_v4', (.62, .54, .42), (.72, .65, .52), .3, 300)], True)

def varios(col, hoja):
    r = random.Random(4); la = bpy.data.materials['laton_v4']; a = Masa(61); a.torno([(0, 0), (1.26, 0), (1.275, .006), (1.27, .013), (0, .014)], Matrix(), 160); o = a.obj('alfombra', col, [m_tapete()], True); o.location = (-.25, .38, 0); bm = bmesh.new()
    for i in range(300): g = i * tau / 300; q = r.uniform(-.25, .25); R = 1.268; l = .055 * r.uniform(.8, 1.1); p = [(-.25 + math.cos(g) * (R + l * t) - math.sin(g) * q * l * t, .38 + math.sin(g) * (R + l * t) + math.cos(g) * q * l * t, .008 - .003 * t) for t in (0, .35, .7, 1)]; tubo(bm, p, .0028, False)
    K.obj('alfombra_flecos', bm, col, [m_tela('fleco_alfombra_v4', (.42, .33, .22), (.55, .45, .32))])
    # planta
    bm = bmesh.new()
    for i in range(40): hoja(bm, Vector((-1.50 + r.uniform(-.05, .05), 1.36 + r.uniform(-.05, .05), .33)), i * 2.4 + r.uniform(-.3, .3), r.uniform(.05, .6), r.uniform(.36, .74), r.uniform(.030, .050), r.uniform(.7, 1.7))
    K.obj('planta', bm, col, [m_hoja('hoja_v4', (.045, .110, .040), (.120, .205, .085))]); p = Masa(62); p.torno(suave_perfil([(0, 0), (.115, 0), (.125, .01), (.150, .16), (.168, .27), (.180, .275), (.183, .315), (.172, .322), (.160, .30), (0, .29)], 4), T4((-1.50, 1.36, 0)), 64, 0, onda=lambda g, i: 1 + (.012 * math.sin(g * 24) if 4 < i < 15 else 0)); p.obj('maceta', col, [m_pintura('barro_v4', (.40, .215, .135), .6)], True)
    # lampara de pie con pantalla plisada
    lx, ly = 1.74, 1.50; l = Masa(63); l.torno(suave_perfil([(0, 0), (.145, 0), (.15, .012), (.10, .028), (.022, .045), (.015, .08), (.013, .5), (.022, .53), (.024, .56), (.013, .59), (.012, 1.05), (.022, 1.075), (.012, 1.10), (.008, 1.32)], 4), T4((lx, ly, 0)), 40); l.obj('lampara_pie', col, [la], True); q = Masa(64); q.torno([(.215, 1.17), (.205, 1.20), (.135, 1.48), (.128, 1.50)], T4((lx, ly, 0)), 240, 0, onda=lambda g, i: 1 + .022 * math.sin(g * 60)); q.F = q.F[:-2]; q.m = q.m[:-2]; k = K.Nodos('pantalla_v4'); k.b.inputs['Base Color'].default_value = (.80, .60, .38, 1); k.b.inputs['Emission Color'].default_value = (1, .56, .25, 1); k.b.inputs['Emission Strength'].default_value = 1.7; k.b.inputs['Roughness'].default_value = .9; q.obj('lampara_pantalla', col, [k.m], True); bm = bmesh.new(); [tubo(bm, [(lx + R * math.cos(g), ly + R * math.sin(g), z) for g in np.linspace(0, tau, 60)[:-1]], .006, True) for R, z in ((.216, 1.17), (.129, 1.50))]; K.obj('lampara_vivo', bm, col, [bpy.data.materials['cortina_v4']])
    # canasta tejida con lenos
    cx, cy = 1.31, 1.40; b = Masa(65); n = 26; b.torno([(.150 + .030 * math.sin(math.pi * i / n) + .0, .012 + .26 * i / n) for i in range(n + 1)], T4((cx, cy, 0)), 144, 0, onda=lambda g, i: 1 + .030 * math.sin(g * 24 + (math.pi if i % 4 < 2 else 0))); b.obj('canasta', col, [m_tela('mimbre_v4', (.25, .130, .055), (.42, .245, .115), .1, 200)], True); bm = bmesh.new(); tubo(bm, [(cx + .158 * math.cos(g), cy + .158 * math.sin(g), .275 + .003 * math.sin(g * 40)) for g in np.linspace(0, tau, 120)[:-1]], .013, True); K.obj('canasta_orilla', bm, col, [bpy.data.materials['mimbre_v4']])
    lenos(col, [((cx - .07, cy - .04, .06), (cx - .11, cy - .05, .47), .046), ((cx + .05, cy - .06, .06), (cx + .07, cy - .09, .44), .050), ((cx + .01, cy + .06, .06), (cx + .02, cy + .10, .50), .048), ((cx + .10, cy + .04, .06), (cx + .15, cy + .05, .42), .040), ((cx - .02, cy - .10, .06), (cx - .02, cy - .13, .39), .036)], 'leno_canasta')
    # herramientas de la chimenea
    fe = bpy.data.materials['hierro_v4']; hx, hy = -1.215, 1.34; bm = bmesh.new(); tubo(bm, [(hx, hy, .02), (hx, hy, .72)], .007, False); [tubo(bm, [(hx + s * .012, hy, .60), (hx + s * .07, hy, .62), (hx + s * .075, hy, .10 + .04 * (s > 0))], .006, False) for s in (1, -1)]; K.obj('herramientas', bm, col, [fe]); h = Masa(66); h.torno([(0, 0), (.09, 0), (.085, .015), (.02, .025), (0, .025)], T4((hx, hy, 0)), 32); h.torno(suave_perfil([(0, .72), (.016, .735), (.010, .76), (0, .775)], 3), T4((hx, hy, 0)), 24); h.caja((hx - .075, hy, .09), (.075, .012, .11), b=.004); h.obj('herramientas_base', col, [la], True)
    # cuadro sobre la chimenea: campo de lavanda al atardecer
    m = Masa(67); cz = 2.18; w, a = .92, .66; mo = [(0, 0), (.0, -.030), (.020, -.040), (.045, -.026), (.055, -.032), (.070, -.012), (.070, 0)]
    for s in (1, -1): m.caja((s * (w / 2 + .03), 1.625, cz), (.075, .045, a + .13), b=.012); m.caja((s * (w / 2 - .012), 1.632, cz), (.014, .030, a), b=.004); m.caja((0, 1.625, cz + s * (a / 2 + .03)), (w + .13, .045, .075), b=.012); m.caja((0, 1.632, cz + s * (a / 2 - .012)), (w, .030, .014), b=.004)
    m.obj('cuadro_marco', col, [K.mat_liso('marco_oro_v4', (.42, .27, .11), .38, Metallic=.9)]); k = K.Nodos('cuadro_lavanda_v4'); g = k.N.new('ShaderNodeNewGeometry'); sp = k.N.new('ShaderNodeSeparateXYZ'); k.L.new(g.outputs['Position'], sp.inputs[0]); M = k.mate; x, z = sp.outputs[0], M('SUBTRACT', sp.outputs[2], cz); n = k.ruido(22, 5, g.outputs['Position']); zz = M('ADD', z, M('MULTIPLY', M('SUBTRACT', n, .5), .035)); c = k.mezcla(k.rango(zz, .02, .33), (.86, .47, .24), (.32, .23, .40)); c = k.mezcla(k.rango(M('SUBTRACT', zz, M('MULTIPLY', M('SINE', M('ADD', M('MULTIPLY', x, 7), 1)), .030)), .045, .055, 1, 0), c, (.205, .145, .235)); c = k.mezcla(k.rango(M('SUBTRACT', zz, M('MULTIPLY', M('SINE', M('MULTIPLY', x, 5)), .018)), -.015, -.005, 1, 0), c, (.135, .150, .095)); su = M('SINE', M('DIVIDE', M('MULTIPLY', x, 34), M('SUBTRACT', .10, zz))); la_ = k.mezcla(k.rango(su, -.5, .5), (.085, .050, .110), (.330, .210, .480)); c = k.mezcla(k.rango(zz, -.055, -.045, 1, 0), c, la_); k.L.new(c, k.b.inputs['Base Color']); k.b.inputs['Roughness'].default_value = .5; relieve(k, k.ruido(160, 3, g.outputs['Position']), .0015, .8); q = Masa(68); q.caja((0, 1.638, cz), (w, .012, a), b=.001); q.obj('cuadro_lienzo', col, [k.m])

def props():
    ns = {}
    for a in (os.path.join(PROY, 'lib', 'estudio.py'), os.path.join(LIB, 'props_redes.py'), os.path.join(LIB, 'radio_v2.py')): exec(compile(open(a).read(), a, 'exec'), ns)
    return ns
def florero(col, ZR):
    v = Masa(71); v.torno(suave_perfil([(0, 0), (.036, 0), (.040, .006), (.058, .050), (.055, .085), (.030, .125), (.026, .145), (.034, .160), (.030, .160), (.022, .145), (0, .10)], 5), T4((.80, 1.52, ZR)), 56, 0); v.obj('florero', col, [m_pintura('florero_v4', (.36, .29, .45), .22)], True); props()['lavanda'](col, (.80, 1.52, ZR + .10), 26, .27, 3, .016, .085)
def radio(col):
    """El radio del perfume: el mismo de la imagen aprobada de redes. Devuelve perilla y aguja."""
    ns = props(); S = 2.30; pos = (.563, .589, .7205); e, pz = ns['radio_vintage_v2'](col, pos, 0.0, S, os.path.join(PROY, 'texturas', '')); D = {o.name.split('.')[0]: o for o in pz}; bpy.context.view_layer.update()
    cu_ = D['radio_cuerpo']; me = bpy.data.meshes.new_from_object(cu_.evaluated_get(bpy.context.evaluated_depsgraph_get())); cu_.modifiers.clear(); cu_.data = me; me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(28)); wn = cu_.modifiers.new('normales', 'WEIGHTED_NORMAL'); wn.keep_sharp = True    # rejillas con canto limpio
    pe = D['radio_perilla-36']; m = K.mat_liso('radio_marca_v4', (.10, .045, .02), .5); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=T4((0, -.0052 * S, .0045 * S)) @ Matrix.Diagonal((.0010 * S, .0012 * S, .0058 * S, 1))); q = K.obj('radio_marca', bm, col, [m]); q.parent = pe
    ag, cu = D['radio_aguja'], D['radio_cupula']; gi = bpy.data.objects.new('radio_giro_aguja', None); col.objects.link(gi); gi.parent = e; gi.location = (cu.location.x, ag.location.y, cu.location.z); bpy.context.view_layer.update(); M = ag.matrix_world.copy(); ag.parent = gi; ag.matrix_parent_inverse = Matrix(); ag.matrix_world = M
    es = bpy.data.materials['radio_esfera_cara']; b = es.node_tree.nodes['Principled BSDF']; t = [n for n in es.node_tree.nodes if n.type == 'TEX_IMAGE'][0]; es.node_tree.links.new(t.outputs['Color'], b.inputs['Emission Color'])
    for f, v in ((1, .0), (40, .0), (47, .55), (600, .55)): b.inputs['Emission Strength'].default_value = v; b.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
    return pe, gi

def aparador(col):
    """Mueble de madera que sostiene la repisa navidena: cuerpo, cuatro puertas con tablero, zoclo, columnas y tiradores."""
    ma = m_madera('nogal_aparador_v4', (.060, .026, .012), (.135, .062, .028), 'Z', .40, .2); m = Masa(91); xf = mundo(0, -.075, 0)[0]; an = 2.12 * ESCN; H = ZREP - .055 * ESCN; m.caja(((xf + PARED_X) / 2, YC, H / 2 + .03), (PARED_X - xf, an, H - .06), b=.004); m.caja((xf + .02, YC, .05), (.06, an + .02, .10), b=.008)
    w = (an - .30) / 4
    for i in range(4):
        y = YC - an / 2 + .15 + w * (i + .5); zc, h = .345, .43
        for s in (1, -1): m.caja((xf - .010, y + s * (w / 2 - .035), zc), (.026, .058, h), b=.005); m.caja((xf - .010, y, zc + s * (h / 2 - .029)), (.026, w - .13, .058), b=.005)
        m.caja((xf - .006, y, zc), (.022, w - .19, h - .17), b=.010)
    for s in (1, -1): m.caja((xf - .012, YC + s * (an / 2 - .07), H / 2 + .02), (.045, .115, H - .04), b=.008); m.caja((xf - .038, YC + s * (an / 2 - .07), H / 2 + .02), (.016, .065, H - .22), b=.006)
    m.obj('aparador', col, [ma]); q = Masa(92)
    for i in range(4): y = YC - an / 2 + .15 + w * (i + .5) + (w / 2 - .035) * (1 if i % 2 == 0 else -1); q.torno([(0, 0), (.006, 0), (.006, .012), (.014, .018), (.015, .026), (.008, .032), (0, .033)], T4((xf - .023, y, .40)) @ R4(-math.pi / 2, 4, 'Y'), 24)
    q.obj('aparador_tiradores', col, [bpy.data.materials['laton_v4']], True)

def pared_media(col):
    """Pared derecha, entre la ventana y la repisa: banca tapizada y dos arbotantes de laton con vela. (La corona y los regalos los pone cierre_v5.)"""
    ma = m_madera('banca_v4', (.075, .034, .016), (.165, .080, .038), 'Y', .42, .15); la = bpy.data.materials['laton_v4']; y0, w, x1, d, h = .62, 1.02, 2.79, .36, .36; m = Masa(101); xc = x1 - d / 2; m.caja((xc, y0, h), (d, w, .035), b=.007); [m.caja((xc + s * (d / 2 - .02), y0, h - .05), (.02, w - .10, .06), b=.004) for s in (-1, 1)]
    for sx in (-1, 1):
        for sy in (-1, 1): m.torno([(0, 0), (.014, 0), (.017, .02), (.013, .05), (.020, .16), (.024, .24), (.017, .27), (.022, .29), (.022, h - .015), (0, h - .015)], T4((xc + sx * (d / 2 - .035), y0 + sy * (w / 2 - .055), 0)), 28)
    m.obj('banca', col, [ma], False); q = Masa(102); q.caja((xc, y0, h + .045), (d - .02, w - .03, .062), b=.026); o = q.obj('banca_cojin', col, [m_tela('banca_tela_v4', (.095, .032, .070), (.150, .055, .110), .6)], True); s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = 2
    a, v, ll = Masa(103), Masa(104), Masa(105); R = R4(-math.pi / 2, 4, 'Y')
    for sy in (-1, 1):
        y, z, x = y0 + sy * .43, 1.50, 2.85; a.torno([(0, 0), (.040, 0), (.042, .006), (.030, .012), (.012, .018), (.010, .022), (0, .022)], T4((x, y, z)) @ R, 36)
        bm = bmesh.new(); tubo(bm, [(x - .02 - .0375 * (1 - math.cos(q_)) , y, z - .045 * math.sin(q_ * 1.0) + .025 * (q_ / math.pi) ** 3) for q_ in np.linspace(0, math.pi / 1.0, 24) if True][:20] + [(x - .095, y, z + .022)], .0065, False); K.obj('arbotante_brazo', bm, col, [la])
        a.torno([(0, 0), (.012, 0), (.036, .010), (.038, .014), (.020, .014), (.017, .034), (0, .034)], T4((x - .095, y, z + .020)), 32); v.torno([(0, 0), (.0135, 0), (.0135, .125), (.010, .130), (0, .127)], T4((x - .095, y, z + .045)), 24); ll.torno([(0, 0), (.0045, .006), (.0060, .014), (.0035, .028), (0, .042)], T4((x - .095, y, z + .176)), 16)
        d_ = bpy.data.lights.new('luz_arbotante', 'POINT'); d_.energy = 2.6; d_.color = (1, .58, .26); d_.shadow_soft_size = .03; lo = bpy.data.objects.new('luz_arbotante', d_); lo.location = (x - .115, y, z + .20); col.objects.link(lo)
    a.obj('arbotantes', col, [la], True); v.obj('arbotante_velas', col, [bpy.data.materials.get('cera_v4') or K.mat_liso('cera_arb_v4', (.86, .74, .56), .5, Subsurface_Weight=.3, Subsurface_Scale=.01)], True); f = ll.obj('arbotante_llamas', col, [m_brillo('llama_arb_v4', (1, .62, .22), 14)], True); f.visible_shadow = False
