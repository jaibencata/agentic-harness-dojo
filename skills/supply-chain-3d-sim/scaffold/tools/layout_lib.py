"""Layout library: one spec shared by Blender (the static world) and three.js (everything that moves).

Map coordinates: x = east (the flow runs left to right), z = south (toward the default camera),
y = up. One unit is about one metre at toy scale. Blender uses (x, -z, y).

A client layout (tools/layout.py) declares columns in flow order and stacks site templates in
them; Board.build() places the columns, builds every site (buildings, docks, yards, piles, lines,
aisle graphs, zones), lays a road grid between the columns and writes build/layout.json plus an
SVG top view for checking.

Templates:
  Depot      compact supplier depot (several suppliers may share one)
  Plant      own plant or co-manufacturer: docks in on the west wall, material piles, lines,
             finished-goods staging per destination, docks out on the east wall
  Warehouse  DC / 3PL: docks in west, racks, staging piles per order, docks out east
  Endpoint   compact customer end point (their trucks start and finish here)
"""
import json, math, os, random

def R(v):
    return round(v, 2)

def rect(x0, z0, x1, z1):
    return [R(min(x0, x1)), R(min(z0, z1)), R(max(x0, x1)), R(max(z0, z1))]

def inside(r, x, z, m=0.0):
    return r[0] - m < x < r[2] + m and r[1] - m < z < r[3] + m

def seg_hits_rect(ax, az, bx, bz, r, m):
    """Liang-Barsky: does segment a-b pass through rect r expanded by m?"""
    x0, z0, x1, z1 = r[0] - m, r[1] - m, r[2] + m, r[3] + m
    dx, dz = bx - ax, bz - az
    p = [-dx, dx, -dz, dz]
    q = [ax - x0, x1 - ax, az - z0, z1 - az]
    u0, u1 = 0.0, 1.0
    for pi, qi in zip(p, q):
        if abs(pi) < 1e-12:
            if qi < 0:
                return False
        else:
            t = qi / pi
            if pi < 0:
                u0 = max(u0, t)
            else:
                u1 = min(u1, t)
            if u0 > u1:
                return False
    return u1 - u0 > 1e-6

TRUCK_HALF = 6.2       # the rig is 12.4 long, origin at its middle, forward = +x
DOCK_GAP = 0.3
PULLUP = 9.0           # a truck backs this far into a door
PILE_P = 1.3           # pallet pitch in a floor pile
HW_WIDTH = 10.0
ACCESS_WIDTH = 6.0

def yaw_for(dx, dz):
    """three.js yaw about +y so that local +x points along (dx, dz)."""
    return R(math.atan2(-dz, dx))

# ----------------------------------------------------------------------------------------
# aisle graphs: forklifts and people move only on these, so they never cross a pile or a line
# ----------------------------------------------------------------------------------------
class Aisles:
    def __init__(self, bounds):
        self.bounds = bounds
        self.obst = []
        self.vlines = []              # (x, z0, z1)
        self.hlines = []              # (z, x0, x1)
        self.poi = {}                 # name -> (x, z)

    def ob(self, r, label=''):
        self.obst.append((r, label))

    def v(self, x, z0=None, z1=None):
        b = self.bounds
        self.vlines.append((x, b[1] + 1.2 if z0 is None else z0, b[3] - 1.2 if z1 is None else z1))

    def h(self, z, x0=None, x1=None):
        b = self.bounds
        self.hlines.append((z, b[0] + 1.2 if x0 is None else x0, b[2] - 1.2 if x1 is None else x1))

    def add(self, name, x, z):
        self.poi[name] = (R(x), R(z))

    def clear(self, a, b, m=0.45):
        for r, _ in self.obst:
            if seg_hits_rect(a[0], a[1], b[0], b[1], r, m):
                return False
        return True

    def build(self, site_id):
        nodes, index = [], {}
        def node(x, z):
            k = (R(x), R(z))
            if k not in index:
                index[k] = len(nodes)
                nodes.append([k[0], k[1]])
            return index[k]
        on_v = {i: [] for i in range(len(self.vlines))}
        on_h = {i: [] for i in range(len(self.hlines))}
        for i, (x, za, zb) in enumerate(self.vlines):
            for j, (z, xa, xb) in enumerate(self.hlines):
                if za - 1e-6 <= z <= zb + 1e-6 and xa - 1e-6 <= x <= xb + 1e-6:
                    n = node(x, z)
                    on_v[i].append(n)
                    on_h[j].append(n)
            on_v[i] += [node(x, za), node(x, zb)]
        for j, (z, xa, xb) in enumerate(self.hlines):
            on_h[j] += [node(xa, z), node(xb, z)]
        edges = set()
        poi_idx = {}
        # project every point of interest onto its nearest reachable aisle line
        for name, (px, pz) in self.poi.items():
            best = None
            for i, (x, za, zb) in enumerate(self.vlines):
                if za <= pz <= zb:
                    d = abs(px - x)
                    if self.clear((px, pz), (x, pz)) and (best is None or d < best[0]):
                        best = (d, 'v', i, x, pz)
            for j, (z, xa, xb) in enumerate(self.hlines):
                if xa <= px <= xb:
                    d = abs(pz - z)
                    if self.clear((px, pz), (px, z)) and (best is None or d < best[0]):
                        best = (d, 'h', j, px, z)
            if best is None:
                raise SystemExit('aisle: no reachable aisle for %s:%s at %s' % (site_id, name, (px, pz)))
            pn = node(px, pz)
            poi_idx[name] = pn
            if best[0] > 1e-3:
                qn = node(best[3], best[4])
                (on_v if best[1] == 'v' else on_h)[best[2]].append(qn)
                edges.add((min(pn, qn), max(pn, qn)))
            else:
                (on_v if best[1] == 'v' else on_h)[best[2]].append(pn)
        for i, lst in on_v.items():
            lst = sorted(set(lst), key=lambda n: nodes[n][1])
            for a, b in zip(lst, lst[1:]):
                if self.clear(nodes[a], nodes[b], 0.35):
                    edges.add((min(a, b), max(a, b)))
        for j, lst in on_h.items():
            lst = sorted(set(lst), key=lambda n: nodes[n][0])
            for a, b in zip(lst, lst[1:]):
                if self.clear(nodes[a], nodes[b], 0.35):
                    edges.add((min(a, b), max(a, b)))
        # every point of interest must be reachable from every other one
        adj = {i: [] for i in range(len(nodes))}
        for a, b in edges:
            adj[a].append(b); adj[b].append(a)
        start = next(iter(poi_idx.values()))
        seen, stack = {start}, [start]
        while stack:
            n = stack.pop()
            for m in adj[n]:
                if m not in seen:
                    seen.add(m); stack.append(m)
        missing = [k for k, n in poi_idx.items() if n not in seen]
        if missing:
            raise SystemExit('aisle graph for %s disconnected: %s' % (site_id, missing[:12]))
        return {'nodes': nodes, 'edges': sorted([list(e) for e in edges]), 'poi': poi_idx}

