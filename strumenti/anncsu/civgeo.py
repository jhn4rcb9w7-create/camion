"""Geometria delle vie OSM per stimare dove sono i civici senza coordinate.
Uso: from civgeo import StreetGeo; G = StreetGeo(); G.paths(key_ids, bbox) -> lista di polilinee (lon, lat)"""
import heapq, math, pickle, re, collections
import numpy as np
import civnorm as cn

_REF = re.compile(r'^(?:[A-Z]{1,3}\d+[A-Za-z]*(?:/[A-Za-z0-9]+)?(?:;[^ ]+)?)\s+')


class StreetGeo:
    def __init__(self, path='/home/user/osm/it.edges.npz', names='/home/user/osm/it.names.pkl'):
        E = np.load(path)
        nid = E['nid']
        NAMES = pickle.load(open(names, 'rb'))
        self.KID = {}
        kn = np.full(len(NAMES), -1, np.int32); kc = np.full(len(NAMES), -1, np.int32)
        for i, nm in enumerate(NAMES):
            if not nm: continue
            ss = _REF.sub('', nm).strip()
            if not ss: continue
            k = cn.nkey(ss)
            if k: kn[i] = self.KID.setdefault(('n', k), len(self.KID))
            c2 = cn.core2(ss)
            if c2: kc[i] = self.KID.setdefault(('c', cn.ltype(ss), c2), len(self.KID))
        sel = np.nonzero((kn[nid] >= 0) | (kc[nid] >= 0))[0]
        goff = E['goff']
        self.ea = E['ea'][sel]; self.eb = E['eb'][sel]; self.len = E['len'][sel].astype(np.float64)
        self.kn = kn[nid[sel]]; self.kc = kc[nid[sel]]
        self.nid = nid[sel]
        self.NAMES = [(_REF.sub('', nm).strip() if nm else '') for nm in NAMES]
        g0 = goff[sel]; g1 = goff[sel + 1]
        # geometria compatta delle sole vie con nome
        cnt = (g1 - g0).astype(np.int64)
        self.goff = np.concatenate([[0], np.cumsum(cnt)])
        idx = np.concatenate([np.arange(a, b) for a, b in zip(g0, g1)]) if len(sel) else np.zeros(0, np.int64)
        self.gx = E['gx'][idx]; self.gy = E['gy'][idx]
        # punto medio di ogni arco per cercarli per riquadro (griglia 0.02 gradi)
        mx = (self.gx[self.goff[:-1]] + self.gx[self.goff[1:] - 1]) / 2e6
        my = (self.gy[self.goff[:-1]] + self.gy[self.goff[1:] - 1]) / 2e6
        self.mx, self.my = mx, my
        cell = (np.floor(mx / 0.02).astype(np.int64) * 100000 + np.floor(my / 0.02).astype(np.int64))
        o = np.argsort(cell, kind='stable')
        self.cell = cell[o]; self.order = o
        print('vie con nome: archi', len(sel), 'nomi', len(self.KID), flush=True)

    def in_box(self, x0, y0, x1, y1):
        """archi con il punto medio nel riquadro"""
        out = []
        for a in range(int(math.floor(x0 / 0.02)), int(math.floor(x1 / 0.02)) + 1):
            lo = np.searchsorted(self.cell, a * 100000 + int(math.floor(y0 / 0.02)), 'left')
            hi = np.searchsorted(self.cell, a * 100000 + int(math.floor(y1 / 0.02)), 'right')
            if hi > lo: out.append(self.order[lo:hi])
        if not out: return np.zeros(0, np.int64)
        e = np.concatenate(out)
        m = (self.mx[e] >= x0) & (self.mx[e] <= x1) & (self.my[e] >= y0) & (self.my[e] <= y1)
        return e[m]

    def index_box(self, x0, y0, x1, y1):
        """chiave -> archi, per un comune"""
        e = self.in_box(x0, y0, x1, y1)
        d = collections.defaultdict(list)
        for i in e:
            if self.kn[i] >= 0: d[int(self.kn[i])].append(int(i))
            if self.kc[i] >= 0: d[int(self.kc[i])].append(int(i))
        return d

    def edge_pts(self, i, rev=False):
        a, b = self.goff[i], self.goff[i + 1]
        p = list(zip(self.gx[a:b] / 1e6, self.gy[a:b] / 1e6))
        return p[::-1] if rev else p

    def components(self, edges):
        """archi -> componenti connesse: [(lunghezza totale, [archi])]"""
        par = {}
        def f(x):
            while par.setdefault(x, x) != x:
                par[x] = par[par[x]]; x = par[x]
            return x
        for i in edges:
            a, b = f(int(self.ea[i])), f(int(self.eb[i]))
            if a != b: par[a] = b
        comp = collections.defaultdict(list)
        for i in edges: comp[f(int(self.ea[i]))].append(i)
        out = [(float(sum(self.len[i] for i in c)), c) for c in comp.values()]
        out.sort(key=lambda t: -t[0])
        return out

    def longest_path(self, edges):
        """il percorso più lungo dentro un gruppo di archi connessi (asse della via): polilinea [(lon,lat)]"""
        adj = collections.defaultdict(list)
        for i in edges:
            a, b, L = int(self.ea[i]), int(self.eb[i]), float(self.len[i])
            adj[a].append((b, L, i, False)); adj[b].append((a, L, i, True))
        def far(src):
            dist = {src: 0.0}; prev = {}; h = [(0.0, src)]
            while h:
                d, u = heapq.heappop(h)
                if d > dist[u]: continue
                for v, L, i, rv in adj[u]:
                    nd = d + L
                    if nd < dist.get(v, 1e18): dist[v] = nd; prev[v] = (u, i, rv); heapq.heappush(h, (nd, v))
            t = max(dist, key=dist.get)
            return t, dist[t], prev
        s0 = int(self.ea[edges[0]])
        a, _, _ = far(s0)
        b, L, prev = far(a)
        # ricostruisci da a a b
        seq = []; u = b
        while u != a:
            p, i, rv = prev[u]; seq.append((i, rv)); u = p
        seq.reverse()
        pts = []
        for i, rv in seq:
            q = self.edge_pts(i, rv)
            pts.extend(q if not pts else q[1:])
        return pts, L


def cum(pts):
    c = [0.0]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        k = math.cos(math.radians((y0 + y1) / 2))
        c.append(c[-1] + math.hypot((x1 - x0) * k, y1 - y0) * 111195)
    return c


def at(pts, c, s):
    """punto alla distanza s lungo la polilinea"""
    if s <= 0: return pts[0]
    if s >= c[-1]: return pts[-1]
    j = max(1, int(np.searchsorted(c, s)))
    t = (s - c[j - 1]) / max(c[j] - c[j - 1], 1e-9)
    return (pts[j - 1][0] + (pts[j][0] - pts[j - 1][0]) * t, pts[j - 1][1] + (pts[j][1] - pts[j - 1][1]) * t)


def dm(a, b):
    k = math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot((a[0] - b[0]) * k, a[1] - b[1]) * 111195
