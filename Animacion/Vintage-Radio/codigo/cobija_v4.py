# Cobija tejida lavanda: usa cache_cobija.npz (cobija_sim.py). Formas absolutas por cuadro + grosor + flecos.
import bpy, bmesh, math, os
import numpy as np
from mathutils import Vector
from comun import *
import cara_v4 as K, animar_v4 as AN
def mat_cobija():
    k = K.Nodos('cobija_v4'); N, L = k.N, k.L; sp = N.new('ShaderNodeSeparateXYZ'); L.new(k.attr('reposo', 'Vector'), sp.inputs[0]); x, y, _ = sp.outputs
    def banda(v, per, a, b): f = k.mate('FRACT', k.mate('ADD', k.mate('DIVIDE', v, per), 50.25)); d = k.mate('ABSOLUTE', k.mate('SUBTRACT', f, .5)); return k.rango(d, a, b, 1, 0)
    c = k.mezcla(k.rango(k.ruido(60, 3), .3, .7), (.245, .165, .385), (.330, .240, .480)); g = k.mate('MULTIPLY', k.mate('ADD', banda(x, .17, .10, .115), banda(y, .17, .10, .115)), .5); c = k.mezcla(k.mate('MULTIPLY', g, .85), c, (.115, .040, .115)); h = k.mate('MAXIMUM', banda(x, .17, .188, .196) if False else k.mate('SUBTRACT', banda(x, .17, .200, .208), banda(x, .17, .170, .178)), k.mate('SUBTRACT', banda(y, .17, .200, .208), banda(y, .17, .170, .178))); c = k.mezcla(k.mate('MULTIPLY', h, .9), c, (.62, .43, .24)); L.new(c, k.b.inputs['Base Color'])
    k.b.inputs['Roughness'].default_value = .95; k.b.inputs['Sheen Weight'].default_value = .8; k.b.inputs['Sheen Roughness'].default_value = .5; k.b.inputs['Sheen Tint'].default_value = (.92, .85, 1, 1); k.b.inputs['Specular IOR Level'].default_value = .15
    t = 2 * math.pi / .0062; pu = k.mate('MULTIPLY', k.mate('ABSOLUTE', k.mate('SINE', k.mate('MULTIPLY', x, t / 2))), k.mate('ADD', .55, k.mate('MULTIPLY', k.mate('SINE', k.mate('ADD', k.mate('MULTIPLY', y, t), k.mate('MULTIPLY', k.mate('ABSOLUTE', k.mate('SINE', k.mate('MULTIPLY', x, t / 2))), 2.2))), .45))); bp = N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .0022; bp.inputs['Strength'].default_value = .85; L.new(k.mate('ADD', pu, k.mate('MULTIPLY', k.ruido(900, 2), .3)), bp.inputs['Height']); L.new(bp.outputs['Normal'], k.b.inputs['Normal']); return k.m
def suaviza(P, F, n=2):
    e = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), axis=1), axis=0); deg = np.bincount(e.ravel(), minlength=P.shape[-2]); 
    for _ in range(n):
        S = np.zeros_like(P); np.add.at(S, (slice(None), e[:, 0]), P[:, e[:, 1]]); np.add.at(S, (slice(None), e[:, 1]), P[:, e[:, 0]]); P = P * .5 + .5 * S / deg[None, :, None]
    return P
