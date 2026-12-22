# Cierre navideno del video (cuadros 604-750). Abre la escena APROBADA y solo anima camara, personas, nieve y velas; la original no se toca.
#   blender -b ../escena_generica/navidad_todos/navidad_todos.blend -P navidad_v4.py   ->  navidad_video.blend
import bpy, sys, os, math, random
import numpy as np
from mathutils import Vector
DIR = os.path.dirname(os.path.abspath(__file__)); PROY = os.path.dirname(DIR); sys.path[:0] = [DIR, os.path.join(PROY, 'escena_generica', 'lib')]
import superficie_sdf as SDF
from recorrido import INI, LLEGA, FIN, UNE, camara_navidad
D = bpy.data; sc = bpy.context.scene; X = np.arange(INI, FIN + 1)
def curva(id_, ruta, i, xs, ys, interp='LINEAR'):
    for x, y in zip(xs, ys):
        o = id_
        if i is None: exec('o.%s = y' % ruta, {'o': o, 'y': type(eval('o.' + ruta, {'o': o}))(y)}); id_.keyframe_insert(ruta, frame=float(x))
        else: getattr(id_, ruta)[i] = float(y); id_.keyframe_insert(ruta, index=i, frame=float(x))
def interpola(id_, interp):
    ad = id_.animation_data
    if not ad: return
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    for fc in cb.fcurves:
        for k in fc.keyframe_points: k.interpolation = interp
# ---- camara: arranca pegada a la cortina y termina EXACTAMENTE en la camara 4:5 aprobada (en 9:16 conserva el ancho)
cam = D.objects['camara_navidad_4x5']; fin_p = cam.location.copy(); fin_r = cam.rotation_euler.copy(); foco = cam.data.dof.focus_distance; sc.camera = cam
for f in X:
    p, rx, fo = camara_navidad(f, fin_p, fin_r[0], foco)
    curva(cam, 'location', 0, [f], [p[0]]); curva(cam, 'location', 1, [f], [p[1]]); curva(cam, 'location', 2, [f], [p[2]]); curva(cam, 'rotation_euler', 0, [f], [rx]); cam.data.dof.focus_distance = fo; cam.data.dof.keyframe_insert('focus_distance', frame=int(f))
interpola(cam, 'LINEAR'); interpola(cam.data, 'LINEAR')
# ---- personas: misma silueta, con ciclo de caminata (piernas con rodilla, vaiven y brazos). Una malla por fase; la fase visible cambia cada cuadro.
PIV = 738; KE = 2.86 / 6.0; mat = D.materials['silueta_abrigo']; col = D.objects['persona_a'].users_collection[0]
def cuerpo(fase, S, bi=(-.16, 0), bd=(.16, 0), gorro=True, falda=False, bulto=None, suelto_i=False, suelto_d=False, balanceo=.10):
    C = SDF.Campo((-.62, -.34, -.03), (.62, .34, 2.0), .019); k = .05; t = 2 * math.pi * fase; bob = -.014 + .014 * math.cos(2 * t + .6)
    for lado, ph in ((.055, 0.0), (-.055, .5)):
        u = (fase + ph) % 1.0
        if u < .5: x = S * (1 - 4 * u); z = .10; pun = 0
        else:
            w = (u - .5) * 2; s = w * w * (3 - 2 * w); x = S * (-1 + 2 * s); z = .10 + .085 * math.sin(math.pi * w); pun = -.03 * math.cos(math.pi * w)
        cad = np.array((0, lado, .84 + bob)); tob = np.array((x, lado, z)); d = tob - cad; L = np.linalg.norm(d); a, b = .386, .372; L = min(L, a + b - .002); h = (a * a - b * b + L * L) / (2 * L); g = math.sqrt(max(a * a - h * h, 0)); e = d / np.linalg.norm(d); n = np.array((-e[2], 0, e[0])); rod = cad + e * h + n * g
        C.cono(cad, rod, .092, .070, k); C.cono(rod, tob, .070, .056, .03); C.elipsoide((x + .045, lado, z - .048 + pun), (.120, .058, .052), .03)
    z0 = bob; C.cono((0, 0, 1.34 + z0), (.012 * math.sin(t), 0, (.62 if falda else .84) + z0), .165, .235 if falda else .195, k); C.elipsoide((0, 0, 1.38 + z0), (.215, .14, .11), .07)
    for s, (hx, hz), su in ((-1, bi, suelto_i), (1, bd, suelto_d)):
        o = s * balanceo * math.sin(t) if su else .012 * math.sin(t); codo = (s * .235 + hx * .35 + o * .45, .02, 1.14 + hz * .45 + z0); mano = (s * .20 + hx + o, .03, .90 + hz + z0 + abs(o) * .12); C.cono((s * .175, 0, 1.38 + z0), codo, .070, .058, .03); C.cono(codo, mano, .058, .045, .03); C.esfera(mano, .050, .02)
        if s == 1 and bulto: C.elipsoide((bulto[0] + o, .03, bulto[1] + z0), (bulto[2], bulto[2] * .7, bulto[2] * 1.15), .01)
    C.elipsoide((.01, 0, 1.47 + z0), (.115, .105, .060), .03); C.elipsoide((.015, 0, 1.60 + z0), (.098, .105, .125), .02)
    if gorro: C.elipsoide((0, 0, 1.67 + z0), (.112, .115, .095), .02); C.esfera((-.02 - .010 * math.cos(2 * t), 0, 1.79 + z0), .042, .012)
    else: C.elipsoide((-.03, 0, 1.60 + z0), (.115, .115, .145), .03)
    return SDF.surface_nets(C.F, C.lo, C.h)
