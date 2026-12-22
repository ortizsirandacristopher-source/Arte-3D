# Sala v4: parte de build_sala (v3) y cambia lo flojo: sillon nuevo, fuego procedural, planta con hojas curvas, mesita, guirnalda de foquitos y luces por escena.
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix, Euler
from comun import *
import cara_v4 as K, sillon_v4, casa_v4 as C
SILLON = (-.86, .80, 0); MESITA = (-.27, .82, .40)

def mat_fuego(semilla):
    """Lenguas de fuego: altura por columna con ruido que sube; bordes rotos; nucleo amarillo."""
    k = K.Nodos('fuego_v4_%d' % semilla); N, L = k.N, k.L; m = k.m; N.remove(k.b); out = [n for n in N if n.type == 'OUTPUT_MATERIAL'][0]; tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'], sp.inputs[0]); x, _, z = sp.outputs; t = N.new('ShaderNodeValue'); dr = t.outputs[0].driver_add('default_value').driver; dr.expression = 'frame/30'; t = t.outputs[0]
    def ru(ex, ez, vt, esc, det=2, off=0.0):
        c = N.new('ShaderNodeCombineXYZ'); L.new(k.mate('MULTIPLY', x, ex), c.inputs[0]); L.new(k.mate('SUBTRACT', k.mate('MULTIPLY', z, ez), k.mate('MULTIPLY', t, vt)), c.inputs[1]); c.inputs[2].default_value = semilla * 3.7 + off; n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = esc; n.inputs['Detail'].default_value = det; L.new(c.outputs[0], n.inputs['Vector']); return n.outputs['Fac']
    v = k.mate('DIVIDE', z, .60); env = k.mate('SUBTRACT', 1.0, k.mate('POWER', k.mate('ABSOLUTE', k.mate('DIVIDE', x, .43)), 2.4)); H = k.mate('MULTIPLY', env, k.rango(ru(1, .25, .55, 6.5), .30, .72, .18, 1.0)); de = k.mate('MULTIPLY', k.mate('SUBTRACT', ru(1, .55, 1.25, 13, 3, 9), .5), .62)
    q = k.mate('ADD', k.mate('SUBTRACT', H, v), k.mate('MULTIPLY', de, k.rango(v, 0, .35, .25, 1))); a = k.mate('MULTIPLY', k.rango(q, .0, .20), k.rango(z, .0, .05)); r = N.new('ShaderNodeValToRGB'); L.new(q, r.inputs[0]); e = r.color_ramp.elements; e[0].position = .02; e[0].color = (.70, .045, .002, 1); e[1].position = .62; e[1].color = (1, .60, .17, 1); g = e.new(.28); g.color = (1, .21, .014, 1)
    em = N.new('ShaderNodeEmission'); L.new(r.outputs[0], em.inputs[0]); L.new(k.rango(q, .0, .6, 1.8, 7.5), em.inputs[1]); tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); L.new(k.mate('MULTIPLY', a, .82), mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs['Surface']); return m

def hoja(bm, base, az, inc, largo, ancho, cae):
    """Hoja con nervio en canal que se dobla por su peso."""
    M = Matrix.Translation(base) @ Matrix.Rotation(az, 4, 'Z'); n = 12; f = []; p = Vector((0, 0, 0)); a = inc
    for i in range(n + 1):
        u = i / n; w = ancho * max(.03, math.sin(math.pi * min(1, u * .96 + .04)) ** .75 * (1 - .25 * u)); d = Vector((math.sin(a), 0, math.cos(a))); no = Vector((-math.cos(a), 0, math.sin(a))); f.append([bm.verts.new(M @ (p + Vector((0, s * w, 0)) + no * (abs(s) * w * .35))) for s in (-1, -.5, 0, .5, 1)]); p = p + d * largo / n; a += cae / n
    for i in range(n): [bm.faces.new((f[i][j], f[i][j + 1], f[i + 1][j + 1], f[i + 1][j])) for j in range(4)]

