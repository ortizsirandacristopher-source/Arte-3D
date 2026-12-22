# Cabeza v4 del changuito segun Carareferencia.jpeg (sin el platano): UNA malla SDF con cuencas, boca con interior y orejas;
# aparte solo lo que en la vida real es aparte: globos oculares, parpados, dientes, lengua, cejas y pelo.
# Prueba: blender -b --factory-startup -P cara_v4.py -- salida.png [muestras] [angulo] [clave=valor ...]
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
DIR = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(DIR, '..', 'escena_generica', 'lib'))
from superficie_sdf import Campo, smin, surface_nets, a_malla_bm

HC = float(os.environ.get('H_CARA', 0.0024))
OJO = Vector((0.0880, -0.1130, 1.0590)); RO = 0.0790          # centro (lado L) y radio del globo
AP = (0.0550, 0.0620)                                       # semiejes de la abertura del ojo
BW, BZ = 0.074, 0.972                                     # boca: semiancho y altura de las comisuras

PHI = math.radians(17); CAIDA = math.radians(9)                                    # los ojos se abren hacia afuera siguiendo la curva de la cabeza
NARIZ = (-0.203, -0.199)                                  # y del centro y de las aletas
def rho_ojo(A, Y, Z):
    """Radio normalizado respecto a la abertura (1 = borde) y profundidad a lo largo de la direccion del ojo."""
    dx, dy = A - OJO.x, Y - OJO.y; u = dx * math.cos(PHI) + dy * math.sin(PHI); return np.sqrt((u / AP[0]) ** 2 + ((Z - OJO.z) / AP[1]) ** 2), dx * math.sin(PHI) - dy * math.cos(PHI)

def smax(a, b, k): return -smin(-a, -b, k)
def elip(X, Y, Z, c, e): return (np.sqrt(((X - c[0]) / e[0]) ** 2 + ((Y - c[1]) / e[1]) ** 2 + ((Z - c[2]) / e[2]) ** 2) - 1) * min(e)

def labios(x, w=BW, z0=BZ, baja=0.012, abre=0.040):
    """Curvas del labio superior e inferior vistas de frente."""
    u = np.clip(np.abs(x) / w, 0, 1); zt = z0 - baja * (1 - u ** 2); return zt, zt - abre * (1 - u ** 2) ** 0.75

def d_oreja(X, Y, Z):
    A = np.abs(X); a = math.radians(24); x, y = A - 0.226, Y - 0.018                       # pabellon abierto hacia el frente
    xr, yr = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
    pab = elip(xr, yr, Z, (0, 0, 1.024), (0.066, 0.025, 0.076)); hue = elip(xr, yr, Z, (0.004, -0.021, 1.026), (0.047, 0.026, 0.057))
    ant = elip(xr, yr, Z, (-0.018, -0.004, 1.020), (0.020, 0.013, 0.030)); pab = smin(pab, elip(xr, yr, Z, (-0.016, 0.014, 1.022), (0.046, 0.026, 0.056)), 0.018)
    return pab, hue, ant