# ----------------------------------------------------------------------------------------
# site primitives (shared by the templates)
# ----------------------------------------------------------------------------------------
def base_site(sid, name, kind, owner, campus, short=None):
    return {'id': sid, 'name': name, 'short': short or name, 'kind': kind, 'owner': owner,
            'campus': campus, 'buildings': [], 'gates': [], 'yards': [], 'docks': [], 'parking': [],
            'doors': [], 'piles': [], 'lines': [], 'tables': [], 'racks': [], 'rooms': [], 'zones': [],
            'props': [], 'aisle': None, 'slots': [], 'tanks': []}

def dock(s, did, wall, x, z, kind, building):
    """door on a building wall; trucks back in from outside."""
    n = {'W': (-1, 0), 'E': (1, 0), 'N': (0, -1), 'S': (0, 1)}[wall]
    cx, cz = x + n[0] * (TRUCK_HALF + DOCK_GAP), z + n[1] * (TRUCK_HALF + DOCK_GAP)
    yaw = yaw_for(n[0], n[1])               # cab points away from the wall
    px, pz = cx + n[0] * PULLUP, cz + n[1] * PULLUP
    ix, iz = x - n[0] * 1.6, z - n[1] * 1.6
    d = {'id': did, 'wall': wall, 'door': [R(x), R(z)], 'pose': [R(cx), R(cz), yaw],
         'pullup': [R(px), R(pz)], 'inside': [R(ix), R(iz)], 'kind': kind, 'building': building}
    s['docks'].append(d)
    return d

def slot(s, x, z, along):
    """yard waiting slot; along='x' or 'z' is the rig's orientation."""
    yaw = 0.0 if along == 'x' else R(-math.pi / 2)
    s['slots'].append([R(x), R(z), yaw])

def building(s, bid, r, kind='plant', h=6.0, label=None):
    b = {'id': bid, 'rect': r, 'kind': kind, 'h': h, 'label': label}
    s['buildings'].append(b)
    return b

def pile(s, pid, material, x0, z0, cols, rows, levels, face, aisles, label=None, dest=None, role=None, load=None):
    """grid of pallet slots; face = side toward the pick aisle ('N','S','E','W').
    material: a material id from the scenario (stock pile), or 'fg' / 'staging' / 'depot'.
    dest: for finished-goods piles, the node the pallets are waiting to ship to."""
    r = rect(x0, z0, x0 + cols * PILE_P, z0 + rows * PILE_P)
    order = []
    for lv in range(levels):
        for ci in range(cols):
            for ri in range(rows):
                order.append((lv, ci, ri))
    def depth(t):
        lv, ci, ri = t
        if face == 'E':
            return (-ci, lv, ri)
        if face == 'W':
            return (ci, lv, ri)
        if face == 'S':
            return (-ri, lv, ci)
        return (ri, lv, ci)
    # fill from the back of the pile toward the pick face, so stock runs down at the face
    order.sort(key=lambda t: (t[0], depth(t)[0], depth(t)[2]))
    slots = [[R(x0 + PILE_P * (ci + 0.5)), R(lv * 1.18), R(z0 + PILE_P * (ri + 0.5))] for lv, ci, ri in order]
    cx, cz = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
    off = 1.1
    pick = {'E': (r[2] + off, cz), 'W': (r[0] - off, cz), 'N': (cx, r[1] - off), 'S': (cx, r[3] + off)}[face]
    p = {'id': pid, 'material': material, 'rect': r, 'slots': slots, 'face': face,
         'pick': [R(pick[0]), R(pick[1])], 'label': label or material}
    if dest:
        p['dest'] = dest
    if role:
        p['role'] = role
    if load:
        p['load'] = load
    s['piles'].append(p)
    aisles.ob(r, pid)
    aisles.add('pile:' + pid, *pick)
    return p

def line(s, lid, kind, x0, x1, zc, aisles, label, stations, w=2.4):
    r = rect(x0, zc - w / 2, x1, zc + w / 2)
    L = {'id': lid, 'kind': kind, 'from': [R(x0), R(zc)], 'to': [R(x1), R(zc)], 'rect': r,
         'label': label, 'stations': [], 'light': [R(x1 - 1.2), 3.2, R(zc - 0.9)],
         'proto': 'line_%s_%d' % (kind, int(math.floor(x1 - x0 + 0.5)))}   # the one key both Blender and the page use
    aisles.ob(r, lid)
    aisles.add('line_in:' + lid, x0 - 1.4, zc)
    aisles.add('line_out:' + lid, x1 + 1.4, zc)
    aisles.add('line_pack:' + lid, x0 + (x1 - x0) * 0.72, zc + w / 2 + 1.0)
    for i, (fx, side) in enumerate(stations):
        px, pz = x0 + (x1 - x0) * fx, zc + side * (w / 2 + 0.75)
        L['stations'].append([R(px), R(pz)])
        aisles.add('st:%s:%d' % (lid, i), px, pz)
    s['lines'].append(L)
    return L

