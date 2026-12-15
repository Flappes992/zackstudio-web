# „Das Zusammentreffen“ — Vorspann für zackstudio.eu. Blender 4.2, Cycles, durchsichtiger Film.
#
# Die Aussage wird gespielt, nicht nur gesetzt: Links steht QUANTITÄT als Wort aus hunderten kleinen
# Clip-Bildern (echte Shortform-Frames, lebendig), rechts QUALITÄT als ein schweres Chromwort. Beim
# Scrollen rücken beide aufeinander zu, der Schwarm verdichtet und verkleinert sich; wo sie sich treffen,
# rasten die Clips von der Mitte nach außen zu massivem Chrom ein, „und“ springt dazwischen, darunter fährt
# „treffen bei Shortform erstmals zusammen.“ ein. Im Browser schlägt genau dort die Klappe. Kamera steht.
#
# Bild 1–40   Anflug (zeitgesteuert beim Laden): Clips strömen zur Formation, QUALITÄT gleitet herein.
# Bild 41–150 Annäherung (scrollgesteuert). 150–168 Zusammentreffen und Verschmelzen. 168–188 zweite Zeile.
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

T_ANFLUG, T_TREFF, T_FUSION, BILDER, FPS = 40, 150, 168, 188, 30
D = 6.0                                                        # Abstand Kamera–Schriftebene
BRENNWEITE = float(ARGS.get('brennweite', 35 if not HOCH else 28))
ZELLE = float(ARGS.get('zelle', 0.034))                        # Höhe eines Clip-Bildchens in der Formation (Metern): dicht genug, dass das Wort steht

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

# Clips: Einzelbilder aus wand.mp4 (3×2 Zellen, sechs echte Referenzclips), wie in der Klappenszene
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
    em.inputs['Strength'].default_value = 2.2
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
# Blitz im Moment des Zusammentreffens: nur in Spiegelungen und als Licht, nicht im Bild
blitz, blitz_em = softbox('Blitz', (0, D - 1.2, 0.3), (1.2, 1.2), 0.0, (1.0, 0.99, 0.97))
for b, w in ((T_TREFF, 0.0), (T_TREFF + 3, 14.0), (T_TREFF + 9, 0.0)):
    blitz_em.inputs['Strength'].default_value = w
    blitz_em.inputs['Strength'].keyframe_insert(data_path='default_value', frame=b)

# ───────────────────────────── Schrift: Maße ──────────────────────────
font = bpy.data.fonts.load(FONT)
AUFRECHT = Quaternion((1, 0, 0), math.radians(90))


def wort(text, em, name=None, mat=CHROM):
    cu = bpy.data.curves.new(name or text, 'FONT')
    cu.body = text
    cu.font = font
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.size = em
    cu.resolution_u = 14
    cu.fill_mode = 'BOTH'
    cu.extrude = 0.055 * em
    cu.bevel_depth = 0.0045 * em
    cu.bevel_resolution = 4
    cu.materials.append(mat)
    o = bpy.data.objects.new(name or text, cu)
    S.collection.objects.link(o)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = AUFRECHT
    o['alpha'] = 1.0
    return o


def breite(o):
    bpy.context.view_layer.update()
    return o.dimensions.x


# Geviert aus der breitesten Endzeile
probe = wort('Quantität und Qualität' if not HOCH else 'und Qualität', 1.0, 'Probe')
EM = SICHT_B * float(ARGS.get('fuellung', 0.84 if not HOCH else 0.86)) / breite(probe)
bpy.data.objects.remove(probe)
EM2 = EM * (0.46 if not HOCH else 0.58)
LUECKE = 0.32 * EM

# Chromwörter der ersten Zeile
q1 = wort('Quantität', EM, 'Quantitaet')       # Chrom-Zwilling der Formation, erscheint beim Verschmelzen
und = wort('und', EM)
q2 = wort('Qualität', EM, 'Qualitaet')
w1, wu, w2 = breite(q1), breite(und), breite(q2)

