# COPIA de comparacion: cabello real (hebras) en lugar del terciopelo.   blender -b video_v4_cierre.blend -P pelo_v4.py -> video_v4_pelo.blend
# Cada hebra nace en un triangulo de la piel y guarda su forma en el marco de ese triangulo: Geometry Nodes la recoloca cada cuadro sobre la piel ya deformada.
import bpy, sys, os, math
import numpy as np
from mathutils.kdtree import KDTree
DIR = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, DIR)
D = bpy.data; sc = bpy.context.scene; rng = np.random.default_rng(7); DZ = -.045; E_ = lambda n, v: float(os.environ.get(n, v))
DENS, RAD, NP_ = E_('DENS', 800000), E_('RAD', .00021), 7
nz = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
ss = lambda x, a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
def lee(me, n, k=1): v = np.empty(len(me.vertices) * k, np.float32); me.attributes[n].data.foreach_get('value' if k == 1 else 'vector', v); return v if k == 1 else v.reshape(-1, k)
def onda(P, f, s): r = np.random.default_rng(s); K = r.normal(0, f, (6, 3)); a = r.uniform(0, 6.28, 6); return np.sin(P @ K.T + a).sum(1) / 3.0       # variacion suave, aprox -1..1
def mechones():
    M = []
    for (x, y, z, dire, cur, L_, rb) in ((-0.050, -0.074, 1.255, (-0.80, -0.62, 0.70), (-0.45, 0.10, -1.25), 0.098, 0.023), (-0.018, -0.040, 1.274, (-0.70, -0.20, 1.0), (-0.60, -0.25, -0.75), 0.100, 0.023), (0.022, -0.004, 1.276, (-0.55, 0.12, 1.0), (-0.55, 0.20, -0.70), 0.088, 0.021),
                                         (-0.074, -0.022, 1.250, (-0.75, 0.10, 0.75), (0.35, 0.15, 0.70), 0.056, 0.014), (0.088, -0.040, 1.252, (-0.25, -0.30, 1.0), (-1.05, 0.10, -0.75), 0.068, 0.018), (0.112, 0.000, 1.240, (-0.05, -0.05, 1.0), (-1.05, 0.10, -0.60), 0.060, 0.016)):
        d = nz(np.array(dire, float)); q = np.array(cur); t = np.linspace(0, 1, 24)[:, None]; M.append((np.array((x, y, z + DZ)) + (t * d + t * t * q * .5) * L_, nz(d + t * q), rb * (1 - t[:, 0]) ** .75))
    return M
def campo_cabeza(P, N, dc):
    """direccion de crecimiento, largo e inclinacion en cada raiz de la cabeza"""
    x, y, z = P.T; r = nz(np.c_[x * 1.1, np.zeros(len(x)), z - .955]); atras = ss(y, -.02, .14)
    v = r * (1 - atras)[:, None] * .9 + np.array((0, 1, 0)) * .75 + np.array((0, 0, -1)) * (.15 + 1.25 * atras + .5 * ss(np.abs(x), .10, .20) * (1 - ss(z, 1.05, 1.18)))[:, None]
    L = .0135 + .0030 * ss(z, 1.12, 1.22) + .002 * atras; inc = np.full(len(x), .50)
    or_ = ss(np.abs(x), .212, .232); v = v * (1 - or_)[:, None] + nz(np.c_[x - np.sign(x) * .19, np.full(len(x), .035), z - .972]) * (1.6 * or_)[:, None]; L = L * (1 - or_) + .0060 * or_
    for A, T, R in mechones():
        d = np.linalg.norm(P[:, None] - A[None], axis=2); j = (d - R * .3).argmin(1); w = (1 - ss(d[np.arange(len(P)), j] / np.maximum(R[j], .004), 1.15, 1.7)) * ss(j / 23., .10, .32); v = v * (1 - w)[:, None] + T[j] * (1.8 * w)[:, None]; L = L * (1 - w) + (.017 + .006 * j / 23.) * w; inc = inc * (1 - w) + .26 * w
    return v, L * (.30 + .70 * ss(-dc, .0005, .026)), inc
