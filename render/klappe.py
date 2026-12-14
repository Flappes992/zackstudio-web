# „Die Klappe“ — Szene für zackstudio.eu, komplett aus Code. Blender 4.2 LTS, Cycles.
#
# Standbilder zum Abstimmen (lokal, klein):
#   blender -b -P render/klappe.py -- aus=render/aus breite=640 samples=24 bilder=30,70,120,200,280
# Teil einer Sequenz (Cloud, groß):
#   blender -b -P render/klappe.py -- aus=render/aus breite=2560 samples=96 von=1 bis=30
# Hochformat fürs Handy: zusätzlich hoch=1
#
# Alles, was die Marke ausmacht, kommt aus den echten Vektoren in render/marke/.
# Die Umgebung ist eine echte HDR-Aufnahme eines Filmstudios (Poly Haven, CC0):
# sie beleuchtet das Chrom UND steht als Hintergrund dahinter, deshalb stimmt
# jede Spiegelung mit dem Raum überein.
import bpy, bmesh, math, os, random, subprocess, sys
from mathutils import Vector

HIER = os.path.dirname(os.path.abspath(__file__))
ARGS = dict(a.split('=', 1) for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) if '=' in a)
AUS = os.path.abspath(ARGS.get('aus', os.path.join(HIER, 'aus')))
BREITE = int(ARGS.get('breite', 640))
SAMPLES = int(ARGS.get('samples', 24))
HOCH = ARGS.get('hoch', '0') == '1'
HDR = ARGS.get('hdr', os.path.join(HIER, 'hdri', 'ferndale_studio_01_4k.hdr'))
os.makedirs(AUS, exist_ok=True)
random.seed(7)

BILDER, FPS = 300, 30
# Takte (Bildnummern)
T_SCHLAG, T_EXPLO, T_SCHWARM, T_ZUSAMMEN, T_STAND = 70, 160, 225, 285, 300

# ───────────────────────────── Grundlagen ─────────────────────────────
bpy.ops.wm.read_factory_settings(use_empty=True)
try:
    bpy.ops.preferences.addon_enable(module='io_curve_svg')
except Exception:
    pass
S = bpy.context.scene
S.render.engine = 'CYCLES'
S.cycles.device = 'CPU'
S.cycles.samples = SAMPLES
S.cycles.use_adaptive_sampling = True
S.cycles.adaptive_threshold = 0.02
S.cycles.use_denoising = True
S.cycles.denoiser = 'OPENIMAGEDENOISE'
S.cycles.denoising_use_gpu = False
S.cycles.max_bounces, S.cycles.glossy_bounces = 8, 6
S.cycles.transmission_bounces, S.cycles.volume_bounces = 4, 0
S.cycles.caustics_reflective = S.cycles.caustics_refractive = False
S.render.resolution_x, S.render.resolution_y = (round(BREITE * 9 / 16), BREITE) if HOCH else (BREITE, round(BREITE * 9 / 16))
S.render.resolution_percentage = 100
S.render.fps = FPS
S.frame_start, S.frame_end = 1, BILDER
S.render.use_motion_blur = True
S.render.motion_blur_shutter = 0.35
S.render.film_transparent = False
S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Medium High Contrast'
S.view_settings.exposure = float(ARGS.get('belichtung', 0.05))
S.render.image_settings.file_format = 'PNG'
S.render.image_settings.color_mode = 'RGB'
S.render.image_settings.color_depth = '8'


def key(obj, pfad, bild, wert):
    """Wert setzen und Schlüsselbild schreiben."""
    setattr(obj, pfad, wert)
    obj.keyframe_insert(data_path=pfad, frame=bild)


def kurven(obj, art='BEZIER', leicht='AUTO'):
    if not obj.animation_data or not obj.animation_data.action:
        return
    for fc in obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation, kp.easing = art, leicht


def mischung(a, b, t):
    return a + (b - a) * t


# ───────────────────────────── Welt: echtes Studio ─────────────────────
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
# Drehung so, dass die Hohlkehle hinter dem Objekt liegt und die Leuchte seitlich einfällt
abbild.inputs['Rotation'].default_value = (0, 0, math.radians(float(ARGS.get('hdryaw', 235))))
# Dunst: macht Lichtkegel sichtbar und gibt dem Raum Tiefe
dunst = nt.nodes.new('ShaderNodeVolumeScatter')
dunst.inputs['Density'].default_value = float(ARGS.get('dunst', 0.0))
dunst.inputs['Anisotropy'].default_value = 0.55
nt.links.new(dunst.outputs['Volume'], nt.nodes['World Output'].inputs['Volume'])