if not HOCH:
    Z1, Z2 = 0.22, -0.56
    gesamt = w1 + LUECKE + wu + LUECKE + w2
    X1 = -gesamt / 2 + w1 / 2
    XU = X1 + w1 / 2 + LUECKE + wu / 2
    X2 = gesamt / 2 - w2 / 2
    zeile2 = [wort('treffen bei Shortform erstmals zusammen.', EM2, 'Zeile2')]
    ende2 = [(0.0, Z2)]
    if breite(zeile2[0]) > 0.92 * SICHT_B:
        zeile2[0].data.size = EM2 * 0.92 * SICHT_B / breite(zeile2[0])
    HALT_Q1, HALT_Q2 = Vector((-1.55, D, Z1 + 0.02)), Vector((1.95, D, Z1))   # Formation bleibt ganz im Bild
    SCHWARM_SKALA = 1.25
else:
    Z1, Z1B = 1.0, 0.3
    X1 = 0.0
    g = wu + LUECKE + w2
    XU, X2 = -g / 2 + wu / 2, g / 2 - w2 / 2
    zeile2 = [wort('treffen bei Shortform', EM2, 'Zeile2a'), wort('erstmals zusammen.', EM2, 'Zeile2b')]
    ende2 = [(0.0, -0.48), (0.0, -0.48 - 0.72 * EM2 * 1.9)]
    HALT_Q1, HALT_Q2 = Vector((0, D, 1.7)), Vector((0, D, -1.3))
    SCHWARM_SKALA = 1.18

# ───────────────────────────── Die Formation: QUANTITÄT aus Clips ─────
def glyph_punkte(text, em, zelle):
    """Rasterpunkte innerhalb der Buchstabenflächen (Objektraum, XY-Ebene)."""
    cu = bpy.data.curves.new('Maske', 'FONT')
    cu.body, cu.font, cu.size = text, font, em
    cu.align_x = cu.align_y = 'CENTER'
    cu.fill_mode = 'FRONT'
    cu.offset = zelle * 0.42                        # Striche fetter: auch die Haarlinien der Didone tragen dann Clips
    o = bpy.data.objects.new('Maske', cu)
    S.collection.objects.link(o)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = o.evaluated_get(dg).to_mesh()
    verts = [v.co.copy() for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    bvh = BVHTree.FromPolygons(verts, polys)
    xs = [v.x for v in verts]
    ys = [v.y for v in verts]
    pts = []
    dx, dy = zelle * 0.64, zelle * 1.08            # Hochkant-Clips (9:16) dicht an dicht
    reihe = 0
    y = min(ys) + dy / 2
    while y < max(ys):
        x = min(xs) + dx / 2 + (dx / 2 if reihe % 2 else 0)
        while x < max(xs):
            tr = bvh.find_nearest(Vector((x, y, 0)), zelle)
            if tr[0] is not None and (tr[0] - Vector((x, y, 0))).length < 1e-5:
                pts.append((x, y))
            x += dx
        y += dy
        reihe += 1
    o.evaluated_get(dg).to_mesh_clear()
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(cu)
    return pts


punkte = glyph_punkte('Quantität', EM, ZELLE / SCHWARM_SKALA)
print('Clips in der Formation:', len(punkte), '| Geviert', round(EM, 3), flush=True)

# sechs Clip-Netze (je eine Zelle der Kachel), jedes Bildchen 9:16
clip_meshes = []
bx, by = ZELLE * 9 / 16 / SCHWARM_SKALA, ZELLE / SCHWARM_SKALA
for v in range(6):
    me = bpy.data.meshes.new(f'ClipNetz{v}')
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=(bx, by, 1), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    me.uv_layers.new(name='UVMap')
    uv = me.uv_layers.active.data
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (co.x / bx + 0.5, co.y / by + 0.5)
    me.materials.append(schirm(f'Clip{v}', v, v * 37))
    clip_meshes.append(me)

schwarm = bpy.data.objects.new('Schwarm', None)          # Träger der Formation: Lage und Größe
S.collection.objects.link(schwarm)
clips = []
halbbreite = max(abs(x) for x, _ in punkte) or 1
halbhoehe = max(abs(y) for _, y in punkte) or 1
for i, (x, y) in enumerate(punkte):
    o = bpy.data.objects.new(f'C{i:04d}', clip_meshes[i % 6])
    S.collection.objects.link(o)
    o.parent = schwarm
    o.rotation_mode = 'QUATERNION'
    ziel_ort = Vector((x, 0, y))
    # Anflug: aus einer lockeren Wolke seitlich und in der Tiefe
    if not HOCH:
        start = ziel_ort + Vector((random.uniform(-2.6, 0.4), random.uniform(1.5, 7.0), random.uniform(-1.4, 1.4)))
    else:
        start = ziel_ort + Vector((random.uniform(-1.0, 1.0), random.uniform(1.5, 7.0), random.uniform(0.4, 3.0)))
    achse = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))).normalized()
    an = T_ANFLUG - random.randint(0, 10)
    key(o, 'location', 1, start)
    key(o, 'location', an, ziel_ort)
    key(o, 'rotation_quaternion', 1, Quaternion(achse, math.radians(random.uniform(-120, 120))) @ AUFRECHT)
    key(o, 'rotation_quaternion', an, AUFRECHT)
    # Atmen in der Formation: kleine, langsame Versätze
    for b in (T_ANFLUG + 25, T_ANFLUG + 60, T_ANFLUG + 95):
        key(o, 'location', b, ziel_ort + Vector((random.uniform(-.012, .012), random.uniform(-.02, .02), random.uniform(-.012, .012))))
    key(o, 'location', T_TREFF - 4, ziel_ort)
    # Verschmelzen: von der Berührungsstelle nach außen, Clips schrumpfen ins Chrom
    naehe = (1 - x / halbbreite) / 2 if not HOCH else (1 + y / halbhoehe) / 2
    verz = int(klemm(naehe) * 10)
    key(o, 'scale', T_TREFF + 1 + verz, (1, 1, 1))
    key(o, 'scale', T_TREFF + 7 + verz, (0.001, 0.001, 0.001))
    clips.append(o)