def campo_cuerpo(o, P, N, dc, F3, arm):
    me = o.data; nom = [g.name for g in o.vertex_groups]; H = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in arm.data.bones}; W = np.zeros((len(me.vertices), len(nom)), np.float32)
    for v in me.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    W = W[F3].mean(1); vd = np.zeros((len(P), 3)); L = np.zeros(len(P)); s = np.zeros(len(P))
    LAR = dict(brazo=.0115, antebrazo=.0115, giro=.0105, mano=.0060, indice=.0032, dedo=.0032, pulgar=.0034, cola=.0140, pie=.0050, pierna=.0090, muslo=.0100)
    for i, n in enumerate(nom):
        if n not in H or n.startswith(('tapado', 'ojo')): continue
        l = next((v for k, v in LAR.items() if n.startswith(k)), .0110); d = nz(H[n][1] - H[n][0]) if not n.startswith(('cadera', 'espalda', 'pecho', 'cuello', 'cabeza', 'clavicula', 'root')) else np.array((0, .25, -1.)); vd += W[:, i, None] * d; L += W[:, i] * l; s += W[:, i]
    tap = sum(W[:, nom.index(g)] for g in ('tapado_playera', 'tapado_jogger') if g in nom); L = L / np.maximum(s, .01)
    vd += np.array((0, .12, -.30)) * (1 - ss(L, .012, .0135))[:, None]                      # el pelo de los brazos cae un poco
    return vd, L * (.35 + .65 * ss(-dc, .0005, .016)), np.full(len(P), .42), tap
def material(nom='mono_cabello_v4', k=1.0):
    m = D.materials.new(nom); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); h = N.new('ShaderNodeBsdfHairPrincipled'); h.model = 'CHIANG'; h.parametrization = 'COLOR'
    hi = N.new('ShaderNodeHairInfo'); ra = N.new('ShaderNodeValToRGB'); ra.color_ramp.elements[0].color = (.115, .031, .0098, 1); ra.color_ramp.elements[1].color = (.285, .086, .028, 1); K.new(hi.outputs['Intercept'], ra.inputs[0])
    hs = N.new('ShaderNodeHueSaturation'); mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .72 * k; mr.inputs['To Max'].default_value = 1.30 * k; K.new(hi.outputs['Random'], mr.inputs['Value']); K.new(mr.outputs['Result'], hs.inputs['Value']); K.new(ra.outputs[0], hs.inputs['Color'])
    K.new(hs.outputs[0], h.inputs['Color']); h.inputs['Roughness'].default_value = .42; h.inputs['Radial Roughness'].default_value = .60; h.inputs['Coat'].default_value = 0; K.new(h.outputs[0], o.inputs['Surface']); return m
