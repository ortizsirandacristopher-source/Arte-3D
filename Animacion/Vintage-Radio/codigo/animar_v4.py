# Animacion v4: canales con claves -> pose calculada cuadro por cuadro (IK exacta en numpy) -> curvas horneadas en los 600 cuadros.
# Cada hueso lleva un giro L en ejes del PERSONAJE (x su izquierda, y espalda, z arriba) dentro de su padre: D = Dpadre L ; base = Rr^T L Rr
import bpy, math
import numpy as np
from mathutils import Matrix, Vector, Euler
import cuerpo_v4 as B
CORTES = (90, 180, 360, 415, 480); NF = 600; ESC = 1.75
v3 = lambda *a: np.array(a, float); nz = lambda a: a / max(np.linalg.norm(a), 1e-9); rad = math.radians
def rot(eje, g): return np.array(Matrix.Rotation(rad(g), 3, eje))
def eul(e): return rot('Z', e[2]) @ rot('Y', e[1]) @ rot('X', e[0])
def marco(a, b): a = nz(a); b = nz(b - a * (a @ b)); return np.array([a, b, np.cross(a, b)]).T
def lleva(a0, b0, a1, b1): return marco(a1, b1) @ marco(a0, b0).T                     # giro que lleva (a0,b0) a (a1,b1)
def parcial(D, f, tope=180):
    q = Matrix(D).to_quaternion(); a, g = q.to_axis_angle()
    if g > math.pi: g -= 2 * math.pi
    return np.array(Matrix.Rotation(max(-rad(tope), min(rad(tope), g * f)), 3, a))

def pchip(fs, vs, x):
    """Interpolacion suave sin rebasar las claves."""
    fs = np.array(fs, float); vs = np.array(vs, float); vs = vs.reshape(len(fs), -1)
    if len(fs) == 1: return np.repeat(vs, len(x), 0)
    h = np.diff(fs)[:, None]; d = np.diff(vs, axis=0) / h; m = np.zeros_like(vs)
    if len(fs) > 2:
        a, b = d[:-1], d[1:]; w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; ok = a * b > 0; m[1:-1] = np.where(ok, (w1 + w2) / np.where(ok, w1 / np.where(ok, a, 1) + w2 / np.where(ok, b, 1), 1), 0)
    x = np.clip(x, fs[0], fs[-1]); i = np.clip(np.searchsorted(fs, x, 'right') - 1, 0, len(fs) - 2); H = h[i]; t = ((x - fs[i])[:, None]) / H
    return (2 * t ** 3 - 3 * t ** 2 + 1) * vs[i] + (t ** 3 - 2 * t ** 2 + t) * H * m[i] + (-2 * t ** 3 + 3 * t ** 2) * vs[i + 1] + (t ** 3 - t ** 2) * H * m[i + 1]

BASE = dict(root=(0, 0, 0), yaw=0, cad=(0, 0, 0), esp=(0, 0, 0), pec=(0, 0, 0), cue=(0, 0, 0), cab=(0, 0, 0), mira=(0, -3, 1.0), abre=1.0, inf=1.0, guino=0, c_arriba=0, c_fruncir=0, c_triste=0,
            boca_cerrada=0, boca_plana=0, boca_o=0, boca_habla=0, boca_triste=0, sonrisa_grande=0, mejillas_sonrisa=0,
            pL=(0, 0, 0), dL=(0, 0, -1), nL=(-1, 0, 0), coL=(.5, .35, -.8), agL=0, cuL=(16, 20), inL=(16, 20), puL=(8, 10), pR=(0, 0, 0), dR=(0, 0, -1), nR=(1, 0, 0), coR=(-.5, .35, -.8), agR=0, cuR=(16, 20), inR=(16, 20), puR=(8, 10), relL=1, relR=1,
            fijoL=0, fijoR=0, pieL=(0, 0, 0), pieR=(0, 0, 0), ppL=0, ppR=0, cola_lado=0, cola_amp=1, cola_sent=0, fr=(0, 0, 0), fre=(0, 0, 0), perilla=0, vida=1)
