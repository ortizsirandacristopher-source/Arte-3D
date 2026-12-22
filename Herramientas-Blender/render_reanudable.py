# Secuencia: blender -b video_v4.blend -P render_v4.py -- carpeta porcentaje muestras ini fin paso [desenfoque_mov 0/1]   (salta los cuadros ya hechos)
import bpy, sys, os, time
av = sys.argv[sys.argv.index('--') + 1:]; carp = os.path.abspath(av[0]); pc, mu, a, b, p = map(int, av[1:6]); mb = len(av) > 6 and av[6] == '1'; os.makedirs(carp, exist_ok=True); sc = bpy.context.scene; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'OPTIX'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'OPTIX'
falta = [i.name for i in bpy.data.images if i.source == 'FILE' and not i.packed_file and not os.path.exists(bpy.path.abspath(i.filepath, library=i.library))]
if falta: print('Error: faltan imagenes', falta); sys.exit(3)
r = sc.render; sc.cycles.device = 'GPU'; sc.cycles.samples = mu; r.resolution_percentage = pc; r.use_motion_blur = mb; r.motion_blur_shutter = .5; r.motion_blur_position = 'START'; r.image_settings.file_format = 'PNG'; t0 = time.time(); n = 0
c = sc.cycles; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'; c.denoising_quality = 'HIGH'; c.denoising_use_gpu = True
if mu >= 200: c.adaptive_threshold = .01
for f in range(a, b + 1, p):
    s = os.path.join(carp, 'c%04d.png' % f)
    if os.path.exists(s) and os.path.getsize(s) > 1000: continue
    sc.frame_set(f); r.filepath = s + '.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(s + '.tmp.png', s); n += 1
    if n % 25 == 0: print('DATO', f, 'media %.1f s/cuadro' % ((time.time() - t0) / n), flush=True)
print('DATO fin', n, 'cuadros, media %.2f s' % ((time.time() - t0) / max(n, 1)))
