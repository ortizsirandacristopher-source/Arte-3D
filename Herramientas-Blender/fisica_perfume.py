# Fisica de frasco de perfume, reutilizable para CUALQUIER perfume.
#   exec(open(RAIZ + '/lib/fisica_perfume.py').read())
#
# 1) CRISTAL  vidrio_fisico(mat, ...)       Fresnel/IOR, dispersion (numero de Abbe), absorcion Beer-Lambert del vidrio,
#                                            imperfecciones de molde y sombra transmitida.
# 2) LIQUIDO  liquido_fisico(mat, ...)      absorcion Beer-Lambert desde el COLOR VISTO a traves de un grosor (medido en
#                                            foto), IOR configurable (relativo al cristal o contra aire), sombra transmitida.
# 3) LLENADO  llenar_frasco(cavidad, ...)   genera la malla del liquido dentro de la cavidad interior de cualquier frasco:
#                                            nivel por GRAVEDAD para un volumen dado (cualquier orientacion del frasco),
#                                            contacto real con el cristal (solape, sin capa de aire), MENISCO capilar
#                                            calculado con tension superficial / densidad / angulo de contacto, y dos
#                                            materiales: paredes (IOR liquido/vidrio) y superficie libre (IOR liquido/aire).
# 4) PERFILES por perfume: PERFILES['khamrah'] ... (anadir uno por perfume; el color del liquido se mide en su foto).
import bpy, bmesh, math
from mathutils import Vector

G = 9.81
PERFILES = {
    # color_liquido: color LINEAL visto a traves de grosor_liquido (m). Medido en una foto de referencia.
    'khamrah': dict(color_liquido=(0.60, 0.22, 0.035), grosor_liquido=0.0466, llenado=0.90,
                    ior_liquido=1.36, tension=0.024, densidad=850.0, angulo_contacto=0.0,
                    ior_vidrio=1.52, abbe=50.0, color_vidrio=(0.975, 0.99, 0.985), grosor_vidrio=0.02,
                    rugosidad_vidrio=0.012, ondulacion_vidrio=0.04),
}
PERFIL_DEFECTO = dict(PERFILES['khamrah'])     # base para perfumes sin perfil propio todavia


def perfil(nombre):
    p = dict(PERFIL_DEFECTO); p.update(PERFILES.get(nombre, {}))
    return p


