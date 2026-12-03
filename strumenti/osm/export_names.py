#!/usr/bin/env python3
"""Nomi delle strade per il navigatore: un numero per arco (stesso ordine di export.py) + elenco dei nomi."""
import numpy as np, json, pickle, os
G = np.load('graph2.npz')
x, a, b = G['x'], G['a'], G['b']
n = len(x)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ow = G['ow']
src = np.concatenate([a, b[ow == 0]]); dst = np.concatenate([b, a[ow == 0]])
M = coo_matrix((np.ones(len(src), np.int8), (src, dst)), shape=(n, n)).tocsr()
nc, lab = connected_components(M, directed=True, connection='strong')
cnt = np.bincount(lab); keepn = cnt[lab] >= 300
E = np.nonzero(keepn[a] & keepn[b])[0]
el = np.fromfile('out/cam-el.bin', '<f4')
assert len(E) == len(el) and np.allclose(G['len'][E].astype('<f4'), el), 'ordine diverso da export.py'
names = pickle.load(open('it.names.pkl', 'rb'))
na, nb = G['nna'][E], G['nnb'][E]
used = np.unique(np.concatenate([na, nb]))
remap = np.zeros(int(used.max()) + 1, np.int64); remap[used] = np.arange(len(used))
L = [names[i] or '' for i in used]
ia, ib = remap[na], remap[nb]
diff = np.nonzero(ia != ib)[0]
print('edges', len(E), 'names', len(L), 'edges with different end name', len(diff))
ia.astype('<u4').tofile('out/cam-na.bin')
json.dump({'n': L, 'b': np.stack([diff, ib[diff]], 1).ravel().tolist()}, open('out/cam-names.json', 'w'), ensure_ascii=False, separators=(',', ':'))
for f in ('out/cam-na.bin', 'out/cam-names.json'): print(f, round(os.path.getsize(f) / 1e6, 2), 'MB')
print(L[:20])