def table(s, tid, kind, x0, z0, x1, z1, aisles, crew_side='both', n_each=2):
    """work table with crew stations on its long sides; points of interest table_in / table_out at its ends."""
    r = rect(x0, z0, x1, z1)
    t = {'id': tid, 'kind': kind, 'rect': r, 'stations': []}
    aisles.ob(r, tid)
    sides = ([r[1] - 0.8] if crew_side in ('both', 'N') else []) + ([r[3] + 0.8] if crew_side in ('both', 'S') else [])
    k = 0
    for zz in sides:
        for i in range(n_each):
            px = r[0] + (r[2] - r[0]) * (i + 0.5) / n_each
            t['stations'].append([R(px), R(zz)])
            aisles.add('st:%s:%d' % (tid, k), px, zz)
            k += 1
    aisles.add('table_in:' + tid, r[0] - 1.2, (r[1] + r[3]) / 2)
    aisles.add('table_out:' + tid, r[2] + 1.2, (r[1] + r[3]) / 2)
    s['tables'].append(t)
    return t

def parking(s, r, rows, door_out):
    """car stalls in rows along x."""
    spots = []
    x0, z0, x1, z1 = r
    n = int((x1 - x0 - 1) // 2.6)
    for ri in range(rows):
        zz = z0 + 2.6 + ri * 5.4 if rows > 1 else (z0 + z1) / 2
        for i in range(n):
            spots.append([R(x0 + 1.8 + i * 2.6), R(zz), R(math.pi / 2 if ri % 2 == 0 else -math.pi / 2)])
    s['parking'].append({'rect': r, 'spots': spots, 'door': door_out})

def door(s, did, wall, x, z, aisles):
    n = {'W': (-1, 0), 'E': (1, 0), 'N': (0, -1), 'S': (0, 1)}[wall]
    s['doors'].append({'id': did, 'pos': [R(x), R(z)], 'out': [R(x + n[0] * 2.4), R(z + n[1] * 2.4)],
                       'in': [R(x - n[0] * 1.6), R(z - n[1] * 1.6)], 'wall': wall})
    aisles.add('door:' + did, x - n[0] * 1.6, z - n[1] * 1.6)

def zone(s, zid, step, r, kind, label):
    s['zones'].append({'id': zid, 'step': step, 'rect': r, 'kind': kind, 'label': label})

def rack_pairs(s, x0, x1, z_starts, aisles, rid_prefix='R'):
    """back-to-back rack pairs along x; each pair 2.2 deep; 2 pallet slots per bay and level, 3 levels."""
    BAY = 2.7
    nb = int((x1 - x0) // BAY)
    allslots = []
    for k, zs in enumerate(z_starts):
        for face, zr in (('N', zs), ('S', zs + 1.1)):
            r = rect(x0, zr, x0 + nb * BAY, zr + 1.1)
            rack = {'id': '%s%d%s' % (rid_prefix, k, face), 'rect': r, 'bays': nb, 'face': face, 'levels': 3}
            s['racks'].append(rack)
            aisles.ob(r, rack['id'])
            pz = zr - 1.9 if face == 'N' else zr + 1.1 + 1.9
            for b in range(nb):
                bx = x0 + BAY * (b + 0.5)
                aisles.add('bay:%s:%d' % (rack['id'], b), bx, pz)
                for lv in range(3):
                    for q in (-0.66, 0.66):
                        allslots.append({'p': [R(bx + q), R(0.18 + lv * 1.42), R(zr + 0.55)],
                                         'bay': 'bay:%s:%d' % (rack['id'], b)})
    return allslots

# ----------------------------------------------------------------------------------------
# templates: each knows its footprint (size) and builds itself at (x0, z0) = campus top-left
# ----------------------------------------------------------------------------------------
class Depot:
    """Compact supplier depot. Several suppliers can share one (members); each truck still carries
    its own supplier name and PO. Gate on the east side."""
    W, H = 38.0, 22.0
    def __init__(self, sid, name, role, members=None, load='load_generic'):
        self.sid, self.name, self.role, self.members, self.load = sid, name, role, members or [sid], load
        self.gates = {'E'}
    def size(self):
        return self.W, self.H
    def build(self, board, x0, z0):
        sid = self.sid
        zc = z0 + self.H / 2
        s = base_site(sid, self.name, 'supplier', 'partner', rect(x0, z0, x0 + self.W, z0 + self.H))
        s['role'] = self.role
        s['members'] = self.members
        s['compact'] = True
        br = rect(x0 + 2, zc - 7, x0 + 16, zc + 7)
        building(s, sid + '_b', br, 'supplier', 4.4)
        ai = Aisles(br)
        board.gate(s, sid + '_g', 'E', x0 + self.W, zc)
        s['yards'].append({'rect': rect(x0 + 16, z0, x0 + self.W, z0 + self.H)})
        dock(s, sid + '_d1', 'E', x0 + 16, zc - 3.5, 'out', sid + '_b')
        dock(s, sid + '_d2', 'E', x0 + 16, zc + 3.5, 'out', sid + '_b')
        slot(s, x0 + 27, zc + 9.4, 'x')
        pile(s, sid + '_stock', 'depot', x0 + 3.4, zc - 5.2, 3, 8, 2, 'E', ai, label='stock', load=self.load)
        ai.v(x0 + 11.2)
        ai.add('dock_in:%s_d1' % sid, x0 + 14.4, zc - 3.5); ai.add('dock_in:%s_d2' % sid, x0 + 14.4, zc + 3.5)
        ai.h(zc - 3.5); ai.h(zc + 3.5)
        s['aisle'] = ai.build(sid)
        s['label'] = [R(x0 + 9), 6.5, R(zc)]
        return s

class Endpoint:
    """Compact customer end point: its trucks start and finish here; what happens inside is out of scope.
    Gate on the west side."""
    W, H = 44.0, 20.0
    def __init__(self, sid, name, role):
        self.sid, self.name, self.role = sid, name, role
        self.gates = {'W'}
    def size(self):
        return self.W, self.H
    def build(self, board, x0, z0):
        sid = self.sid
        zc = z0 + self.H / 2
        s = base_site(sid, self.name, 'customer', 'customer', rect(x0, z0, x0 + self.W, z0 + self.H))
        s['role'] = self.role
        s['compact'] = True
        building(s, sid + '_b', rect(x0 + 26, zc - 6, x0 + 42, zc + 6), 'dc', 4.6)
        board.gate(s, sid + '_g', 'W', x0, zc)
        s['yards'].append({'rect': rect(x0 + 2, z0, x0 + 26, z0 + self.H)})
        slot(s, x0 + 14, zc - 5, 'x'); slot(s, x0 + 14, zc + 5, 'x')
        s['label'] = [R(x0 + 34), 6.0, R(zc)]
        return s

DEFAULT_STATIONS = [(0.08, 1), (0.62, 1), (0.8, 1), (0.93, 1)]

class Plant:
    """Own plant or co-manufacturer.
    lines:     [(line_id, kind, label)] or dicts with 'stations'; kind picks the Blender line recipe
    materials: [(pile_id, material_id, label)]; stock piles, split over two columns
    fg:        [(pile_id, dest_node, label)]; finished-goods staging per destination
    steps:     (stock_zone_step, line_zone_step), the process-map numbers on the badges"""
    YARD = 34.0
    def __init__(self, sid, name, lines, materials, fg, short=None, kind='plant', owner='client',
                 docks_in=3, docks_out=3, steps=('2.1', '3.1'), line_len=30.0, tanks=2, parking_rows=2, h=6.4):
        self.sid, self.name, self.short, self.kind, self.owner = sid, name, short or name, kind, owner
        self.lines = [l if isinstance(l, dict) else {'id': l[0], 'kind': l[1], 'label': l[2]} for l in lines]
        self.materials, self.fg = materials, fg
        self.docks_in, self.docks_out, self.steps, self.L = docks_in, docks_out, steps, line_len
        self.tanks, self.parking_rows, self.h = tanks, parking_rows, h
        self.gates = {'W', 'E'}
        na = (len(materials) + 1) // 2
        self.colA, self.colB = materials[:na], materials[na:]
        rows = max(len(self.colA), len(self.colB), len(fg))
        self.BW = self.L + 38.0
        self.BD = max(rows * 7.4 + 1.0, len(self.lines) * 5.5 + 4.0, max(docks_in, docks_out) * 10.0 + 2.0) + 3.0
        self.PH = 3.0 + (self.parking_rows * 5.4 + 3.0 if self.parking_rows else 0) + 3.0
    def size(self):
        return self.BW + 2 * self.YARD, 12.0 + self.BD + self.PH
    def build(self, board, cx0, cz0):
        sid, L = self.sid, self.L
        W, H = self.size()
        s = base_site(sid, self.name, self.kind, self.owner, rect(cx0, cz0, cx0 + W, cz0 + H), short=self.short)
        x0, z0 = cx0 + self.YARD, cz0 + 12.0
        x1, z1 = x0 + self.BW, z0 + self.BD
        B = rect(x0, z0, x1, z1)
        building(s, sid + '_b', B, 'plant', self.h)
        ai = Aisles(B)
        zm = (z0 + z1) / 2
        board.gate(s, sid + '_gw', 'W', cx0, zm)
        board.gate(s, sid + '_ge', 'E', cx0 + W, zm)
        s['yards'] += [{'rect': rect(cx0, cz0, x0, cz0 + H)}, {'rect': rect(x1, cz0, cx0 + W, cz0 + H)}]
        def spread(n, a, b):
            return [a + (b - a) * (i + 0.5) / n for i in range(n)]
        for i, z in enumerate(spread(self.docks_in, z0 + 4, z1 - 4)):
            dock(s, '%s_in%d' % (sid, i + 1), 'W', x0, R(z), 'in', sid + '_b')
        for i, z in enumerate(spread(self.docks_out, z0 + 4, z1 - 4)):
            dock(s, '%s_out%d' % (sid, i + 1), 'E', x1, R(z), 'out', sid + '_b')
        for z in spread(4, cz0 + 8, cz0 + H - 8):
            slot(s, cx0 + 4, R(z), 'z'); slot(s, cx0 + W - 4, R(z), 'z')
        # x structure (from the west wall): aisle, column A (faces east), aisle, column B (faces west),
        # aisle, lines, aisle, finished-goods piles (face west), aisle
        xW1, xA, xW2, xB, xW3 = x0 + 2.4, x0 + 4.0, x0 + 11.6, x0 + 13.8, x0 + 21.0
        xl0 = x0 + 23.5
        xl1 = xl0 + L
        xE1 = xl1 + 2.1
        xF = xE1 + 2.0
        xE2 = xE1 + 10.0
        rows = [z0 + 2.2 + 7.4 * k for k in range(max(len(self.colA), len(self.colB), len(self.fg), 1))]
        for (pid, mat, lab), z in zip(self.colA, rows):
            pile(s, pid, mat, xA, z, 4, 3, 2, 'E', ai, label=lab)
        for (pid, mat, lab), z in zip(self.colB, rows):
            pile(s, pid, mat, xB, z, 4, 3, 2, 'W', ai, label=lab)
        for (pid, dest, lab), z in zip(self.fg, rows):
            pile(s, pid, 'fg', xF, z, 4, 3, 2, 'W', ai, label=lab, dest=dest)
        n = len(self.lines)
        lz = [z0 + 4.6 + 5.5 * k + (self.BD - 9.2 - 5.5 * (n - 1)) / 2 for k in range(n)]
        for k, (spec, zc) in enumerate(zip(self.lines, lz)):
            line(s, spec['id'], spec['kind'], xl0, xl1, R(zc), ai, spec['label'], spec.get('stations', DEFAULT_STATIONS))
        for x in (xW1, xW2, xW3, xE1, xE2):
            ai.v(x)
        ai.h(z0 + 1.6); ai.h(z1 - 1.6)
        used = len(rows)
        for r0 in rows[:-1][:used]:
            ai.h(R(r0 + 3.9 + 1.75))
        hz = set()
        for zc in lz:
            hz.add(R(zc - 2.75)); hz.add(R(zc + 2.75))
        for z in sorted(hz):
            if z0 + 1.0 < z < z1 - 1.0:
                ai.h(z, xW3, xE1)
        for d in s['docks']:
            ai.add('dock_in:' + d['id'], *d['inside'])
        xd = R((xl0 + xl1) / 2)
        door(s, sid + '_door', 'S', xd, z1, ai)
        s['aisle'] = ai.build(sid)
        if self.parking_rows:
            parking(s, rect(x0 + 4, z1 + 3, x1 - 4, z1 + 3 + self.parking_rows * 5.4 + 1.0), self.parking_rows, [xd, z1 + 2.4])
        last = rows[max(len(self.colA), len(self.colB)) - 1] if self.materials else z0 + 6
        zone(s, sid + '_mat', self.steps[0], rect(xA - 0.6, z0 + 1.2, xB + 5.8, last + 4.6), 'stock', '%s materials + packaging' % self.short)
        zone(s, sid + '_lines', self.steps[1], rect(xl0 - 0.8, lz[0] - 2.2, xl1 + 0.8, lz[-1] + 2.2), 'work', '%s lines' % self.short)
        s['label'] = [R((x0 + x1) / 2), 9.5, R(z0 - 6.0)]
        s['props'] += [['booth', R(cx0 + 3.6), R(zm - 5.2), 0], ['booth', R(cx0 + W - 3.6), R(zm - 5.2), 0]]
        s['tanks'] = [[R(x1 + 6 + 6 * i), R(cz0 + 6.0), 2.2, 7.0] for i in range(self.tanks)]
        return s

class Warehouse:
    """DC or 3PL warehouse: inbound docks west, racks, staging piles for orders, outbound docks east."""
    YARD = 34.0
    def __init__(self, sid, name, step, short=None, owner='partner', rack_rows=7, staging=6, h=7.6, work_tables=0, kit_step=None):
        """work_tables: kitting tables in a band along the south wall (zone <id>_kit, step kit_step)."""
        self.sid, self.name, self.step, self.short, self.owner = sid, name, step, short or name, owner
        self.rack_rows, self.staging, self.h = rack_rows, staging, h
        self.work_tables, self.kit_step = min(3, work_tables), kit_step or step
        self.gates = {'W', 'E'}
        self.BW = 56.0
        self.BD = max(rack_rows * 5.8 + 6.0, staging * 7.4 + 6.0, 48.0) + (14.0 if work_tables else 0.0)
    def size(self):
        return self.BW + 2 * self.YARD, 12.0 + self.BD + 18.0
    def build(self, board, cx0, cz0):
        sid = self.sid
        W, H = self.size()
        s = base_site(sid, self.name, 'warehouse', self.owner, rect(cx0, cz0, cx0 + W, cz0 + H), short=self.short)
        x0, z0 = cx0 + self.YARD, cz0 + 12.0
        x1, z1 = x0 + self.BW, z0 + self.BD
        WB = rect(x0, z0, x1, z1)
        building(s, sid + '_b', WB, 'warehouse', self.h)
        zm = (z0 + z1) / 2
        board.gate(s, sid + '_gw', 'W', cx0, zm)
        board.gate(s, sid + '_ge', 'E', cx0 + W, zm)
        s['yards'] += [{'rect': rect(cx0, cz0, x0, cz0 + H)}, {'rect': rect(x1, cz0, cx0 + W, cz0 + H)}]
        dz = [zm - 18, zm - 8, zm + 8, zm + 18]
        for i, z in enumerate(dz):
            dock(s, '%s_in%d' % (sid, i + 1), 'W', x0, R(z), 'in', sid + '_b')
            dock(s, '%s_out%d' % (sid, i + 1), 'E', x1, R(z), 'out', sid + '_b')
        for z in (zm - 30, zm - 16, zm + 16, zm + 30):
            if cz0 + 7 < z < cz0 + H - 7:
                slot(s, cx0 + 4, R(z), 'z'); slot(s, cx0 + W - 4, R(z), 'z')
        ai = Aisles(WB)
        band = 14.0 if self.work_tables else 0.0          # the kitting band along the south wall
        zs, z = [], z0 + 4.0
        while len(zs) < self.rack_rows and z + 2.2 <= z1 - band - 5.4:
            zs.append(R(z)); z += 5.8
        s['rackSlots'] = rack_pairs(s, x0 + 12.0, x0 + 42.0, zs, ai, rid_prefix=sid[:2].upper())
        for k in range(self.staging):
            zz = z0 + 4.0 + 7.4 * k
            if zz + 3.9 > z1 - band - 2.0:
                break
            pile(s, '%s_OUT%d' % (sid.upper(), k + 1), 'staging', x0 + 46.4, R(zz), 4, 3, 2, 'W', ai, label='Staged for pickup', role='staging')
        ai.v(x0 + 2.6); ai.v(x0 + 9.0); ai.v(x0 + 44.4); ai.v(x0 + 53.8)
        ai.h(z0 + 1.6); ai.h(z1 - 1.6)
        for zz in zs:
            ai.h(R(zz - 1.9), x0 + 9.0, x0 + 44.4)
            ai.h(R(zz + 2.2 + 1.9), x0 + 9.0, x0 + 44.4)
        if self.work_tables:
            sz = z1 - 7.6
            xs_t = [x0 + 13.0 + 10.0 * i for i in range(self.work_tables)]
            for i, x in enumerate(xs_t):
                table(s, '%s_KT%d' % (sid.upper(), i + 1), 'kit', x, sz - 1.4, x + 7.0, sz + 1.4, ai, 'both', 2)
            ai.h(R(sz - 4.2), x0 + 2.6, x0 + 53.8); ai.h(R(sz + 4.2), x0 + 2.6, x0 + 53.8)
            for x in xs_t + [xs_t[-1] + 10.0]:
                ai.v(R(x - 1.6), R(sz - 4.2), R(sz + 4.2))
            zone(s, sid + '_kit', self.kit_step, rect(x0 + 9.4, sz - 5.4, x0 + 50.0, sz + 5.0), 'kit', '%s kitting' % self.short)
        for d in s['docks']:
            ai.add('dock_in:' + d['id'], *d['inside'])
        door(s, sid + '_door', 'S', R(x0 + 28), z1, ai)
        s['aisle'] = ai.build(sid)
        parking(s, rect(x0 + 4, z1 + 3, x1 - 4, z1 + 15), 2, [R(x0 + 28), z1 + 2.4])
        zone(s, sid + '_zone', self.step, rect(x0 + 1.6, z0 + 0.6, x1 - 2.2, z1 - 0.6 - (band + 1.0 if band else 0.0)), 'dc', self.name)
        s['label'] = [R((x0 + x1) / 2), 10.0, R(z0 - 6.0)]
        s['props'] += [['booth', R(cx0 + 3.6), R(zm - 5.2), 0], ['booth', R(cx0 + W - 3.6), R(zm - 5.2), 0]]
        return s

# ----------------------------------------------------------------------------------------
# the board: columns in flow order, a road grid between them, laybys, scenery, output
# ----------------------------------------------------------------------------------------
class Column:
    def __init__(self, step, title, gap=26.0, spread=False):
        self.step, self.title, self.gap, self.spread = step, title, gap, spread
        self.items = []
    def add(self, item):
        self.items.append(item)
        return item
    def size(self):
        w = max(it.size()[0] for it in self.items)
        h = sum(it.size()[1] for it in self.items) + self.gap * (len(self.items) - 1)
        return w, h

class Board:
    ROAD_GAP = 26.0          # between columns: a 10-wide road plus margins

    def __init__(self, seed=7):
        self.columns = []
        self.sites = []
        self.highways = {}
        self.road_points = {}
        self.access = []
        self.truck_stops = []
        self.rng = random.Random(seed)

    def column(self, step, title, gap=26.0, spread=False):
        c = Column(step, title, gap, spread)
        self.columns.append(c)
        return c

    # ---------------- roads
    def highway(self, hid, axis, fixed, a, b):
        self.highways[hid] = (axis, R(fixed), R(a), R(b))
        self.road_points[hid] = set()
        if axis == 'x':
            self._hw_point(hid, a, fixed); self._hw_point(hid, b, fixed)
        else:
            self._hw_point(hid, fixed, a); self._hw_point(hid, fixed, b)

    def _hw_point(self, hid, x, z):
        self.road_points[hid].add((R(x), R(z)))

    def gate(self, s, gid, wall, x, z):
        """a gate on the campus wall, joined by an access road to the column's side road."""
        n = {'W': (-1, 0), 'E': (1, 0), 'N': (0, -1), 'S': (0, 1)}[wall]
        out = (x + n[0] * 3.0, z + n[1] * 3.0)
        inn = (x - n[0] * 4.0, z - n[1] * 4.0)
        hid = self._side_road[(s['id'], wall)]
        axis, fixed, a, b = self.highways[hid]
        j = (fixed, out[1]) if axis == 'z' else (out[0], fixed)
        self._hw_point(hid, *j)
        self.access.append(([R(out[0]), R(out[1])], [R(j[0]), R(j[1])], hid))
        g = {'id': gid, 'wall': wall, 'pos': [R(x), R(z)], 'out': [R(out[0]), R(out[1])],
             'in': [R(inn[0]), R(inn[1])], 'road': [R(j[0]), R(j[1])], 'hw': hid}
        s['gates'].append(g)
        return g

    def truck_stop(self, tid, hid, x0, x1, side):
        """layby on the shoulder of an x-highway (side -1 north, +1 south): solo drivers rest here."""
        axis, fixed, a, b = self.highways[hid]
        zc = fixed + side * 8.6
        self._hw_point(hid, x0 + 3, fixed); self._hw_point(hid, x1 - 3, fixed)
        slots = [[R(x0 + 10 + i * ((x1 - x0 - 20) / 2.0)), R(zc), 0.0] for i in range(3)]
        self.truck_stops.append({'id': tid, 'pad': rect(x0, zc - 3.2, x1, zc + 3.2), 'entry': [R(x0 + 3), R(fixed)],
                                 'exit': [R(x1 - 3), R(fixed)], 'in': [R(x0 + 5), R(zc)], 'out': [R(x1 - 5), R(zc)],
                                 'slots': slots, 'highway': hid})

    # ---------------- placement + build
    def build(self, out_dir, columns_z_text=None):
        cols = self.columns
        # x: columns left to right with a road gap between neighbours
        xs, x = [], 0.0
        for c in cols:
            w, h = c.size()
            xs.append((x, x + w))
            x += w + self.ROAD_GAP
        H = max(c.size()[1] for c in cols)
        top = -H / 2
        # vertical side roads between columns
        roads_x = [(xs[i][1] + xs[i + 1][0]) / 2 for i in range(len(cols) - 1)]
        z_top, z_bot = top - 18.0, top + H + 18.0
        for i, rx in enumerate(roads_x):
            self.highway('V%d' % (i + 1), 'z', rx, z_top, z_bot)
        x_left, x_right = xs[0][0] - 16.0, xs[-1][1] + 16.0
        self.highway('H_N', 'x', z_top, x_left, x_right)
        self.highway('H_S', 'x', z_bot, x_left, x_right)
        # which road each site's gates use, then place and build the sites
        self._side_road = {}
        placed = []
        for ci, c in enumerate(cols):
            w, h = c.size()
            sizes = [it.size() for it in c.items]
            if c.spread and len(c.items) > 1:
                gap = (H - sum(sz[1] for sz in sizes)) / (len(c.items) - 1)
                z = top
            else:
                gap = c.gap
                z = top + (H - h) / 2
            for it, (iw, ih) in zip(c.items, sizes):
                cx0 = xs[ci][0] + (w - iw) / 2
                for wall in it.gates:
                    ri = ci - 1 if wall == 'W' else ci
                    if ri < 0 or ri >= len(roads_x):
                        raise SystemExit('site %s needs a road on its %s side' % (it.sid, wall))
                    self._side_road[(it.sid, wall)] = 'V%d' % (ri + 1)
                placed.append((it, cx0, z, ci))
                z += ih + gap
        # east-west connectors in the gaps between stacked sites that have roads on both sides
        k = 0
        for ci, c in enumerate(cols):
            if not (0 < ci < len(cols) - 1) or c.spread:
                continue
            items = [p for p in placed if p[3] == ci]
            for a, b in zip(items, items[1:]):
                zg = (a[2] + a[0].size()[1] + b[2]) / 2
                if b[2] - (a[2] + a[0].size()[1]) >= 16:
                    k += 1
                    self.highway('H_M%d' % k, 'x', zg, roads_x[ci - 1], roads_x[ci])
        # intersections
        for h1, (ax1, f1, a1, b1) in self.highways.items():
            for h2, (ax2, f2, a2, b2) in self.highways.items():
                if ax1 == 'x' and ax2 == 'z' and a1 - 1e-6 <= f2 <= b1 + 1e-6 and a2 - 1e-6 <= f1 <= b2 + 1e-6:
                    self._hw_point(h1, f2, f1); self._hw_point(h2, f2, f1)
        for it, cx0, cz0, ci in placed:
            s = it.build(self, R(cx0), R(cz0))
            s['column'] = ci
            self.sites.append(s)
        # laybys on the outer highways, over the middle columns
        n = 0
        for ci in range(1, len(cols) - 1):
            a, b = xs[ci]
            mid = (a + b) / 2
            n += 1; self.truck_stop('ly_n%d' % n, 'H_N', R(mid - 32), R(mid + 32), -1)
            self.truck_stop('ly_s%d' % n, 'H_S', R(mid - 32), R(mid + 32), +1)
        exits = [('exit_nw', x_left, z_top), ('exit_ne', x_right, z_top), ('exit_sw', x_left, z_bot), ('exit_se', x_right, z_bot)]
        board = rect(x_left, z_top - 20.0, x_right, z_bot + 40.0)
        text_band = rect(x_left, z_bot + 16.0, x_right, z_bot + 40.0)
        column_titles = [{'step': c.step, 'title': c.title, 'x': R((xs[i][0] + xs[i][1]) / 2)} for i, c in enumerate(cols)]
        self._finish(out_dir, board, text_band, column_titles, R(z_bot + 28.0), exits)

    def _finish(self, out_dir, BOARD, TEXT_BAND, COLUMNS, columnZ, EXITS):
        nodes, nidx, edges = [], {}, []
        def rn(p):
            k = (R(p[0]), R(p[1]))
            if k not in nidx:
                nidx[k] = len(nodes)
                nodes.append([k[0], k[1]])
            return nidx[k]
        for hid, (axis, fixed, a, b) in self.highways.items():
            pts = sorted(self.road_points[hid], key=lambda p: p[0] if axis == 'x' else p[1])
            for p, q in zip(pts, pts[1:]):
                edges.append([rn(p), rn(q), 'hw', hid])
        for site in self.sites:
            for g in site['gates']:
                a, b, c = rn(g['road']), rn(g['out']), rn(g['in'])
                edges.append([a, b, 'access', site['id']])
                edges.append([b, c, 'gate', site['id']])
                g['roadNode'], g['outNode'], g['inNode'] = a, b, c
        exits = {eid: rn((x, z)) for eid, x, z in EXITS}
        for ts in self.truck_stops:
            ts['entryNode'], ts['exitNode'] = rn(ts['entry']), rn(ts['exit'])
        # scenery: trees off the campuses, roads and the text band; lamps along the highways; cars on stalls
        occupied = [s['campus'] for s in self.sites] + [ts['pad'] for ts in self.truck_stops]
        def on_road(x, z, m):
            for hid, (axis, fixed, a, b) in self.highways.items():
                if axis == 'x' and a - m <= x <= b + m and abs(z - fixed) < HW_WIDTH / 2 + m:
                    return True
                if axis == 'z' and a - m <= z <= b + m and abs(x - fixed) < HW_WIDTH / 2 + m:
                    return True
            for o, j, hid in self.access:
                if inside(rect(o[0], o[1], j[0], j[1]), x, z, ACCESS_WIDTH / 2 + m):
                    return True
            return False
        rnd = self.rng
        area = (BOARD[2] - BOARD[0]) * (BOARD[3] - BOARD[1])
        want = int(area / 520)
        trees, tries = [], 0
        while len(trees) < want and tries < 60000:
            tries += 1
            x = rnd.uniform(BOARD[0] + 4, BOARD[2] - 4)
            z = rnd.uniform(BOARD[1] + 4, BOARD[3] - 4)
            if any(inside(r, x, z, 3.0) for r in occupied) or inside(TEXT_BAND, x, z, 0) or on_road(x, z, 3.5):
                continue
            if any((x - t[1]) ** 2 + (z - t[2]) ** 2 < 16 for t in trees):
                continue
            trees.append(['tree' if rnd.random() < 0.7 else 'pine', R(x), R(z), R(rnd.uniform(0, 6.28)), R(rnd.uniform(0.75, 1.35))])
        lamps = []
        for hid, (axis, fixed, a, b) in self.highways.items():
            t = a + 12
            while t < b - 6:
                x, z = (t, fixed - 7.0) if axis == 'x' else (fixed + 7.0, t)
                if not any(inside(r, x, z, 1.0) for r in occupied) and not on_road(x, z, 0.5):
                    lamps.append(['lamp', R(x), R(z), 0])
                t += 34
        cars = []
        for site in self.sites:
            for pk in site['parking']:
                for sp in pk['spots']:
                    cars.append(['car', sp[0], sp[1], sp[2], rnd.randint(0, 7)])
        layout = {
            'version': 2,
            'board': BOARD, 'textBand': TEXT_BAND, 'columns': COLUMNS, 'columnZ': columnZ,
            'planning': None,
            'roads': {'nodes': nodes, 'edges': edges, 'hwWidth': HW_WIDTH, 'accessWidth': ACCESS_WIDTH,
                      'highways': {k: list(v) for k, v in self.highways.items()},
                      'access': self.access, 'exits': exits, 'truckStops': self.truck_stops},
            'sites': self.sites,
            'scenery': {'trees': trees, 'lamps': lamps, 'cars': cars},
        }
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, 'layout.json'), 'w') as f:
            json.dump(layout, f, separators=(',', ':'))
        self._svg(out_dir, BOARD, trees)
        print('sites', len(self.sites), 'road nodes', len(nodes), 'edges', len(edges), 'trees', len(trees), 'cars', len(cars),
              'board %.0f x %.0f' % (BOARD[2] - BOARD[0], BOARD[3] - BOARD[1]))
        for site in self.sites:
            if site.get('aisle'):
                print(' %-14s aisle nodes %3d edges %3d poi %3d piles %2d lines %d docks %d' % (
                    site['id'], len(site['aisle']['nodes']), len(site['aisle']['edges']), len(site['aisle']['poi']),
                    len(site['piles']), len(site['lines']), len(site['docks'])))

    def _svg(self, out_dir, BOARD, trees):
        S = 2.0
        W = (BOARD[2] - BOARD[0]) * S
        H = (BOARD[3] - BOARD[1]) * S
        X = lambda x: (x - BOARD[0]) * S
        Z = lambda z: (z - BOARD[1]) * S
        out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" style="background:#dfe8d5;font-family:sans-serif">' % (W, H, W, H)]
        def rr(r, fill, stroke='none', sw=0.5, op=1):
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="%s" stroke-width="%s" opacity="%s"/>' % (X(r[0]), Z(r[1]), (r[2]-r[0])*S, (r[3]-r[1])*S, fill, stroke, sw, op))
        def ln(a, b, col, w):
            out.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%s"/>' % (X(a[0]), Z(a[1]), X(b[0]), Z(b[1]), col, w))
        for hid, (axis, fixed, a, b) in self.highways.items():
            rr(rect(a, fixed - 5, b, fixed + 5) if axis == 'x' else rect(fixed - 5, a, fixed + 5, b), '#555')
        for o, j, hid in self.access:
            ln(o, j, '#777', ACCESS_WIDTH * S)
        for ts in self.truck_stops:
            rr(ts['pad'], '#999')
        for site in self.sites:
            c = {'client': '#a9d0d4', 'partner': '#e8e2d6', 'customer': '#dde3ea'}.get(site['owner'], '#eee')
            rr(site['campus'], c, '#666', 1)
            for y in site['yards']:
                rr(y['rect'], '#bbb', 'none', 0, 0.6)
            for pk in site['parking']:
                rr(pk['rect'], '#aaa', 'none', 0, 0.7)
            for b in site['buildings']:
                rr(b['rect'], '#fff', '#333', 1.2)
            for p in site['piles']:
                rr(p['rect'], '#d9b38c', '#8a6', 0.5)
            for L in site['lines']:
                rr(L['rect'], '#7a7', '#353', 0.5)
            for rk in site['racks']:
                rr(rk['rect'], '#46a', 'none')
            for d in site['docks']:
                px, pz, yaw = d['pose']
                dx, dz = math.cos(yaw), -math.sin(yaw)
                ln((px - dx * 6.2, pz - dz * 6.2), (px + dx * 6.2, pz + dz * 6.2), '#c33' if d['kind'] == 'in' else '#36c', 2.6 * S)
            for sl in site['slots']:
                dx, dz = math.cos(sl[2]), -math.sin(sl[2])
                ln((sl[0] - dx * 6.2, sl[1] - dz * 6.2), (sl[0] + dx * 6.2, sl[1] + dz * 6.2), '#c90', 2.6 * S)
            for g in site['gates']:
                ln(g['out'], g['in'], '#f0f', 2)
            ag = site.get('aisle')
            if ag:
                for a, b in ag['edges']:
                    ln(ag['nodes'][a], ag['nodes'][b], '#e33', 0.6)
            for zn in site['zones']:
                rr(zn['rect'], 'none', '#0a0', 1.2)
            out.append('<text x="%.1f" y="%.1f" font-size="10" fill="#222">%s</text>' % (X(site['campus'][0] + 1), Z(site['campus'][1] + 4), site['short']))
        for t in trees:
            out.append('<circle cx="%.1f" cy="%.1f" r="2.5" fill="#7a9"/>' % (X(t[1]), Z(t[2])))
        out.append('</svg>')
        with open(os.path.join(out_dir, 'layout_top.svg'), 'w') as f:
            f.write('\n'.join(out))