# ------------------------------------------------------------------ nodos comunes
def grupo_absorcion():
    """Grupo 'Liquido_absorcion': k_c = -ln(T_c)/grosor*intensidad; Volume Absorption densidad=max k, color=1-k/max k."""
    g = bpy.data.node_groups.get('Liquido_absorcion')
    if g:
        return g
    g = bpy.data.node_groups.new('Liquido_absorcion', 'ShaderNodeTree')
    I = g.interface
    I.new_socket('Color visto', in_out='INPUT', socket_type='NodeSocketColor')
    I.new_socket('Grosor (m)', in_out='INPUT', socket_type='NodeSocketFloat')
    I.new_socket('Intensidad', in_out='INPUT', socket_type='NodeSocketFloat')
    I.new_socket('Color', in_out='OUTPUT', socket_type='NodeSocketColor')
    I.new_socket('Densidad', in_out='OUTPUT', socket_type='NodeSocketFloat')
    N, L = g.nodes, g.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    sep = N.new('ShaderNodeSeparateColor'); L.new(gi.outputs['Color visto'], sep.inputs['Color'])
    def m(op, a, b=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    ks = []
    for c in ('Red', 'Green', 'Blue'):
        ln = m('LOGARITHM', m('MAXIMUM', sep.outputs[c], 1e-4), 2.718281828)
        ks.append(m('MULTIPLY', m('DIVIDE', m('MULTIPLY', ln, -1.0), gi.outputs['Grosor (m)']), gi.outputs['Intensidad']))
    kmax = m('MAXIMUM', m('MAXIMUM', ks[0], ks[1]), ks[2])
    comb = N.new('ShaderNodeCombineColor')
    for k, c in zip(ks, ('Red', 'Green', 'Blue')):
        L.new(m('SUBTRACT', 1.0, m('DIVIDE', k, kmax)), comb.inputs[c])
    L.new(comb.outputs['Color'], go.inputs['Color']); L.new(kmax, go.inputs['Densidad'])
    return g


def _volumen_absorcion(nt, color, grosor, intensidad=1.0, etiqueta='Absorcion (Beer-Lambert)'):
    N, L = nt.nodes, nt.links
    out = [n for n in N if n.type == 'OUTPUT_MATERIAL'][0]
    gn = N.new('ShaderNodeGroup'); gn.node_tree = grupo_absorcion(); gn.label = etiqueta; gn.location = (0, -250)
    gn.inputs['Color visto'].default_value = (*color, 1)
    gn.inputs['Grosor (m)'].default_value = grosor
    gn.inputs['Intensidad'].default_value = intensidad
    va = N.new('ShaderNodeVolumeAbsorption'); va.location = (300, -250)
    L.new(gn.outputs['Color'], va.inputs['Color']); L.new(gn.outputs['Densidad'], va.inputs['Density'])
    L.new(va.outputs['Volume'], out.inputs['Volume'])


def sombra_transmitida(m, transmision=0.92):
    """Rayos de sombra: atraviesan la superficie (perdida de Fresnel ~8 % en dos caras) y el VOLUMEN aplica su
    Beer-Lambert -> sombra tenida segun el recorrido real. Aproxima la luz transmitida sin desviacion por refraccion
    (Cycles no resuelve caústicas de sol a traves de muchas interfaces). Camara/reflejos/refraccion: BSDF fisico."""
    nt = m.node_tree; N, L = nt.nodes, nt.links
    if N.get('sombra_mix'):
        return m
    out = [n for n in N if n.type == 'OUTPUT_MATERIAL'][0]
    link = list(out.inputs['Surface'].links)[0]
    src = link.from_socket
    lp = N.new('ShaderNodeLightPath'); lp.location = (300, 450)
    tr = N.new('ShaderNodeBsdfTransparent'); tr.location = (300, 350); tr.inputs['Color'].default_value = (transmision,) * 3 + (1,)
    mx = N.new('ShaderNodeMixShader'); mx.name = 'sombra_mix'; mx.label = 'Sombra transmitida'; mx.location = (450, 200)
    L.remove(link)
    L.new(lp.outputs['Is Shadow Ray'], mx.inputs['Fac']); L.new(src, mx.inputs[1]); L.new(tr.outputs['BSDF'], mx.inputs[2])
    L.new(mx.outputs['Shader'], out.inputs['Surface'])
    return m


def _limpiar(m):
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (700, 0)
    b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.location = (300, 200)
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    return nt, b


# ------------------------------------------------------------------ 1) cristal
def vidrio_fisico(m, ior=1.52, abbe=50.0, color_visto=(0.975, 0.99, 0.985), grosor=0.02,
                  rugosidad_max=0.012, ondulacion=0.04, sombra=True):
    nt, b = _limpiar(m); N, L = nt.nodes, nt.links
    b.inputs['Base Color'].default_value = (1, 1, 1, 1)
    b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['IOR'].default_value = ior
    b.inputs['Transmission Dispersion Abbe Number'].default_value = abbe
    b.inputs['Transmission Dispersion Scale'].default_value = 1.0
    tc = N.new('ShaderNodeTexCoord'); tc.location = (-600, 300)
    nr = N.new('ShaderNodeTexNoise'); nr.inputs['Scale'].default_value = 300; nr.inputs['Detail'].default_value = 4
    L.new(tc.outputs['Object'], nr.inputs['Vector'])
    rr = N.new('ShaderNodeMapRange'); rr.inputs['From Min'].default_value = 0.45; rr.inputs['From Max'].default_value = 0.8
    rr.inputs['To Min'].default_value = 0.0; rr.inputs['To Max'].default_value = rugosidad_max
    L.new(nr.outputs['Fac'], rr.inputs['Value']); L.new(rr.outputs['Result'], b.inputs['Roughness'])
    no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 22; no.inputs['Detail'].default_value = 2
    L.new(tc.outputs['Object'], no.inputs['Vector'])
    bu = N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = ondulacion; bu.inputs['Distance'].default_value = 0.0004
    L.new(no.outputs['Fac'], bu.inputs['Height']); L.new(bu.outputs['Normal'], b.inputs['Normal'])
    _volumen_absorcion(nt, color_visto, grosor, etiqueta='Tinte del cristal')
    if sombra:
        sombra_transmitida(m, 0.92)
    return m


def vidrio_de_perfil(m, nombre_perfil):
    p = perfil(nombre_perfil)
    return vidrio_fisico(m, p['ior_vidrio'], p['abbe'], p['color_vidrio'], p['grosor_vidrio'],
                         p['rugosidad_vidrio'], p['ondulacion_vidrio'])


# ------------------------------------------------------------------ 2) liquido (material)
def liquido_fisico(m, color_visto, grosor, ior=1.36, intensidad=1.0, sombra=True):
    nt, b = _limpiar(m)
    b.inputs['Base Color'].default_value = (1.0, 0.98, 0.95, 1)     # transmision neutra: el color lo da el volumen
    b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.0; b.inputs['IOR'].default_value = ior
    _volumen_absorcion(nt, color_visto, grosor, intensidad)
    if sombra:
        sombra_transmitida(m, 0.92)
    return m


def materiales_liquido(prefijo, nombre_perfil):
    """(pared, superficie): pared con IOR relativo liquido/vidrio (interfaz anidada), superficie libre con IOR liquido/aire."""
    p = perfil(nombre_perfil)
    mp = bpy.data.materials.get(prefijo + '_liquido') or bpy.data.materials.new(prefijo + '_liquido')
    ms = bpy.data.materials.get(prefijo + '_liquido_superficie') or bpy.data.materials.new(prefijo + '_liquido_superficie')
    liquido_fisico(mp, p['color_liquido'], p['grosor_liquido'], p['ior_liquido'] / p['ior_vidrio'])
    liquido_fisico(ms, p['color_liquido'], p['grosor_liquido'], p['ior_liquido'])
    return mp, ms


# ------------------------------------------------------------------ 3) llenado por gravedad + menisco
def longitud_capilar(tension, densidad):
    return math.sqrt(tension / (densidad * G))


def altura_menisco(tension, densidad, angulo_contacto_grados):
    """Altura del menisco contra una pared plana vertical: h = lc * sqrt(2 (1 - sin(theta)))."""
    th = math.radians(angulo_contacto_grados)
    return longitud_capilar(tension, densidad) * math.sqrt(2 * (1 - math.sin(th)))


def _malla_mundo(obj):
    """Malla evaluada (con modificadores) en coordenadas de mundo, aunque el objeto este oculto."""
    oculto = obj.hide_viewport; obj.hide_viewport = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    oe = obj.evaluated_get(dg)
    bm = bmesh.new(); bm.from_mesh(oe.to_mesh()); oe.to_mesh_clear()
    bm.transform(obj.matrix_world)
    obj.hide_viewport = oculto
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bm.normal_update()
    return bm


def _cortar(bm0, up, h):
    bm = bm0.copy()
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=up * h, plane_no=up, clear_outer=True)
    borde = [e for e in bm.edges if e.is_boundary]
    tapa = bmesh.ops.holes_fill(bm, edges=borde, sides=0)['faces'] if borde else []
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])      # normales hacia fuera (la tapa mira hacia 'arriba')
    for f in tapa:
        if f.normal.dot(up) < 0:
            f.normal_flip()
    return bm, tapa