# Formation und Chromwörter: Halt, Annäherung, Zusammentreffen
sk = SCHWARM_SKALA
key(schwarm, 'location', 1, HALT_Q1)
key(schwarm, 'scale', 1, (sk, sk, sk))
key(schwarm, 'location', T_ANFLUG, HALT_Q1)
key(schwarm, 'scale', T_ANFLUG, (sk, sk, sk))
key(schwarm, 'location', T_TREFF, Vector((X1, D, Z1)))
key(schwarm, 'scale', T_TREFF, (1, 1, 1))

q1.location = Vector((X1, D, Z1))
alpha_key(q1, 1, 0.0)
alpha_key(q1, T_TREFF + 1, 0.0)
alpha_key(q1, T_TREFF + 12, 1.0)

q2.location = HALT_Q2 + (Vector((2.8, 0, 0)) if not HOCH else Vector((0, 0, -1.6)))
alpha_key(q2, 1, 0.0)
key(q2, 'location', 1, q2.location.copy())
alpha_key(q2, T_ANFLUG - 6, 1.0)
key(q2, 'location', T_ANFLUG, HALT_Q2)
key(q2, 'location', T_TREFF, Vector((X2, D, Z1 if not HOCH else Z1B)))

und.location = Vector((XU, D, Z1 if not HOCH else Z1B))
key(und, 'scale', T_TREFF - 1, (0.001,) * 3)
key(und, 'scale', T_TREFF + 7, (1.0,) * 3)
alpha_key(und, T_TREFF - 1, 0.0)
alpha_key(und, T_TREFF + 4, 1.0)

for o, (ex, ez) in zip(zeile2, ende2):
    o.location = Vector((ex, D, ez - 0.45))
    key(o, 'location', T_FUSION, o.location.copy())
    key(o, 'location', T_FUSION + 16, Vector((ex, D, ez)))
    alpha_key(o, 1, 0.0)
    alpha_key(o, T_FUSION, 0.0)
    alpha_key(o, T_FUSION + 14, 1.0)

# Klemmen: Scrubben braucht ruhige, eindeutige Zwischenbilder (keine Überschwinger)
for o in [schwarm, q1, q2, und] + zeile2:
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation, kp.easing = 'BEZIER', 'EASE_IN_OUT'
                kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'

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