# ───────────────────────────── Materialien ─────────────────────────────
def metall(name, farbe, rau, aniso=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*farbe, 1)
    p.inputs['Metallic'].default_value = 1.0
    p.inputs['Roughness'].default_value = rau
    if 'Anisotropic' in p.inputs:
        p.inputs['Anisotropic'].default_value = aniso
    return m


CHROM = metall('Chrom', (0.93, 0.94, 0.96), 0.055, 0.25)
GRAPHIT = metall('Graphit', (0.30, 0.31, 0.35), 0.20)
SCHWARZLACK = bpy.data.materials.new('Schwarzlack')
SCHWARZLACK.use_nodes = True
_p = SCHWARZLACK.node_tree.nodes['Principled BSDF']
_p.inputs['Base Color'].default_value = (0.012, 0.012, 0.014, 1)
_p.inputs['Roughness'].default_value = 0.12
_p.inputs['Coat Weight'].default_value = 1.0
_p.inputs['Coat Roughness'].default_value = 0.03

# Clips: Einzelbilder aus wand.mp4 (3×2 Zellen, sechs echte Referenzclips).
# Bildfolge statt Film — läuft in jeder Blender-Fassung, auch ohne ffmpeg-Anbindung.
WAND = os.path.join(HIER, 'material', 'wand')
if not os.path.exists(os.path.join(WAND, '0001.jpg')):
    os.makedirs(WAND, exist_ok=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(HIER, 'material', 'wand.mp4'),
                    '-q:v', '4', os.path.join(WAND, '%04d.jpg')], check=True)
WAND_N = len([f for f in os.listdir(WAND) if f.endswith('.jpg')])
WAND_BILD = bpy.data.images.load(os.path.join(WAND, '0001.jpg'))
WAND_BILD.source = 'SEQUENCE'