AGARRES = dict(orilla=dict(sx=.3, dz=.04, nyz=.2, px=-.055, py=0., indice=(66, 18), dedoA=(-12, 36), dedoB=(0, 9), pulgar=(66, 36)),
               envuelve=dict(sx=1.0, dz=.035, nyz=.05, px=.03, py=0., indice=(6, 9), dedoA=(36, 27), dedoB=(66, 27), pulgar=(-6, 0)),
               abraza=dict(sx=.65, dz=.03, nyz=.05, px=.01, py=0., indice=(6, 0), dedoA=(6, 0), dedoB=(30, 27), pulgar=(-12, 9)))      # calculados con agarre_v4.py: tocan sin atravesar
import os; AG = AGARRES[os.environ.get('AGARRE', 'envuelve')]
class Escena:
    def __init__(s, a, b, **ini): s.a, s.b = a, b; s.c = {}; s.k(a, **{**BASE, **ini})
    def k(s, f, **kw):
        for n, v in kw.items(): assert n in BASE, n; s.c.setdefault(n, []).append((f, v))
    def hornea(s):
        x = np.arange(s.a, s.b + 1); out = {}
        for n, l in s.c.items(): d = dict(l); fs = sorted(d); out[n] = pchip(fs, [np.atleast_1d(d[f]) for f in fs], x)
        return out
    def habla(s, a, b, amp=1.0, sem=1):
        """Silabas irregulares: abre, redondea, cierra (sin lip-sync)."""
        r = np.random.default_rng(sem); f = a; s.k(a - 3, boca_cerrada=0, boca_habla=0, boca_o=0)
        while f < b - 4:
            t = r.integers(0, 4); v = r.uniform(.6, 1) * amp; s.k(f, boca_cerrada=(.05, .10, .62, .30)[t] * v, boca_habla=(.75, .25, .1, .5)[t] * v, boca_o=(0, .45, 0, .12)[t] * v); f += int(r.integers(3, 6))
        s.k(b, boca_cerrada=0, boca_habla=0, boca_o=0)
    def parpadea(s, *fs):
        for f in fs: v = [q for g, q in sorted(s.c['abre']) if g <= f][-1]; w = [q for g, q in sorted(s.c['inf']) if g <= f][-1]; s.k(f, abre=v, inf=w); s.k(f + 3, abre=0, inf=0); s.k(f + 4, abre=0, inf=0); s.k(f + 8, abre=v, inf=w)

