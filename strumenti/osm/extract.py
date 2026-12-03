#!/usr/bin/env python3
"""Estrae dalla mappa OSM dell'Italia la rete stradale per camion.
Pass 1: conta l'uso dei nodi nelle strade (per trovare gli incroci).
Pass 2: con le coordinate, spezza le strade agli incroci e scrive gli archi."""
import osmium, numpy as np, re, sys, math, pickle, os

PBF = sys.argv[1]
OUT = sys.argv[2]

CLS = {'motorway':0,'motorway_link':0,'trunk':1,'trunk_link':1,'primary':2,'primary_link':2,
       'secondary':3,'secondary_link':3,'tertiary':4,'tertiary_link':4,
       'unclassified':5,'residential':6,'living_street':7,'service':8}
LINK = lambda h: h.endswith('_link')
NOACC = {'no','private','agricultural','forestry','delivery_no','permit'}

def num(v):
    if v is None: return None
    v = v.strip().lower().replace(',', '.')
    m = re.match(r"^(\d+(?:\.\d+)?)\s*(m|t|kg|ft|')?", v)
    if not m:
        m2 = re.match(r"^(\d+)'\s*(\d+)\"?", v)
        if m2: return (int(m2.group(1))*12+int(m2.group(2)))*0.0254
        return None
    x = float(m.group(1)); u = m.group(2)
    if u == 'kg': x /= 1000
    if u in ('ft', "'"): x *= 0.3048
    return x

def speed(v):
    if not v: return None
    m = re.match(r"^(\d+)", v.strip())
    if m: return int(m.group(1))
    if 'motorway' in v: return 130
    if 'urban' in v: return 50
    if 'rural' in v: return 90
    return None

def truck_flags(t, hw):
    """0 ok, 1 vietato ai camion, 2 solo destinazione"""
    acc = t.get('access'); mv = t.get('motor_vehicle') or t.get('vehicle')
    hgv = t.get('hgv') or t.get('goods')
    if hgv in ('no',): return 1
    if hgv in ('destination','delivery','local'): return 2
    if hgv in ('yes','designated'): return 0
    if mv in NOACC or acc in NOACC: return 1
    if mv == 'destination' or acc == 'destination': return 2
    return 0

class P1(osmium.SimpleHandler):
    def __init__(s):
        super().__init__(); s.refs = []; s.n = 0
    def way(s, w):
        h = w.tags.get('highway')
        if h not in CLS: return
        if h == 'service' and w.tags.get('service') not in (None,): return
        r = [n.ref for n in w.nodes]
        s.refs.append(np.array(r, dtype=np.int64)); s.n += 1
        # estremi contano doppio: sono sempre nodi del grafo
        s.refs.append(np.array([r[0], r[-1]], dtype=np.int64))

if not os.path.exists(OUT + '.p1.npy'):
    p = P1(); p.apply_file(PBF)
    allr = np.concatenate(p.refs); del p.refs
    u, c = np.unique(allr, return_counts=True)
    keep = u[c >= 2]
    np.save(OUT + '.p1.npy', keep)
    print('ways', p.n, 'node refs', len(allr), 'graph nodes', len(keep), flush=True)
keep = np.load(OUT + '.p1.npy')

from array import array
def simplify(pts, tol):
    # Douglas-Peucker su coordinate in metri approssimati
    if len(pts) <= 2: return pts
    cy = math.cos(math.radians(pts[0][1]))
    keepm = [False]*len(pts); keepm[0] = keepm[-1] = True
    st = [(0, len(pts)-1)]
    while st:
        a, b = st.pop()
        ax, ay = pts[a][0]*cy*111320, pts[a][1]*110540; bx, by = pts[b][0]*cy*111320, pts[b][1]*110540
        dx, dy = bx-ax, by-ay; L2 = dx*dx+dy*dy
        best = -1; bd = tol
        for k in range(a+1, b):
            px, py = pts[k][0]*cy*111320, pts[k][1]*110540
            if L2 == 0: d = math.hypot(px-ax, py-ay)
            else:
                t = max(0, min(1, ((px-ax)*dx+(py-ay)*dy)/L2)); d = math.hypot(px-ax-t*dx, py-ay-t*dy)
            if d > bd: bd = d; best = k
        if best >= 0:
            keepm[best] = True; st.append((a, best)); st.append((best, b))
    return [p for p, k in zip(pts, keepm) if k]