def schirm(name, zelle, versatz):
    """Leuchtende Fläche mit einer Zelle der Kachel; darüber eine dünne spiegelnde Schicht."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes
    l = m.node_tree.links
    for x in list(n):
        n.remove(x)
    aus = n.new('ShaderNodeOutputMaterial')
    tex = n.new('ShaderNodeTexImage')
    tex.image = WAND_BILD
    tex.image_user.frame_duration = WAND_N
    # Versatz ueber frame_start: Blender bricht zyklisch um und addiert den
    # frame_offset erst danach - mit Offset laeuft die Folge ueber ihr Ende hinaus
    # und die Platte wird pink.
    tex.image_user.frame_start = 1 - (versatz % WAND_N)
    tex.image_user.frame_offset = 0
    tex.image_user.use_cyclic = True
    tex.image_user.use_auto_refresh = True
    tex.extension = 'CLIP'
    ab = n.new('ShaderNodeMapping')
    sp, ze = zelle % 3, zelle // 3
    ab.inputs['Scale'].default_value = (1 / 3, 1 / 2, 1)
    ab.inputs['Location'].default_value = (sp / 3, 1 - (ze + 1) / 2, 0)
    ko = n.new('ShaderNodeTexCoord')
    l.new(ko.outputs['UV'], ab.inputs['Vector'])
    l.new(ab.outputs['Vector'], tex.inputs['Vector'])
    em = n.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 2.6
    l.new(tex.outputs['Color'], em.inputs['Color'])
    gl = n.new('ShaderNodeBsdfGlossy')
    gl.inputs['Roughness'].default_value = 0.08
    gl.inputs['Color'].default_value = (1, 1, 1, 1)
    lw = n.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.35
    mix = n.new('ShaderNodeMixShader')
    l.new(lw.outputs['Fresnel'], mix.inputs['Fac'])
    l.new(em.outputs['Emission'], mix.inputs[1])
    l.new(gl.outputs['BSDF'], mix.inputs[2])
    l.new(mix.outputs['Shader'], aus.inputs['Surface'])
    return m


# ───────────────────────────── Aufbau: Bühne in der XY-Ebene ───────────
# Gebaut wird liegend (SVG-Ebene), dann stellt der Träger alles auf:
# Bau (x, y, z) → Welt (x, −z, y). Bau +Y = oben, Bau +Z = zur Kamera.
rig = bpy.data.objects.new('Klappe', None)
S.collection.objects.link(rig)
rig.rotation_euler = (math.radians(90), 0, 0)

MARKE = os.path.join(HIER, 'marke')


SKALA = [None]   # Meter je Importeinheit, wird an der Tafel bestimmt


def svg_koerper(datei, name, dicke, mat, fase):
    vorher = set(bpy.data.objects)
    bpy.ops.import_curve.svg(filepath=os.path.join(MARKE, datei))
    neu = [o for o in bpy.data.objects if o not in vorher]
    for o in bpy.data.objects:
        o.select_set(False)
    for o in neu:
        o.select_set(True)
    bpy.context.view_layer.objects.active = neu[0]
    if len(neu) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    c = o.data
    c.dimensions = '2D'
    c.fill_mode = 'BOTH'
    c.resolution_u = 6
    c.bevel_resolution = 4
    c.materials.clear()
    c.materials.append(mat)
    # Der SVG-Import liefert Millimeterkram; auf Meter bringen und den Maßstab
    # in die Punkte einrechnen, damit Dicke und Fase danach in Metern stimmen.
    if SKALA[0] is None:
        SKALA[0] = 1.10 / o.dimensions.x        # Tafel: 700 SVG-Einheiten = 1,10 m
    o.scale = (SKALA[0],) * 3
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    # Ohne Aktualisierung liefert bound_box danach noch die alten Masse -
    # Mittelpunkt und Groesse des Z stimmten deshalb nicht.
    bpy.context.view_layer.update()
    return o, c


# Maßstab aus der Tafel ableiten: 700 SVG-Einheiten Breite sollen 0,80 m sein
tafel, c_tafel = svg_koerper('z2-tafel.svg', 'Tafel', 0.014, CHROM, 0.0015)
F = SKALA[0]
# Mittelpunkt der Tafel in Objekt-Koordinaten (Import spiegelt y)
bb = [Vector(v) for v in tafel.bound_box]
mitte = sum(bb, Vector()) / 8


def fertig(o, c, dicke, fase, z=0.0):
    """Dicke und Fase in Objekt-Einheiten setzen, an den Träger hängen, zentrieren."""
    c.extrude = dicke / 2
    c.bevel_depth = fase
    o.parent = rig
    o.location = Vector((-mitte.x, -mitte.y, z))
    return o


fertig(tafel, c_tafel, 0.014, 0.0015)
tafel.hide_render = True            # nur Massvorlage - das Z darin ist nicht das Marken-Z
tafel.hide_viewport = True
tb = [Vector(v) for v in tafel.bound_box]
t_w = max(v.x for v in tb) - min(v.x for v in tb)
t_h = max(v.y for v in tb) - min(v.y for v in tb)
t_mitte_y = (max(v.y for v in tb) + min(v.y for v in tb)) / 2 - mitte.y


def platte_mit_gravur():
    """Chromplatte in Tafelgroesse; das Marken-Z (z-klein) ist 6 mm tief
    eingraviert, der Grund der Gravur schwarz lackiert - so wie es Sicci
    auf dem Standbild angezeichnet hat. Boolean mit Materialuebernahme,
    danach die Fase, damit auch die Gravurkanten Licht fangen."""
    me = bpy.data.meshes.new('Tafel')
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(t_w, t_h, 0.016), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new('Tafel', me)
    S.collection.objects.link(o)
    o.data.materials.append(CHROM)
    o.parent = rig
    o.location = (0, t_mitte_y, 0.0)
    # Schneidkoerper: das Z, in Mesh gewandelt, mit schwarzem Lack
    z_cut, c_cut = svg_koerper('z-klein.svg', 'Gravur', 0.012, SCHWARZLACK, 0.0)
    c_cut.extrude, c_cut.bevel_depth = 0.006, 0.0
    for ob in bpy.data.objects:
        ob.select_set(False)
    z_cut.select_set(True)
    bpy.context.view_layer.objects.active = z_cut
    bpy.ops.object.convert(target='MESH')
    z_cut = bpy.context.view_layer.objects.active
    zb_ = [Vector(v) for v in z_cut.bound_box]
    zm_ = Vector(((max(v.x for v in zb_) + min(v.x for v in zb_)) / 2,
                  (max(v.y for v in zb_) + min(v.y for v in zb_)) / 2, 0))
    zh_ = max(v.y for v in zb_) - min(v.y for v in zb_)
    sk_ = (t_h * 0.56) / zh_
    z_cut.parent = o
    z_cut.scale = (sk_, sk_, 1.0)
    z_cut.location = Vector((-zm_.x * sk_, -zm_.y * sk_, 0.008 - 0.006 + 0.0062))
    z_cut.hide_render = True
    z_cut.display_type = 'WIRE'
    b = o.modifiers.new('Gravur', 'BOOLEAN')
    b.operation, b.object, b.solver = 'DIFFERENCE', z_cut, 'EXACT'
    try:
        b.material_mode = 'TRANSFER'
    except Exception:
        pass
    f = o.modifiers.new('Fase', 'BEVEL')
    f.width, f.segments, f.limit_method = 0.0025, 3, 'ANGLE'
    return o


tafel_alt = tafel
tafel = platte_mit_gravur()

balken, c_balken = svg_koerper('z2-klappe.svg', 'Balken', 0.022, CHROM, 0.0018)
fertig(balken, c_balken, 0.022, 0.0018, z=0.004)

# Der bewegliche Arm: zweiter Streifenbalken, oben drauf, Scharnier links unten
arm, c_arm = svg_koerper('z2-klappe.svg', 'Arm', 0.022, CHROM, 0.0018)
fertig(arm, c_arm, 0.022, 0.0018, z=0.004)
abb = [Vector(v) for v in balken.bound_box]
b_min = Vector((min(v.x for v in abb), min(v.y for v in abb), 0))
b_max = Vector((max(v.x for v in abb), max(v.y for v in abb), 0))
scharnier = bpy.data.objects.new('Scharnier', None)
S.collection.objects.link(scharnier)
scharnier.parent = rig
# Scharnier = linke obere Ecke des festen Balkens plus 1 cm Luft; dort sitzt die
# linke untere Ecke des Arms. Der Arm dreht um diese Achse (Bau-Z = Blickachse).
scharnier.location = Vector((b_min.x - mitte.x, b_max.y - mitte.y + 0.01, 0.004))
arm.parent = scharnier
arm.location = Vector((-b_min.x, -b_min.y, 0))

# Rückplatte aus Schwarzlack, etwas größer als die Tafel: gibt der Explosion eine Schicht mehr
def kasten(name, bx, by, bz, mat, fase=0.004):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(bx, by, bz), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    S.collection.objects.link(o)
    o.data.materials.append(mat)
    mod = o.modifiers.new('Fase', 'BEVEL')
    mod.width, mod.segments = fase, 3
    for p in me.polygons:
        p.use_smooth = False
    return o


rueck = kasten('Rueckplatte', t_w + 0.05, t_h + 0.05, 0.03, SCHWARZLACK)
rueck.parent = rig
rueck.location = (0, t_mitte_y, -0.026)

# Boden: polierter Studioboden, der die Klappe spiegelt. Zum Rand hin wird
# er durchsichtig und uebergibt an den fotografierten Boden der HDRI -
# so gibt es Spiegelungen ohne sichtbare Naht.
def studioboden():
    me = bpy.data.meshes.new('Boden')
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=7.0)
    bm.to_mesh(me)
    bm.free()
    m = bpy.data.materials.new('Studioboden')
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    for x in list(n):
        n.remove(x)
    out = n.new('ShaderNodeOutputMaterial')
    pb = n.new('ShaderNodeBsdfPrincipled')
    pb.inputs['Base Color'].default_value = (0.56, 0.565, 0.58, 1)
    pb.inputs['Roughness'].default_value = float(ARGS.get('bodenrau', 0.18))
    pb.inputs['Coat Weight'].default_value = 0.6
    pb.inputs['Coat Roughness'].default_value = 0.08
    tr = n.new('ShaderNodeBsdfTransparent')
    ko = n.new('ShaderNodeTexCoord')
    gr = n.new('ShaderNodeTexGradient')
    gr.gradient_type = 'SPHERICAL'
    ab = n.new('ShaderNodeMapping')
    ab.inputs['Scale'].default_value = (0.36, 0.36, 1)
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[1].position = 0.75
    mix = n.new('ShaderNodeMixShader')
    l.new(ko.outputs['Object'], ab.inputs['Vector'])
    l.new(ab.outputs['Vector'], gr.inputs['Vector'])
    l.new(gr.outputs['Fac'], ramp.inputs['Fac'])
    l.new(ramp.outputs['Color'], mix.inputs['Fac'])
    l.new(tr.outputs['BSDF'], mix.inputs[1])
    l.new(pb.outputs['BSDF'], mix.inputs[2])
    l.new(mix.outputs['Shader'], out.inputs['Surface'])
    m.blend_method = 'HASHED'
    o = bpy.data.objects.new('Boden', me)
    S.collection.objects.link(o)
    o.data.materials.append(m)
    o.location = (0, 0.4, 0.0)
    return o


boden = studioboden()
# Träger so heben, dass die Rückplatte zwei Zentimeter über dem Boden steht
rig.location.z = -(t_mitte_y - t_h / 2 - 0.025) + 0.02

# ───────────────────────────── Das Z ───────────────────────────────────
z_koerper, c_z = svg_koerper('z-klein.svg', 'Z', 0.06, CHROM, 0.004)
c_z.extrude, c_z.bevel_depth = 0.03, 0.004
z_koerper.parent = rig
zb = [Vector(v) for v in z_koerper.bound_box]
z_m = Vector(((max(v.x for v in zb) + min(v.x for v in zb)) / 2, (max(v.y for v in zb) + min(v.y for v in zb)) / 2, 0))
z_h = max(v.y for v in zb) - min(v.y for v in zb)
Z_HOCH = 1.25
Z_SKAL = Z_HOCH / z_h
# Das Z steht am Ende auf dem Boden: Mitte = halbe Hoehe plus zwei Zentimeter,
# in Bau-Koordinaten um die Traegerhoehe bereinigt.
Z_MITTE_Y = Z_HOCH / 2 + 0.02 - rig.location.z
z_halter = bpy.data.objects.new('ZHalter', None)
S.collection.objects.link(z_halter)
z_halter.parent = rig
z_halter.location = (0, Z_MITTE_Y, 0.3)
z_koerper.parent = z_halter
z_koerper.location = -z_m
z_koerper.scale = (1, 1, 1)
key(z_halter, 'scale', T_SCHWARM + 20, (0.0001,) * 3)
key(z_halter, 'scale', T_ZUSAMMEN - 6, (Z_SKAL * 1.06,) * 3)
key(z_halter, 'scale', T_ZUSAMMEN + 6, (Z_SKAL,) * 3)
key(z_halter, 'rotation_euler', T_SCHWARM + 20, (0, math.radians(-50), 0))
key(z_halter, 'rotation_euler', T_ZUSAMMEN, (0, 0, 0))
kurven(z_halter)

# Z-Umriss für die Zielpunkte der Platten (SVG z3-klinge)
Z_PFAD = [(172.1, 781.7), (210.4, 786.1), (661.0, 199.2), (232.5, 150.0), (698.7, 150.0), (838.7, 150.0),
          (827.9, 218.3), (789.6, 213.9), (339.0, 800.8), (767.5, 850.0), (301.3, 850.0), (161.3, 850.0)]


def drin(x, y, k):
    c = False
    for i in range(len(k)):
        a, b = k[i], k[(i + 1) % len(k)]
        if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
            c = not c
    return c


Z_ZIELE = []
sk = Z_HOCH / 700.0
for gy in range(150, 850, 42):
    for gx in range(160, 840, 42):
        if drin(gx + 23, gy + 23, Z_PFAD):
            Z_ZIELE.append(Vector(((gx + 21 - 500) * sk, (500 - (gy + 21)) * sk + Z_MITTE_Y, 0.3)))
random.shuffle(Z_ZIELE)

# ───────────────────────────── Platten: die Clips in der Klappe ────────
N = 72
P_B, P_H = 0.115, 0.115 * 16 / 9
platten = []
for i in range(N):
    rahmen = kasten(f'Platte{i:02d}', P_B + 0.008, P_H + 0.008, 0.006, CHROM, 0.0012)
    bild = bpy.data.meshes.new(f'Schirm{i:02d}')
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=(P_B, P_H, 1), verts=bm.verts)
    bm.to_mesh(bild)
    bm.free()
    # UV 0..1 über die Fläche
    bild.uv_layers.new(name='UVMap')
    uv = bild.uv_layers.active.data
    for poly in bild.polygons:
        for li in poly.loop_indices:
            v = bild.vertices[bild.loops[li].vertex_index].co
            uv[li].uv = (v.x / P_B + 0.5, v.y / P_H + 0.5)
    schirm_o = bpy.data.objects.new(f'Schirm{i:02d}', bild)
    S.collection.objects.link(schirm_o)
    schirm_o.data.materials.append(schirm(f'Clip{i:02d}', i % 6, (i * 37) % WAND_N))
    schirm_o.parent = rahmen
    schirm_o.location = (0, 0, 0.0036)
    rahmen.parent = rig
    platten.append(rahmen)

# Choreografie der Platten
for i, p in enumerate(platten):
    jitter = random.randint(-7, 7)
    if i < 10:
        # Vorboten: schweben waehrend der Ankunft weit hinten im Raum, leicht
        # unscharf - der Raum lebt schon, bevor etwas passiert.
        fern = Vector((random.uniform(-2.4, 2.4), t_mitte_y + random.uniform(0.2, 1.6), random.uniform(-4.5, -2.5)))
        key(p, 'location', 1, fern)
        key(p, 'location', T_SCHLAG, fern + Vector((random.uniform(-.25, .25), random.uniform(.05, .3), 0)))
        key(p, 'scale', 1, (0.9,) * 3)
        key(p, 'scale', T_SCHLAG + 4 + jitter, (0.9,) * 3)
        key(p, 'rotation_euler', 1, (0, random.uniform(-.6, .6), random.uniform(-.1, .1)))
    else:
        # im Innern der Klappe, unsichtbar klein
        start = Vector((random.uniform(-t_w * .4, t_w * .4), t_mitte_y + random.uniform(-t_h * .4, t_h * .4), -0.01))
        key(p, 'location', 1, start)
        key(p, 'scale', 1, (0.001,) * 3)
        key(p, 'rotation_euler', 1, (0, 0, random.uniform(-.3, .3)))
        key(p, 'location', T_SCHLAG + 4 + jitter, start)
        key(p, 'scale', T_SCHLAG + 4 + jitter, (0.001,) * 3)
    # Explosion: eine geschwungene Wand aus Clips zwischen Rueckplatte und Tafel.
    # Exploded view heisst Ordnung - die Zufallswolke kommt erst im Schwarm.
    sp, re = i % 24, i // 24
    bogen = math.sin(math.pi * sp / 23)
    explo = Vector(((sp - 11.5) * 0.165 + random.uniform(-.012, .012),
                    t_mitte_y + (1 - re) * 0.30 + random.uniform(-.015, .015),
                    0.22 + 0.42 * bogen + re * 0.07))
    key(p, 'location', T_EXPLO + jitter, explo)
    key(p, 'scale', T_EXPLO + jitter, (0.82,) * 3)
    key(p, 'rotation_euler', T_EXPLO + jitter, (0, -(sp - 11.5) * 0.045, 0))
    # Schwarm: weit in die Tiefe, einige dicht vor der Kamera
    schwarm = Vector((random.uniform(-1.7, 1.7), t_mitte_y + random.uniform(-0.8, 1.1), random.uniform(-1.4, 2.6)))
    key(p, 'location', T_SCHWARM + jitter, schwarm)
    key(p, 'rotation_euler', T_SCHWARM + jitter, (random.uniform(-.4, .4), random.uniform(-.9, .9), random.uniform(-.3, .3)))
    # Zusammensetzen: auf das Z zu, dann im Z verschwinden
    ziel = Z_ZIELE[i % len(Z_ZIELE)]
    key(p, 'location', T_ZUSAMMEN - 10 + jitter // 2, ziel + Vector((0, 0, 0.06)))
    key(p, 'rotation_euler', T_ZUSAMMEN - 10 + jitter // 2, (0, 0, 0))
    key(p, 'scale', T_ZUSAMMEN - 12 + jitter // 2, (0.75,) * 3)
    key(p, 'location', T_ZUSAMMEN + 6, ziel)
    key(p, 'scale', T_ZUSAMMEN + 6, (0.001,) * 3)
    kurven(p)

# ───────────────────────────── Klappe: Schlag und Explosion ────────────
# Arm: offen, spannt, schlägt zu, federt
for b, w in ((1, 0.50), (T_SCHLAG - 12, 0.58), (T_SCHLAG - 5, 0.98), (T_SCHLAG, 0.0), (T_SCHLAG + 2, 0.05), (T_SCHLAG + 6, 0.0)):
    key(scharnier, 'rotation_euler', b, (0, 0, w))
kurven(scharnier)
for fc in scharnier.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        if abs(kp.co.x - (T_SCHLAG - 5)) < .5:
            kp.interpolation, kp.easing = 'EXPO', 'EASE_IN'

# Schichten fahren auseinander — entlang der Marken-Diagonale (6,3°) und in die Tiefe
RI = Vector((math.cos(math.radians(6.3)), math.sin(math.radians(6.3)), 0))
for obj, ruhe, tiefe, laengs in ((rueck, rueck.location.copy(), -0.55, -0.25),
                                 (tafel, tafel.location.copy(), 1.05, 0.10),
                                 (balken, balken.location.copy(), 1.45, 0.30),
                                 (scharnier, scharnier.location.copy(), 1.85, 0.55)):
    key(obj, 'location', T_SCHLAG + 6, ruhe)
    key(obj, 'location', T_EXPLO, ruhe + RI * laengs + Vector((0, 0, tiefe)))
    key(obj, 'location', T_SCHWARM - 20, ruhe + RI * laengs * 1.6 + Vector((0, 0, tiefe * 1.5)))
    # beim Zusammensetzen aus dem Bild
    key(obj, 'location', T_ZUSAMMEN - 30, ruhe + RI * laengs * 3.5 + Vector((0, -1.2, tiefe * 2.5)))
    kurven(obj)
for obj in (rueck, tafel, balken, scharnier):
    key(obj, 'scale', T_ZUSAMMEN - 40, (1, 1, 1))
    key(obj, 'scale', T_ZUSAMMEN - 22, (0.001,) * 3)
    kurven(obj)

# ───────────────────────────── Licht ───────────────────────────────────
def lampe(name, art, ort, ziel, energie, groesse=1.0, farbe=(1, 1, 1)):
    ld = bpy.data.lights.new(name, art)
    ld.energy = energie
    ld.color = farbe
    if art == 'AREA':
        ld.size = groesse
    o = bpy.data.objects.new(name, ld)
    S.collection.objects.link(o)
    o.location = ort
    c = o.constraints.new('TRACK_TO')
    c.target = ziel
    c.track_axis, c.up_axis = 'TRACK_NEGATIVE_Z', 'UP_Y'
    return o


ziel = bpy.data.objects.new('Ziel', None)
S.collection.objects.link(ziel)


def softbox(name, ort, groesse, staerke, farbe=(1, 1, 1)):
    """Große Leuchtfläche, für die Kamera unsichtbar: sie existiert nur in
    den Spiegelungen. Ohne solche Flächen spiegelt Chrom in einem dunklen
    Studio nur dunkle Wand und sieht aus wie Graphit."""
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

RIG_Z = rig.location.z
welt_mitte = Vector((0, 0, RIG_Z + t_mitte_y))
hauptlicht = lampe('Fuehrung', 'AREA', (-2.4, -2.2, 2.6), ziel, 320, 1.6, (1.0, 0.97, 0.93))
# Spiegel-Softboxen: breite Decke oben vorn (der helle Streifen im Chrom), schmale Kante seitlich
softbox('Decke', (0.0, -2.6, 3.4), (4.0, 1.4), 5.0, (1.0, 0.98, 0.95))
softbox('Seite', (3.2, -1.0, 1.4), (0.5, 2.6), 3.0, (0.88, 0.93, 1.0))
softbox('Fuellung', (-3.0, -2.4, 1.0), (1.8, 1.8), 2.0)
softbox('Front', (0.6, -4.2, 2.6), (3.2, 1.2), 1.5, (1.0, 0.99, 0.97))
kante = lampe('Kante', 'AREA', (2.6, 1.4, 1.9), ziel, 160, 0.6, (0.86, 0.92, 1.0))
blitz = lampe('Blitz', 'AREA', (-1.6, -2.0, 3.2), ziel, 0, 2.5)
for b, w in ((T_SCHLAG - 1, 0), (T_SCHLAG, 220), (T_SCHLAG + 2, 0)):
    blitz.data.energy = w
    blitz.data.keyframe_insert(data_path='energy', frame=b)

# ───────────────────────────── Staub im Licht ─────────────────────────
# Zwei Wolken winziger Kugeln, eine nah, eine fern. Mit Tiefenschaerfe werden
# die nahen zu Lichtkreisen - das ist der "teure" Blick durch eine echte Linse.
def staub(name, n, box, radius, staerke):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for _ in range(n):
        r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius * random.uniform(.6, 1.4))
        ort = Vector((random.uniform(*box[0]), random.uniform(*box[1]), random.uniform(*box[2])))
        bmesh.ops.translate(bm, vec=ort, verts=r['verts'])
    bm.to_mesh(me)
    bm.free()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n_ = m.node_tree.nodes
    for x in list(n_):
        n_.remove(x)
    em = n_.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = staerke
    em.inputs['Color'].default_value = (1.0, 0.96, 0.9, 1)
    out = n_.new('ShaderNodeOutputMaterial')
    m.node_tree.links.new(em.outputs['Emission'], out.inputs['Surface'])
    o = bpy.data.objects.new(name, me)
    S.collection.objects.link(o)
    o.data.materials.append(m)
    o.visible_shadow = False
    # langsames Treiben ueber die ganze Sequenz
    key(o, 'location', 1, (0, 0, 0))
    key(o, 'location', BILDER, (random.uniform(-.12, .12), random.uniform(-.1, .1), random.uniform(-.06, -.02)))
    key(o, 'rotation_euler', 1, (0, 0, 0))
    key(o, 'rotation_euler', BILDER, (0, 0, random.uniform(-.04, .04)))
    kurven(o, 'LINEAR')
    return o


# Leise: Staub ist fast unsichtbar, bis er ins Licht kommt. Zu hell wird er Schnee.
staub('StaubNah', 90, ((-2.2, 2.2), (-3.4, -0.6), (0.05, 2.4)), 0.0014, 0.9)
staub('StaubFern', 140, ((-3.5, 3.5), (-0.6, 2.5), (0.1, 3.0)), 0.0018, 0.55)

# ───────────────────────────── Kamera ──────────────────────────────────
cam_d = bpy.data.cameras.new('Kamera')
cam_d.lens = float(ARGS.get('brennweite', 40 if not HOCH else 35))   # weiter = kuerzer; Klappe muss immer ganz im Bild sein
cam_d.sensor_fit = 'HORIZONTAL' if not HOCH else 'VERTICAL'
cam_d.dof.use_dof = True
cam_d.dof.focus_object = ziel
cam_d.dof.aperture_fstop = float(ARGS.get('blende', 2.2))
cam = bpy.data.objects.new('Kamera', cam_d)
S.collection.objects.link(cam)
S.camera = cam
c = cam.constraints.new('TRACK_TO')
c.target = ziel
c.track_axis, c.up_axis = 'TRACK_NEGATIVE_Z', 'UP_Y'

W = float(ARGS.get('abstand', 0.72 if not HOCH else 1.18))       # Kameraabstand; Hochformat weiter weg
zm = welt_mitte
fahrt = (
    (1,            (-2.8, -2.9, zm.z + 0.60), zm + Vector((0, 0, 0.05))),
    (T_SCHLAG - 10, (0.75, -3.3, zm.z + 0.28), zm),
    (T_SCHLAG + 2,  (-0.45, -2.35, zm.z + 0.22), zm),
    (T_EXPLO,       (2.6, -4.6, zm.z + 0.9), zm + Vector((0.1, -0.5, 0.05))),
    (T_SCHWARM,     (0.55, -1.5, zm.z + 0.15), zm + Vector((0.0, 0.9, 0.05))),
    (T_ZUSAMMEN,    (0.0, -4.1, 0.75), Vector((0, -0.3, Z_HOCH / 2 + 0.02))),
    (T_STAND,       (0.0, -3.9, 0.72), Vector((0, -0.3, Z_HOCH / 2 + 0.02))),
)
for b, ort, bl in fahrt:
    ort = Vector(ort)
    bl = Vector(bl)
    ort.y *= W if b < T_ZUSAMMEN else 1.0     # Schluss: das Z braucht Luft
    bl.z += float(ARGS.get('blickhoch', 0))   # Blickpunkt anheben, damit der Klappenarm oben Platz hat
    if HOCH:
        # Hochformat zeigt mehr Decke: Kamera tiefer, Blick leicht nach unten,
        # sonst steht die Studiolampe ausgebrannt im oberen Bilddrittel.
        ort.z -= 0.1
        bl.z -= 0.42
        if b >= T_ZUSAMMEN:
            ort.y -= 1.1                       # das Z braucht im Hochformat mehr Abstand
    key(cam, 'location', b, ort)
    key(ziel, 'location', b, bl)
kurven(cam)
kurven(ziel)
# Ruck beim Schlag: die Kamera zuckt zwei Bilder lang, dann steht sie wieder
S.frame_set(T_SCHLAG + 2)
ruhe = cam.location.copy()
for b, dx, dz in ((T_SCHLAG, 0, 0), (T_SCHLAG + 1, .018, -.012), (T_SCHLAG + 2, -.010, .008), (T_SCHLAG + 4, 0, 0)):
    S.frame_set(b)
    key(cam, 'location', b, cam.location + Vector((dx, 0, dz)))

# ───────────────────────────── Rendern ─────────────────────────────────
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
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AUS, 'klappe.blend'))