def camina(nombre, vel, T, desf, **kw):
    """vel en m/s (signo = sentido); T = cuadros por ciclo. La zancada sale de la velocidad: el pie apoyado no patina."""
    o = D.objects[nombre]; esc = o.scale.x; S = abs(vel) * KE * (T / 30) / (4 * esc); e = D.objects.new(nombre + '_anda', None); col.objects.link(e); s = 1 if vel > 0 else -1; e.scale = (esc * s, esc, esc); e.location = o.location; x0 = o.location.x; o.hide_render = o.hide_viewport = True
    curva(e, 'location', 0, [INI, FIN], [x0 + vel * KE * (f - PIV) / 30 for f in (INI, FIN)]); interpola(e, 'LINEAR')
    for i in range(T):
        V, Q = cuerpo((i / T + desf) % 1, S, **kw); me = D.meshes.new('%s_%02d' % (nombre, i)); me.from_pydata(V.tolist(), [], Q.tolist()); me.materials.append(mat); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); q = D.objects.new(me.name, me); col.objects.link(q); q.parent = e
        vis = [f for f in X if (f - INI) % T == i]; q.hide_render = True; q.keyframe_insert('hide_render', frame=INI - 1)
        for f in vis: q.hide_render = False; q.keyframe_insert('hide_render', frame=int(f)); q.hide_render = True; q.keyframe_insert('hide_render', frame=int(f) + 1)
        interpola(q, 'CONSTANT')
    print('DATO', nombre, 'zancada %.2f m' % (2 * S * esc / KE), flush=True)
camina('persona_mama', .60, 36, .10, gorro=False, falda=True, bd=(.09, -.06), suelto_i=True)
camina('persona_nino', .60, 23, .35, bi=(-.10, .36), bd=(.10, .44))
camina('persona_papa', .60, 38, .60, bi=(-.09, -.10), bd=(.05, .02), bulto=(.27, .72, .12), balanceo=.04, suelto_d=True)
camina('persona_a', -.48, 38, .20, falda=True, bi=(-.02, 0), suelto_d=True)
camina('persona_b', -.48, 40, .55, bd=(.02, 0), suelto_i=True)
# ---- nieve: cada copo cae a su velocidad; una segunda tanda arriba rellena, asi ninguno "salta" de abajo hacia arriba
rnd = random.Random(5); cop = [o for o in D.objects if o.name.startswith('copo_v')]
for o in cop:
    y = o.location.y; alto = 1.2 * (y + 2.4) / 2.7; vz = rnd.uniform(.26, .46); vx = rnd.uniform(-.05, .09); base = o.location.copy(); grupo = [o]
    for j in range(1, 1 + math.ceil(vz * (FIN - LLEGA + 90) / 30 / alto)): q = o.copy(); col.objects.link(q); grupo.append(q)
    for j, q in enumerate(grupo):
        for f in (INI, FIN):
            t = (f - LLEGA) / 30; q.location = (base.x + vx * t, y, base.z + j * alto - vz * t); q.keyframe_insert('location', frame=f)
        interpola(q, 'LINEAR')
    # antes de LLEGA el copo esta mas arriba: tanda inferior para que la ventana nunca quede vacia
    q = o.copy(); q.animation_data_clear(); col.objects.link(q)
    for f in (INI, FIN): t = (f - LLEGA) / 30; q.location = (base.x + vx * t, y, base.z - alto - vz * t); q.keyframe_insert('location', frame=f)
    interpola(q, 'LINEAR')
# ---- velas: la llama respira y su luz con ella
for n, a in (('vela_0', 0), ('vela_1', 2.1)):
    ll = D.objects[n + '_llama']; lz = D.objects[n + '_luz']; b = ll.scale.copy(); e0 = lz.data.energy
    for f in X:
        t = f / 30; s = .5 * math.sin(t * 7.1 + a) + .3 * math.sin(t * 12.7 + a * 2) + .2 * math.sin(t * 19.3 + a); ll.scale = (b.x * (1 - .03 * s), b.y, b.z * (1 + .08 * s)); ll.rotation_euler[1] = .05 * math.sin(t * 3.3 + a); ll.keyframe_insert('scale', frame=int(f)); ll.keyframe_insert('rotation_euler', index=1, frame=int(f)); lz.data.energy = e0 * (1 + .10 * s); lz.data.keyframe_insert('energy', frame=int(f))
r = sc.render; r.resolution_x, r.resolution_y = 1080, 1920; r.resolution_percentage = 100; r.fps = 30; r.use_border = False; sc.frame_start, sc.frame_end = INI, FIN; r.use_persistent_data = True
exec(open(os.path.join(DIR, 'navidad_marco.py')).read()) if os.path.exists(os.path.join(DIR, 'navidad_marco.py')) else None
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, 'navidad_video.blend'), copy=True); print('GUARDADO', len(D.objects))
