# „Der Titel“ — Vorspann für zackstudio.eu. Blender 4.2, Cycles, durchsichtiger Film.
#
# Der Leitsatz steht fest im Raum: Takt für Takt in die Tiefe gestaffelt, entlang einer sanften
# S-Kurve, abwechselnd etwas höher und tiefer. Die Kamera fliegt hindurch: vor jedem Takt ein
# Lesepunkt (das Wort steht groß, mittig, scharf), dann zieht sie darüber oder darunter hinweg
# zum nächsten. Nichts taumelt, nichts blendet aus, nur Kamerafahrt und Schärfe.
#
# Bild 1–40  Anflug (im Browser zeitgesteuert): die Kamera gleitet an den ersten Lesepunkt.
# Bild 41–188 Durchflug (im Browser scrollgesteuert): alle 24 Bilder ein Takt, sechs Takte;
#            im Takt verweilt die Kamera erst am Lesepunkt und zieht dann zügig weiter (x³).
#
# Standbilder zum Abstimmen (lokal, klein):
#   blender -b -P render/titel.py -- aus=render/aus/titel breite=480 samples=6 bilder=1,20,40,50,58,70
# Teil einer Sequenz (Cloud, groß):
#   blender -b -P render/titel.py -- aus=aus breite=2560 samples=64 von=1 bis=13 [hoch=1]
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Euler, Quaternion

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

# Takte: jedes Wort ein eigener Körper, kurze Wörter teilen sich einen Takt
TAKTE = [['Quantität'], ['und', 'Qualität'], ['treffen'], ['bei', 'Shortform'], ['erstmals'], ['zusammen.']]
T_ANFLUG, JE_TAKT = 40, 24
BILDER, FPS = T_ANFLUG + JE_TAKT * len(TAKTE) + 4, 30          # 188
D_HALT = 6.0                                                   # Leseabstand Kamera–Wort
TAKT_ABSTAND = 11.0                                            # Tiefe zwischen zwei Takten
PASS_HOEHE = 1.9 if not HOCH else 2.2                          # so weit über/unter dem Wort zieht die Kamera vorbei (weit genug für einen ruhigen Überflug)
BRENNWEITE = float(ARGS.get('brennweite', 35 if not HOCH else 28))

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


