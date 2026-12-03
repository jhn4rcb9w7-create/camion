#!/usr/bin/env python3
"""File per la ricerca di vie e numeri civici, a riquadri di 0,5 gradi.
Formato JSON per riquadro: {"s":[nomi vie], "v":[[i_via, x, y, ...punti]], "n":[[i_via, "civico", x, y], ...]}
Coordinate intere in 1e-4 gradi relative all'angolo del riquadro (circa 10 m)."""
import numpy as np, pickle, json, os, re, collections, math
T = 0.5
D = np.load('it.edges.npz'); names = pickle.load(open('it.names.pkl', 'rb'))
A = pickle.load(open('it.addr.pkl', 'rb'))
os.makedirs('out/vie', exist_ok=True)
def tkey(x, y): return (math.floor(x / T), math.floor(y / T))
tiles = collections.defaultdict(lambda: {'s': {}, 'v': collections.defaultdict(list), 'n': []})
REF = re.compile(r'^(?:[A-Z]{1,3}\d+[A-Za-z]*(?:;[^ ]+)?)\s+')
def street_name(nm):
    # togli la sigla (SP35, SS10...) e tieni il nome
    return REF.sub('', nm).strip()
goff, gx, gy, nid, cls = D['goff'], D['gx'], D['gy'], D['nid'], D['cls']
for e in range(len(nid)):
    nm = names[nid[e]]
    if not nm: continue
    s = street_name(nm)
    if not s or s[0].isdigit(): continue
    a, b = goff[e], goff[e + 1]
    xs = gx[a:b] / 1e6; ys = gy[a:b] / 1e6
    k = len(xs) // 2
    x, y = float(xs[k]), float(ys[k])
    t = tiles[tkey(x, y)]
    i = t['s'].setdefault(s, len(t['s']))
    t['v'][i].append((x, y))
print('streets done', flush=True)
strs = A['strs']
for st, hn, city, pc, x, y in A['rows']:
    x /= 1e5; y /= 1e5
    t = tiles[tkey(x, y)]
    i = t['s'].setdefault(strs[st], len(t['s']))
    t['n'].append((i, hn, x, y))
tot = 0; cnt = 0
for (tx, ty), t in tiles.items():
    ox, oy = tx * T, ty * T
    q = lambda v, o: int(round((v - o) * 1e4))
    S = [None] * len(t['s'])
    for k, v in t['s'].items(): S[v] = k
    V = []
    for i, pts in t['v'].items():
        # stessa via in paesi diversi (es. Via Roma): una riga per zona di circa 2 km, max 4 punti per zona
        cl = collections.defaultdict(list)
        for x, y in pts: cl[(math.floor(x / 0.025), math.floor(y / 0.02))].append((x, y))
        for zp in cl.values():
            zp = zp[:: max(1, len(zp) // 4)][:4]
            row = [i]
            for x, y in zp: row += [q(x, ox), q(y, oy)]
            V.append(row)
    N = [[i, hn, q(x, ox), q(y, oy)] for i, hn, x, y in t['n']]
    fn = 'out/vie/v%d_%d.json' % (tx, ty)
    json.dump({'o': [ox, oy], 's': S, 'v': V, 'n': N}, open(fn, 'w'), separators=(',', ':'), ensure_ascii=False)
    tot += os.path.getsize(fn); cnt += 1
print('tiles', cnt, 'MB', round(tot / 1e6, 1))
sizes = sorted(os.path.getsize('out/vie/' + f) for f in os.listdir('out/vie'))
print('largest MB', [round(s / 1e6, 1) for s in sizes[-5:]])
