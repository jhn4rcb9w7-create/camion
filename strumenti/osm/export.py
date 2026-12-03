#!/usr/bin/env python3
"""Esporta il grafo camion in file binari per l'app (little endian, struttura ad array)."""
import numpy as np, os, json
G = np.load('graph.npz')
x, y, a, b = G['x'], G['y'], G['a'], G['b']
n, m = len(x), len(a)
# componenti fortemente connesse (rispettando i sensi unici): tieni quelle con almeno 300 nodi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ow = G['ow']
src = np.concatenate([a, b[ow == 0]]); dst = np.concatenate([b, a[ow == 0]])
M = coo_matrix((np.ones(len(src), np.int8), (src, dst)), shape=(n, n)).tocsr()
nc, lab = connected_components(M, directed=True, connection='strong')
cnt = np.bincount(lab)
keepn = cnt[lab] >= 300
print('scc', nc, 'kept comps', int((cnt >= 300).sum()), 'nodes kept', int(keepn.sum()), 'of', n)
keepe = keepn[a] & keepn[b]
remap = -np.ones(n, np.int64); remap[keepn] = np.arange(int(keepn.sum()))
# geometria interna di ogni arco (nodi intermedi della catena)
go, gn, ax, ay = G['gnodes_off'], G['gnodes'], G['allx'], G['ally']
E = np.nonzero(keepe)[0]
offs = [0]; px = []; py = []
for e in E:
    p = gn[go[e] + 1: go[e + 1] - 1]
    px.append(ax[p]); py.append(ay[p]); offs.append(offs[-1] + len(p))
px = np.concatenate(px); py = np.concatenate(py)
os.makedirs('out', exist_ok=True)
def w(name, arr):
    arr.tofile('out/' + name); print(name, arr.dtype, len(arr), round(os.path.getsize('out/' + name) / 1e6, 1), 'MB')
X = np.round(x[keepn] / 10).astype('<i4'); Y = np.round(y[keepn] / 10).astype('<i4')  # 1e-5 gradi
w('cam-nx.bin', X); w('cam-ny.bin', Y)
w('cam-ea.bin', remap[a[E]].astype('<u4')); w('cam-eb.bin', remap[b[E]].astype('<u4'))
w('cam-el.bin', G['len'][E].astype('<f4')); w('cam-et.bin', G['t'][E].astype('<f4'))
f = G['f'][E].astype(np.uint8); ow = G['ow'][E].astype(np.uint8); c = G['c'][E].astype(np.uint8)
w('cam-ef.bin', (f | (ow << 2) | (c << 3)).astype('u1'))
w('cam-eh.bin', np.clip(np.round(G['mh'][E] * 10), 0, 255).astype('u1'))
w('cam-ew.bin', np.clip(np.round(G['mw'][E] * 2), 0, 255).astype('u1'))
w('cam-go.bin', np.array(offs, dtype='<u4'))
w('cam-gx.bin', np.round(px / 10).astype('<i4')); w('cam-gy.bin', np.round(py / 10).astype('<i4'))
json.dump({'nodes': int(keepn.sum()), 'edges': int(len(E)), 'gpts': int(len(px)), 'fonte': 'OpenStreetMap', 'data': '2026-12-01'}, open('out/cam-info.json', 'w'))