def build(col):
    """Casa detallada (casa_v4) + sillon + fuego + luces de ambiente."""
    ca = coleccion('casa'); C.chimenea(ca); C.muros(ca); ZR = C.repisa(ca, hoja); C.florero(ca, ZR); C.ventana(ca); C.aparador(ca); C.pared_media(ca); C.librero(ca, hoja); C.mesas(ca, MESITA); C.varios(ca, hoja); pe, ag = C.radio(ca)
    c = coleccion('sillon'); raiz, P = sillon_v4.build_sillon(c); raiz.location = SILLON
    for i, (y, sx) in enumerate(((1.735, .86), (1.81, .80), (1.88, .88))):
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=.5); [setattr(v, 'co', Vector((v.co.x * .90, 0, (v.co.y + .5) * .85))) for v in bm.verts]; o = K.obj('fuego_%d' % i, bm, col, [mat_fuego(i)]); o.location = ((i - 1) * .04, y, .17); o.scale = (sx, 1, .86); o.visible_shadow = False; o.visible_diffuse = False
    def punto(n, e, co, r, p): d = bpy.data.lights.new(n, 'POINT'); d.energy = e; d.color = co; d.shadow_soft_size = r; o = bpy.data.objects.new(n, d); o.location = p; col.objects.link(o); return o
    f = punto('luz_fuego', 90, (1, .45, .14), .22, (0, 1.52, .38)); d = f.data.driver_add('energy').driver; d.expression = '56 + 8*sin(frame*0.9) + 6*sin(frame*2.3+1) + 3*sin(frame*4.1)'; g = punto('luz_brasas', 9, (1, .36, .08), .12, (0, 1.80, .40)); punto('luz_lampara', 34, (1, .62, .30), .10, (1.74, 1.50, 1.36)); punto('luz_librero', 7, (1, .66, .36), .15, (-1.50, 1.30, 1.75)); punto('luz_velas', 5, (1, .60, .26), .05, (.52, 1.42, 1.86)); punto('luz_velas2', 4, (1, .60, .26), .05, (-.85, 1.42, 1.86))
    lc = bpy.data.collections.new('sin_luz_de_fuego')                          # el fuego quemaba en blanco el costado de la mesa: no la toca directo
    for n in ('mesa_patas', 'mesa_tapa'): lc.objects.link(bpy.data.objects[n])
    f.light_linking.receiver_collection = lc
    for x in lc.collection_objects: x.light_linking.link_state = 'EXCLUDE'
    q = bpy.data.lights.new('luz_noche', 'AREA'); q.energy = 9; q.size = .8; q.color = (.50, .60, 1.0); o = bpy.data.objects.new('luz_noche', q); o.location = (1.62, 1.90, 1.75); o.rotation_euler = (math.radians(-75), 0, 0); col.objects.link(o)
    v = caja('volumen_polvo', (.14, -1.48, 1.49), (5.38, 6.92, 2.94), mat_vol('polvo', .012, .45, (1, .85, .7)), col); v.display_type = 'WIRE'; v.visible_shadow = False
    w = bpy.context.scene.world or bpy.data.worlds.new('mundo'); bpy.context.scene.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.34, .22, .24, 1); bg.inputs[1].default_value = .30
    return {'luz_fuego': f, 'perilla': pe, 'aguja': ag}

def luces(col, plan):
    """plan: por escena (cuadro, foco, [(nombre, posicion relativa, energia, tamano, color)]). Cada luz salta en el corte."""
    for f, foco, l in plan:
        for n, p, e, s, c in l:
            o = bpy.data.objects.get('luz_' + n)
            if not o: d = bpy.data.lights.new('luz_' + n, 'AREA'); d.shape = 'DISK'; o = bpy.data.objects.new('luz_' + n, d); col.objects.link(o)
            o.location = Vector(foco) + Vector(p); o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); o.data.energy = e; o.data.size = s; o.data.color = c
            for q in ('location', 'rotation_euler'): o.keyframe_insert(q, frame=f)
            for q in ('energy', 'size', 'color'): o.data.keyframe_insert(q, frame=f)
    from escenas import all_fcurves
    for o in [o for o in col.objects if o.type == 'LIGHT' and o.animation_data and o.animation_data.action]:
        for ad in (o.animation_data, o.data.animation_data):
            for fc in all_fcurves(ad.action): [setattr(k, 'interpolation', 'CONSTANT') for k in fc.keyframe_points]
