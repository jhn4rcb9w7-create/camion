#!/usr/bin/env python3
"""Estrae i numeri civici (addr:*) da nodi ed edifici: via, civico, comune, cap, coordinate."""
import osmium, sys, pickle
from array import array
PBF, OUT = sys.argv[1], sys.argv[2]

class A(osmium.SimpleHandler):
    def __init__(s):
        super().__init__(); s.rows = []; s.strs = {}
    def sid(s, v):
        return s.strs.setdefault(v or '', len(s.strs))
    def add(s, t, lon, lat):
        hn = t.get('addr:housenumber'); st = t.get('addr:street') or t.get('addr:place')
        if not hn or not st: return
        s.rows.append((s.sid(st), hn[:12], s.sid(t.get('addr:city') or ''), t.get('addr:postcode') or '', round(lon*1e5), round(lat*1e5)))
    def node(s, n):
        if 'addr:housenumber' in n.tags: s.add(n.tags, n.location.lon, n.location.lat)
    def way(s, w):
        if 'addr:housenumber' not in w.tags: return
        try:
            xs = [n.lon for n in w.nodes]; ys = [n.lat for n in w.nodes]
        except osmium.InvalidLocationError: return
        if xs: s.add(w.tags, sum(xs)/len(xs), sum(ys)/len(ys))

a = A()
a.apply_file(PBF, locations=True, idx='sparse_file_array,' + OUT + '.nodes.idx')
strs = [None]*len(a.strs)
for k, v in a.strs.items(): strs[v] = k
with open(OUT + '.addr.pkl', 'wb') as f: pickle.dump({'rows': a.rows, 'strs': strs}, f)
print('addresses', len(a.rows), flush=True)
