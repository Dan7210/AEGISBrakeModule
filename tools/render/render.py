# Cycles renders of a pcb2blender .pcb3d board, optionally inside the AEGIS enclosure STLs.
# blender -b --factory-startup --addons bl_ext.user_default.pcb3d_importer --python render.py -- \
#     <board.pcb3d> <out.png> <view: iso|top|low|case_open|case_closed> <samples> [<mechanical/export dir>] [<width> <height>]
import bpy, sys, math, os
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
pcb3d, out, view, samples = argv[0], argv[1], argv[2], int(argv[3])
encl = argv[4] if len(argv) > 4 and argv[4] != '-' else None
W, H = (int(argv[5]), int(argv[6])) if len(argv) > 6 else (1800, 1200)

for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.pcb2blender.import_pcb3d(filepath=pcb3d, texture_dpi=3000.0)
# pcb2blender's defaults are glossy: real silkscreen is matte, HASL is satin, and JLC's green mask is darker
for m in bpy.data.materials:
    if not m.node_tree: continue
    for n in m.node_tree.nodes:
        nt = getattr(n, 'node_tree', None); name = nt.name if nt else ''
        if 'PcbSilkscreen' in name: n.inputs['Roughness'].default_value = 0.6
        elif 'PcbSurfaceFinish' in name: n.inputs['Roughness'].default_value = 0.35
        elif 'BsdfSolder' in name: n.inputs['Roughness'].default_value = 0.35
        elif 'PcbSolderMask' in name:
            n.inputs['Roughness'].default_value = 0.55
            n.inputs['Light Color'].default_value = (0.035, 0.22, 0.04, 1)
            n.inputs['Dark Color'].default_value = (0.01, 0.06, 0.012, 1)
board_objs = [o for o in bpy.data.objects if o.type == 'MESH']

def bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi

blo, bhi = bbox(board_objs)
pcb = [o for o in board_objs if o.parent is None][0]
plo, phi = bbox([pcb])
board_bottom = plo.z
print('BOARD bbox', tuple(blo), tuple(bhi), 'pcb z', plo.z, phi.z)

