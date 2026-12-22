# Utilidades comunes del video (Blender 5.x). Unidades: metros. Frente de la camara = -Y.
import bpy, bmesh, math, os
from mathutils import Vector, Matrix, Euler

DIR = os.path.dirname(os.path.abspath(__file__))
PROY = os.path.dirname(DIR)

def mat(nombre, color, rough=0.5, metal=0.0, sss=0.0, sss_color=None, emis=None, emis_fuerza=1.0, coat=0.0, sheen=0.0, spec=0.5):
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color[:3], 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (0.6, 0.25, 0.15)
        b.inputs['Subsurface Scale'].default_value = 0.03
    if coat: b.inputs['Coat Weight'].default_value = coat
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if emis is not None:
        b.inputs['Emission Color'].default_value = (*emis[:3], 1)
        b.inputs['Emission Strength'].default_value = emis_fuerza
    return m

def bump_ruido(m, escala=300, fuerza=0.15, detalle=6):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = escala; n.inputs['Detail'].default_value = detalle
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = fuerza; bp.inputs['Distance'].default_value = 0.002
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def coleccion(nombre):
    c = bpy.data.collections.get(nombre)
    if not c:
        c = bpy.data.collections.new(nombre); bpy.context.scene.collection.children.link(c)
    return c

def nuevo_obj(nombre, mesh, col, m=None, suave=True):
    o = bpy.data.objects.new(nombre, mesh); col.objects.link(o)
    if m: o.data.materials.append(m)
    if suave:
        for p in mesh.polygons: p.use_smooth = True
    return o

def malla_elipsoide(radios, seg=24, anillos=14):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=anillos, radius=1.0)
    for v in bm.verts: v.co = Vector((v.co.x*radios[0], v.co.y*radios[1], v.co.z*radios[2]))
    me = bpy.data.meshes.new('m'); bm.to_mesh(me); bm.free(); return me

def elipsoide(nombre, centro, radios, m, col, rot=(0, 0, 0), seg=24, anillos=14):
    me = malla_elipsoide(radios, seg, anillos)
    o = nuevo_obj(nombre, me, col, m)
    o.location = centro; o.rotation_euler = [math.radians(a) for a in rot]
    return o

def cilindro(nombre, p0, p1, r0, r1, m, col, seg=20):
    p0 = Vector(p0); p1 = Vector(p1); d = p1 - p0; L = d.length
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r0, radius2=r1, depth=L)
    me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free()
    o = nuevo_obj(nombre, me, col, m)
    o.location = (p0 + p1) / 2
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler()
    return o

def caja(nombre, centro, dims, m, col, bisel=0.0, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x*dims[0], v.co.y*dims[1], v.co.z*dims[2]))
    me = bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free()
    o = nuevo_obj(nombre, me, col, m, suave=False)
    o.location = centro; o.rotation_euler = [math.radians(a) for a in rot]
    if bisel:
        bv = o.modifiers.new('bisel', 'BEVEL'); bv.width = bisel; bv.segments = 2; bv.limit_method = 'ANGLE'
    return o

def asignar_hueso(o, arm, hueso, cache={}):
    """Parenta o al hueso conservando su posicion actual (reposo)."""
    M = o.matrix_basis.copy()
    o.parent = arm; o.parent_type = 'BONE'; o.parent_bone = hueso
    o.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    P = o.matrix_world @ M.inverted()  # matriz del padre-hueso
    o.matrix_parent_inverse = P.inverted()
    o.matrix_world = M

# ---------- PBR con texturas reales (CC0: Poly Haven / ambientCG) ----------
TEX = os.path.join(PROY, 'texturas')

def _img(ruta, no_color=False):
    im = bpy.data.images.load(ruta, check_existing=True)
    if no_color: im.colorspace_settings.name = 'Non-Color'
    return im

def pbr(nombre, diff, rough=None, nor=None, escala=1.0, tinte=None, tinte_f=1.0, rough_mul=1.0, bump=1.0, metal=0.0, sheen=0.0, sss=0.0, proj='BOX', rot=(0, 0, 0), disp=None):
    """Material PBR con mapas reales. Coordenadas de objeto (m) x escala = repeticiones por metro."""
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (escala,)*3; mp.inputs['Rotation'].default_value = [math.radians(a) for a in rot]
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    def tex(ruta, nc):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = _img(ruta, nc); t.projection = proj; t.projection_blend = 0.25
        nt.links.new(mp.outputs['Vector'], t.inputs['Vector']); return t
    td = tex(diff, False); col = td.outputs['Color']
    if tinte is not None:
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = tinte_f
        mx.inputs['B'].default_value = (*tinte[:3], 1); nt.links.new(col, mx.inputs['A']); col = mx.outputs['Result']
    nt.links.new(col, b.inputs['Base Color'])
    if rough:
        tr = tex(rough, True)
        if rough_mul != 1.0:
            mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = rough_mul; mu.use_clamp = True
            nt.links.new(tr.outputs['Color'], mu.inputs[0]); nt.links.new(mu.outputs[0], b.inputs['Roughness'])
        else: nt.links.new(tr.outputs['Color'], b.inputs['Roughness'])
    if nor:
        tn = tex(nor, True); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = bump
        nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Metallic'].default_value = metal
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Scale'].default_value = 0.01
    return m

def mat_vol(nombre, densidad, anis=0.3, color=(1, 1, 1)):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    v = nt.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value = densidad; v.inputs['Anisotropy'].default_value = anis
    v.inputs['Color'].default_value = (*color, 1)
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(v.outputs[0], o.inputs['Volume']); return m