def arbol(piel):
    g = D.node_groups.new('pelo_sigue_' + piel.name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N, K = g.nodes, g.links
    gi, go, oi, pos, sp = [N.new(t) for t in ('NodeGroupInput', 'NodeGroupOutput', 'GeometryNodeObjectInfo', 'GeometryNodeInputPosition', 'GeometryNodeSetPosition')]; oi.inputs['Object'].default_value = piel; oi.transform_space = 'RELATIVE'
    def at(n, t): a = N.new('GeometryNodeInputNamedAttribute'); a.data_type = t; a.inputs['Name'].default_value = n; return a.outputs['Attribute']
    def P(n): s = N.new('GeometryNodeSampleIndex'); s.data_type = 'FLOAT_VECTOR'; s.domain = 'POINT'; K.new(oi.outputs['Geometry'], s.inputs['Geometry']); K.new(pos.outputs[0], s.inputs['Value']); K.new(at(n, 'INT'), s.inputs['Index']); return s.outputs[0]
    def V(op, a, b=None):
        v = N.new('ShaderNodeVectorMath'); v.operation = op; K.new(a, v.inputs[0])
        if b is not None: K.new(b, v.inputs['Scale' if op == 'SCALE' else 1])
        return v.outputs[0]
    p0, p1, p2 = P('i0'), P('i1'), P('i2'); a, b = V('SUBTRACT', p1, p0), V('SUBTRACT', p2, p0); t = V('NORMALIZE', a); n = V('NORMALIZE', V('CROSS_PRODUCT', a, b)); bt = V('CROSS_PRODUCT', n, t); s1, s2 = [N.new('ShaderNodeSeparateXYZ') for _ in 'ab']; K.new(at('marco', 'FLOAT_VECTOR'), s1.inputs[0]); K.new(at('peso', 'FLOAT_VECTOR'), s2.inputs[0])
    r = V('ADD', p0, V('ADD', V('SCALE', a, s2.outputs[0]), V('SCALE', b, s2.outputs[1]))); r = V('ADD', r, V('ADD', V('SCALE', t, s1.outputs[0]), V('ADD', V('SCALE', bt, s1.outputs[1]), V('SCALE', n, s1.outputs[2])))); K.new(gi.outputs[0], sp.inputs['Geometry']); K.new(r, sp.inputs['Position']); K.new(sp.outputs[0], go.inputs[0]); return g
def pela(piel, base, col, mat, campo, nombre):
    me = base.data; V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3).astype(float); Q = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', Q); Q = Q.reshape(-1, 4); T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); dc = lee(me, 'd_cara')
    nn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); ar = np.linalg.norm(nn, axis=1) / 2; ok = dc[T].max(1) < .0004
    if campo == 'cabeza': bi = lee(me, 'boca_int')[T].max(1); ok &= (bi < .01) & (lee(me, 'orejas_int')[T].max(1) < .02) & (V[T].mean(1)[:, 2] > .80)
    p = ar * ok; n = int(p.sum() * DENS); it = np.sort(rng.choice(len(T), n, p=p / p.sum())); F = T[it]; u = rng.random((n, 2)); u = np.where(u.sum(1, keepdims=True) > 1, 1 - u, u); a, b = V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]; R = V[F[:, 0]] + a * u[:, :1] + b * u[:, 1:]
    vn = np.empty(len(V) * 3, np.float32); me.vertices.foreach_get('normal', vn); Nn = nz(vn.reshape(-1, 3)[F].mean(1)); dd = dc[F].mean(1)
    if campo == 'cabeza': v, L, inc = campo_cabeza(R, Nn, dd); tap = np.zeros(n)
    else: v, L, inc, tap = campo_cuerpo(base, R, Nn, dd, F, D.objects['mono_rig'])
    q = tap < .35; F, u, a, b, R, Nn, v, L, inc = [k[q] for k in (F, u, a, b, R, Nn, v, L, inc)]; n = len(R)
    v = v + .16 * np.c_[onda(R, 28, 1), onda(R, 28, 2), onda(R, 28, 3)] + rng.normal(0, .10, (n, 3)); tg = nz(v - Nn * (v * Nn).sum(1, keepdims=True)); L = L * (1 + .16 * onda(R, 45, 4)) * rng.uniform(.72, 1.12, n); inc = inc * rng.uniform(.75, 1.25, n)
    t = np.linspace(0, 1, NP_)[None, :, None]; al = np.sin(inc)[:, None, None]; O = L[:, None, None] * (t * np.sqrt(1 - al ** 2 * .6) * tg[:, None] + (al * (t - .58 * t * t) * 1.25 - .02) * Nn[:, None]); O += L[:, None, None] * t ** 2 * .10 * rng.normal(0, 1, (n, 1, 3))
    m = max(int(n / 26), 1); ce = rng.choice(n, m, replace=False); kd = KDTree(m); [kd.insert(R[c], i) for i, c in enumerate(ce)]; kd.balance(); cl = ce[np.array([kd.find(r)[1] for r in R])]; junta = (.42 + .20 * rng.random(n))[:, None, None] * t ** 1.6; dist = np.linalg.norm(R[cl] - R, axis=1); junta *= (dist < .008)[:, None, None]
    PT = R[:, None] + O; PT = PT * (1 - junta) + junta * (R[cl][:, None] + O[cl] * (L / L[cl])[:, None, None]); LO = PT - R[:, None]
    e1 = nz(a); e3 = nz(np.cross(a, b)); e2 = np.cross(e3, e1); loc = np.stack([(LO * e[:, None]).sum(2) for e in (e1, e2, e3)], 2).astype(np.float32)
    hc = D.hair_curves.new(nombre); hc.add_curves([NP_] * n); hc.points.foreach_set('position', PT.astype(np.float32).ravel()); hc.materials.append(mat)
    def pon(nom, tipo, dom, v, k='value'): x = hc.attributes.get(nom) or hc.attributes.new(nom, tipo, dom); x.data.foreach_set(k, v)
    pf = (1 - .80 * np.linspace(0, 1, NP_) ** 1.5); pon('radius', 'FLOAT', 'POINT', (RAD * rng.uniform(.8, 1.2, (n, 1)) * pf[None]).astype(np.float32).ravel()); pon('marco', 'FLOAT_VECTOR', 'POINT', loc.ravel(), 'vector'); pon('peso', 'FLOAT_VECTOR', 'CURVE', np.c_[u, np.zeros(n)].astype(np.float32).ravel(), 'vector')
    for i in range(3): pon('i%d' % i, 'INT', 'CURVE', F[:, i].astype(np.int32))
    o = D.objects.new(nombre, hc); col.objects.link(o); md = o.modifiers.new('sigue la piel', 'NODES'); md.node_group = arbol(piel); print('DATO', nombre, n, 'hebras, largo medio %.1f mm' % (L.mean() * 1000), flush=True); return o
col = D.collections.new('cabello'); sc.collection.children.link(col); mat = material(); cab, cue = D.objects['mono_cabeza'], D.objects['mono_cuerpo']
piel = cue.copy(); piel.name = 'mono_cuerpo_base_pelo'; col.objects.link(piel); [piel.modifiers.remove(m) for m in list(piel.modifiers) if m.type == 'MASK']; piel.hide_render = True
pela(cab, cab, col, mat, 'cabeza', 'cabello_cabeza'); pela(piel, cue, col, material('mono_cabello_cuerpo_v4', 1.30), 'cuerpo', 'cabello_cuerpo')
sc.cycles_curves.shape = 'RIBBONS'; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, os.environ.get('SALIDA', 'video_v4_pelo.blend')), copy=True); print('GUARDADO')