class Actor:
    def __init__(s, arm):
        s.arm = arm; s.R = {b.name: np.array(b.matrix_local.to_3x3()) for b in arm.data.bones}; s.H = {b.name: np.array(b.head_local) for b in arm.data.bones}; s.P = {b.name: b.parent.name if b.parent else None for b in arm.data.bones}; s.orden = [b.name for b in arm.data.bones]; s.av = []
    def coloca(s, L, n): p = s.P[n]; s.D[n] = s.D[p] @ L if p else L; s.p[n] = s.p[p] + s.D[p] @ (s.H[n] - s.H[p]) if p else s.H[n] + s.t; s.L[n] = L
    def brazo(s, l, wr, Dm, polo, f):
        """wr = muneca (mundo), Dm = giro de la mano (mundo), polo = hacia donde cae el codo (ejes del personaje)."""
        sg = 1 if l == '.L' else -1; m = v3(sg, 1, 1); u0, w0 = (B.COD - B.HOM) * m, (B.MUN - B.COD) * m; a, b = np.linalg.norm(u0), np.linalg.norm(w0); n0 = nz(np.cross(u0, v3(0, -1, 0))); Dp = s.D['pecho']; pol = s.D['root'] @ v3(*polo); C = np.eye(3)
        for it in range(3):
            s.coloca(C, 'clavicula' + l); ho = s.p['clavicula' + l] + s.D['clavicula' + l] @ (s.H['brazo' + l] - s.H['clavicula' + l]); e = wr - ho; d = np.linalg.norm(e); dd = min(d, (a + b) * .996); e = nz(e); x = (a * a - b * b + dd * dd) / (2 * dd); y = math.sqrt(max(a * a - x * x, 0)); q = nz(pol - e * (pol @ e)); co = ho + e * x + q * y; u1 = co - ho; w1 = ho + e * dd - co; n1 = nz(np.cross(u1, w1)); Db = lleva(u0, n0, u1, n1)
            if it < 2:                                                                # el hombro acompana: sube y avanza con el brazo
                r = Dp.T @ nz(u1); r0 = nz(u0); g = np.cross(r0, r); an = math.degrees(math.atan2(np.linalg.norm(g), r0 @ r)); C = np.array(Matrix.Rotation(rad(min(max(an - 25, 0) * .26, 24)), 3, Vector(g))) if an > 26 else np.eye(3)
        if d > (a + b) * 1.004: s.av.append((f, l, round(d - a - b, 3)))
        s.coloca(s.D['clavicula' + l].T @ Db, 'brazo' + l); Df = lleva(w0, n0, w1, n1)
        r = Df.T @ Dm; q = Matrix(r).to_quaternion(); ej = nz(w0); tw = 2 * math.atan2(q.x * ej[0] + q.y * ej[1] + q.z * ej[2], q.w); tw = (tw + math.pi) % (2 * math.pi) - math.pi; s.tw = max(s.tw, abs(math.degrees(tw)))      # la torsion se reparte: codo 38 %, el resto en el hueso de giro
        Df = Df @ np.array(Matrix.Rotation(tw * .38, 3, Vector(ej))); s.coloca(Db.T @ Df, 'antebrazo' + l); s.coloca(Df.T @ Dm, 'mano' + l); s.coloca(np.eye(3), 'giro' + l)
    def pierna(s, l, to, yaw, pp):
        sg = 1 if l == '.L' else -1; m = v3(sg, 1, 1); u0, w0 = (B.ROD - B.CAD) * m, (B.TOB - B.ROD) * m; a, b = np.linalg.norm(u0), np.linalg.norm(w0); n0 = nz(np.cross(u0, v3(0, 1, 0))); ho = s.p['cadera'] + s.D['cadera'] @ (s.H['muslo' + l] - s.H['cadera']); e = to - ho; d = min(np.linalg.norm(e), (a + b) * .9995); e = nz(e)
        x = (a * a - b * b + d * d) / (2 * d); y = math.sqrt(max(a * a - x * x, 0)); pol = s.D['root'] @ v3(sg * .12, -1, .1); q = nz(pol - e * (pol @ e)); co = ho + e * x + q * y; u1 = co - ho; w1 = ho + e * d - co; n1 = s.D['root'] @ v3(1, 0, 0) if y < .004 else nz(np.cross(u1, w1)); Dm = lleva(u0, n0, u1, n1); Dp = lleva(w0, n0, w1, n1)
        s.coloca(s.D['cadera'].T @ Dm, 'muslo' + l); s.coloca(Dm.T @ Dp, 'pierna' + l); s.coloca(Dp.T @ rot('Z', yaw) @ rot('X', pp), 'pie' + l)
    def pose(s, c, f):
        """c = canales del cuadro. Devuelve bases locales de cada hueso y raiz."""
        s.D, s.p, s.L = {}, {}, {}; s.tw = 0; vi = c['vida'][0]; on = lambda per, fa: math.sin(2 * math.pi * (f / per + fa)); s.t = v3(*c['root']); yaw = c['yaw'][0]
        s.coloca(rot('Z', yaw), 'root'); s.coloca(eul(c['cad']), 'cadera'); s.coloca(eul(c['esp']) @ eul((vi * .5 * on(78, 0), 0, vi * .5 * on(131, .2))), 'espalda'); s.coloca(eul(c['pec']) @ rot('X', -vi * .9 * on(78, .06)), 'pecho'); s.coloca(eul(c['cue']), 'cuello')
        s.coloca(eul(c['cab']) @ eul((vi * (.8 * on(78, .14) + .5 * on(47, .3)), vi * .8 * on(113, .5), vi * .9 * on(151, .1))), 'cabeza')
        Fr = eul(c['fre']); fp = v3(*c['fr'])
        for l, sg in (('.L', 1), ('.R', -1)):
            k = l[1]; rel = c['rel' + k][0]; Dr = rot('Z', yaw)                                       # rel=1: metas de mano en ejes del personaje; 0: mundo
            p = v3(*c['p' + k]); p = rel * (s.t + Dr @ p) + (1 - rel) * p; d, n = v3(*c['d' + k]), v3(*c['n' + k]); d, n = [nz(rel * (Dr @ q) + (1 - rel) * q) for q in (d, n)]; g = c['ag' + k][0]
            if g > 0:                                                                # agarre: palma detras del frasco, dedos por una orilla y pulgar por la otra
                dg, ng = Fr @ nz(v3(sg * AG['sx'], .06, 1)), Fr @ nz(v3(0, -1, AG['nyz'])); pg = fp + Fr @ v3(sg * AG['px'], .018 * ESC + .026 * B.HM + AG['py'], AG['dz']) - dg * .040 * B.HM; p, d, n = p * (1 - g) + pg * g, nz(d * (1 - g) + dg * g), nz(n * (1 - g) + ng * g)
            Dm = lleva(B.D * v3(sg, 1, 1), B.N * v3(sg, 1, 1), d, n); s.brazo(l, p, Dm, c['co' + k], f)
        for l, sg in (('.L', 1), ('.R', -1)):
            k = l[1]; fi = c['fijo' + k][0]; base = v3(*c['root']) * (1, 1, 0) + rot('Z', yaw) @ (B.TOB * v3(sg, 1, 1)); to = base * (1 - fi) + v3(*c['pie' + k]) * fi + (1 - fi) * v3(*c['pie' + k]); s.pierna(l, to, yaw, c['pp' + k][0])
        ce, am = c['cola_sent'][0], c['cola_amp'][0]
        for i in range(5): s.coloca(rot('Z', -ce * (62, 30, 8, 0, 0)[i] + c['cola_lado'][0] * (.5, .3, .2, .1, .1)[i] + am * (5, 6, 7, 8, 9)[i] * on(64, -.09 * i)) @ rot('X', am * (2, 2.5, 3, 4, 5)[i] * on(97, -.08 * i + .3)) @ rot('Y', -10 * ce if i == 0 else 0), 'cola%d' % (i + 1))
        # ojos: apuntan al punto de mirada, con tope natural
        oj = (s.p['cabeza'] + s.D['cabeza'] @ (v3(0, B.K.OJO.y, B.K.OJO.z + B.DZ) - s.H['cabeza'])); q = s.D['cabeza'].T @ (v3(*c['mira']) - oj); ay = max(-17, min(17, math.degrees(math.atan2(q[0], -q[1])))); ap = max(-11, min(11, math.degrees(math.atan2(q[2], math.hypot(q[0], q[1]))))); s.mirada = (ay, ap)
        for l in ('.L', '.R'): s.coloca(rot('Z', ay) @ rot('X', -ap), 'ojo' + l)
        out = {}
        for n in s.L: b = s.R[n].T @ s.L[n] @ s.R[n]; out[n] = Matrix(b).to_quaternion()
        for l in 'LR':
            for n in B.DEDOS:
                x = c['in' + l] if n == 'indice' else c['pu' + l] if n == 'pulgar' else c['cu' + l]; ga = c['ag' + l][0]; x = [a * (1 - ga) + b_ * ga for a, b_ in zip(x, AG[n])]
                for k, g in zip(('', '2'), x): out[n + k + '.' + l] = Matrix.Rotation(rad(g), 3, 'X').to_quaternion()
        return out, s.R['root'].T @ s.t, Fr, fp

