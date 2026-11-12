"""Build every 3D asset in Blender (headless) from build/layout.json.

Run:  blender -b --factory-startup --python blender/build_world.py -- [--no-render]

Outputs
  build/world.glb              static world (W_*) + prototypes (P_*) with vertex colours
  preview/world_overview.png   the whole board with props placed (check it before the web build)
  preview/world_closeup.png    the first plant's interior
  preview/assets_sheet.png     every small prototype, labelled
  preview/assets_lines.png     every production-line prototype

Map coordinates (x east, y up, z south) become Blender (x, -z, y), so the glTF export (+Y up)
lands back in map coordinates for three.js. Everything is procedural: boxes, cylinders and
spheres with one colour per face, so the GLB stays small and needs no textures.
"""
import bpy, json, math, os, sys, random
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
LAYOUT = json.load(open(os.path.join(ROOT, 'build', 'layout.json')))
CLIENT = json.load(open(os.path.join(ROOT, 'config', 'client.json')))
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
DO_RENDER = '--no-render' not in ARGV
random.seed(7)

# ----------------------------------------------------------------------------- palette
def hexc(h, a=1.0):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (lin[0], lin[1], lin[2], a)

P = {k: hexc(v) for k, v in {
    'grass': '#A7BC8A', 'grass2': '#9FB582', 'grass3': '#B1C595', 'base': '#8B6F57', 'base_top': '#7A604B',
    'asphalt': '#5A5F67', 'asphalt2': '#676C74', 'yard': '#8C9097', 'parking': '#7C8188', 'concrete': '#D2CEC6',
    'campus': '#C9C5BC', 'mark': '#F3F2EC', 'mark_y': '#E6C24E', 'floor': '#D9D4CA',
    'brand': CLIENT.get('brand', '#1d6b73'), 'brand_l': CLIENT.get('brandLight', '#5fa3ab'), 'brand_d': CLIENT.get('brandDark', '#134a50'),
    'partner': '#B8B1A4', 'partner_d': '#8D867A', 'cust': '#A6AEB8', 'cust_d': '#7C8590',
    'steel': '#9CA8B4', 'steel_d': '#56616C', 'steel_l': '#BAC4CD', 'belt': '#3A3E44', 'rubber': '#26282B',
    'rack_up': '#2F5D8C', 'rack_beam': '#DD7A35', 'wire': '#B7BEC5',
    'wood': '#C39A6B', 'wood_d': '#A67D52', 'kraft': '#C8A27A', 'kraft_d': '#B08A62',
    'white': '#F3F3F0', 'offwhite': '#E9E6DE', 'tote_cage': '#9AA3AB', 'drum': '#3C77B4', 'drum2': '#4E8F5C',
    'bottle': '#DDEBF2', 'bottle_cap': '#2F6FB0', 'film': '#DCE3EA', 'film_core': '#8C96A0', 'sack': '#E8DCC2',
    'close_a': '#E2554C', 'close_b': '#F2B84B', 'label_roll': '#F4F1E8', 'case_band': CLIENT.get('brand', '#1d6b73'),
    'cab': '#F4F4F1', 'trailer': '#F7F7F4', 'glass_d': '#3A4754', 'light_w': '#FFF4C8', 'light_r': '#D23C3C',
    'fork_body': '#E2B23C', 'fork_cw': '#3E3F42', 'fork_mast': '#6B6E73',
    'smock': '#FBFBFA', 'pants': '#3B4556', 'skin1': '#E6BE9C', 'skin2': '#B9805A', 'skin3': '#7F5238',
    'hairnet': '#D7E4F0', 'hivis': '#C6E03A', 'hat': '#F7F7F3', 'shoe': '#2B2B2B',
    'leaf1': '#6E9A5A', 'leaf2': '#5D8A4E', 'leaf3': '#7FA865', 'trunk': '#7A5A3E', 'pine': '#4F7A57',
    'lamp_pole': '#6B7280', 'lamp_head': '#FFF1BF', 'room': '#E6EEF4', 'room_d': '#C3D3DF',
    'text': '#FBFAF4', 'tank': '#D6DCE1', 'roof_frame': '#6F6A62', 'exit': '#7DB35A',
    'prod_a': '#3AA0D8', 'prod_b': '#F2B84B', 'prod_c': '#8BC48A', 'prod_d': '#D96B4F',
}.items()}

def owner_cols(owner):
    return {
        'client': (P['brand'], P['brand_d'], P['brand_l']),
        'partner': (P['partner'], P['partner_d'], P['offwhite']),
        'customer': (P['cust'], P['cust_d'], P['offwhite']),
    }.get(owner, (P['partner'], P['partner_d'], P['offwhite']))

