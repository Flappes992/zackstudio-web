# „Der Titel“ — Vorspann für zackstudio.eu: der Leitsatz als Chromschrift,
# die dem Betrachter entgegenfliegt und über ihn hinwegzieht. Blender 4.2, Cycles.
# Gerendert mit durchsichtigem Film: im Browser liegt die Schrift über der Klappe,
# Studio-HDR und Leuchtflächen sind dieselben, deshalb passen die Spiegelungen.
#
# Standbilder zum Abstimmen (lokal, klein):
#   blender -b -P render/titel.py -- aus=render/aus/titel breite=560 samples=10 bilder=1,25,40,60,72
# Teil einer Sequenz (Cloud, groß):
#   blender -b -P render/titel.py -- aus=aus breite=2560 samples=64 von=1 bis=9 [hoch=1]
import bpy, bmesh, math, os, sys
from mathutils import Vector

HIER = os.path.dirname(os.path.abspath(__file__))
ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) if '=' in a)
AUS = os.path.abspath(ARGS.get('aus', os.path.join(HIER, 'aus', 'titel')))
BREITE = int(ARGS.get('breite', 640))
SAMPLES = int(ARGS.get('samples', 24))
HOCH = ARGS.get('hoch', '0') == '1'
HDR = ARGS.get('hdr', os.path.join(HIER, 'hdri', 'ferndale_studio_01_4k.hdr'))
FONT = ARGS.get('font', os.path.join(HIER, 'material', 'font', 'BodoniModa-Titel.ttf'))
os.makedirs(AUS, exist_ok=True)

BILDER, FPS = 90, 30
T_HALT = 40          # bis hier fliegt der Satz heran und steht lesbar, danach zieht er über den Betrachter hinweg
D_FERN, D_HALT, D_NAH = 70.0, 6.0, 0.4
ZEILEN = (['Quantität', 'und Qualität', 'schließen sich', 'bei Shortform', 'nicht länger aus.'] if HOCH
          else ['Quantität und Qualität', 'schließen sich bei Shortform', 'nicht länger aus.'])
BRENNWEITE = float(ARGS.get('brennweite', 35 if not HOCH else 28))

# ───────────────────────────── Grundlagen ─────────────────────────────
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'CYCLES'
S.cycles.device = 'CPU'
S.cycles.samples = SAMPLES
S.cycles.use_adaptive_sampling = True
S.cycles.adaptive_threshold = 0.02
S.cycles.use_denoising = True
S.cycles.denoiser = 'OPENIMAGEDENOISE'
S.cycles.denoising_use_gpu = False
S.cycles.max_bounces, S.cycles.glossy_bounces = 6, 6
S.cycles.transmission_bounces, S.cycles.volume_bounces = 2, 0
S.cycles.caustics_reflective = S.cycles.caustics_refractive = False
S.render.resolution_x, S.render.resolution_y = (round(BREITE * 9 / 16), BREITE) if HOCH else (BREITE, round(BREITE * 9 / 16))
S.render.resolution_percentage = 100
S.render.fps = FPS
S.frame_start, S.frame_end = 1, BILDER
S.render.use_motion_blur = True
S.render.motion_blur_shutter = 0.25
S.render.film_transparent = True
S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.view_settings.exposure = float(ARGS.get('belichtung', 0.05))
S.render.image_settings.file_format = 'PNG'
S.render.image_settings.color_mode = 'RGBA'
S.render.image_settings.color_depth = '8'


def key(obj, pfad, bild, wert):
    setattr(obj, pfad, wert)
    obj.keyframe_insert(data_path=pfad, frame=bild)


# ───────────────────────────── Welt: dasselbe Studio wie die Klappe ───
welt = bpy.data.worlds.new('Studio')
S.world = welt
welt.use_nodes = True
nt = welt.node_tree
hinter = nt.nodes['Background']
env = nt.nodes.new('ShaderNodeTexEnvironment')
env.image = bpy.data.images.load(HDR)
abbild = nt.nodes.new('ShaderNodeMapping')
koord = nt.nodes.new('ShaderNodeTexCoord')
nt.links.new(koord.outputs['Generated'], abbild.inputs['Vector'])
nt.links.new(abbild.outputs['Vector'], env.inputs['Vector'])
nt.links.new(env.outputs['Color'], hinter.inputs['Color'])
hinter.inputs['Strength'].default_value = float(ARGS.get('hdrstaerke', 1.0))
abbild.inputs['Rotation'].default_value = (0, 0, math.radians(float(ARGS.get('hdryaw', 235))))