def mat(name, color, rough, metal=0.0, trans=0.0, ior=1.45, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Transmission Weight'].default_value = trans
    p.inputs['IOR'].default_value = ior
    p.inputs['Alpha'].default_value = alpha
    return m

scene_objs = list(board_objs)
if encl and view.startswith('case'):
    explode = view == 'case_open'
    lift = 0.032 if explode else 0          # the lid, its light pipes and screws lift together
    asa = mat('ASA', (0.035, 0.037, 0.042), 0.6)
    nylon = mat('Nylon', (0.02, 0.02, 0.022), 0.55)
    steel = mat('Stainless', (0.62, 0.62, 0.64), 0.3, metal=1.0)
    brass = mat('Brass', (0.85, 0.62, 0.3), 0.35, metal=1.0)
    copper = mat('Copper', (0.93, 0.55, 0.38), 0.3, metal=1.0)
    pipe = mat('Clear PC', (0.95, 0.97, 1.0), 0.03, trans=1.0, ior=1.58)
    leds = [(17.6, -8.0), (17.6, -12.0)]
    parts = [('AEGIS_Base', asa, 0, (0, 0)), ('AEGIS_Lid', asa, lift, (0, 0)),
             ('AEGIS_Gasket', mat('Silicone', (0.75, 0.16, 0.05), 0.6), 0, (0, 0)),
             ('AEGIS_Gland', nylon, 0, (0, 0)), ('AEGIS_GlandNut', nylon, 0, (0, 0)),
             ('AEGIS_Wire_12V', mat('Red PVC', (0.55, 0.03, 0.025), 0.45), 0, (0, 0)),
             ('AEGIS_Wire_GND', mat('Black PVC', (0.015, 0.015, 0.016), 0.45), 0, (0, 0)),
             ('AEGIS_Wire_BRAKE', mat('Yellow PVC', (0.75, 0.55, 0.03), 0.45), 0, (0, 0)),
             ('AEGIS_WireCores', copper, 0, (0, 0)), ('AEGIS_PCBScrews', steel, 0, (0, 0)),
             ('AEGIS_LidInserts', brass, 0, (0, 0)), ('AEGIS_LidScrews', steel, lift * 1.45, (0, 0)),
             ('AEGIS_LightPipe', pipe, lift, leds[0]), ('AEGIS_LightPipe', pipe, lift, leds[1])]
    for name, m, dz, (x, y) in parts:
        path = os.path.join(encl, name + '.STL')
        if not os.path.exists(path): path = os.path.join(encl, name + '.stl')
        if not os.path.exists(path):
            print('MISSING', name); continue
        bpy.ops.wm.stl_import(filepath=path, global_scale=0.001)
        o = bpy.context.selected_objects[0]
        o.data.materials.clear(); o.data.materials.append(m)
        o.location = (x * 0.001, y * 0.001, board_bottom + dz)
        bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
        scene_objs.append(o)
    bpy.context.view_layer.update()

lo, hi = bbox(scene_objs)
center = (lo + hi) / 2
size = hi - lo
diag = size.length

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
for backend in ('OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = backend; prefs.get_devices()
        if any(d.type == backend for d in prefs.devices): break
    except TypeError:
        pass
for d in prefs.devices: d.use = d.type != 'CPU'
sc.cycles.device = 'GPU'
sc.cycles.samples = samples
sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
sc.cycles.denoising_prefilter = 'ACCURATE'
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.004
sc.cycles.max_bounces = 12; sc.cycles.transmission_bounces = 12
sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'None'
sc.view_settings.exposure = -0.35

# world: Blender's bundled studio HDRI for reflections (hidden by the transparent film)
w = bpy.data.worlds.new('studio'); sc.world = w; w.use_nodes = True
nt = w.node_tree; env = nt.nodes.new('ShaderNodeTexEnvironment')
env.image = bpy.data.images.load(os.path.join(bpy.utils.system_resource('DATAFILES'), 'studiolights', 'world', 'studio.exr'))
bg = nt.nodes['Background']; bg.inputs['Strength'].default_value = 0.25
nt.links.new(env.outputs['Color'], bg.inputs['Color'])

# shadow catcher under everything
bpy.ops.mesh.primitive_plane_add(size=diag * 20, location=(center.x, center.y, lo.z - 0.0002))
bpy.context.object.is_shadow_catcher = True

def light(name, loc, energy, size_m, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size_m; d.color = color
    o = bpy.data.objects.new(name, d); sc.collection.objects.link(o)
    o.location = center + Vector(loc) * diag
    o.rotation_euler = (center - o.location).to_track_quat('-Z', 'Y').to_euler()
k = diag / 0.05                       # light power scales with the scene's size squared
light('key', (-1.2, -1.0, 1.6), 0.16 * k * k, diag * 2.2, (1.0, 0.97, 0.92))
light('fill', (1.4, -0.6, 0.9), 0.05 * k * k, diag * 2.5, (0.9, 0.95, 1.0))
light('rim', (0.3, 1.6, 0.8), 0.09 * k * k, diag * 1.5)

cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
aspect = W / H
if view == 'top':
    cam_d.type = 'ORTHO'
    cam_d.ortho_scale = max(size.x, size.y * aspect) * 1.12
    cam.location = (center.x, center.y, hi.z + diag * 3); cam.rotation_euler = (0, 0, 0)
    cam_d.clip_end = diag * 10
else:
    az, el, lens = {'iso': (34, 40, 85), 'low': (-20, 16, 100), 'case_open': (-36, 32, 70), 'case_closed': (-36, 30, 70)}[view]
    cam_d.lens = lens; cam_d.sensor_width = 36
    fov = 2 * math.atan(18 / lens) if aspect >= 1 else 2 * math.atan(18 / lens * aspect)
    fov_v = 2 * math.atan(math.tan(fov / 2) / aspect)
    dirv = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
    r = diag / 2
    dist = r / math.sin(min(fov, fov_v) / 2) * 0.78
    cam.location = center + dirv * dist
    cam.rotation_euler = (center - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_d.clip_start = dist / 100; cam_d.clip_end = dist * 10
    cam_d.dof.use_dof = False; cam_d.dof.focus_distance = dist; cam_d.dof.aperture_fstop = 11

sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print('RENDERED', out)