# ----------------------------------------------------------------------------- mesh builder
class MB:
    """Accumulates polygons in map coordinates with one colour per polygon."""
    def __init__(self, name):
        self.name, self.V, self.F, self.C = name, [], [], []

    def _add(self, verts, faces, color, center=None):
        base = len(self.V)
        self.V.extend(verts)
        for f in faces:
            if center is not None:
                pts = [verts[i] for i in f]
                n = newell(pts)
                cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts); cz = sum(p[2] for p in pts) / len(pts)
                if (cx - center[0]) * n[0] + (cy - center[1]) * n[1] + (cz - center[2]) * n[2] < 0:
                    f = list(reversed(f))
            self.F.append([base + i for i in f])
            self.C.append(color)

    def box(self, x0, y0, z0, x1, y1, z1, color, bev=0.0):
        x0, x1 = min(x0, x1), max(x0, x1); y0, y1 = min(y0, y1), max(y0, y1); z0, z1 = min(z0, z1), max(z0, z1)
        c = (0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))
        bev = min(bev, min(x1 - x0, y1 - y0, z1 - z0) * 0.45)
        if bev <= 1e-4:
            V = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
            idx = lambda i, j, k: i * 4 + j * 2 + k
            F = [[idx(0, 0, 0), idx(0, 0, 1), idx(0, 1, 1), idx(0, 1, 0)], [idx(1, 0, 0), idx(1, 1, 0), idx(1, 1, 1), idx(1, 0, 1)],
                 [idx(0, 0, 0), idx(1, 0, 0), idx(1, 0, 1), idx(0, 0, 1)], [idx(0, 1, 0), idx(0, 1, 1), idx(1, 1, 1), idx(1, 1, 0)],
                 [idx(0, 0, 0), idx(0, 1, 0), idx(1, 1, 0), idx(1, 0, 0)], [idx(0, 0, 1), idx(1, 0, 1), idx(1, 1, 1), idx(0, 1, 1)]]
            self._add(V, F, color, c)
            return
        # chamfered box: 3 vertices per corner (one per adjacent face)
        X = {-1: x0, 1: x1}; Y = {-1: y0, 1: y1}; Z = {-1: z0, 1: z1}
        V, key = [], {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    px, py, pz = X[sx], Y[sy], Z[sz]
                    key[(sx, sy, sz, 'x')] = len(V); V.append((px, py - sy * bev, pz - sz * bev))
                    key[(sx, sy, sz, 'y')] = len(V); V.append((px - sx * bev, py, pz - sz * bev))
                    key[(sx, sy, sz, 'z')] = len(V); V.append((px - sx * bev, py - sy * bev, pz))
        F = []
        for sx in (-1, 1):
            F.append([key[(sx, -1, -1, 'x')], key[(sx, 1, -1, 'x')], key[(sx, 1, 1, 'x')], key[(sx, -1, 1, 'x')]])
        for sy in (-1, 1):
            F.append([key[(-1, sy, -1, 'y')], key[(1, sy, -1, 'y')], key[(1, sy, 1, 'y')], key[(-1, sy, 1, 'y')]])
        for sz in (-1, 1):
            F.append([key[(-1, -1, sz, 'z')], key[(1, -1, sz, 'z')], key[(1, 1, sz, 'z')], key[(-1, 1, sz, 'z')]])
        for sy in (-1, 1):
            for sz in (-1, 1):
                F.append([key[(-1, sy, sz, 'y')], key[(1, sy, sz, 'y')], key[(1, sy, sz, 'z')], key[(-1, sy, sz, 'z')]])
        for sx in (-1, 1):
            for sz in (-1, 1):
                F.append([key[(sx, -1, sz, 'x')], key[(sx, 1, sz, 'x')], key[(sx, 1, sz, 'z')], key[(sx, -1, sz, 'z')]])
        for sx in (-1, 1):
            for sy in (-1, 1):
                F.append([key[(sx, sy, -1, 'x')], key[(sx, sy, 1, 'x')], key[(sx, sy, 1, 'y')], key[(sx, sy, -1, 'y')]])
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    F.append([key[(sx, sy, sz, 'x')], key[(sx, sy, sz, 'y')], key[(sx, sy, sz, 'z')]])
        self._add(V, F, color, c)

    def cyl(self, cx, y0, cz, r, h, color, n=12, axis='y', r2=None, caps=True):
        """cylinder (or cone when r2 = 0) from (cx, y0, cz) along +axis by h."""
        r2 = r if r2 is None else r2
        ring0, ring1 = [], []
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            u, v = math.cos(a), math.sin(a)
            if axis == 'y':
                ring0.append((cx + u * r, y0, cz + v * r)); ring1.append((cx + u * r2, y0 + h, cz + v * r2))
            elif axis == 'x':
                ring0.append((cx, y0 + u * r, cz + v * r)); ring1.append((cx + h, y0 + u * r2, cz + v * r2))
            else:
                ring0.append((cx + u * r, y0 + v * r, cz)); ring1.append((cx + u * r2, y0 + v * r2, cz + h))
        V = ring0 + ring1
        F = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        if caps:
            F.append(list(range(n)))
            if r2 > 1e-4:
                F.append(list(range(n, 2 * n)))
        c = (cx, y0 + h / 2, cz) if axis == 'y' else ((cx + h / 2, y0, cz) if axis == 'x' else (cx, y0, cz + h / 2))
        if r2 <= 1e-4:
            apex = (cx, y0 + h, cz) if axis == 'y' else ring1[0]
            V = ring0 + [apex]
            F = [[i, (i + 1) % n, n] for i in range(n)] + [list(range(n))]
        self._add(V, F, color, c)

    def sphere(self, cx, cy, cz, r, color, sub=1, sy=1.0):
        t = (1 + 5 ** 0.5) / 2
        verts = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
                 (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
        faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
                 (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
                 (8, 6, 7), (9, 8, 1)]
        verts = [tuple(c / math.sqrt(sum(q * q for q in v)) for c in v) for v in verts]
        for _ in range(sub):
            cache, nf = {}, []
            def mid(a, b):
                k = (min(a, b), max(a, b))
                if k not in cache:
                    va, vb = verts[a], verts[b]
                    m = [(va[i] + vb[i]) / 2 for i in range(3)]
                    l = math.sqrt(sum(q * q for q in m))
                    verts.append(tuple(q / l for q in m))
                    cache[k] = len(verts) - 1
                return cache[k]
            for a, b, c in faces:
                ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
                nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
            faces = nf
        V = [(cx + v[0] * r, cy + v[1] * r * sy, cz + v[2] * r) for v in verts]
        self._add(V, [list(f) for f in faces], color, (cx, cy, cz))

    def flat(self, x0, z0, x1, z1, y, color):
        x0, x1 = min(x0, x1), max(x0, x1); z0, z1 = min(z0, z1), max(z0, z1)
        self._add([(x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0)], [[0, 1, 2, 3]], color, None)

    def merge_from(self, other, dx=0, dy=0, dz=0, yaw=0.0, s=1.0):
        ca, sa = math.cos(yaw), math.sin(yaw)
        base = len(self.V)
        for (x, y, z) in other.V:
            x, y, z = x * s, y * s, z * s
            self.V.append((x * ca + z * sa + dx, y + dy, -x * sa + z * ca + dz))
        for f, c in zip(other.F, other.C):
            self.F.append([base + i for i in f]); self.C.append(c)

    def build(self, material, collection):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([(x, -z, y) for (x, y, z) in self.V], [], self.F)
        me.update()
        attr = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
        cols = []
        for poly in me.polygons:
            cols.extend(self.C[poly.index] * poly.loop_total)
        attr.data.foreach_set('color', cols)
        me.color_attributes.active_color = attr
        try:
            me.color_attributes.render_color_index = me.color_attributes.active_color_index
        except Exception:
            pass
        me.materials.append(material)
        ob = bpy.data.objects.new(self.name, me)
        collection.objects.link(ob)
        return ob

def newell(pts):
    nx = ny = nz = 0.0
    for i in range(len(pts)):
        x1, y1, z1 = pts[i]; x2, y2, z2 = pts[(i + 1) % len(pts)]
        nx += (y1 - y2) * (z1 + z2); ny += (z1 - z2) * (x1 + x2); nz += (x1 - x2) * (y1 + y2)
    return (nx, ny, nz)

# ----------------------------------------------------------------------------- scene + materials
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
EXPORT = bpy.data.collections.new('EXPORT'); scene.collection.children.link(EXPORT)
PREVIEW = bpy.data.collections.new('PREVIEW'); scene.collection.children.link(PREVIEW)

def vc_material(name='VC', rough=0.78):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    ca = nt.nodes.new('ShaderNodeVertexColor')
    ca.layer_name = 'Col'
    nt.links.new(ca.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    return m

MAT_VC = vc_material()
MAT_GLASS = bpy.data.materials.new('Glass')
MAT_GLASS.use_nodes = True
gb = MAT_GLASS.node_tree.nodes.get('Principled BSDF')
gb.inputs['Base Color'].default_value = hexc('#D7ECF7')
gb.inputs['Alpha'].default_value = 0.16
gb.inputs['Roughness'].default_value = 0.1
try:
    MAT_GLASS.surface_render_method = 'BLENDED'
except Exception:
    pass
MAT_ROOF = MAT_GLASS.copy(); MAT_ROOF.name = 'RoofGlass'
MAT_ROOF.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value = 0.08

# ============================================================================= PROTOTYPES
PROTOS = {}

def proto(name):
    def deco(fn):
        mb = MB('P_' + name)
        fn(mb)
        PROTOS[name] = mb
        return fn
    return deco

def wheel(mb, x, z, r=0.48, w=0.34):
    mb.cyl(x, r, z - w / 2, r, w, P['rubber'], n=12, axis='z')
    mb.cyl(x, r, z + w / 2 - 0.02, r * 0.45, 0.03, P['steel'], n=8, axis='z')

@proto('tractor')
def _(mb):
    # rig origin at its middle; the tractor occupies x in [3.0, 6.2]
    mb.box(3.0, 0.42, -0.55, 6.2, 0.72, 0.55, P['steel_d'], 0.05)
    mb.box(4.3, 0.70, -1.22, 6.25, 3.25, 1.22, P['cab'], 0.22)
    mb.box(6.12, 1.95, -1.05, 6.32, 2.95, 1.05, P['glass_d'], 0.04)
    mb.box(4.6, 2.05, -1.27, 5.9, 2.85, -1.18, P['glass_d'], 0.02)
    mb.box(4.6, 2.05, 1.18, 5.9, 2.85, 1.27, P['glass_d'], 0.02)
    mb.box(5.95, 0.55, -1.25, 6.45, 1.0, 1.25, P['steel_d'], 0.08)
    mb.box(6.3, 1.05, -1.05, 6.36, 1.35, -0.65, P['light_w'], 0.0)
    mb.box(6.3, 1.05, 0.65, 6.36, 1.35, 1.05, P['light_w'], 0.0)
    mb.box(4.25, 3.25, -0.9, 6.0, 3.55, 0.9, P['cab'], 0.12)
    mb.cyl(4.2, 1.0, -1.05, 0.1, 2.9, P['steel'], n=8)
    mb.cyl(4.2, 1.0, 1.05, 0.1, 2.9, P['steel'], n=8)
    mb.box(3.1, 0.75, -0.7, 4.2, 0.85, 0.7, P['rubber'], 0.03)
    for x in (3.55, 5.55):
        for z in (-1.12, 1.12):
            wheel(mb, x, z, 0.5, 0.36)

def trailer_body(mb, reefer=False):
    mb.box(-6.2, 1.0, -1.28, 2.85, 3.95, 1.28, P['trailer'], 0.12)
    mb.box(-6.25, 1.05, -1.2, -6.18, 3.9, 1.2, P['offwhite'], 0.0)
    mb.box(-6.27, 1.1, -0.02, -6.2, 3.85, 0.02, P['steel_d'], 0.0)
    mb.box(-6.0, 1.45, -1.31, 2.6, 1.6, -1.27, P['steel_l'], 0.0)
    mb.box(-6.0, 1.45, 1.27, 2.6, 1.6, 1.31, P['steel_l'], 0.0)
    mb.box(-6.25, 0.85, -1.15, -5.9, 1.0, 1.15, P['steel_d'], 0.0)
    mb.box(-6.29, 1.15, -1.1, -6.25, 1.35, -0.8, P['light_r'], 0.0)
    mb.box(-6.29, 1.15, 0.8, -6.25, 1.35, 1.1, P['light_r'], 0.0)
    for x in (-5.35, -4.3):
        for z in (-1.1, 1.1):
            wheel(mb, x, z, 0.48, 0.36)
    mb.box(-5.9, 0.75, -0.7, -3.8, 1.0, 0.7, P['steel_d'], 0.0)
    mb.box(0.9, 0.25, -0.9, 1.05, 1.0, -0.75, P['steel_d'], 0.0)
    mb.box(0.9, 0.25, 0.75, 1.05, 1.0, 0.9, P['steel_d'], 0.0)
    if reefer:
        mb.box(2.35, 2.1, -1.05, 2.98, 3.75, 1.05, P['steel_l'], 0.12)
        mb.box(2.96, 2.4, -0.8, 3.0, 3.45, 0.8, P['steel_d'], 0.0)

@proto('trailer_dry')
def _(mb):
    trailer_body(mb, False)

@proto('trailer_reefer')
def _(mb):
    trailer_body(mb, True)

def person(mb, top, skin, hat, vest=None, seated=False):
    if not seated:
        mb.box(-0.13, 0.0, -0.2, 0.13, 0.12, -0.03, P['shoe'], 0.03)
        mb.box(-0.13, 0.0, 0.03, 0.13, 0.12, 0.2, P['shoe'], 0.03)
        mb.box(-0.11, 0.1, -0.19, 0.11, 0.82, -0.03, P['pants'], 0.04)
        mb.box(-0.11, 0.1, 0.03, 0.11, 0.82, 0.19, P['pants'], 0.04)
        y = 0.8
    else:
        y = 0.55
        mb.box(-0.1, y - 0.12, -0.2, 0.42, y + 0.06, 0.2, P['pants'], 0.04)
    mb.box(-0.16, y, -0.26, 0.16, y + 0.62, 0.26, top, 0.08)
    if vest:
        mb.box(-0.17, y + 0.18, -0.27, 0.17, y + 0.58, 0.27, vest, 0.05)
    mb.box(-0.09, y + 0.05, -0.37, 0.09, y + 0.58, -0.26, top, 0.04)
    mb.box(-0.09, y + 0.05, 0.26, 0.09, y + 0.58, 0.37, top, 0.04)
    mb.box(-0.06, y + 0.0, -0.36, 0.06, y + 0.08, -0.27, skin, 0.02)
    mb.box(-0.06, y + 0.0, 0.27, 0.06, y + 0.08, 0.36, skin, 0.02)
    mb.sphere(0.0, y + 0.82, 0.0, 0.17, skin, 1)
    mb.sphere(0.0, y + 0.9, 0.0, 0.175, hat, 1, sy=0.62)

@proto('person_plant')
def _(mb):
    person(mb, P['smock'], P['skin1'], P['hairnet'])

@proto('person_plant2')
def _(mb):
    person(mb, P['smock'], P['skin3'], P['hairnet'])

@proto('person_wh')
def _(mb):
    person(mb, P['pants'], P['skin2'], P['hat'], vest=P['hivis'])

@proto('forklift')
def _(mb):
    mb.box(-1.15, 0.28, -0.6, 0.6, 1.05, 0.6, P['fork_body'], 0.12)
    mb.box(-1.25, 0.28, -0.62, -0.75, 1.25, 0.62, P['fork_cw'], 0.12)
    for x in (-0.85, 0.3):
        for z in (-0.6, 0.6):
            mb.cyl(x, 0.28, z - 0.11, 0.28, 0.22, P['rubber'], n=10, axis='z')
    for x, z in ((-0.95, -0.55), (-0.95, 0.55), (0.42, -0.55), (0.42, 0.55)):
        mb.box(x - 0.04, 1.05, z - 0.04, x + 0.04, 2.1, z + 0.04, P['fork_cw'], 0.0)
    mb.box(-1.0, 2.08, -0.6, 0.48, 2.16, 0.6, P['fork_cw'], 0.03)
    mb.box(0.62, 0.12, -0.42, 0.72, 2.35, -0.3, P['fork_mast'], 0.02)
    mb.box(0.62, 0.12, 0.3, 0.72, 2.35, 0.42, P['fork_mast'], 0.02)
    mb.box(0.62, 1.2, -0.42, 0.72, 1.3, 0.42, P['fork_mast'], 0.0)
    mb.box(0.72, 0.1, -0.38, 0.8, 0.85, 0.38, P['fork_mast'], 0.0)
    mb.box(0.8, 0.08, -0.36, 2.0, 0.14, -0.22, P['steel_d'], 0.0)
    mb.box(0.8, 0.08, 0.22, 2.0, 0.14, 0.36, P['steel_d'], 0.0)
    mb.box(-0.55, 1.0, -0.3, -0.25, 1.35, 0.3, P['fork_cw'], 0.05)
    sub = MB('tmp')
    person(sub, P['pants'], P['skin2'], P['hat'], vest=P['hivis'], seated=True)
    mb.merge_from(sub, dx=-0.62, dy=0.55)

def pallet(mb):
    mb.box(-0.6, 0.0, -0.5, 0.6, 0.06, 0.5, P['wood_d'], 0.0)
    for z in (-0.45, 0.0, 0.45):
        mb.box(-0.6, 0.06, z - 0.06, 0.6, 0.11, z + 0.06, P['wood_d'], 0.0)
    mb.box(-0.6, 0.11, -0.5, 0.6, 0.15, 0.5, P['wood'], 0.0)

@proto('pallet')
def _(mb):
    pallet(mb)

# ---- generic loads: one per kind of pallet a client moves (pick by MATERIALS[...].load)
@proto('load_cases')
def _(mb):
    # finished cases: three layers of shipping cases with a brand band
    pallet(mb)
    for y0 in (0.15, 0.47, 0.79):
        for x in (-0.29, 0.29):
            for z in (-0.24, 0.24):
                mb.box(x - 0.27, y0, z - 0.22, x + 0.27, y0 + 0.31, z + 0.22, P['kraft'], 0.03)
        mb.box(-0.57, y0 + 0.12, -0.47, 0.57, y0 + 0.19, 0.47, P['case_band'], 0.0)

@proto('load_totes')
def _(mb):
    # IBC tote: white tank in a cage (liquids, bases, syrups, oils)
    pallet(mb)
    mb.box(-0.55, 0.15, -0.48, 0.55, 1.12, 0.48, P['white'], 0.08)
    for x in (-0.55, 0.0, 0.55):
        mb.box(x - 0.025, 0.15, -0.5, x + 0.025, 1.14, 0.5, P['tote_cage'], 0.0)
    mb.box(-0.57, 1.06, -0.5, 0.57, 1.14, 0.5, P['tote_cage'], 0.0)
    mb.cyl(0.0, 1.12, 0.0, 0.12, 0.08, P['steel_d'], n=8)

@proto('load_drums')
def _(mb):
    pallet(mb)
    for x in (-0.28, 0.28):
        for z in (-0.24, 0.24):
            mb.cyl(x, 0.15, z, 0.24, 0.88, P['drum'], n=12)
            mb.cyl(x, 1.03, z, 0.2, 0.02, P['steel_d'], n=10)

@proto('load_bottles')
def _(mb):
    # empty bottles: a bagged block with the bottle shapes on top
    pallet(mb)
    mb.box(-0.56, 0.15, -0.47, 0.56, 1.05, 0.47, P['bottle'], 0.06)
    for x in (-0.38, -0.13, 0.13, 0.38):
        for z in (-0.3, 0.0, 0.3):
            mb.cyl(x, 1.05, z, 0.09, 0.16, P['bottle'], n=8)
            mb.cyl(x, 1.21, z, 0.05, 0.04, P['bottle_cap'], n=6)

@proto('load_closures')
def _(mb):
    # caps, lids, pumps, closures: small boxes with coloured tops
    pallet(mb)
    for i, y0 in enumerate((0.15, 0.53)):
        for x in (-0.28, 0.28):
            for z in (-0.23, 0.23):
                mb.box(x - 0.27, y0, z - 0.22, x + 0.27, y0 + 0.36, z + 0.22, P['kraft_d'] if (i + (x > 0)) % 2 else P['kraft'], 0.03)
    mb.box(-0.56, 0.9, -0.46, 0.56, 0.96, 0.46, P['close_a'], 0.02)

@proto('load_rolls')
def _(mb):
    # labels, film, pouch or carton stock: rolls standing on end
    pallet(mb)
    for x in (-0.3, 0.3):
        for z in (-0.25, 0.25):
            mb.cyl(x, 0.15, z, 0.23, 0.42, P['label_roll'], n=14)
            mb.cyl(x, 0.57, z, 0.23, 0.42, P['film'], n=14)
            mb.cyl(x, 0.99, z, 0.07, 0.01, P['film_core'], n=8)

@proto('load_corrugate')
def _(mb):
    # flat shipping cases (knocked down)
    pallet(mb)
    for i in range(8):
        y0 = 0.15 + i * 0.1
        mb.box(-0.56, y0, -0.47, 0.56, y0 + 0.09, 0.47, P['kraft'] if i % 2 else P['kraft_d'], 0.01)
    mb.box(-0.57, 0.5, -0.1, 0.57, 0.6, 0.1, P['white'], 0.0)

@proto('load_sacks')
def _(mb):
    pallet(mb)
    for y0 in (0.15, 0.37, 0.59):
        for z in (-0.25, 0.25):
            mb.box(-0.55, y0, z - 0.23, 0.55, y0 + 0.21, z + 0.23, P['sack'], 0.09)

@proto('load_generic')
def _(mb):
    pallet(mb)
    mb.box(-0.56, 0.15, -0.47, 0.56, 1.0, 0.47, P['kraft'], 0.05)

# ------------------------------------------------------------- production lines (origin = line start, +x)
# A line is a recipe of modules along x; conveyors fill whatever length is left. Add recipes for
# a client's own line types (the layout's line 'kind' picks the recipe).
def conveyor(mb, x0, x1, z0=-0.45, z1=0.45, y=0.85):
    if x1 - x0 < 0.2:
        return
    mb.box(x0, y - 0.12, z0, x1, y, z1, P['belt'], 0.0)
    mb.box(x0, y - 0.18, z0 - 0.06, x1, y + 0.05, z0, P['steel'], 0.0)
    mb.box(x0, y - 0.18, z1, x1, y + 0.05, z1 + 0.06, P['steel'], 0.0)
    k = max(2, int((x1 - x0) // 1.6) + 1)
    for i in range(k):
        x = x0 + 0.1 + i * (x1 - x0 - 0.2) / (k - 1)
        mb.box(x - 0.05, 0.08, z0, x + 0.05, y - 0.18, z0 + 0.08, P['steel_d'], 0.0)
        mb.box(x - 0.05, 0.08, z1 - 0.08, x + 0.05, y - 0.18, z1, P['steel_d'], 0.0)

def m_tank(mb, x0, L):          # mix / buffer tank on legs
    cx = x0 + L / 2
    mb.cyl(cx, 0.8, 0.0, min(0.95, L / 2 - 0.1), 1.6, P['steel'], n=14)
    mb.sphere(cx, 2.4, 0.0, min(0.95, L / 2 - 0.1), P['steel'], 1, sy=0.35)
    for dx, dz in ((-0.6, -0.6), (0.6, -0.6), (-0.6, 0.6), (0.6, 0.6)):
        mb.box(cx + dx - 0.06, 0.08, dz - 0.06, cx + dx + 0.06, 0.85, dz + 0.06, P['steel_d'], 0.0)

def m_filler(mb, x0, L):        # rotary filler under a guard
    cx = x0 + L / 2
    mb.box(x0, 0.08, -0.95, x0 + L, 0.9, 0.95, P['steel_l'], 0.1)
    mb.cyl(cx, 0.9, 0.0, 0.8, 0.5, P['steel'], n=16)
    for i in range(10):
        a = 2 * math.pi * i / 10
        mb.cyl(cx + math.cos(a) * 0.62, 1.4, math.sin(a) * 0.62, 0.05, 0.5, P['steel_d'], n=6)
    mb.box(x0 + 0.1, 0.9, -0.95, x0 + L - 0.1, 2.1, -0.9, P['glass_d'], 0.0)
    mb.box(x0, 2.1, -0.95, x0 + L, 2.2, 0.95, P['steel_d'], 0.0)

def m_capper(mb, x0, L):        # capper / can seamer with a hopper
    mb.box(x0, 0.08, -0.7, x0 + L, 1.25, 0.7, P['steel_l'], 0.1)
    mb.cyl(x0 + L / 2, 1.25, -0.25, 0.42, 0.7, P['steel'], n=12, r2=0.55)
    mb.box(x0 + 0.2, 1.25, 0.2, x0 + 0.7, 1.75, 0.6, P['glass_d'], 0.04)

def m_labeler(mb, x0, L):
    mb.box(x0, 0.08, -0.65, x0 + L, 1.15, 0.65, P['steel_l'], 0.1)
    mb.cyl(x0 + L * 0.35, 1.15, -0.4, 0.3, 0.12, P['label_roll'], n=12)
    mb.cyl(x0 + L * 0.65, 1.15, -0.4, 0.3, 0.12, P['label_roll'], n=12)

def m_casepacker(mb, x0, L):    # case erector + packer, pallet build spot at the end
    mb.box(x0, 0.08, -0.85, x0 + L - 1.1, 1.6, 0.85, P['steel'], 0.12)
    mb.box(x0 + 0.3, 1.6, -0.6, x0 + L - 1.4, 1.9, 0.6, P['kraft'], 0.05)
    mb.box(x0 + L - 1.1, 0.08, -0.6, x0 + L, 0.2, 0.6, P['wood'], 0.0)

def m_pouch(mb, x0, L):         # pouch or carton form-fill-seal tower with a roll on top
    mb.box(x0, 0.08, -0.8, x0 + L, 2.4, 0.8, P['steel_l'], 0.12)
    mb.cyl(x0 + L / 2, 2.4, -0.55, 0.45, 1.1, P['label_roll'], n=12, axis='z')
    mb.box(x0 + L - 0.6, 1.0, 0.8, x0 + L - 0.2, 1.6, 0.86, P['glass_d'], 0.0)

def m_kettle(mb, x0, L):        # cook kettle (food)
    m_tank(mb, x0, L)

def m_oven(mb, x0, L, h=1.75):  # long dryer / oven tunnel (food, coatings)
    mb.box(x0, 0.08, -1.0, x0 + L, h, 1.0, P['steel'], 0.14)
    for i in range(int(L // 2.0)):
        x = x0 + 1.0 + i * 2.0
        mb.box(x - 0.08, h - 0.02, -1.02, x + 0.08, h + 0.08, 1.02, P['steel_d'], 0.0)

def m_wrapper(mb, x0, L):       # flow wrapper with a film roll
    mb.box(x0, 0.08, -0.75, x0 + L, 1.35, 0.75, P['steel_l'], 0.12)
    mb.cyl(x0 + L / 2, 1.35, -0.55, 0.38, 1.1, P['film'], n=12, axis='z')

def m_bagger(mb, x0, L):        # vertical bagger with a weigher hopper
    mb.box(x0, 0.08, -0.8, x0 + L, 2.3, 0.8, P['steel_l'], 0.12)
    mb.cyl(x0 + L / 2, 2.3, 0.0, 0.75, 1.0, P['steel'], n=12, r2=0.95)

def m_bench(mb, x0, L):         # manual assembly bench
    mb.box(x0, 0.85, -0.9, x0 + L, 0.95, 0.9, P['steel_l'], 0.04)
    for x in (x0 + 0.2, x0 + L - 0.2):
        for z in (-0.75, 0.75):
            mb.box(x - 0.05, 0.0, z - 0.05, x + 0.05, 0.85, z + 0.05, P['steel_d'], 0.0)
    for k in range(int(L // 1.6)):
        mb.box(x0 + 0.4 + k * 1.6, 0.95, -0.3, x0 + 1.0 + k * 1.6, 1.2, 0.3, P['kraft'], 0.03)

MODULES = {'tank': m_tank, 'filler': m_filler, 'capper': m_capper, 'labeler': m_labeler, 'casepacker': m_casepacker,
           'pouch': m_pouch, 'kettle': m_kettle, 'oven': m_oven, 'wrapper': m_wrapper, 'bagger': m_bagger, 'bench': m_bench}
# recipe: [(module, length)]; 'oven' may take length 0 = fill the rest
LINE_RECIPES = {
    'fill_can': [('tank', 2.8), ('filler', 3.2), ('capper', 2.4), ('labeler', 2.4), ('casepacker', 3.6)],
    'fill_bottle': [('tank', 2.8), ('filler', 3.2), ('capper', 2.0), ('labeler', 2.4), ('casepacker', 3.6)],
    'fill_pouch': [('tank', 2.8), ('pouch', 4.4), ('casepacker', 3.6)],
    'process_pack': [('kettle', 2.8), ('oven', 0), ('wrapper', 2.6), ('bagger', 2.4), ('casepacker', 3.6)],
    'assembly': [('bench', 4.0), ('bench', 4.0), ('bench', 4.0), ('casepacker', 3.6)],
}

def build_line(mb, kind, L):
    recipe = LINE_RECIPES.get(kind)
    if recipe is None:
        print('WARNING: no line recipe for kind %r; drawing it as assembly (add one to LINE_RECIPES)' % kind)
        recipe = LINE_RECIPES['assembly']
    mb.box(0.0, 0.0, -1.1, L, 0.08, 1.1, P['steel_d'], 0.0)                     # plinth
    fixed = sum(l for _, l in recipe)
    fill = [i for i, (_, l) in enumerate(recipe) if l == 0]
    gaps = len(recipe) + 1
    spare = max(0.0, L - fixed)
    if fill:
        oven_len = spare * 0.8 / len(fill)
        spare -= oven_len * len(fill)
    gap = spare / gaps
    x = gap
    for i, (name, l) in enumerate(recipe):
        if l == 0:
            l = oven_len
        conveyor(mb, x - gap, x)
        MODULES[name](mb, x, l)
        x += l + gap
    conveyor(mb, x - gap, min(L, x))
    mb.box(L - 1.25, 0.08, -1.0, L - 1.15, 3.0, -0.8, P['steel_d'], 0.0)        # stack-light pole

# one prototype per (kind, length); the key comes from the layout so the page asks for the same name
LINE_PROTOS = {}
for _s in LAYOUT['sites']:
    for _L in _s['lines']:
        LINE_PROTOS[_L['proto']] = (_L['kind'], float(_L['proto'].rsplit('_', 1)[1]))
for _name, (_kind, _len) in sorted(LINE_PROTOS.items()):
    _mb = MB('P_' + _name)
    build_line(_mb, _kind, _len)
    PROTOS[_name] = _mb

# ------------------------------------------------------------- static props
@proto('rack_bay')
def _(mb):
    W, D, H = 2.7, 1.1, 4.3
    for x in (0.0, W):
        for z in (0.0, D):
            mb.box(x - 0.06, 0.0, z - 0.06, x + 0.06, H, z + 0.06, P['rack_up'], 0.0)
        mb.box(x - 0.04, 0.6, 0.0, x + 0.04, 0.68, D, P['rack_up'], 0.0)
        mb.box(x - 0.04, 2.0, 0.0, x + 0.04, 2.08, D, P['rack_up'], 0.0)
    for y in (0.08, 1.5, 2.92):
        for z in (0.04, D - 0.04):
            mb.box(0.0, y, z - 0.05, W, y + 0.12, z + 0.05, P['rack_beam'], 0.0)
    for y in (1.62, 3.04):
        mb.box(0.05, y, 0.05, W - 0.05, y + 0.02, D - 0.05, P['wire'], 0.0)

@proto('table_work')
def _(mb):
    L, Wd = 14.0, 2.2
    mb.box(0.0, 0.85, -Wd / 2, L, 0.95, Wd / 2, P['steel_l'], 0.04)
    for x in (0.3, L / 2, L - 0.3):
        for z in (-Wd / 2 + 0.15, Wd / 2 - 0.15):
            mb.box(x - 0.05, 0.0, z - 0.05, x + 0.05, 0.85, z + 0.05, P['steel_d'], 0.0)
    for k in range(6):
        x = 1.1 + k * 2.3
        mb.box(x - 0.5, 0.95, -0.4, x + 0.5, 1.15, 0.4, P['kraft'], 0.02)

@proto('booth')
def _(mb):
    mb.box(-1.0, 0.0, -1.0, 1.0, 2.6, 1.0, P['offwhite'], 0.15)
    mb.box(-1.05, 1.3, -1.05, 1.05, 2.2, 1.05, P['glass_d'], 0.05)
    mb.box(-1.25, 2.6, -1.25, 1.25, 2.9, 1.25, P['steel_d'], 0.12)
    mb.box(1.2, 0.0, 1.0, 1.5, 1.2, 1.3, P['steel_d'], 0.05)
    mb.box(1.25, 1.05, 1.1, 1.45, 1.2, 7.0, P['light_r'], 0.03)
    for z in (2.2, 3.6, 5.0, 6.4):
        mb.box(1.24, 1.04, z, 1.46, 1.21, z + 0.6, P['white'], 0.0)

@proto('lamp')
def _(mb):
    mb.cyl(0.0, 0.0, 0.0, 0.12, 6.2, P['lamp_pole'], n=8)
    mb.box(-0.1, 6.0, -0.1, 1.6, 6.2, 0.1, P['lamp_pole'], 0.03)
    mb.box(1.2, 5.85, -0.25, 1.9, 6.1, 0.25, P['lamp_head'], 0.05)

@proto('tree')
def _(mb):
    mb.cyl(0.0, 0.0, 0.0, 0.28, 1.6, P['trunk'], n=8)
    mb.sphere(0.0, 2.7, 0.0, 1.55, P['leaf1'], 1)
    mb.sphere(0.6, 3.4, 0.3, 1.0, P['leaf3'], 1)
    mb.sphere(-0.5, 2.3, -0.4, 1.05, P['leaf2'], 1)

@proto('pine')
def _(mb):
    mb.cyl(0.0, 0.0, 0.0, 0.25, 1.0, P['trunk'], n=8)
    mb.cyl(0.0, 1.0, 0.0, 1.5, 2.2, P['pine'], n=9, r2=0.0)
    mb.cyl(0.0, 2.3, 0.0, 1.15, 2.0, P['leaf2'], n=9, r2=0.0)
    mb.cyl(0.0, 3.5, 0.0, 0.8, 1.7, P['pine'], n=9, r2=0.0)

@proto('car')
def _(mb):
    mb.box(-2.0, 0.3, -1.0, 2.0, 1.0, 1.0, P['white'], 0.25)
    mb.box(-1.2, 1.0, -0.85, 0.9, 1.55, 0.85, P['white'], 0.2)
    mb.box(-1.0, 1.08, -0.88, 0.75, 1.45, 0.88, P['glass_d'], 0.08)
    for x in (-1.3, 1.3):
        for z in (-0.95, 0.95):
            mb.cyl(x, 0.33, z - 0.12, 0.33, 0.24, P['rubber'], n=10, axis='z')

# ============================================================================= WORLD
# Layer heights keep coplanar faces apart (z-fighting shows as flickering stripes):
# grass 0, campus 0.08, roads 0.12 / access 0.15, yards 0.16, parking 0.18, markings 0.2-0.26,
# building slab 0.3, aisle marks 0.34.
W_GROUND = MB('W_ground'); W_ROADS = MB('W_roads'); W_PADS = MB('W_pads'); W_STRUCT = MB('W_struct')
W_GLASS = MB('W_glass'); W_ROOF = MB('W_roofglass'); W_TEXT = MB('W_text')

B = LAYOUT['board']
W_GROUND.box(B[0] - 3, -6.0, B[1] - 3, B[2] + 3, -0.6, B[3] + 3, P['base'], 2.2)
W_GROUND.box(B[0] - 1.2, -0.9, B[1] - 1.2, B[2] + 1.2, -0.35, B[3] + 1.2, P['base_top'], 0.5)
GX, GZ = int((B[2] - B[0]) / 9.5), int((B[3] - B[1]) / 9.5)
dx, dz = (B[2] - B[0]) / GX, (B[3] - B[1]) / GZ
for i in range(GX):
    for j in range(GZ):
        r = random.random()
        W_GROUND.flat(B[0] + i * dx, B[1] + j * dz, B[0] + (i + 1) * dx, B[1] + (j + 1) * dz, 0.0, P['grass'] if r < 0.6 else (P['grass2'] if r < 0.82 else P['grass3']))

HW = LAYOUT['roads']['hwWidth']; AW = LAYOUT['roads']['accessWidth']
hws = LAYOUT['roads']['highways']
for hid, (axis, fixed, a, b) in hws.items():
    if axis == 'x':
        W_ROADS.flat(a, fixed - HW / 2, b, fixed + HW / 2, 0.12, P['asphalt'])
        W_ROADS.flat(a, fixed - 0.28, b, fixed - 0.12, 0.2, P['mark_y'])
        W_ROADS.flat(a, fixed + 0.12, b, fixed + 0.28, 0.2, P['mark_y'])
        W_ROADS.flat(a, fixed - HW / 2 + 0.35, b, fixed - HW / 2 + 0.55, 0.2, P['mark'])
        W_ROADS.flat(a, fixed + HW / 2 - 0.55, b, fixed + HW / 2 - 0.35, 0.2, P['mark'])
        t = a + 2
        while t < b - 3:
            for off in (-2.5, 2.5):
                W_ROADS.flat(t, fixed + off - 0.1, t + 3.0, fixed + off + 0.1, 0.2, P['mark'])
            t += 7
    else:
        W_ROADS.flat(fixed - HW / 2, a, fixed + HW / 2, b, 0.12, P['asphalt'])
        W_ROADS.flat(fixed - 0.28, a, fixed - 0.12, b, 0.2, P['mark_y'])
        W_ROADS.flat(fixed + 0.12, a, fixed + 0.28, b, 0.2, P['mark_y'])
        W_ROADS.flat(fixed - HW / 2 + 0.35, a, fixed - HW / 2 + 0.55, b, 0.2, P['mark'])
        W_ROADS.flat(fixed + HW / 2 - 0.55, a, fixed + HW / 2 - 0.35, b, 0.2, P['mark'])
        t = a + 2
        while t < b - 3:
            for off in (-2.5, 2.5):
                W_ROADS.flat(fixed + off - 0.1, t, fixed + off + 0.1, t + 3.0, 0.2, P['mark'])
            t += 7
for h1, (ax1, f1, a1, b1) in hws.items():
    for h2, (ax2, f2, a2, b2) in hws.items():
        if ax1 == 'x' and ax2 == 'z' and a1 - 1 <= f2 <= b1 + 1 and a2 - 1 <= f1 <= b2 + 1:
            W_ROADS.flat(f2 - HW / 2, f1 - HW / 2, f2 + HW / 2, f1 + HW / 2, 0.26, P['asphalt'])
for o, j, hid in LAYOUT['roads']['access']:
    x0, z0, x1, z1 = o[0], o[1], j[0], j[1]
    if abs(z1 - z0) < 1e-6:
        W_ROADS.flat(min(x0, x1), z0 - AW / 2, max(x0, x1), z0 + AW / 2, 0.15, P['asphalt2'])
        t = min(x0, x1) + 0.8
        while t < max(x0, x1) - 2.5:
            W_ROADS.flat(t, z0 - 0.08, t + 1.6, z0 + 0.08, 0.23, P['mark'])
            t += 3.2
    else:
        W_ROADS.flat(x0 - AW / 2, min(z0, z1), x0 + AW / 2, max(z0, z1), 0.15, P['asphalt2'])
for eid, n in LAYOUT['roads']['exits'].items():
    x, z = LAYOUT['roads']['nodes'][n]
    side = -1 if x < (B[0] + B[2]) / 2 else 1
    xe = x + side * 1.0
    W_STRUCT.box(xe - 1.2, 0.0, z - HW / 2 - 2.0, xe + 1.2, 6.0, z - HW / 2, P['steel_d'], 0.3)
    W_STRUCT.box(xe - 1.2, 0.0, z + HW / 2, xe + 1.2, 6.0, z + HW / 2 + 2.0, P['steel_d'], 0.3)
    W_STRUCT.box(xe - 1.2, 6.0, z - HW / 2 - 2.0, xe + 1.2, 7.4, z + HW / 2 + 2.0, P['steel_d'], 0.3)
    W_STRUCT.box(xe - 1.25, 6.3, z - 3.5, xe + 1.25, 7.1, z + 3.5, P['exit'], 0.1)
for ts in LAYOUT['roads']['truckStops']:
    r = ts['pad']
    W_PADS.flat(r[0], r[1], r[2], r[3], 0.13, P['asphalt2'])
    axis, fixed, a, b = hws[ts['highway']]
    outer = r[1] + 0.25 if r[1] < fixed else r[3] - 0.4
    W_PADS.flat(r[0] + 2, outer, r[2] - 2, outer + 0.15, 0.21, P['mark'])
    for sx, sz, syaw in ts['slots']:
        W_PADS.flat(sx - 6.8, sz - 1.7, sx - 6.6, sz + 1.7, 0.21, P['mark'])

def walls_with_gaps(s, wcol):
    x0, z0, x1, z1 = s['campus']
    gaps = {'W': [], 'E': [], 'N': [], 'S': []}
    for g in s['gates']:
        gaps[g['wall']].append(g['pos'])
    th, h = 0.5, 1.0
    def run(axis, fixed, a, b, gl):
        cuts = sorted([(p[1] if axis == 'z' else p[0]) for p in gl])
        segs, cur = [], a
        for c in cuts:
            segs.append((cur, c - 4.5)); cur = c + 4.5
        segs.append((cur, b))
        for sa, sb in segs:
            if sb - sa < 0.5:
                continue
            if axis == 'x':
                W_STRUCT.box(sa, 0.0, fixed - th / 2, sb, h, fixed + th / 2, wcol, 0.12)
            else:
                W_STRUCT.box(fixed - th / 2, 0.0, sa, fixed + th / 2, h, sb, wcol, 0.12)
        for c in cuts:
            for e in (c - 4.5, c + 4.5):
                if axis == 'x':
                    W_STRUCT.box(e - 0.45, 0.0, fixed - 0.45, e + 0.45, 2.2, fixed + 0.45, wcol, 0.15)
                else:
                    W_STRUCT.box(fixed - 0.45, 0.0, e - 0.45, fixed + 0.45, 2.2, e + 0.45, wcol, 0.15)
    run('x', z0, x0, x1, gaps['N']); run('x', z1, x0, x1, gaps['S'])
    run('z', x0, z0, z1, gaps['W']); run('z', x1, z0, z1, gaps['E'])

def building_shell(s, b):
    x0, z0, x1, z1 = b['rect']
    H = b['h']
    wall, frame, trim = owner_cols('customer' if b['kind'] == 'dc' else s['owner'])
    W_STRUCT.box(x0 - 0.6, 0.0, z0 - 0.6, x1 + 0.6, 0.3, z1 + 0.6, P['floor'], 0.1)
    low = 1.5
    opens = {'W': [], 'E': [], 'N': [], 'S': []}
    for d in s['docks']:
        if d['building'] == b['id']:
            opens[d['wall']].append((d['door'], 3.4))
    for d in s['doors']:
        dxp, dzp = d['pos']
        if x0 - 0.1 <= dxp <= x1 + 0.1 and z0 - 0.1 <= dzp <= z1 + 0.1:
            opens[d['wall']].append((d['pos'], 1.6))
    th = 0.35
    def wall_run(side):
        # see-through buildings: a low solid wall, glass above it
        if side in ('N', 'S'):
            zz = z0 if side == 'N' else z1
            cur = x0
            for c, w in sorted([(p[0], w) for p, w in opens[side]]):
                if c - w / 2 > cur:
                    W_STRUCT.box(cur, 0.0, zz - th / 2, c - w / 2, low, zz + th / 2, wall, 0.08)
                cur = c + w / 2
            if x1 > cur:
                W_STRUCT.box(cur, 0.0, zz - th / 2, x1, low, zz + th / 2, wall, 0.08)
            W_GLASS.box(x0, low, zz - 0.04, x1, H - 0.25, zz + 0.04, P['white'], 0.0)
        else:
            xx = x0 if side == 'W' else x1
            cur = z0
            for c, w in sorted([(p[1], w) for p, w in opens[side]]):
                if c - w / 2 > cur:
                    W_STRUCT.box(xx - th / 2, 0.0, cur, xx + th / 2, low, c - w / 2, wall, 0.08)
                cur = c + w / 2
            if z1 > cur:
                W_STRUCT.box(xx - th / 2, 0.0, cur, xx + th / 2, low, z1, wall, 0.08)
            W_GLASS.box(xx - 0.04, low, z0, xx + 0.04, H - 0.25, z1, P['white'], 0.0)
    for side in 'NSWE':
        wall_run(side)
    for d in s['docks']:
        if d['building'] != b['id']:
            continue
        px, pz = d['door']
        n = {'W': (-1, 0), 'E': (1, 0), 'N': (0, -1), 'S': (0, 1)}[d['wall']]
        if n[1] == 0:
            W_STRUCT.box(px - 0.3, 0.0, pz - 1.9, px + 0.3, 3.9, pz - 1.7, frame, 0.04)
            W_STRUCT.box(px - 0.3, 0.0, pz + 1.7, px + 0.3, 3.9, pz + 1.9, frame, 0.04)
            W_STRUCT.box(px - 0.3, 3.6, pz - 1.9, px + 0.3, 4.4, pz + 1.9, frame, 0.04)
            W_STRUCT.box(px - 0.25, 3.1, pz - 1.65, px + 0.25, 3.6, pz + 1.65, P['steel_l'], 0.06)
            ox = px + n[0] * 0.5
            W_STRUCT.box(ox - 0.2, 0.0, pz - 1.55, ox + 0.2, 0.45, pz - 1.25, P['rubber'], 0.03)
            W_STRUCT.box(ox - 0.2, 0.0, pz + 1.25, ox + 0.2, 0.45, pz + 1.55, P['rubber'], 0.03)
            W_STRUCT.box(px + n[0] * 0.1 - 0.9, 0.0, pz - 1.4, px + n[0] * 0.1 + 0.9, 0.34, pz + 1.4, P['steel'], 0.0)
        else:
            W_STRUCT.box(px - 1.9, 0.0, pz - 0.3, px - 1.7, 3.9, pz + 0.3, frame, 0.04)
            W_STRUCT.box(px + 1.7, 0.0, pz - 0.3, px + 1.9, 3.9, pz + 0.3, frame, 0.04)
            W_STRUCT.box(px - 1.9, 3.6, pz - 0.3, px + 1.9, 4.4, pz + 0.3, frame, 0.04)
            W_STRUCT.box(px - 1.65, 3.1, pz - 0.25, px + 1.65, 3.6, pz + 0.25, P['steel_l'], 0.06)
    step = 9.0
    def cols_along(a, bb):
        n = max(1, int(round((bb - a) / step)))
        return [a + (bb - a) * i / n for i in range(n + 1)]
    for x in cols_along(x0, x1):
        for zz in (z0, z1):
            W_STRUCT.box(x - 0.22, 0.0, zz - 0.22, x + 0.22, H, zz + 0.22, frame, 0.05)
    for zz in cols_along(z0, z1)[1:-1]:
        for xx in (x0, x1):
            W_STRUCT.box(xx - 0.22, 0.0, zz - 0.22, xx + 0.22, H, zz + 0.22, frame, 0.05)
    W_STRUCT.box(x0 - 0.3, H - 0.35, z0 - 0.3, x1 + 0.3, H, z0 + 0.3, wall, 0.08)
    W_STRUCT.box(x0 - 0.3, H - 0.35, z1 - 0.3, x1 + 0.3, H, z1 + 0.3, wall, 0.08)
    W_STRUCT.box(x0 - 0.3, H - 0.35, z0 - 0.3, x0 + 0.3, H, z1 + 0.3, wall, 0.08)
    W_STRUCT.box(x1 - 0.3, H - 0.35, z0 - 0.3, x1 + 0.3, H, z1 + 0.3, wall, 0.08)
    for x in cols_along(x0, x1)[1:-1]:
        W_STRUCT.box(x - 0.12, H - 0.25, z0, x + 0.12, H - 0.05, z1, P['roof_frame'], 0.0)
    W_ROOF.box(x0, H - 0.02, z0, x1, H + 0.02, z1, P['white'], 0.0)
    if s['owner'] == 'client':
        W_STRUCT.box(x0 - 0.32, H - 0.05, z0 - 0.32, x1 + 0.32, H + 0.25, z0 + 0.32, trim, 0.05)
        W_STRUCT.box(x0 - 0.32, H - 0.05, z1 - 0.32, x1 + 0.32, H + 0.25, z1 + 0.32, trim, 0.05)

for s in LAYOUT['sites']:
    x0, z0, x1, z1 = s['campus']
    wall, frame, trim = owner_cols(s['owner'])
    W_PADS.flat(x0, z0, x1, z1, 0.08, P['campus'])
    for y in s['yards']:
        r = y['rect']
        W_PADS.flat(r[0] + 0.3, r[1] + 0.3, r[2] - 0.3, r[3] - 0.3, 0.16, P['yard'])
    for pk in s['parking']:
        r = pk['rect']
        W_PADS.flat(r[0], r[1], r[2], r[3], 0.18, P['parking'])
        for sx, sz, syaw in pk['spots']:
            W_PADS.flat(sx - 1.3, sz - 2.3, sx - 1.2, sz + 2.3, 0.25, P['mark'])
        dxp, dzp = pk['door']
        W_PADS.flat(dxp - 0.8, min(dzp, r[1]), dxp + 0.8, max(dzp, r[1] + 0.5), 0.22, P['concrete'])
    for sx, sz, syaw in s['slots']:
        if abs(syaw) < 0.1:
            W_PADS.flat(sx - 6.6, sz - 1.7, sx + 6.6, sz - 1.55, 0.24, P['mark'])
            W_PADS.flat(sx - 6.6, sz + 1.55, sx + 6.6, sz + 1.7, 0.24, P['mark'])
        else:
            W_PADS.flat(sx - 1.7, sz - 6.6, sx - 1.55, sz + 6.6, 0.24, P['mark'])
            W_PADS.flat(sx + 1.55, sz - 6.6, sx + 1.7, sz + 6.6, 0.24, P['mark'])
    for d in s['docks']:
        px, pz, yaw = d['pose']
        dxv, dzv = math.cos(yaw), -math.sin(yaw)
        for off in (-1.7, 1.7):
            ox, oz = -dzv * off, dxv * off
            ax, az = d['door'][0] + ox, d['door'][1] + oz
            bx, bz = ax + dxv * 12.0, az + dzv * 12.0
            W_PADS.flat(min(ax, bx) - 0.08, min(az, bz) - 0.08, max(ax, bx) + 0.08, max(az, bz) + 0.08, 0.24, P['mark_y'])
    if not s.get('compact'):
        walls_with_gaps(s, wall if s['owner'] != 'customer' else P['cust'])
    else:
        # compact suppliers and customers: a low kerb instead of a fence
        W_STRUCT.box(x0, 0.0, z0, x1, 0.25, z0 + 0.3, P['campus'], 0.0)
        W_STRUCT.box(x0, 0.0, z1 - 0.3, x1, 0.25, z1, P['campus'], 0.0)
        W_STRUCT.box(x0, 0.0, z0, x0 + 0.3, 0.25, z1, P['campus'], 0.0)
        W_STRUCT.box(x1 - 0.3, 0.0, z0, x1, 0.25, z1, P['campus'], 0.0)
    for b in s['buildings']:
        building_shell(s, b)
    for rm in s.get('rooms', []):
        rx0, rz0, rx1, rz1 = rm['rect']
        sides = {'N': (rx0, rz0, rx1, rz0 + 0.25), 'S': (rx0, rz1 - 0.25, rx1, rz1), 'W': (rx0, rz0, rx0 + 0.25, rz1), 'E': (rx1 - 0.25, rz0, rx1, rz1)}
        for k, (a0, b0, a1, b1) in sides.items():
            if k != rm['open']:
                W_STRUCT.box(a0, 0.0, b0, a1, 2.1, b1, P['room'], 0.05)
    for tx, tz, tr, th in s.get('tanks', []):
        W_STRUCT.cyl(tx, 0.0, tz, tr, th, P['tank'], n=16)
        W_STRUCT.sphere(tx, th, tz, tr, P['tank'], 1, sy=0.35)
        W_STRUCT.box(tx + tr - 0.1, 0.0, tz - 0.15, tx + tr + 0.2, th, tz + 0.15, P['steel_d'], 0.0)
    ag = s.get('aisle')
    if ag:
        for a, bb in ag['edges']:
            pa, pb = ag['nodes'][a], ag['nodes'][bb]
            if abs(pa[0] - pb[0]) < 1e-3 and abs(pa[1] - pb[1]) > 2.0:
                W_STRUCT.flat(pa[0] - 0.05, min(pa[1], pb[1]), pa[0] + 0.05, max(pa[1], pb[1]), 0.34, P['offwhite'])
            elif abs(pa[1] - pb[1]) < 1e-3 and abs(pa[0] - pb[0]) > 2.0:
                W_STRUCT.flat(min(pa[0], pb[0]), pa[1] - 0.05, max(pa[0], pb[0]), pa[1] + 0.05, 0.34, P['offwhite'])

def add_text(mb, body, x, z, size, col, y=0.06, extrude=0.18, align='CENTER'):
    cu = bpy.data.curves.new('txt', 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.resolution_u = 3
    cu.align_x = align
    cu.align_y = 'CENTER'
    ob = bpy.data.objects.new('txt', cu)
    scene.collection.objects.link(ob)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    base = len(mb.V)
    for v in me.vertices:
        lx, ly, lz = v.co
        mb.V.append((x + lx, y + lz + extrude, z - ly))
    for p in me.polygons:
        mb.F.append([base + i for i in p.vertices]); mb.C.append(col)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)

for c in LAYOUT['columns']:
    add_text(W_TEXT, '%s  %s' % (c['step'], c['title']), c['x'], LAYOUT['columnZ'], 8.0, P['text'])

# ============================================================================= export
OBJ = {}
for mb in (W_GROUND, W_ROADS, W_PADS, W_STRUCT, W_TEXT):
    OBJ[mb.name] = mb.build(MAT_VC, EXPORT)
OBJ['W_glass'] = W_GLASS.build(MAT_GLASS, EXPORT)
OBJ['W_roofglass'] = W_ROOF.build(MAT_ROOF, EXPORT)
PROTO_OBJ = {name: mb.build(MAT_VC, EXPORT) for name, mb in PROTOS.items()}
tri = sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in EXPORT.objects)
print('EXPORT objects', len(EXPORT.objects), 'triangles', tri)
bpy.ops.object.select_all(action='DESELECT')
for ob in EXPORT.objects:
    ob.select_set(True)
glb = os.path.join(ROOT, 'build', 'world.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_apply=True,
                          export_normals=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False,
                          export_texcoords=False, export_materials='EXPORT', export_yup=True,
                          export_cameras=False, export_lights=False, export_extras=False)
print('GLB bytes', os.path.getsize(glb))
if not DO_RENDER:
    sys.exit(0)

# ============================================================================= preview renders (look at them)
def place(name, x, y, z, yaw=0.0, s=1.0, coll=PREVIEW):
    ob = bpy.data.objects.new(name + '_inst', PROTO_OBJ[name].data)
    ob.location = (x, -z, y)
    ob.rotation_euler = (0, 0, yaw)
    ob.scale = (s, s, s)
    coll.objects.link(ob)
    return ob

for ob in PROTO_OBJ.values():
    ob.hide_render = True
MATERIAL_LOAD = {}
for s in LAYOUT['sites']:
    for L in s['lines']:
        x0, z0 = L['from']; x1, z1 = L['to']
        place(L['proto'], x0, 0.3, z0, 0.0, 1.0)
        for st in L['stations']:
            place('person_plant' if random.random() < 0.6 else 'person_plant2', st[0], 0.3, st[1], random.uniform(0, 6.28))
    for rk in s['racks']:
        for b in range(rk['bays']):
            place('rack_bay', rk['rect'][0] + 2.7 * b, 0.3, rk['rect'][1], 0.0)
    for tb in s['tables']:
        place('table_work', tb['rect'][0], 0.3, (tb['rect'][1] + tb['rect'][3]) / 2, 0.0, (tb['rect'][2] - tb['rect'][0]) / 14.0)
        for st in tb['stations']:
            place('person_wh', st[0], 0.3, st[1], random.uniform(0, 6.28))
    for sl in s.get('rackSlots', [])[::2]:
        if random.random() < 0.55:
            place('load_cases', sl['p'][0], 0.3 + sl['p'][1], sl['p'][2], 0.0)
    for p in s['piles']:
        lp = p.get('load') or ('load_cases' if p['material'] in ('fg', 'staging') else 'load_generic')
        n = int(len(p['slots']) * random.uniform(0.3, 0.8))
        for sl in p['slots'][:n]:
            place(lp if lp in PROTO_OBJ else 'load_generic', sl[0], 0.3 + sl[1], sl[2], 0.0)
    for pr in s['props']:
        if pr[0] == 'booth':
            place('booth', pr[1], 0.17, pr[2], pr[3])
    for d in s['docks'][::2]:
        px, pz, yaw = d['pose']
        place('tractor', px, 0.13, pz, yaw)
        place('trailer_dry', px, 0.13, pz, yaw)
for t in LAYOUT['scenery']['trees']:
    place(t[0], t[1], 0.0, t[2], t[3], t[4])
for l in LAYOUT['scenery']['lamps']:
    place('lamp', l[1], 0.0, l[2], 0.0)
for c in LAYOUT['scenery']['cars'][::2]:
    place('car', c[1], 0.18, c[2], c[3])
world = bpy.data.worlds.new('World')
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = hexc('#EEF2F6')
bg.inputs['Strength'].default_value = 0.9
sun_d = bpy.data.lights.new('Sun', 'SUN')
sun_d.energy = 3.2
sun_d.angle = math.radians(6)
sun = bpy.data.objects.new('Sun', sun_d)
sun.rotation_euler = (math.radians(48), math.radians(12), math.radians(-35))
scene.collection.objects.link(sun)
scene.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
try:
    scene.eevee.taa_render_samples = 24
except Exception:
    pass
scene.view_settings.view_transform = 'Standard'

def cam_look(loc, target, lens=35, ortho=None):
    cd = bpy.data.cameras.new('Cam')
    cam = bpy.data.objects.new('Cam', cd)
    scene.collection.objects.link(cam)
    l = Vector((loc[0], -loc[2], loc[1])); t = Vector((target[0], -target[2], target[1]))
    cam.location = l
    cam.rotation_euler = (t - l).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = lens
    cd.clip_end = 5000
    if ortho:
        cd.type = 'ORTHO'; cd.ortho_scale = ortho
    scene.camera = cam

def render(path, w, h):
    scene.render.resolution_x = w; scene.render.resolution_y = h
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('rendered', path)

PRE = os.path.join(ROOT, 'preview')
os.makedirs(PRE, exist_ok=True)
cx, cz = (B[0] + B[2]) / 2, (B[1] + B[3]) / 2
span = max(B[2] - B[0], (B[3] - B[1]) * 1.4)
cam_look((cx, span * 0.82, cz + span * 0.9), (cx, 0, cz), lens=32)
render(os.path.join(PRE, 'world_overview.png'), 1800, 1100)
plant = next((s for s in LAYOUT['sites'] if s['lines']), LAYOUT['sites'][0])
bx0, bz0, bx1, bz1 = plant['buildings'][0]['rect']
cam_look(((bx0 + bx1) / 2 + 20, 62, bz1 + 48), ((bx0 + bx1) / 2, 0, (bz0 + bz1) / 2), lens=36)
render(os.path.join(PRE, 'world_closeup.png'), 1600, 1000)

for ob in list(PREVIEW.objects):
    ob.hide_render = True
for ob in OBJ.values():
    ob.hide_render = True
SHEET = bpy.data.collections.new('SHEET'); scene.collection.children.link(SHEET)
names = sorted(PROTO_OBJ.keys())
big = [n for n in names if n.startswith('line_') or n == 'table_work']
small = [n for n in names if n not in big]
labels, floor = MB('sheet_labels'), MB('sheet_floor')
COLS, CELL = 7, 7.0
for i, n in enumerate(small):
    gx, gz = (i % COLS) * CELL, (i // COLS) * CELL
    truck = n in ('tractor', 'trailer_dry', 'trailer_reefer')
    place(n, gx, 0.0, gz, math.radians(-20 if truck else -35), 0.55 if truck else 1.0, SHEET)
    add_text(labels, n.replace('_', ' '), gx, gz + 2.6, 0.62, P['steel_d'], y=0.02, extrude=0.01)
rows_small = (len(small) + COLS - 1) // COLS
floor.flat(-5, -5, COLS * CELL, rows_small * CELL, 0.0, P['floor'])
floor.build(MAT_VC, SHEET); labels.build(MAT_VC, SHEET)
cam_look((21 + 60, 60, rows_small * CELL / 2 + 60), (21, 0, rows_small * CELL / 2 - 4), ortho=COLS * CELL * 1.1)
render(os.path.join(PRE, 'assets_sheet.png'), 1800, 1300)
for ob in list(SHEET.objects):
    ob.hide_render = True
SHEET2 = bpy.data.collections.new('SHEET2'); scene.collection.children.link(SHEET2)
labels2, floor2 = MB('sheet_labels2'), MB('sheet_floor2')
for i, n in enumerate(big):
    place(n, 0.0, 0.0, i * 5.2, 0.0, 1.0, SHEET2)
    add_text(labels2, n.replace('_', ' '), -1.0, i * 5.2 + 0.2, 0.9, P['steel_d'], y=0.02, extrude=0.01, align='RIGHT')
floor2.flat(-16, -4, 42, len(big) * 5.2, 0.0, P['floor'])
floor2.build(MAT_VC, SHEET2); labels2.build(MAT_VC, SHEET2)
cam_look((13 + 45, 48, len(big) * 2.6 + 45), (13, 0, len(big) * 2.6 - 3), ortho=62)
render(os.path.join(PRE, 'assets_lines.png'), 1800, 1300)
print('DONE')