def klemm(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def glatt(t):
    t = klemm(t)
    return t * t * (3 - 2 * t)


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

# ───────────────────────────── Material: Chrom mit Ausblendung je Wort ─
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
# Objekteigenschaft „alpha“ (je Wort animiert) blendet das Wort kurz vor der Kamera aus,
# sonst saeße die Kamera zwei Bilder lang im Inneren der Buchstaben.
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
ziel.location = (0, D_HALT, 0)

cam_d = bpy.data.cameras.new('Kamera')
cam_d.lens = BRENNWEITE
cam_d.sensor_fit = 'HORIZONTAL' if not HOCH else 'VERTICAL'
cam_d.clip_start = 0.05
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = float(ARGS.get('blende', 2.8))
cam = bpy.data.objects.new('Kamera', cam_d)
S.collection.objects.link(cam)
S.camera = cam
cam.location = (0, 0, 0)
blick = bpy.data.objects.new('Blick', None)                     # animiertes Blickziel
S.collection.objects.link(blick)
c = cam.constraints.new('TRACK_TO')
c.target = blick
c.track_axis, c.up_axis = 'TRACK_NEGATIVE_Z', 'UP_Y'
# Lichter haengen an der Kamera (Welt-Versatz mit Blick +Y -> Kamera-lokal mit Blick -Z): die Lichtstimmung fliegt mit
ziel.parent = cam
ziel.location = (0, 0, -D_HALT)
def an_kamera(o, ort):
    o.parent = cam
    o.location = Vector((ort.x, ort.z, -ort.y))

# Sichtbare Breite am Haltepunkt: daraus die Schriftgröße
if HOCH:
    sicht_hoehe = 2 * D_HALT * (cam_d.sensor_height / 2) / BRENNWEITE
    sicht_breite = sicht_hoehe * 9 / 16
else:
    sicht_breite = 2 * D_HALT * (cam_d.sensor_width / 2) / BRENNWEITE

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


K = 2.2                                  # Klappenaufbau mal 2,2: die Wörter sind viel größer als die Klappe
Z = Vector((0, D_HALT, 0))
def rel(x, y, z): return Z + Vector((x * K, y * K, z * K))
an_kamera(lampe('Fuehrung', rel(-2.4, -2.2, 2.6), 320 * K * K, 1.6 * K, (1.0, 0.97, 0.93)), rel(-2.4, -2.2, 2.6))
an_kamera(softbox('Decke', rel(0.0, -2.6, 3.4), (4.0 * K, 1.4 * K), 5.0, (1.0, 0.98, 0.95)), rel(0.0, -2.6, 3.4))
an_kamera(softbox('Seite', rel(3.2, -1.0, 1.4), (0.5 * K, 2.6 * K), 3.0, (0.88, 0.93, 1.0)), rel(3.2, -1.0, 1.4))
an_kamera(softbox('Fuellung', rel(-3.0, -2.4, 1.0), (1.8 * K, 1.8 * K), 2.0), rel(-3.0, -2.4, 1.0))
an_kamera(softbox('Front', rel(0.6, -4.2, 2.6), (3.2 * K, 1.2 * K), 1.5, (1.0, 0.99, 0.97)), rel(0.6, -4.2, 2.6))
an_kamera(lampe('Kante', rel(2.6, 1.4, 1.9), 160 * K * K, 0.6 * K, (0.86, 0.92, 1.0)), rel(2.6, 1.4, 1.9))
# Horizont: große helle Fläche hinter der Kamera, Oberkante knapp über der Achse. Die flachen
# Vorderseiten der Buchstaben spiegeln sie als harte Kante quer durch die Schrift: unten hell,
# oben der dunkle Studiohimmel. Ohne diese Kante ist Chromschrift nur graues Blech.
hz = softbox('Horizont', (0, -6.0, float(ARGS.get('horizont', 0.35)) - 2.5), (16.0, 5.0), float(ARGS.get('horizontlicht', 2.2)), (1.0, 0.99, 0.97))
hz.constraints.clear()
an_kamera(hz, Vector((0, -6.0, float(ARGS.get('horizont', 0.35)) - 2.5)))
hz.rotation_euler = (0, 0, 0)                       # in der Kameraebene, leuchtet nach vorn in die Szene

# ───────────────────────────── Die Wörter ─────────────────────────────
font = bpy.data.fonts.load(FONT)
AUFRECHT = Quaternion((1, 0, 0), math.radians(90))   # Schrift steht, Vorderseite zur Kamera (−Y)
woerter = []                                           # dicts: obj, takt, wort, lx, lz, richtung, weite, taumel
for takt, liste in enumerate(TAKTE):
    for wort in liste:
        cu = bpy.data.curves.new(wort, 'FONT')
        cu.body = wort
        cu.font = font
        cu.align_x = 'CENTER'
        cu.align_y = 'CENTER'
        cu.size = 1.0
        cu.resolution_u = 14
        cu.fill_mode = 'BOTH'
        cu.materials.append(CHROM)
        o = bpy.data.objects.new(wort, cu)
        S.collection.objects.link(o)
        o.rotation_mode = 'QUATERNION'
        o['alpha'] = 1.0
        phi = random.uniform(0, 2 * math.pi)                           # aus welcher Richtung das Wort kommt
        achse = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))).normalized()
        woerter.append(dict(obj=o, takt=takt, wort=wort, richtung=(math.cos(phi), math.sin(phi)),
                            weite=random.uniform(0.75, 1.35),          # wie weit draußen seine Bahn liegt
                            taumel=(achse, math.radians(random.uniform(45, 110)) * random.choice((-1, 1)))))

bpy.context.view_layer.update()
LUECKE = 0.30
breiten = {w['wort']: w['obj'].dimensions.x for w in woerter}
if HOCH:
    # Hochformat: Wörter eines Takts stehen übereinander, das breiteste Wort füllt die schmale Sicht
    groesster = max(breiten.values())
    EM = sicht_breite * float(ARGS.get('fuellung', 0.80)) / groesster
else:
    # Querformat: Wörter eines Takts stehen nebeneinander, der breiteste Takt füllt die Sicht
    groesster = max(sum(breiten[w] for w in t) + LUECKE * (len(t) - 1) for t in TAKTE)
    EM = sicht_breite * float(ARGS.get('fuellung', 0.72)) / groesster
for w in woerter:
    cu = w['obj'].data
    cu.size = EM
    cu.extrude = 0.055 * EM                       # Tiefe insgesamt 11 % des Gevierts
    cu.bevel_depth = 0.0045 * EM                  # kleine Fase: die Kante fängt das Licht
    cu.bevel_resolution = 4