def llenar_frasco(cavidad, nombre, col, mat_pared, mat_superficie, llenado=0.90, gravedad=(0, 0, -1),
                  solape=0.0001, tension=0.024, densidad=850.0, angulo_contacto=0.0, padre=None,
                  anillos=(0.00012, 0.00025, 0.0004, 0.0006, 0.0009, 0.0013, 0.0019, 0.0027, 0.0038, 0.0052)):
    """Crea el liquido dentro de 'cavidad' (malla cerrada del hueco interior del frasco, en su posicion final).
    llenado: fraccion del volumen de la cavidad. gravedad: direccion en mundo. Devuelve (objeto, info)."""
    bm0 = _malla_mundo(cavidad)
    for v in bm0.verts:                      # solape con el cristal: el liquido toca la pared (sin capa de aire)
        v.co += v.normal * solape
    up = -Vector(gravedad).normalized()
    v_total = bm0.calc_volume(signed=False)
    hs = [v.co.dot(up) for v in bm0.verts]
    lo, hi = min(hs), max(hs)
    objetivo = llenado * v_total
    for _ in range(40):                      # biseccion del nivel para el volumen pedido
        h = (lo + hi) / 2
        bm, _t = _cortar(bm0, up, h)
        vol = bm.calc_volume(signed=False); bm.free()
        if vol < objetivo: lo = h
        else: hi = h
    h = (lo + hi) / 2
    bm, tapa = _cortar(bm0, up, h)
    vol = bm.calc_volume(signed=False)
    # menisco capilar: anillos concentricos desde la pared, elevados h0*exp(-d/lc) (perfil exponencial de pared plana)
    lc = longitud_capilar(tension, densidad); h0 = altura_menisco(tension, densidad, angulo_contacto)
    sup = set(tapa)
    caras = list(tapa)
    d_prev = 0.0
    alt = {}
    for vv in {v for f in caras for v in f.verts}:
        alt[vv] = 0.0
    for d in anillos:
        r = bmesh.ops.inset_region(bm, faces=caras, thickness=d - d_prev, depth=0.0, use_even_offset=True)
        sup.update(r['faces'])
        for f in caras:
            for vv in f.verts:
                if vv not in alt: alt[vv] = d
        d_prev = d
    for vv, d in alt.items():
        vv.co += up * (h0 * math.exp(-d / lc))
    # control: ningun vertice del liquido puede salir de la cavidad (proyeccion horizontal + solape)
    import mathutils
    bvh = mathutils.bvhtree.BVHTree.FromBMesh(bm0)
    fuera = 0
    for vv in bm.verts:                      # el menisco sube pegado a la pared: si la pared se curva (bisel del techo)
        loc, nrm, idx, dist = bvh.find_nearest(vv.co)    # el vertice se proyecta sobre ella (no puede atravesar el cristal)
        if loc is not None and (vv.co - loc).dot(nrm) > 1e-6:
            vv.co = loc.copy(); fuera += 1
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me)
    sup_idx = {f.index for f in sup if f.is_valid}
    bm.free(); bm0.free()
    obj = bpy.data.objects.new(nombre, me); col.objects.link(obj)
    me.materials.append(mat_pared); me.materials.append(mat_superficie)
    for p in me.polygons:
        p.material_index = 1 if p.index in sup_idx else 0
        p.use_smooth = True
    es = obj.modifiers.new('Aristas', 'EDGE_SPLIT'); es.split_angle = math.radians(40); es.use_edge_sharp = False
    if padre:
        obj.parent = padre; obj.matrix_parent_inverse = padre.matrix_world.inverted()
    info = dict(ajustados_a_pared=fuera, volumen_ml=round(vol * 1e6, 2), cavidad_ml=round(v_total * 1e6, 2), llenado=round(vol / v_total, 3),
                menisco_mm=round(h0 * 1000, 2), longitud_capilar_mm=round(lc * 1000, 2))
    return obj, info