# ───────────────────────────── Material ───────────────────────────────
CHROM = bpy.data.materials.new('Chrom')
CHROM.use_nodes = True
_p = CHROM.node_tree.nodes['Principled BSDF']
_p.inputs['Base Color'].default_value = (0.93, 0.94, 0.96, 1)
_p.inputs['Metallic'].default_value = 1.0
_p.inputs['Roughness'].default_value = 0.055
if 'Anisotropic' in _p.inputs:
    _p.inputs['Anisotropic'].default_value = 0.25

# ───────────────────────────── Kamera und Ziel ────────────────────────
ziel = bpy.data.objects.new('Ziel', None)
S.collection.objects.link(ziel)
ziel.location = (0, D_HALT, 0)

cam_d = bpy.data.cameras.new('Kamera')
cam_d.lens = BRENNWEITE
cam_d.sensor_fit = 'HORIZONTAL' if not HOCH else 'VERTICAL'
cam_d.clip_start = 0.05
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = float(ARGS.get('blende', 5.6))
cam = bpy.data.objects.new('Kamera', cam_d)
S.collection.objects.link(cam)
S.camera = cam
cam.location = (0, 0, 0)
c = cam.constraints.new('TRACK_TO')
c.target = ziel
c.track_axis, c.up_axis = 'TRACK_NEGATIVE_Z', 'UP_Y'

# Sichtbare Breite am Haltepunkt: daraus die Schriftgröße
if HOCH:
    sicht_hoehe = 2 * D_HALT * (cam_d.sensor_height / 2) / BRENNWEITE
    sicht_breite = sicht_hoehe * 9 / 16
else:
    sicht_breite = 2 * D_HALT * (cam_d.sensor_width / 2) / BRENNWEITE
ZIELBREITE = sicht_breite * float(ARGS.get('fuellung', 0.84))

# ───────────────────────────── Licht (wie bei der Klappe, nur größer) ──
def softbox(name, ort, groesse, staerke, farbe=(1, 1, 1)):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=(groesse[0], groesse[1], 1), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes
    for x in list(n):
        n.remove(x)
    em = n.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = staerke
    em.inputs['Color'].default_value = (*farbe, 1)
    out = n.new('ShaderNodeOutputMaterial')
    m.node_tree.links.new(em.outputs['Emission'], out.inputs['Surface'])
    o = bpy.data.objects.new(name, me)
    S.collection.objects.link(o)
    o.data.materials.append(m)
    o.location = ort
    o.visible_camera = False
    o.visible_shadow = False
    c = o.constraints.new('TRACK_TO')
    c.target = ziel
    c.track_axis, c.up_axis = 'TRACK_NEGATIVE_Z', 'UP_Y'
    return o