def curva(ob, dp, i, X, Y, grupo=None):
    ad = ob.animation_data or ob.animation_data_create(); ac = ad.action
    if not ac: ac = ad.action = bpy.data.actions.new(ob.name + '_a')
    fc = ac.fcurve_ensure_for_datablock(ob, dp, index=i); fc.keyframe_points.clear() if hasattr(fc.keyframe_points, 'clear') else None; k = fc.keyframe_points; k.add(len(X)); co = np.empty(2 * len(X), np.float32); co[::2] = X; co[1::2] = Y; k.foreach_set('co', co)
    k.foreach_set('interpolation', [0 if x in CORTES else 1 for x in X]); fc.update(); return fc

def anima(arm, frasco, perilla, escenas):
    A = Actor(arm); X = np.arange(1, NF + 1); Q = {}; T = np.zeros((NF, 3)); FL = np.zeros((NF, 3)); FE = np.zeros((NF, 3)); can = {n: np.zeros((NF, len(np.atleast_1d(v)))) for n, v in BASE.items()}
    for e in escenas:
        for n, v in e.hornea().items(): can[n][e.a - 1:e.b] = v
    tw = []; ant = None
    for i in range(NF):
        o, T[i], Fr, FL[i] = A.pose({n: v[i] for n, v in can.items()}, i + 1); tw.append(A.tw); en = Matrix(Fr).to_euler('XYZ', ant) if ant else Matrix(Fr).to_euler('XYZ'); ant = en; FE[i] = en[:]
        for n, q in o.items():
            a = Q.setdefault(n, np.zeros((NF, 4))); q = np.array(q); a[i] = -q if i and q @ a[i - 1] < 0 else q
    for n, a in Q.items():
        arm.pose.bones[n].rotation_mode = 'QUATERNION'
        for k in range(4): curva(arm, 'pose.bones["%s"].rotation_quaternion' % n, k, X, a[:, k])
    for k in range(3): curva(arm, 'pose.bones["root"].location', k, X, T[:, k]); curva(frasco, 'location', k, X, FL[:, k]); curva(frasco, 'rotation_euler', k, X, FE[:, k])
    curva(perilla, 'rotation_euler', 1, X, np.radians(can['perilla'][:, 0]))
    ab, inf = can['abre'][:, 0], can['inf'][:, 0]; gu = can['guino'][:, 0]
    for l in 'LR':
        x = ab * (1 - gu) if l == 'R' else ab; y = inf * (1 - gu) if l == 'R' else inf; curva(bpy.data.objects['parpado_' + l], 'rotation_euler', 0, X, np.radians(33 - 82 * x)); curva(bpy.data.objects['parpado_inf_' + l], 'rotation_euler', 0, X, np.radians(30 + 22 * y))
        ks = bpy.data.objects['ceja_' + l].data.shape_keys
        for n in ('arriba', 'fruncir', 'triste'): curva(ks, 'key_blocks["%s"].value' % n, -1, X, can['c_' + n][:, 0]) if False else curva(ks, 'key_blocks["%s"].value' % n, 0, X, can['c_' + n][:, 0])
    ks = bpy.data.objects['mono_cabeza'].data.shape_keys
    for n in ('boca_cerrada', 'boca_plana', 'boca_o', 'boca_habla', 'boca_triste', 'sonrisa_grande', 'mejillas_sonrisa'): curva(ks, 'key_blocks["%s"].value' % n, 0, X, can[n][:, 0])
    av = {}
    for f, l, d in A.av: k = (l, sum(f > c for c in CORTES)); av.setdefault(k, []).append((f, d))
    for k, v in av.items(): print('DATO no alcanza %s escena %d: cuadros %d-%d, falta max %.3f' % (k[0], k[1] + 1, v[0][0], v[-1][0], max(d for _, d in v)))
    print('DATO torsion max de muneca', round(max(tw)), 'en cuadro', int(np.argmax(tw)) + 1); return can
