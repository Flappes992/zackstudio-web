# „Die Fusion“ — Vorspann für zackstudio.eu. Blender 4.2, Cycles, durchsichtiger Film.
#
# Im Browser steht mittig ein Glas-Panel „Shortform Content“ (HTML). Diese Ebene liefert, was dazu fließt:
# QUANTITÄT kommt als Chromwort von links, QUALITÄT von rechts (Hochformat: von oben und unten). Beim
# Scrollen fließen beide in die Panelkanten hinein (stauchen, strecken, verschwinden), danach fließt aus
# der Unterkante des Panels ein Strom aus Chromtropfen hinunter ins Z der Klappe. Kamera steht; Panel-
# und Z-Lage kommen als Bildanteile (0…1) herein und müssen zur Seite passen.
#
# Bild 1–40   Anflug (zeitgesteuert): die Wörter gleiten an ihren Platz neben dem Panel.
# Bild 41–120 Einfließen (scrollgesteuert). 121–188 Strom aus dem Panel ins Z.
#
# Standbilder zum Abstimmen (lokal, klein):
#   blender -b -P render/titel.py -- aus=render/aus/titel breite=480 samples=8 bilder=1,40,100,150,160,188
# Teil einer Sequenz (Cloud, groß):
#   blender -b -P render/titel.py -- aus=aus breite=2560 samples=64 von=1 bis=10 [hoch=1]
import bpy, bmesh, math, os, random, subprocess, sys
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree

HIER = os.path.dirname(os.path.abspath(__file__))
ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) if '=' in a)
AUS = os.path.abspath(ARGS.get('aus', os.path.join(HIER, 'aus', 'titel')))
BREITE = int(ARGS.get('breite', 640))
SAMPLES = int(ARGS.get('samples', 24))
HOCH = ARGS.get('hoch', '0') == '1'
HDR = ARGS.get('hdr', os.path.join(HIER, 'hdri', 'ferndale_studio_01_4k.hdr'))
FONT = ARGS.get('font', os.path.join(HIER, 'material', 'font', 'BodoniModa-Titel.ttf'))
os.makedirs(AUS, exist_ok=True)
random.seed(11)

T_ANFLUG, T_EIN, T_STROM, BILDER, FPS = 40, 120, 188, 188, 30
D = 6.0                                                        # Abstand Kamera–Schriftebene
BRENNWEITE = float(ARGS.get('brennweite', 35 if not HOCH else 28))
# Lage im Bild (Anteile 0…1 von links/oben), identisch in web/index.html gesetzt
PANEL = dict(x=0.5, y=float(ARGS.get('panely', 0.26 if not HOCH else 0.27)), b=float(ARGS.get('panelb', 0.46 if not HOCH else 0.84)), h=float(ARGS.get('panelh', 0.15 if not HOCH else 0.11)))
ZPUNKT = (float(ARGS.get('zx', 0.49 if not HOCH else 0.50)), float(ARGS.get('zy', 0.52 if not HOCH else 0.44)))
ZELLE = float(ARGS.get('zelle', 0.03))                        # Höhe eines Clip-Bildchens in der Formation (Metern): dicht genug, dass das Wort steht

# ───────────────────────────── Grundlagen ─────────────────────────────
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'CYCLES'
S.cycles.device = 'CPU'
S.cycles.samples = SAMPLES
S.cycles.use_adaptive_sampling = True
S.cycles.adaptive_threshold = 0.012
S.cycles.use_denoising = True
S.cycles.denoiser = 'OPENIMAGEDENOISE'
S.cycles.denoising_use_gpu = False
S.cycles.max_bounces, S.cycles.glossy_bounces = 6, 6
S.cycles.transmission_bounces, S.cycles.transparent_max_bounces, S.cycles.volume_bounces = 2, 12, 0
S.cycles.caustics_reflective = S.cycles.caustics_refractive = False
S.render.resolution_x, S.render.resolution_y = (round(BREITE * 9 / 16), BREITE) if HOCH else (BREITE, round(BREITE * 9 / 16))
S.render.resolution_percentage = 100
S.render.fps = FPS
S.frame_start, S.frame_end = 1, BILDER
S.render.use_motion_blur = True
S.render.motion_blur_shutter = 0.08      # kurz: beim Scrollen steht jedes Bild einzeln, es muss scharf sein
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