def lampe(name, ort, energie, groesse, farbe=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy, ld.color, ld.size = energie, farbe, groesse
    o = bpy.data.objects.new(name, ld)
    S.collection.objects.link(o)
    o.location = ort
    c = o.constraints.new('TRACK_TO')
    c.target = ziel
    c.track_axis, c.up_axis = 'TRACK_NEGATIVE_Z', 'UP_Y'
    return o


K = 2.2                                  # Klappenaufbau mal 2,2: der Satz ist viel größer als die Klappe
Z = Vector((0, D_HALT, 0))
def rel(x, y, z): return Z + Vector((x * K, y * K, z * K))
lampe('Fuehrung', rel(-2.4, -2.2, 2.6), 320 * K * K, 1.6 * K, (1.0, 0.97, 0.93))
softbox('Decke', rel(0.0, -2.6, 3.4), (4.0 * K, 1.4 * K), 5.0, (1.0, 0.98, 0.95))
softbox('Seite', rel(3.2, -1.0, 1.4), (0.5 * K, 2.6 * K), 3.0, (0.88, 0.93, 1.0))
softbox('Fuellung', rel(-3.0, -2.4, 1.0), (1.8 * K, 1.8 * K), 2.0)
softbox('Front', rel(0.6, -4.2, 2.6), (3.2 * K, 1.2 * K), 1.5, (1.0, 0.99, 0.97))
lampe('Kante', rel(2.6, 1.4, 1.9), 160 * K * K, 0.6 * K, (0.86, 0.92, 1.0))
# Horizont: große helle Fläche hinter der Kamera, Oberkante knapp über der Achse. Die flachen
# Vorderseiten der Buchstaben spiegeln sie als harte Kante quer durch die Schrift: unten hell,
# oben der dunkle Studiohimmel. Ohne diese Kante ist Chromschrift nur graues Blech.
hz = softbox('Horizont', (0, -6.0, float(ARGS.get('horizont', 0.35)) - 2.5), (16.0, 5.0), float(ARGS.get('horizontlicht', 2.2)), (1.0, 0.99, 0.97))
hz.constraints.clear()
hz.rotation_euler = (math.radians(90), 0, 0)      # steht senkrecht, Leuchtseite zur Szene

# ───────────────────────────── Der Satz ───────────────────────────────
font = bpy.data.fonts.load(FONT)
block = bpy.data.objects.new('Block', None)
S.collection.objects.link(block)

zeilen = []
for i, text in enumerate(ZEILEN):
    cu = bpy.data.curves.new(f'Zeile{i}', 'FONT')
    cu.body = text
    cu.font = font
    cu.align_x = 'CENTER'
    cu.align_y = 'BOTTOM_BASELINE'
    cu.size = 1.0
    cu.resolution_u = 10
    cu.fill_mode = 'BOTH'
    cu.materials.append(CHROM)
    o = bpy.data.objects.new(f'Zeile{i}', cu)
    S.collection.objects.link(o)
    o.parent = block
    o.rotation_euler = (math.radians(90), 0, 0)    # steht aufrecht, Vorderseite zur Kamera (−Y)
    zeilen.append(o)

bpy.context.view_layer.update()
breit = max(o.dimensions.x for o in zeilen)
EM = ZIELBREITE / breit                           # Schriftgröße in Metern je Geviert
ZH = 1.14 * EM                                    # Zeilenabstand
STAFFEL = float(ARGS.get('staffel', 0.5 if not HOCH else 0.3))   # Tiefenversatz je Zeile: Parallaxe beim Anflug
n = len(zeilen)
for i, o in enumerate(zeilen):
    cu = o.data
    cu.size = EM
    cu.extrude = 0.055 * EM                       # Tiefe insgesamt 11 % des Gevierts
    cu.bevel_depth = 0.0045 * EM                  # kleine Fase: die Kante fängt das Licht
    cu.bevel_resolution = 2
    # Grundlinien so verteilen, dass der ganze Block um die Mitte steht (Versalhöhe ≈ 0,7 Geviert)
    o.location = (0, i * STAFFEL, ((n - 1) / 2 - i) * ZH - 0.35 * EM)
cam_d.dof.focus_object = zeilen[n // 2]
bpy.context.view_layer.update()
print('Geviert', round(EM, 3), 'Zeilenbreiten', [round(o.dimensions.x, 2) for o in zeilen], 'Sicht', round(sicht_breite, 2), flush=True)


# ───────────────────────────── Flug ───────────────────────────────────
def lage(f):
    """Abstand, Höhe, Gier, Neigung des Blocks für Bild f."""
    if f <= T_HALT:
        t = (f - 1) / (T_HALT - 1)
        t = 1 - (1 - t) ** 1.7                    # leichtes Ausrollen vor dem Halt
        d = D_FERN * (D_HALT / D_FERN) ** t       # logarithmisch: gleichmäßig empfundene Annäherung
        return d, -0.7 * (1 - t) ** 2, math.radians(14) * (1 - t) ** 2, 0.0
    s = (f - T_HALT) / (BILDER - T_HALT)
    d = D_HALT - (D_HALT - D_NAH) * s ** 1.4      # zieht an, je näher er kommt
    return d, float(ARGS.get('hub', 2.3)) * s ** 2, 0.0, -math.radians(38) * s ** 2


for f in range(1, BILDER + 1):
    d, z, gier, neig = lage(f)
    key(block, 'location', f, Vector((0, d, z)))
    key(block, 'rotation_euler', f, (neig, 0, gier))
for fc in block.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = 'LINEAR'

# ───────────────────────────── Rendern ────────────────────────────────
if 'bilder' in ARGS:
    for b in [int(x) for x in ARGS['bilder'].split(',') if x]:
        S.frame_set(b)
        S.render.filepath = os.path.join(AUS, f'b{b:04d}.png')
        bpy.ops.render.render(write_still=True)
        print('Bild', b, 'fertig', flush=True)
else:
    S.frame_start = int(ARGS.get('von', 1))
    S.frame_end = int(ARGS.get('bis', BILDER))
    S.render.filepath = os.path.join(AUS, 'b')
    bpy.ops.render.render(animation=True)
if ARGS.get('blend') == '1':
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AUS, 'titel.blend'))