class P2(osmium.SimpleHandler):
    def __init__(s):
        super().__init__()
        s.ea=array('q'); s.eb=array('q'); s.len=array('f'); s.cls=array('b'); s.flag=array('b'); s.mh=array('f'); s.mw=array('f'); s.ow=array('b'); s.sp=array('h')
        s.goff=array('q',[0]); s.gx=array('i'); s.gy=array('i'); s.nid=array('i'); s.names={}
        s.bad = 0
    def way(s, w):
        t = w.tags; h = t.get('highway')
        if h not in CLS: return
        if h == 'service' and t.get('service') is not None: return
        if t.get('area') == 'yes': return
        c = CLS[h]
        fl = truck_flags(t, h)
        mh = num(t.get('maxheight:physical')) or num(t.get('maxheight'))
        mw = None
        for k in ('maxweight:hgv','maxweight','maxweightrating:hgv','maxweightrating'):
            x = num(t.get(k))
            if x is not None: mw = x if mw is None else min(mw, x)
        ow = t.get('oneway'); o = 0
        if ow in ('yes','true','1') or t.get('junction') in ('roundabout','circular') or (h == 'motorway' and ow != 'no'): o = 1
        if ow == '-1': o = -1
        if ow == 'reversible': fl = 1
        sp = speed(t.get('maxspeed:hgv')) or speed(t.get('maxspeed'))
        nm = ' '.join(x for x in (t.get('ref'), t.get('name')) if x)
        ni = s.names.setdefault(nm, len(s.names))
        try:
            pts = [(n.ref, n.lon, n.lat) for n in w.nodes]
        except osmium.InvalidLocationError:
            s.bad += 1; return
        refs = np.fromiter((p[0] for p in pts), dtype=np.int64, count=len(pts))
        j = np.searchsorted(keep, refs); j[j >= len(keep)] = 0
        isn = keep[j] == refs; isn[0] = isn[-1] = True
        idx = np.nonzero(isn)[0]
        for a, b in zip(idx[:-1], idx[1:]):
            seg = [(x, y) for _, x, y in pts[a:b+1]]
            L = 0.0
            for (x1,y1),(x2,y2) in zip(seg[:-1], seg[1:]):
                L += math.hypot((x2-x1)*math.cos(math.radians((y1+y2)/2))*111320, (y2-y1)*110540)
            if L <= 0: continue
            s.ea.append(pts[a][0]); s.eb.append(pts[b][0]); s.len.append(L); s.cls.append(c)
            s.flag.append(fl); s.mh.append(mh or 0); s.mw.append(mw or 0); s.ow.append(o); s.sp.append(min(sp or 0, 32000)); s.nid.append(ni)
            for x, y in simplify(seg, 12):
                s.gx.append(round(x*1e6)); s.gy.append(round(y*1e6))
            s.goff.append(len(s.gx))

p2 = P2()
p2.apply_file(PBF, locations=True, idx='sparse_file_array,' + OUT + '.nodes.idx')
print('edges', len(p2.ea), 'bad', p2.bad, 'geom pts', len(p2.gx), flush=True)
np.savez(OUT + '.edges.npz', **{k: np.frombuffer(getattr(p2, k), dtype={'q':np.int64,'f':np.float32,'b':np.int8,'h':np.int16,'i':np.int32}[getattr(p2,k).typecode]) for k in ('ea','eb','len','cls','flag','mh','mw','ow','sp','goff','gx','gy','nid')})
names = [None]*len(p2.names)
for k, v in p2.names.items(): names[v] = k
with open(OUT + '.names.pkl', 'wb') as f: pickle.dump(names, f)
print('saved', flush=True)