bpy.context.view_layer.update()
# Platz im Takt (lx, lz), bezogen auf die Achse
for takt, liste in enumerate(TAKTE):
    ws = [w for w in woerter if w['takt'] == takt]
    if HOCH:
        n = len(ws)
        for i, w in enumerate(ws):
            w['lx'], w['lz'] = 0.0, ((n - 1) / 2 - i) * 1.12 * EM
    else:
        gesamt = sum(w['obj'].dimensions.x for w in ws) + LUECKE * EM * (len(ws) - 1)
        x = -gesamt / 2
        for w in ws:
            b = w['obj'].dimensions.x
            w['lx'], w['lz'] = x + b / 2, 0.0
            x += b + LUECKE * EM
print('Geviert', round(EM, 3), 'Sicht', round(sicht_breite, 2), 'Bilder', BILDER, flush=True)


# ───────────────────────────── Aufstellung: der Satz als Korridor ─────
# Takt k steht bei y = 6 + 11k, seitlich auf einer sanften S-Kurve, abwechselnd etwas höher und tiefer.
# Lesepunkt R_k: 6 m davor; Passpunkt A_k: knapp hinter dem Wort, darüber bzw. darunter, in Richtung des nächsten Takts.
takte = []
for k in range(len(TAKTE)):
    sx = 2.2 * math.sin(0.95 * k) * (0.6 if HOCH else 1.0)
    sz = 1.2 * (1 if k % 2 == 0 else -1)                       # deutlich versetzt: der nächste Takt steht frei neben dem aktuellen
    W = Vector((sx, TAKT_ABSTAND * k + D_HALT, sz))
    R = Vector((sx * 0.35, TAKT_ABSTAND * k, sz))
    naechst_z = -sz                                               # der nächste Takt liegt auf der anderen Seite
    A = Vector((sx, TAKT_ABSTAND * k + D_HALT + 0.8, sz + PASS_HOEHE * (1 if naechst_z > sz else -1)))
    n = (R - W).normalized()
    takte.append(dict(W=W, R=R, A=A, yaw=math.atan2(n.x, -n.y)))
for w in woerter:
    t = takte[w['takt']]
    rot = Quaternion((0, 0, 1), t['yaw'])
    w['obj'].location = t['W'] + rot @ Vector((w['lx'], 0, w['lz']))
    w['obj'].rotation_quaternion = rot @ AUFRECHT

# ───────────────────────────── Kamerafahrt ────────────────────────────
START = Vector((0.5, -30.0, 1.2))
ENDE = takte[-1]['A'] + Vector((0, 10.0, 0))
ENDE.z *= 0.3
P = [START] + [q for t in takte for q in (t['R'], t['A'])] + [ENDE]
# Segmente: 0: START->R0, 1+2k: Rk->Ak, 2+2k: Ak->R(k+1) bzw. ->ENDE


def catmull(j, t):
    p0, p1, p2, p3 = P[max(j - 1, 0)], P[j], P[j + 1], P[min(j + 2, len(P) - 1)]
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def kamera(f):
    """Ort, Blickziel, Schärfeabstand im Bild f."""
    if f <= T_ANFLUG:
        t = (f - 1) / (T_ANFLUG - 1)
        t = 1 - (1 - t) ** 2.2                                    # schnell los, weich ankommen
        pos = catmull(0, t)
        return pos, takte[0]['W'], (pos - takte[0]['W']).length
    s = (f - T_ANFLUG) / JE_TAKT
    k = min(int(s), len(takte) - 1)
    letzter = k == len(takte) - 1
    x = (f - T_ANFLUG - k * JE_TAKT) / (JE_TAKT + 4 if letzter else JE_TAKT)
    w = min(1.0, x) ** 4                                          # lange verweilen am Lesepunkt (gut die Hälfte des Takts), dann zügig weiter
    u = 2 * w
    pos = catmull(1 + 2 * k, u) if u < 1 else catmull(2 + 2 * k, min(1.0, u - 1))
    weiter = takte[k + 1]['W'] if not letzter else takte[k]['W'] + Vector((0, 14, 0))
    b = glatt((w - 0.2) / 0.5)                                    # früh zum nächsten Wort blicken, dann schaut die Kamera beim Überflug nicht steil nach unten
    ziel_blick = takte[k]['W'].lerp(weiter, b)
    schaerfe = (pos - takte[k]['W']).length * (1 - b) + (pos - weiter).length * b
    return pos, ziel_blick, schaerfe


for f in range(1, BILDER + 1):
    pos, zb, sch = kamera(f)
    key(cam, 'location', f, pos)
    key(blick, 'location', f, zb)
    key(cam_d.dof, 'focus_distance', f, max(1.0, sch))
for o in (cam, blick):
    for fc in o.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
for fc in (cam_d.animation_data.action.fcurves if cam_d.animation_data else []):   # Schaerfe haengt an den Kameradaten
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