def llenar_con_perfil(cavidad, nombre, col, prefijo, nombre_perfil, gravedad=(0, 0, -1), padre=None, ocultar=None):
    """Atajo: materiales del perfil + llenado. 'ocultar': liquido antiguo del modelo a desactivar en esta escena."""
    p = perfil(nombre_perfil)
    mp, ms = materiales_liquido(prefijo, nombre_perfil)
    obj, info = llenar_frasco(cavidad, nombre, col, mp, ms, p['llenado'], gravedad, tension=p['tension'],
                              densidad=p['densidad'], angulo_contacto=p['angulo_contacto'], padre=padre)
    if ocultar:
        ocultar.hide_render = True; ocultar.hide_viewport = True
    return obj, info


# ------------------------------------------------------------------ 5) iluminacion del liquido (truco de estudio)
def tarjeta_contraluz(liquido, cam, col, fuerza=1.0, color=(1.0, 0.88, 0.70), dist=None, escala=(0.8, 0.72), nombre=None):
    """Tarjeta emisora detras del liquido segun la camara: solo se ve A TRAVES del cristal y del perfume
    (visible_transmission), no aparece en camara, no ilumina la escena ni da sombra. Equivale a la luz que en una
    foto real entra por detras (ventana, tela iluminada) y enciende el perfume. dist=None: justo tras la cara
    posterior del liquido (dentro de la pared de cristal), util cuando el frasco esta apoyado sobre algo."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); le = liquido.evaluated_get(dg); me = le.to_mesh()
    pts = [le.matrix_world @ v.co for v in me.vertices]; le.to_mesh_clear()
    c = sum(pts, Vector()) / len(pts)
    vcam = (c - cam.matrix_world.translation).normalized()
    if dist is None:
        dist = max((p - c).dot(vcam) for p in pts) + 0.0025
    # tamano: extension del liquido en el plano perpendicular a la vista
    ref = Vector((0, 0, 1)) if abs(vcam.z) < 0.9 else Vector((0, 1, 0))
    ax = vcam.cross(ref).normalized(); ay = ax.cross(vcam).normalized()
    ancho = max(p.dot(ax) for p in pts) - min(p.dot(ax) for p in pts)
    alto = max(p.dot(ay) for p in pts) - min(p.dot(ay) for p in pts)
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    nm = nombre or (liquido.name + '_tarjeta')
    mesh = bpy.data.meshes.new(nm); bm.to_mesh(mesh); bm.free()
    tj = bpy.data.objects.new(nm, mesh); col.objects.link(tj)
    tj.location = c + vcam * dist
    from mathutils import Matrix
    rot = Matrix((ax, ay, -vcam)).transposed()
    tj.rotation_euler = rot.to_euler()
    tj.scale = (ancho * escala[0], alto * escala[1], 1)
    m = bpy.data.materials.new(nm); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1); em.inputs['Strength'].default_value = fuerza
    nt.links.new(em.outputs['Emission'], out.inputs['Surface']); mesh.materials.append(m)
    tj.visible_camera = False; tj.visible_diffuse = False; tj.visible_glossy = False
    tj.visible_shadow = False; tj.visible_volume_scatter = False; tj.visible_transmission = True
    return tj