def alpha_key(obj, bild, wert):
    obj['alpha'] = wert
    obj.keyframe_insert(data_path='["alpha"]', frame=bild)


def klemm(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def linear(obj):
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'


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

# ───────────────────────────── Material: Chrom mit Deckkraft je Objekt ─
CHROM = bpy.data.materials.new('Chrom')
CHROM.use_nodes = True
_n = CHROM.node_tree.nodes
_l = CHROM.node_tree.links
_p = _n['Principled BSDF']
_p.inputs['Base Color'].default_value = (0.93, 0.94, 0.96, 1)
_p.inputs['Metallic'].default_value = 1.0
_p.inputs['Roughness'].default_value = 0.055
if 'Anisotropic' in _p.inputs:
    _p.inputs['Anisotropic'].default_value = 0.25
_a = _n.new('ShaderNodeAttribute')
_a.attribute_type = 'OBJECT'
_a.attribute_name = 'alpha'
_t = _n.new('ShaderNodeBsdfTransparent')
_m = _n.new('ShaderNodeMixShader')
_l.new(_a.outputs['Fac'], _m.inputs['Fac'])
_l.new(_t.outputs['BSDF'], _m.inputs[1])
_l.new(_p.outputs['BSDF'], _m.inputs[2])
_l.new(_m.outputs['Shader'], _n['Material Output'].inputs['Surface'])

# ───────────────────────────── Kamera ─────────────────────────────────
ziel = bpy.data.objects.new('Ziel', None)
S.collection.objects.link(ziel)
ziel.location = (0, D, 0)
cam_d = bpy.data.cameras.new('Kamera')
cam_d.lens = BRENNWEITE
cam_d.sensor_fit = 'HORIZONTAL' if not HOCH else 'VERTICAL'
cam_d.clip_start = 0.05
cam_d.dof.use_dof = True
cam_d.dof.focus_object = ziel
cam_d.dof.aperture_fstop = float(ARGS.get('blende', 4.0))
cam = bpy.data.objects.new('Kamera', cam_d)
S.collection.objects.link(cam)
S.camera = cam
cam.location = (0, 0, 0)
c = cam.constraints.new('TRACK_TO')
c.target = ziel
c.track_axis, c.up_axis = 'TRACK_NEGATIVE_Z', 'UP_Y'
# leises Heranschieben über den ganzen Vorspann: nichts steht völlig still
key(cam, 'location', 1, Vector((0, -0.25, 0)))
key(cam, 'location', BILDER, Vector((0, 0.10, 0)))
linear(cam)

if HOCH:
    SICHT_H = 2 * D * (cam_d.sensor_height / 2) / BRENNWEITE
    SICHT_B = SICHT_H * 9 / 16
else:
    SICHT_B = 2 * D * (cam_d.sensor_width / 2) / BRENNWEITE
    SICHT_H = SICHT_B * 9 / 16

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
    return o, em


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


K = 2.2
Z = Vector((0, D, 0))
def rel(x, y, z): return Z + Vector((x * K, y * K, z * K))
lampe('Fuehrung', rel(-2.4, -2.2, 2.6), 320 * K * K, 1.6 * K, (1.0, 0.97, 0.93))
softbox('Decke', rel(0.0, -2.6, 3.4), (4.0 * K, 1.4 * K), 5.0, (1.0, 0.98, 0.95))
softbox('Seite', rel(3.2, -1.0, 1.4), (0.5 * K, 2.6 * K), 3.0, (0.88, 0.93, 1.0))
softbox('Fuellung', rel(-3.0, -2.4, 1.0), (1.8 * K, 1.8 * K), 2.0)
softbox('Front', rel(0.6, -4.2, 2.6), (3.2 * K, 1.2 * K), 1.5, (1.0, 0.99, 0.97))
lampe('Kante', rel(2.6, 1.4, 1.9), 160 * K * K, 0.6 * K, (0.86, 0.92, 1.0))
# Horizont hinter der Kamera: harte Kante quer durch die Chromschrift, sonst graues Blech
hz, _ = softbox('Horizont', (0, -6.0, float(ARGS.get('horizont', 0.35)) - 2.5), (16.0, 5.0), float(ARGS.get('horizontlicht', 2.2)), (1.0, 0.99, 0.97))
hz.constraints.clear()
hz.rotation_euler = (math.radians(90), 0, 0)

# ───────────────────────────── Bildanteile → Welt ─────────────────────
def welt(fx, fy, tiefe=D):
    """Bildanteil (0…1 von links/oben) auf die Ebene im Abstand `tiefe`."""
    sb, sh = SICHT_B * tiefe / D, SICHT_H * tiefe / D
    return Vector(((fx - 0.5) * sb, tiefe, (0.5 - fy) * sh))


font = bpy.data.fonts.load(FONT)
AUFRECHT = Quaternion((1, 0, 0), math.radians(90))


def wort(text, em, name, ankerx):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body, cu.font, cu.size = text, font, em
    cu.align_x, cu.align_y = ankerx, 'CENTER'
    cu.resolution_u = 14
    cu.fill_mode = 'BOTH'
    cu.extrude = 0.055 * em
    cu.bevel_depth = 0.0045 * em
    cu.bevel_resolution = 4
    cu.materials.append(CHROM)
    o = bpy.data.objects.new(name, cu)
    S.collection.objects.link(o)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = AUFRECHT
    o['alpha'] = 1.0
    return o


def breite(o):
    bpy.context.view_layer.update()
    return o.dimensions.x


# ───────────────────────────── Die Wörter: Größe und Plätze ───────────
PB, PH = PANEL['b'] * SICHT_B, PANEL['h'] * SICHT_H          # Panel in Metern
PM = welt(PANEL['x'], PANEL['y'])                           # Panelmitte
if not HOCH:
    # Wörter neben dem Panel, zwischen Bildrand und Panelkante
    frei = (1 - PANEL['b']) / 2 * SICHT_B                   # freier Streifen links bzw. rechts
    probe = wort('Quantität', 1.0, 'Probe', 'CENTER')
    EM = frei * 0.82 / breite(probe)
    bpy.data.objects.remove(probe)
    q1 = wort('Quantität', EM, 'Quantitaet', 'RIGHT')         # Anker an der Kante zum Panel
    q2 = wort('Qualität', EM, 'Qualitaet', 'LEFT')
    kante1 = PM + Vector((-PB / 2, 0, 0))                     # linke Panelkante
    kante2 = PM + Vector((PB / 2, 0, 0))
    halt1 = kante1 + Vector((-frei * 0.09, 0, 0))             # Wortende kurz vor der Kante
    halt2 = kante2 + Vector((frei * 0.09, 0, 0))
    start1 = halt1 + Vector((-SICHT_B * 0.6, 0, 0))
    start2 = halt2 + Vector((SICHT_B * 0.6, 0, 0))
    richtung1, richtung2 = Vector((1, 0, 0)), Vector((-1, 0, 0))
    strecken = lambda o, f: setattr(o, 'scale', (max(0.05, 1 - 0.95 * f), 1, max(0.35, 1 - 0.65 * f)))   # zur Panelkante hin eingesogen
else:
    # Hochformat: Wörter über und unter dem Panel, fließen senkrecht hinein
    probe = wort('Quantität', 1.0, 'Probe', 'CENTER')
    EM = SICHT_B * 0.66 / breite(probe)
    bpy.data.objects.remove(probe)
    q1 = wort('Quantität', EM, 'Quantitaet', 'CENTER')
    q2 = wort('Qualität', EM, 'Qualitaet', 'CENTER')
    kante1 = PM + Vector((0, 0, PH / 2))
    kante2 = PM + Vector((0, 0, -PH / 2))
    halt1 = kante1 + Vector((0, 0, 0.55 * EM))
    halt2 = kante2 + Vector((0, 0, -0.55 * EM))
    start1 = halt1 + Vector((0, 0, SICHT_H * 0.45))
    start2 = halt2 + Vector((0, 0, -SICHT_H * 0.45))
    richtung1, richtung2 = Vector((0, 0, -1)), Vector((0, 0, 1))
    strecken = lambda o, f: setattr(o, 'scale', (max(0.35, 1 - 0.65 * f), 1, max(0.05, 1 - 0.95 * f)))
print('Geviert', round(EM, 3), 'Panel', round(PB, 2), 'x', round(PH, 2), flush=True)

for o, start, halt, kante, richt in ((q1, start1, halt1, kante1, richtung1), (q2, start2, halt2, kante2, richtung2)):
    # Anflug: von außen an den Platz neben dem Panel
    key(o, 'location', 1, start)
    alpha_key(o, 1, 0.0)
    alpha_key(o, 8, 1.0)
    key(o, 'location', T_ANFLUG, halt)
    # Einfließen: zur Kante, dort gestaucht und gestreckt hinein, im Panel verschwunden
    for f in range(T_ANFLUG, T_EIN + 1):
        u = (f - T_ANFLUG) / (T_EIN - T_ANFLUG)
        lauf = u * u * (3 - 2 * u)
        pos = halt.lerp(kante, min(1.0, lauf / 0.5))             # erste Hälfte: an die Kante
        tief = max(0.0, (lauf - 0.5) / 0.5)                      # zweite Hälfte: eingesogen
        pos = pos + richt * (tief * 0.12 * EM)
        key(o, 'location', f, pos)
        strecken(o, tief)
        o.keyframe_insert(data_path='scale', frame=f)
        alpha_key(o, f, 1.0 if tief < 0.6 else max(0.0, 1 - (tief - 0.6) / 0.35))
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'

# ───────────────────────────── Der Strom: Chromtropfen vom Panel ins Z ─
unten = PM + Vector((0, 0, -PH / 2))                        # Unterkante Panelmitte
zziel = welt(ZPUNKT[0], ZPUNKT[1])
steuer = (unten + zziel) / 2 + Vector((0, -0.6, -0.25))     # Bogen leicht zur Kamera: fängt Licht
tropfen_mesh = bpy.data.meshes.new('Tropfen')
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
bm.to_mesh(tropfen_mesh)
bm.free()
for pg in tropfen_mesh.polygons:
    pg.use_smooth = True
tropfen_mesh.materials.append(CHROM)
N_TROPFEN = int(ARGS.get('tropfen', 220))
DAUER = 30                                                  # Bilder, die ein Tropfen vom Panel bis ins Z braucht
for i in range(N_TROPFEN):
    o = bpy.data.objects.new(f'T{i:03d}', tropfen_mesh)
    S.collection.objects.link(o)
    o['alpha'] = 1.0
    r = random.uniform(0.016, 0.05) * (SICHT_B / 6.17)
    seit = Vector((random.uniform(-1, 1), random.uniform(-0.3, 0.3), random.uniform(-1, 1))) * 0.13 * (SICHT_B / 6.17)
    t0 = T_EIN - 6 + random.uniform(0, (T_STROM - T_EIN) - 10)      # der Strom reißt bis zum Ende nicht ab
    for k in range(DAUER + 1):
        t = k / DAUER
        f = int(round(t0 + k))
        if f > BILDER + 1: break
        # quadratischer Bezier von der Unterkante ins Z
        pkt = (1 - t) ** 2 * unten + 2 * (1 - t) * t * steuer + t * t * zziel + seit * math.sin(math.pi * t)
        key(o, 'location', f, pkt)
        g = min(1.0, t / 0.12) * (1 - max(0.0, (t - 0.82) / 0.18))   # wächst heraus, versinkt im Z
        key(o, 'scale', f, (r * g,) * 3)
    key(o, 'scale', 1, (0.0001,) * 3)
    key(o, 'scale', int(round(t0)) - 1, (0.0001,) * 3)
    key(o, 'scale', int(round(t0 + DAUER)) + 1, (0.0001,) * 3)
    for fc in o.animation_data.action.fcurves:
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