def flecos(P, orillas, sem):
    """Mechones en las orillas cortas: cada uno cuelga de su punto. Devuelve (T,N,3) y caras."""
    r = np.random.default_rng(sem); out = []; F = []; n0 = 0; T = P.shape[0]
    for fila, dentro in orillas:
        for a, b in zip(range(len(fila) - 1), range(1, len(fila))):
            for s in (.25, .75):
                p = P[:, fila[a]] * (1 - s) + P[:, fila[b]] * s; q = P[:, dentro[a]] * (1 - s) + P[:, dentro[b]] * s; d = p - q; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; an = P[:, fila[b]] - P[:, fila[a]]; an /= np.linalg.norm(an, axis=1)[:, None] + 1e-9; no = np.cross(an, d); la = .040 * r.uniform(.85, 1.1); j = r.uniform(-.2, .2)
                # cuatro anillos: nudo, cuerpo, punta
                for u, ra in ((-.08, .0016), (.06, .0032), (.16, .0021), (.55, .0027), (1., .0012)):
                    dd = d * (1 - .55 * max(u, 0)) + np.array((0, 0, -1.)) * .55 * max(u, 0) + an * j * max(u, 0); c = p + dd * la * u
                    c[:, 2] = np.maximum(c[:, 2], .020)
                    for g in np.linspace(0, 2 * math.pi, 7)[:-1]: out.append(c + (an * math.cos(g) + no * math.sin(g)) * ra)
                for k in range(4): F += [(n0 + k * 6 + i, n0 + k * 6 + (i + 1) % 6, n0 + k * 6 + 6 + (i + 1) % 6, n0 + k * 6 + 6 + i) for i in range(6)]
                n0 += 30
    return np.stack(out, 1), F
def objeto(nombre, P, F, uv, m, cs, f0=None):
    me = bpy.data.meshes.new(nombre); me.from_pydata([tuple(v) for v in P[0]], [], [tuple(int(i) for i in f) for f in F]); me.materials.append(m); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = bpy.data.objects.new(nombre, me); cs.objects.link(o)
    q = me.attributes.new('reposo', 'FLOAT_VECTOR', 'POINT'); q.data.foreach_set('vector', np.c_[uv, np.zeros(len(uv))].reshape(-1).astype(np.float32))
    if len(P) > 1:
        for i, p in enumerate(P): kb = o.shape_key_add(name='f%d' % (f0 + i), from_mix=False); kb.data.foreach_set('co', p.reshape(-1).astype(np.float32)); 
        ks = me.shape_keys; ks.use_relative = False; fr = [k.frame for k in ks.key_blocks]; ks.eval_time = 0; AN.curva(ks, 'eval_time', 0, [f0, f0 + len(P) - 1], [fr[0], fr[-1]]); [setattr(k, 'interpolation', 'LINEAR') for k in ks.animation_data.action.fcurve_ensure_for_datablock(ks, 'eval_time').keyframe_points]
        for k in ks.key_blocks: k.interpolation = 'KEY_LINEAR'
    return o
def oculta(o, tramos):
    for dp in ('hide_render', 'hide_viewport'): fc = AN.curva(o, dp, 0, [a for a, _ in tramos], [v for _, v in tramos]); [setattr(k, 'interpolation', 'CONSTANT') for k in fc.keyframe_points]
def build(cs, can):
    z = np.load(os.path.join(DIR, 'cache_cobija.npz')); m = mat_cobija(); mf = K.mat_liso('cobija_fleco_v4', (.40, .30, .54), .95, Sheen_Weight=.6); nx, ny, ax, ay = z['dim']
    P = suaviza(z['P'].astype(float), z['F']); a = objeto('cobija_regazo', P, z['F'], z['uv'], m, cs, 416); fila = lambda j: [j * nx + i for i in range(nx)]; Q, G = flecos(P, [(fila(ny - 1), fila(ny - 2))], 1); b = objeto('cobija_regazo_flecos', Q, G, np.zeros((Q.shape[1], 2)), mf, cs, 416)
    P2 = suaviza(z['P2'][None].astype(float), z['F2']); c = objeto('cobija_brazo', P2, z['F2'], z['uv2'], m, cs); co = lambda i: [j * ay + i for j in range(ax)]; Q, G = flecos(P2, [(co(0), co(1)), (co(ay - 1), co(ay - 2))], 2); d = objeto('cobija_brazo_flecos', Q, G, np.zeros((Q.shape[1], 2)), mf, cs)
    for o in (a, c): s = o.modifiers.new('suave', 'SUBSURF'); s.levels = s.render_levels = 1; g = o.modifiers.new('grosor', 'SOLIDIFY'); g.thickness = .0085; g.offset = 0; g.use_rim = True
    for o in (a, b): oculta(o, [(1, 1), (416, 0), (481, 1)])
    for o in (c, d): oculta(o, [(1, 0), (416, 1), (481, 0)])