def campo_cabeza():
    C = Campo((-0.33, -0.30, 0.83), (0.33, 0.24, 1.41), HC); X, Y, Z = C.coords(); A = np.abs(X)
    F = elip(X, Y, Z, (0, 0.012, 1.105), (0.200, 0.182, 0.186))
    F = smin(F, elip(X, Y, Z, (0, -0.008, 1.008), (0.180, 0.158, 0.116)), 0.09)            # mandibula ancha y redonda
    F = smin(F, elip(X, Y, Z, (0, -0.120, 0.962), (0.100, 0.085, 0.062)), 0.070)            # hocico corto
    F = smin(F, elip(A, Y, Z, (0.104, -0.094, 0.972), (0.060, 0.054, 0.046)), 0.06)        # cachetes
    F = smin(F, elip(X, Y, Z, (0, -0.122, 0.926), (0.070, 0.076, 0.036)), 0.05)            # barbilla redonda
    F = smin(F, elip(A, Y, Z, (0.076, -0.106, 1.130), (0.056, 0.040, 0.030)), 0.06)        # arco de las cejas
    pab, hue, ant = d_oreja(X, Y, Z)
    F = smin(F, smin(smax(pab, -hue, 0.012), ant, 0.014), 0.022)
    # parpados: anillo de carne que abraza al globo; luego se vacia la cuenca y la abertura
    A0 = A; A = np.sqrt(X ** 2 + 0.018 ** 2) - 0.0018                                     # simetria suave: sin pliegue en el entrecejo
    dg = np.sqrt((A - OJO.x) ** 2 + (Y - OJO.y) ** 2 + (Z - OJO.z) ** 2)
    rho, hon = rho_ojo(A, Y, Z)
    # la cara pasa lisa alrededor del ojo: junto a la abertura la piel queda a la altura del globo y se mezcla poco a poco con la forma de la cara
    uu = (A - OJO.x) * math.cos(PHI) + (Y - OJO.y) * math.sin(PHI); rr = np.maximum(rho, 1e-3); borde = np.sqrt(np.maximum(RO ** 2 - (uu / rr) ** 2 - ((Z - OJO.z) / rr) ** 2, 0)) + 0.0080
    w = np.clip((rho - 0.95) / (0.62 + 0.45 * np.clip(uu / 0.05, 0, 1)), 0, 1); w = 1 - w * w * w * (w * (w * 6 - 15) + 10); F = np.where(hon > -0.02, F + ((hon - borde) * 0.92 - F) * w * np.clip((hon + 0.02) / 0.03, 0, 1), F)
    F = smin(F, dg - (RO + 0.0085), 0.035)                                                # carne de los parpados: envuelve TODO el globo, tambien de lado
    F = np.maximum(F, -(dg - (RO + 0.0036)))
    tun = np.maximum((rho - 1.0 - np.clip((dg - RO - 0.004) / 0.022, 0, 1) * 0.10) * AP[0], -hon); F = smax(F, -tun, 0.007); A = A0
    # nariz de boton con dos fosas
    F = smin(F, elip(X, Y, Z, (0, NARIZ[0], 1.012), (0.0250, 0.020, 0.0150)), 0.006); F = smin(F, elip(A, Y, Z, (0.0200, NARIZ[1], 1.006), (0.0125, 0.0145, 0.0105)), 0.005)
    F = smax(F, -elip(A, Y, Z, (0.0115, NARIZ[0] - 0.0155, 1.0010), (0.0056, 0.0085, 0.0040)), 0.0025)
    # labios y cavidad
    zt, zb = labios(X); front = Y < -0.09
    bx = np.maximum(A - BW, 0); lab = np.sqrt(bx ** 2 + np.minimum(np.abs(Z - zt), np.abs(Z - zb)) ** 2)
    F = np.where(front & (lab < 0.02), F - 0.0022 * np.clip(1 - lab / 0.02, 0, 1) ** 2, F)
    d2 = np.maximum(np.maximum(Z - zt, zb - Z), (A - BW) * 0.6); cav = np.maximum(d2 + np.maximum(Y + 0.195, 0) * 0.12, Y + 0.105)
    F = smax(F, -cav, 0.015)
    # nacimiento del cuello
    F = smin(F, np.maximum(np.sqrt(X ** 2 + (Y - 0.012) ** 2) - 0.062, Z - 0.93), 0.05)
    C.F = F.astype(np.float32)
    # mechones de terciopelo fundidos a la cabeza: (raiz, direccion, curva, largo, radio)
    for (x, y, z, dire, cur, L_, rb) in ((-0.050, -0.074, 1.255, (-0.80, -0.62, 0.70), (-0.45, 0.10, -1.25), 0.098, 0.023), (-0.018, -0.040, 1.274, (-0.70, -0.20, 1.0), (-0.60, -0.25, -0.75), 0.100, 0.023),
                                         (0.022, -0.004, 1.276, (-0.55, 0.12, 1.0), (-0.55, 0.20, -0.70), 0.088, 0.021), (-0.074, -0.022, 1.250, (-0.75, 0.10, 0.75), (0.35, 0.15, 0.70), 0.056, 0.014),
                                         (0.088, -0.040, 1.252, (-0.25, -0.30, 1.0), (-1.05, 0.10, -0.75), 0.068, 0.018), (0.112, 0.000, 1.240, (-0.05, -0.05, 1.0), (-1.05, 0.10, -0.60), 0.060, 0.016)):
        d = np.array(Vector(dire).normalized()); q = np.array(cur); P = [tuple(np.array((x, y, z)) + (t * d + t * t * q * 0.5) * L_) + (max(rb * (1 - t) ** 0.75, 0.0022),) for t in np.linspace(0, 1, 9)]; C.cadena(P, 0.007)
    return C

def mascara_cara(V):
    """Distancia con signo a la mascara clara (positivo = cara clara): dos arcos con pico en la frente y mandibula."""
    A, Y, Z = np.abs(V[:, 0]), V[:, 1], V[:, 2]
    e1 = (1 - np.sqrt(((A - 0.081) / np.where(A > 0.081, 0.135, 0.092)) ** 2 + ((Z - 1.064) / 0.127) ** 2)) * 0.095
    e2 = (1 - np.sqrt((A / 0.215) ** 2 + ((Z - 0.984) / 0.102) ** 2)) * 0.105
    lado = (-0.078 - 1.3 * (Z - 1.015) ** 2 - Y) * 0.9                                   # de lado la orilla es UNA sola curva
    return -smax(-smax(e1, e2, 0.045 * np.clip((A - 0.05) / 0.05, 0.05, 1)), -lado, 0.03 * np.clip((A - 0.06) / 0.06, 0.02, 1))

def deforma_boca(P, w, z0, baja, abre, y_o=0.0):
    """Lleva la boca del modelo (abierta, sonriente) a otra forma. El desplazamiento de cada labio se suaviza mas cuanto mas lejos
    esta el punto (piel elastica), sin salto en las comisuras, y se apaga antes de llegar a los parpados."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; A = np.abs(x); zt, zb = labios(A); s = w / BW
    g = np.linspace(-0.2, 0.2, 401); gt, gb = labios(g); u = np.clip(np.abs(g), 0, BW); gt2, gb2 = labios(u * s, w, z0, baja, abre)
    dist = np.sqrt(np.maximum(A - BW, 0) ** 2 + np.maximum(np.maximum(z - zt, zb - z), 0) ** 2)
    sig = np.array([0.0, 0.003, 0.007, 0.013, 0.022]); niv = np.interp(dist, (0.0, 0.004, 0.012, 0.026, 0.050), np.arange(5.0))
    def tabla(d):
        T = []
        for q in sig:
            if q == 0: T.append(d); continue
            m = int(4 * q / 0.001); kr = np.exp(-0.5 * (np.arange(-m, m + 1) * 0.001 / q) ** 2); T.append(np.convolve(np.pad(d, m, 'edge'), kr / kr.sum(), 'valid'))
        T = np.array(T); a = np.minimum(niv.astype(int), 3); f = niv - a; c = np.stack([np.interp(x, g, t) for t in T]); q = np.arange(len(x)); return c[a, q] * (1 - f) + c[a + 1, q] * f
    dt, db = tabla(gt2 - gt), tabla(gb2 - gb); m = 0.0004 + 0.9 * np.maximum(A - BW * 0.96, 0); t = np.clip((z - zb + m) / (zt - zb + 2 * m), 0, 1); dz = db + (dt - db) * t
    f = np.clip(1 - np.sqrt(np.maximum(A - BW, 0) ** 2 + (np.maximum(z - zt, 0) * 1.35) ** 2 + (np.maximum(zb - z, 0) * 1.45) ** 2) / 0.052, 0, 1); f = f * f * (3 - 2 * f) * np.clip((-0.055 - y) / 0.05, 0, 1)
    rho, _ = rho_ojo(A, y, z); e = np.clip((rho - 1.08) / 0.42, 0, 1); f = f * e * e * (3 - 2 * e)
    Q = P.copy(); Q[:, 2] += dz * f; Q[:, 0] += x * (s - 1) * f; Q[:, 1] += y_o * f; return Q

FORMAS = dict(boca_cerrada=(0.062, 0.974, 0.014, 0.0006, 0.001), boca_plana=(0.046, 0.958, 0.001, 0.0006, 0.0), boca_o=(0.030, 0.947, -0.010, 0.040, -0.006),
              boca_habla=(0.050, 0.964, 0.006, 0.026, -0.002), boca_triste=(0.044, 0.950, -0.010, 0.0006, 0.0), sonrisa_grande=(0.077, 0.981, 0.018, 0.046, 0.0))

# ------------------------------------------------------------------ materiales
class Nodos:
    def __init__(s, nombre):
        s.m = bpy.data.materials.new(nombre); s.m.use_nodes = True; s.N, s.L = s.m.node_tree.nodes, s.m.node_tree.links; s.b = s.N['Principled BSDF']
    def attr(s, n, sal='Fac'): a = s.N.new('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs[sal]
    def rango(s, v, a, b, c=0.0, d=1.0):
        n = s.N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; s.L.new(v, n.inputs['Value'])
        for k, x in zip(('From Min', 'From Max', 'To Min', 'To Max'), (a, b, c, d)): n.inputs[k].default_value = x
        return n.outputs['Result']
    def mate(s, op, a, b=0.0):
        n = s.N.new('ShaderNodeMath'); n.operation = op
        for i, x in enumerate((a, b)):
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: s.L.new(x, n.inputs[i])
        return n.outputs[0]
    def mezcla(s, f, a, b):
        n = s.N.new('ShaderNodeMix'); n.data_type = 'RGBA'; s.L.new(f, n.inputs['Factor'])
        for k, x in (('A', a), ('B', b)):
            if isinstance(x, tuple): n.inputs[k].default_value = x if len(x) == 4 else (*x, 1)
            else: s.L.new(x, n.inputs[k])
        return n.outputs['Result']
    def ruido(s, esc, det=3, vec=None):
        n = s.N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = esc; n.inputs['Detail'].default_value = det
        s.L.new(vec or s.attr('reposo', 'Vector'), n.inputs['Vector']); return n.outputs['Fac']

PIEL = (0.93, 0.470, 0.195); PIEL_ROJA = (0.86, 0.205, 0.095); CAFE = (0.092, 0.024, 0.0080); CAFE_CL = (0.200, 0.058, 0.018)

def mat_piel():
    k = Nodos('mono_piel_v4'); b = k.b
    c = k.mezcla(k.rango(k.ruido(9), 0.35, 0.68), PIEL, (0.96, 0.515, 0.225))
    c = k.mezcla(k.mate('MULTIPLY', k.attr('rubor'), 0.62), c, PIEL_ROJA); c = k.mezcla(k.attr('orejas_int'), c, (0.60, 0.135, 0.075))
    borde = k.mate('ADD', k.attr('d_cara'), k.mate('MULTIPLY', k.mate('SUBTRACT', k.ruido(420, 2), 0.5), 0.0035)); piel = k.rango(borde, -0.0016, 0.0016)
    # terciopelo: base profunda y pareja; la felpa 'peinada' cambia muy poco el tono en zonas grandes
    peine = k.rango(k.ruido(16, 2), 0.35, 0.65); pelo = k.mezcla(peine, (0.136, 0.0365, 0.0117), (0.152, 0.0415, 0.0134)); c = k.mezcla(piel, pelo, c)
    c = k.mezcla(k.mate('MULTIPLY', k.attr('nariz'), 0.85), c, (0.80, 0.215, 0.120)); c = k.mezcla(k.mate('MULTIPLY', k.attr('fosas'), 0.85), c, (0.20, 0.022, 0.012))
    c = k.mezcla(k.rango(k.attr('linea_ojo'), 0.25, 0.6), c, (0.030, 0.009, 0.004))
    c = k.mezcla(k.attr('boca_int'), c, (0.105, 0.010, 0.008)); k.L.new(c, b.inputs['Base Color'])
    def dos(sal, terc, pl): k.L.new(k.rango(piel, 0, 1, terc, pl), b.inputs[sal])
    dos('Roughness', 0.95, 0.52); dos('Subsurface Weight', 0.0, 0.22); dos('Specular IOR Level', 0.08, 0.35); dos('Sheen Weight', 1.0, 0.18); dos('Sheen Roughness', 0.48, 0.45)
    b.inputs['Subsurface Scale'].default_value = 0.012; b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.18); k.L.new(k.mezcla(piel, k.mezcla(peine, (0.95, 0.46, 0.24), (1.0, 0.62, 0.36)), (1.0, 0.72, 0.5)), b.inputs['Sheen Tint'])
    fibra = k.rango(piel, 0, 1, 1.0, 0.30); h = k.mate('ADD', k.mate('MULTIPLY', k.ruido(900, 2), 0.65), k.mate('MULTIPLY', k.ruido(240, 3), 0.35))
    bp = k.N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = 0.0016; k.L.new(k.mate('MULTIPLY', fibra, 0.55), bp.inputs['Strength']); k.L.new(h, bp.inputs['Height']); k.L.new(bp.outputs['Normal'], b.inputs['Normal']); return k.m

def mat_liso(nombre, col, rug=0.4, **kw):
    k = Nodos(nombre); k.b.inputs['Base Color'].default_value = (*col, 1); k.b.inputs['Roughness'].default_value = rug
    for a, v in kw.items(): k.b.inputs[a.replace('_', ' ')].default_value = v
    return k.m

def mat_ojo():
    """Iris grande cafe-ambar mas claro abajo, pupila grande, contorno oscuro y brillo pintado (siempre presente, como en la referencia)."""
    k = Nodos('mono_ojo_v4'); tc = k.N.new('ShaderNodeTexCoord'); sp = k.N.new('ShaderNodeSeparateXYZ'); esc = k.N.new('ShaderNodeVectorMath'); esc.operation = 'SCALE'; esc.inputs['Scale'].default_value = 0.865; k.L.new(tc.outputs['Object'], esc.inputs[0]); k.L.new(esc.outputs[0], sp.inputs[0]); x, y, z = sp.outputs
    r = k.mate('SQRT', k.mate('ADD', k.mate('POWER', x, 2), k.mate('POWER', z, 2)))
    iris = k.mezcla(k.rango(z, 0.018, -0.034), (0.165, 0.030, 0.006), (0.95, 0.42, 0.035)); iris = k.mezcla(k.rango(r, 0.0335, 0.0385), iris, (0.050, 0.012, 0.004))
    c = k.mezcla(k.rango(r, 0.0290, 0.0312), (0.002, 0.0015, 0.0015), iris); c = k.mezcla(k.rango(r, 0.0378, 0.0396), c, (0.86, 0.85, 0.83)); c = k.mezcla(k.rango(y, -0.01, 0.0), c, (0.86, 0.85, 0.83))
    def pto(px, pz, rad):
        q = k.mate('SQRT', k.mate('ADD', k.mate('POWER', k.mate('SUBTRACT', x, px), 2), k.mate('POWER', k.mate('SUBTRACT', z, pz), 2))); return k.rango(q, rad, rad * 0.82)
    h = k.mate('MULTIPLY', k.mate('MAXIMUM', pto(-0.0135, 0.0165, 0.0088), k.mate('MULTIPLY', pto(0.013, -0.015, 0.0040), 0.45)), k.rango(y, 0.0, -0.01))
    k.L.new(k.mezcla(h, c, (1, 1, 1)), k.b.inputs['Base Color']); k.b.inputs['Emission Color'].default_value = (1, 1, 1, 1); k.L.new(k.mate('MULTIPLY', h, 0.75), k.b.inputs['Emission Strength'])
    k.b.inputs['Roughness'].default_value = 0.12; k.b.inputs['Coat Weight'].default_value = 1.0; k.b.inputs['Coat Roughness'].default_value = 0.02; return k.m

def mat_pelo():
    m = bpy.data.materials.new('mono_pelo_v4'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); h = N.new('ShaderNodeBsdfHairPrincipled')
    h.parametrization = 'COLOR'; hi = N.new('ShaderNodeHairInfo'); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = (*CAFE, 1); mx.inputs['B'].default_value = (*CAFE_CL, 1)
    r = N.new('ShaderNodeMapRange'); L.new(hi.outputs['Intercept'], r.inputs['Value']); r.inputs['To Min'].default_value = 0.15; r.inputs['To Max'].default_value = 0.85; L.new(r.outputs['Result'], mx.inputs['Factor'])
    L.new(mx.outputs['Result'], h.inputs['Color']); h.inputs['Roughness'].default_value = 0.55; h.inputs['Radial Roughness'].default_value = 0.75; h.inputs['Coat'].default_value = 0.0; [setattr(q, 'default_value', 0.25) for q in h.inputs if q.name.lower() == 'random color']
    L.new(h.outputs[0], o.inputs['Surface']); return m

# ------------------------------------------------------------------ geometria auxiliar
def obj(nombre, bm, col, mats, liso=True):
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    if liso: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    o = bpy.data.objects.new(nombre, me); col.objects.link(o); return o

def esfera_bm(r, u=64, v=40):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r); return bm

def tubo_cerrado(pts, radios, seg=14, aplana=1.0, normales=None):
    """Tubo con radio variable y puntas CERRADAS (la ceja v3 tenia los extremos abiertos)."""
    bm = bmesh.new(); n = len(pts); an = []; P = [Vector(p) for p in pts]
    for i in range(n):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); u = t.cross(normales[i] if normales else Vector((0, -1, 0))).normalized(); w = t.cross(u).normalized()
        an.append([bm.verts.new(P[i] + (u * math.cos(2 * math.pi * k / seg) + w * math.sin(2 * math.pi * k / seg) * aplana) * radios[i]) for k in range(seg)])
    for i in range(n - 1):
        for k in range(seg): bm.faces.new((an[i][k], an[i][(k + 1) % seg], an[i + 1][(k + 1) % seg], an[i + 1][k]))
    for fila, p in ((an[0], P[0]), (an[-1], P[-1])):
        c = bm.verts.new(p)
        for k in range(seg): bm.faces.new((fila[k], fila[(k + 1) % seg], c))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def curvas_pelo(nombre, pts, radio, col, mat):
    """pts: (N, K, 3). Radio en la raiz, afinado a la punta."""
    n, k = pts.shape[:2]; cu = bpy.data.hair_curves.new(nombre); cu.add_curves([k] * n); cu.position_data.foreach_set('vector', pts.reshape(-1).astype(np.float32))
    ra = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT'); perf = np.linspace(1, 0.12, k) ** 0.8
    ra.data.foreach_set('value', (np.broadcast_to(radio, (n,))[:, None] * perf).reshape(-1).astype(np.float32)); cu.materials.append(mat); o = bpy.data.objects.new(nombre, cu); col.objects.link(o); return o

def normaliza(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def pelaje(o, V, col, mat, n=70000):
    """Pelito corto peinado desde el pico de la frente hacia atras y a los lados, y mechones de punta en la coronilla."""
    rg = np.random.default_rng(5); me = o.data; me.calc_loop_triangles(); T = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3)
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; cen = (a + b + c) / 3; nor = np.cross(b - a, c - a); ar = np.linalg.norm(nor, axis=1) / 2
    pab, _, _ = d_oreja(cen[:, 0], cen[:, 1], cen[:, 2]); d = mascara_cara(cen); ok = (d < 0.001) & (pab > 0.004) & (cen[:, 2] > 0.875) & ~((np.abs(cen[:, 0]) < 0.09) & (cen[:, 1] < -0.06) & (cen[:, 2] < 0.99)); p = ar * ok; p /= p.sum()
    it = rg.choice(len(T), n, p=p); u, v = rg.random(n), rg.random(n); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    P = a[it] + (b[it] - a[it]) * u[:, None] + (c[it] - a[it]) * v[:, None]; Nn = normaliza(nor[it]); dd = -mascara_cara(P)
    fl = P - np.array([0, -0.200, 1.120]); fl[:, 2] -= 0.10 * np.clip((P[:, 1] + 0.02) / 0.1, 0, 1) + 0.05 * np.clip((1.10 - P[:, 2]) / 0.08, 0, 1)
    fl += 0.018 * np.sin(P[:, [2, 0, 1]] * 55); fl = normaliza(fl - (fl * Nn).sum(1, keepdims=True) * Nn); fl = normaliza(fl + rg.normal(0, 0.055, (n, 3)))
    L = (0.0065 + 0.0075 * np.clip(dd / 0.03, 0, 1)) * rg.uniform(0.75, 1.2, n); K = 5; t = np.linspace(0, 1, K)
    H = P[:, None] - Nn[:, None] * 0.0008 + (L[:, None] * t)[..., None] * (fl[:, None] * 0.97) + (L[:, None] * (0.27 * t - 0.20 * t * t))[..., None] * Nn[:, None]
    obs = [curvas_pelo('mono_pelito', H, 0.00034, col, mat)]
    # mechones: (raiz x, y, z aprox, direccion, largo, radio de base)
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons([tuple(q) for q in V], [tuple(q.vertices) for q in me.polygons]); G = []
    for (x, y, dire, cur, L_, rb, m) in ((-0.046, -0.058, (-0.80, -0.42, 0.75), (-0.55, 0.0, -1.35), 0.088, 0.032, 2000), (-0.016, -0.060, (-0.62, -0.34, 1.0), (-0.62, 0.0, -0.75), 0.080, 0.031, 2000),
                                         (0.022, -0.050, (-0.55, -0.28, 0.9), (-0.55, 0.0, -0.70), 0.070, 0.030, 1800), (-0.076, -0.040, (-0.60, -0.30, 0.55), (0.55, 0.0, 0.75), 0.048, 0.019, 1000),
                                         (0.106, -0.020, (-0.02, -0.20, 1.0), (-0.75, 0.0, -0.10), 0.046, 0.017, 900), (0.124, -0.010, (0.16, -0.15, 0.9), (-0.65, 0.0, 0.0), 0.036, 0.014, 700)):
        rr = rb * np.sqrt(rg.random(m)); an = rg.uniform(0, 2 * math.pi, m); dv = np.array(Vector(dire).normalized()); cv = np.array(cur); t = np.linspace(0, 1, 9)
        rz = []
        for qx, qy in zip(x + rr * np.cos(an), y + rr * np.sin(an) * 0.8):
            h = bvh.ray_cast(Vector((qx, qy, 1.6)), Vector((0, 0, -1))); rz.append(tuple(h[0]))
        R0 = np.array(rz); ce = R0.mean(0); eje = ce + (t[:, None] * dv + (t ** 2)[:, None] * cv * 0.5) * L_; off = R0 - ce; cierre = (1 - t) ** 0.62 * (1 - 0.30 * t)
        la = rg.uniform(0.80, 1.0, m); G.append(eje[None] * la[:, None, None] + ce * (1 - la[:, None, None]) + off[:, None] * cierre[None, :, None] + rg.normal(0, 0.0005, (m, 1, 3)) * t[None, :, None])
    obs.append(curvas_pelo('mono_mechones', np.concatenate(G), 0.00055, col, mat)); return obs

# ------------------------------------------------------------------ montaje
def build_cabeza(col, pelo=False):
    C = campo_cabeza(); V, Q = surface_nets(C.F, C.lo, C.h); bm = a_malla_bm(V, Q, 2); cab = obj('mono_cabeza', bm, col, [mat_piel()]); me = cab.data
    V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); A = np.abs(V[:, 0])
    def at(n, v): q = me.attributes.new(n, 'FLOAT', 'POINT'); q.data.foreach_set('value', np.clip(v, -1, 1).astype(np.float32))
    pab, hue, ant = d_oreja(*V.T); d = mascara_cara(V); es_or = pab < 0.006; _a = math.radians(24); yr_or = (A - 0.226) * math.sin(_a) + (V[:, 1] - 0.018) * math.cos(_a); at('d_cara', np.where(es_or, np.maximum(d, np.where(hue < 0.004, 0.006, np.minimum((0.006 - pab) * 1.5 - 0.002, (0.0045 - yr_or) * 1.0))), d))
    at('orejas_int', np.clip(1 - hue / 0.006, 0, 1) * np.clip((0.30 - np.abs(A - 0.226) / 0.066 * 0.30) / 0.12, 0, 1) * 0.75 * (pab < 0.004))
    bola = lambda c, r: np.clip(1 - np.linalg.norm(np.c_[A, V[:, 1:]] - np.array(c), axis=1) / r, 0, 1)
    eo, _ = rho_ojo(A, V[:, 1], V[:, 2]); orb = np.clip(1 - np.abs(eo - 1.05) / 0.30, 0, 1) * (V[:, 1] < -0.075)
    at('linea_ojo', np.clip(1 - np.abs(eo - 0.985) / 0.055, 0, 1) * (V[:, 1] < -0.075) * np.clip(0.35 + (V[:, 2] - OJO.z) / 0.045, 0.0, 1))
    at('nariz', np.clip((0.0045 - np.minimum(elip(A, V[:, 1], V[:, 2], (0, NARIZ[0], 1.012), (0.0250, 0.020, 0.0150)), elip(A, V[:, 1], V[:, 2], (0.0200, NARIZ[1], 1.006), (0.0125, 0.0145, 0.0105)))) / 0.004, 0, 1))
    at('fosas', np.clip(1.6 - np.sqrt(((A - 0.0115) / 0.0050) ** 2 + ((V[:, 2] - 1.0010) / 0.0036) ** 2), 0, 1) * (V[:, 1] < -0.15))
    at('rubor', np.clip(np.clip(1 - np.sqrt(((A - 0.130) / 0.044) ** 2 + ((V[:, 2] - 0.984) / 0.032) ** 2), 0, 1) * (V[:, 1] < -0.05) * 1.0 + bola((0, NARIZ[0], 1.008), 0.032) * 1.5 + orb * 0.0, 0, 1))
    zt, zb = labios(V[:, 0]); dentro = (V[:, 2] < zt + 0.004) & (V[:, 2] > zb - 0.004) & (A < BW + 0.002) & (V[:, 1] > -0.24)
    # profundidad respecto al labio: la piel exterior a esa altura
    from mathutils.bvhtree import BVHTree
    prof = np.zeros(len(V)); ys_, yi_ = np.interp(A, *_perfil_labio(C)), np.interp(A, *_perfil_labio(C, False)); tt = np.clip((V[:, 2] - zb) / np.maximum(zt - zb, 1e-4), 0, 1); yl = yi_ + (ys_ - yi_) * tt; prof = np.clip((V[:, 1] - yl - 0.003) / 0.008, 0, 1); at('boca_int', prof * dentro * (V[:, 1] < -0.08))
    r = me.attributes.new('reposo', 'FLOAT_VECTOR', 'POINT'); r.data.foreach_set('vector', V.reshape(-1))
    # formas de la boca y mejillas
    cab.shape_key_add(name='Basis')
    for n, a in FORMAS.items(): kb = cab.shape_key_add(name=n); kb.data.foreach_set('co', deforma_boca(V, *a).reshape(-1).astype(np.float32))
    W = V.copy(); f = bola((0.105, -0.12, 0.985), 0.06) ** 1.5; W[:, 2] += 0.010 * f; W[:, 1] -= 0.004 * f; kb = cab.shape_key_add(name='mejillas_sonrisa'); kb.data.foreach_set('co', W.reshape(-1))
    for kb in cab.data.shape_keys.key_blocks: kb.value = 0
    print('CABEZA verts', len(V))
    piezas = {'cabeza': cab}; m_ojo = mat_ojo(); m_lid = mat_liso('mono_parpado_v4', (0.93, 0.455, 0.190), 0.5, Subsurface_Weight=0.2, Subsurface_Scale=0.01); m_osc = mat_liso('mono_pestana_v4', (0.018, 0.007, 0.004), 0.5)
    m_ceja = mat_liso('mono_ceja_v4', (0.050, 0.016, 0.007), 0.65, Sheen_Weight=0.3)
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons([tuple(q) for q in V], [tuple(q.vertices) for q in me.polygons])
    for s, l in ((1, 'L'), (-1, 'R')):
        c = Vector((s * OJO.x, OJO.y, OJO.z)); o = obj('ojo_' + l, esfera_bm(RO, 96, 64), col, [m_ojo]); o.location = c; piezas['ojo_' + l] = o
        for nom, arriba in (('parpado_', True), ('parpado_inf_', False)):
            bm = esfera_bm(RO + 0.0018, 72, 48); bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.z < -1e-5 if arriba else v.co.z > 1e-5)], context='VERTS'); p = obj(nom + l, bm, col, [m_lid]); p.location = c
            sm = p.modifiers.new('grosor', 'SOLIDIFY'); sm.thickness = 0.0016; sm.offset = 1; p.rotation_euler = (math.radians(-49 if arriba else 52), s * CAIDA, s * PHI); piezas[nom + l] = p
            R = RO + 0.0034; pts = [(R * math.cos(t), R * math.sin(t), 0) for t in np.linspace(math.pi * 1.04, math.pi * 1.96, 40)]; g = np.sin(np.linspace(0, math.pi, 40)) ** 0.5
            q = obj('pestana_' + ('' if arriba else 'inf_') + l, tubo_cerrado(pts, (0.0004 + (0.0021 if arriba else 0.0008) * g)), col, [m_osc]); q.parent = p; piezas[q.name] = q
        u = np.linspace(0, 1, 26); cx = s * (0.064 + 0.052 * u); cz = 1.158 + 0.015 * np.sin(math.pi * (u * 0.86 + 0.10)) - 0.007 * u; pts = []; nrm = []
        for x, z in zip(cx, cz): h = bvh.ray_cast(Vector((float(x), -0.6, float(z))), Vector((0, 1, 0))); pts.append((float(x), h[0].y + 0.0022, float(z))); nrm.append(h[1])
        g = 0.0012 + 0.0066 * np.sin(math.pi * np.clip(u, 0.0, 1)) ** 0.6 * (1 - 0.35 * u); ce = obj('ceja_' + l, tubo_cerrado(pts, g, 16, 0.5, nrm), col, [m_ceja]); piezas['ceja_' + l] = ce
        B = np.array([v.co for v in ce.data.vertices]); un = np.clip((np.abs(B[:, 0]) - 0.066) / 0.058, 0, 1); ce.shape_key_add(name='Basis')
        for n, dz in (('arriba', 0.014 + 0 * un), ('fruncir', -0.013 * (1 - un) + 0.004 * un), ('triste', 0.013 * (1 - un) - 0.005 * un)):
            D = B.copy(); D[:, 2] += dz; kb = ce.shape_key_add(name=n); kb.data.foreach_set('co', D.reshape(-1).astype(np.float32))
    # lengua y dientes dentro de la boca
    bm = esfera_bm(1, 48, 32)
    for v in bm.verts: x, y, z = v.co; v.co = (x * 0.040, -0.146 + y * 0.036, 0.9235 + z * 0.0165 - 0.004 * math.exp(-(x / 0.18) ** 2) * (z > 0) + 0.004 * x * x)
    piezas['lengua'] = obj('lengua', bm, col, [mat_liso('mono_lengua_v4', (0.62, 0.095, 0.070), 0.32, Subsurface_Weight=0.25, Subsurface_Scale=0.008)])
    m_d = mat_liso('mono_diente_v4', (0.86, 0.80, 0.68), 0.22, Subsurface_Weight=0.1, Subsurface_Scale=0.004); piezas['dientes'] = []
    for i, x in enumerate((-0.0165, 0.0165)):
        zt, _ = labios(np.array([x])); yf = float(np.interp(abs(x), *_perfil_labio(C))); bm = esfera_bm(1, 24, 16)
        for v in bm.verts: v.co = (x + v.co.x * 0.0070 * (1 - 0.25 * max(0, -v.co.z)), yf + 0.0085 + v.co.y * 0.0045, float(zt[0]) - 0.000 + v.co.z * 0.0080)
        piezas['dientes'].append(obj('diente_%d' % i, bm, col, [m_d]))
    for q in [piezas['lengua']] + piezas['dientes']:
        B = np.array([v.co for v in q.data.vertices]); ce = B.mean(0); q.shape_key_add(name='Basis'); es_d = q is not piezas['lengua']
        for n, a in FORMAS.items():
            D = B.copy(); s_ = a[0] / BW
            if es_d:
                zt, _ = labios(np.array([ce[0]])); zt2, _ = labios(np.array([ce[0] * s_]), *a[:4]); D[:, 2] += float(zt2[0] - zt[0]); D[:, 0] += ce[0] * (s_ - 1); D[:, 1] += a[4]
                if a[3] < 0.01: D[:, 2] += 0.012; D[:, 1] += 0.016
            else:
                D[:, 0] *= min(1, s_ * 1.05); D[:, 2] += 0.002 if a[3] > 0.01 else 0.010; D[:, 1] += 0.034 if a[3] < 0.01 else 0.004
            kb = q.shape_key_add(name=n); kb.data.foreach_set('co', D.reshape(-1).astype(np.float32))
            dr = kb.driver_add('value').driver; dr.type = 'AVERAGE'; va = dr.variables.new(); va.targets[0].id_type = 'KEY'; va.targets[0].id = cab.data.shape_keys; va.targets[0].data_path = 'key_blocks["%s"].value' % n
    if pelo: piezas['pelo'] = pelaje(cab, V, col, mat_pelo(), int(os.environ.get('N_PELO', 70000)))
    return piezas

def _perfil_labio(C, sup=True):
    """y de la piel justo sobre el labio superior, por |x|."""
    xs = np.linspace(0, BW, 24); ys = []
    for x in xs:
        zt, zb = labios(np.array([x])); i = int(round((x - C.lo[0]) / C.h)); k = int(round(((float(zt[0]) + 0.007 if sup else float(zb[0]) - 0.007) - C.lo[2]) / C.h)); f = C.F[i, :, k]; ys.append(C.lo[1] + C.h * int(np.argmax(f < 0)))
    return xs, np.array(ys)

if __name__ == '__main__':
    av = sys.argv[sys.argv.index('--') + 1:]; sal = os.path.abspath(av[0]); mu = int(av[1]) if len(av) > 1 else 48; ang = float(av[2]) if len(av) > 2 else 0; op = dict(a.split('=') for a in av[3:])
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    sc = bpy.context.scene; col = bpy.data.collections.new('cara'); sc.collection.children.link(col); P = build_cabeza(col, os.environ.get('PELO', '0') == '1')
    kb = P['cabeza'].data.shape_keys.key_blocks
    for n, v in op.items():
        if n in kb: kb[n].value = float(v)
        elif n in ('parp', 'inf'): [setattr(P[('parpado_' if n == 'parp' else 'parpado_inf_') + l], 'rotation_euler', (math.radians(float(v)), CAIDA if l == 'L' else -CAIDA, PHI if l == 'L' else -PHI)) for l in 'LR']
        elif n.startswith('ceja_'): 
            for l in 'LR': P['ceja_' + l].data.shape_keys.key_blocks[n[5:]].value = float(v)
    [setattr(P['ojo_' + l], 'rotation_euler', (0, 0, math.radians(7 if l == 'L' else -7))) for l in 'LR']; piv = Vector((0, -0.02, 1.075)); az = math.radians(ang); cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); cd.lens = 85
    el = math.radians(float(os.environ.get('ELEV', 1))); cam.location = piv + 1.55 * Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))); cam.rotation_euler = (piv - cam.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = cam
    def luz(loc, e, s, c): l = bpy.data.lights.new('l', 'AREA'); l.energy, l.size, l.color = e, s, c; o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (piv - o.location).to_track_quat('-Z', 'Y').to_euler()
    luz((-0.9, -1.5, 1.9), 27, 0.9, (1, .90, .78)); luz((1.3, -1.0, 1.1), 9, 1.2, (1, .86, .76)); luz((-1.0, 0.9, 1.6), 10, 0.5, (1, .80, .45)); luz((1.0, 0.8, 1.5), 9, 0.5, (.45, .65, 1))
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.52, 0.50, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.35
    sc.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'OPTIX'
    sc.cycles.device = 'GPU'; sc.cycles.samples = mu; sc.cycles.use_denoising = True; sc.view_settings.look = 'AgX - Medium High Contrast'; r = sc.render; r.resolution_x, r.resolution_y = 900, 800; r.filepath = sal; bpy.ops.render.render(write_still=True)
    if os.environ.get('GUARDA'): bpy.ops.wm.save_as_mainfile(filepath=os.environ['GUARDA'])
