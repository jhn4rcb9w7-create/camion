#!/usr/bin/env python3
"""Costruisce il grafo camion per l'app: strade principali (autostrade..strade comunali non classificate),
catene senza incroci fuse in un solo arco, attributi camion (altezza, peso, divieti, sensi unici)."""
import numpy as np, sys, os, json
D = np.load('it.edges.npz')
cls = D['cls']; sel = cls <= 5
ea, eb = D['ea'][sel], D['eb'][sel]
L = D['len'][sel].astype(np.float64); C = cls[sel]; F = D['flag'][sel]; MH = D['mh'][sel]; MW = D['mw'][sel]; OW = D['ow'][sel]; SP = D['sp'][sel].astype(np.float64); NID = D['nid'][sel]
goff = D['goff']; gx = D['gx']; gy = D['gy']
gidx = np.nonzero(sel)[0]
# coordinate dei nodi dagli estremi della geometria
fx = gx[goff[:-1][sel]]; fy = gy[goff[:-1][sel]]; lx = gx[goff[1:][sel]-1]; ly = gy[goff[1:][sel]-1]
# togli gli archi vietati ai camion in ogni caso (hgv=no, accesso privato)
ok = F != 1
ea, eb, L, C, F, MH, MW, OW, SP, fx, fy, lx, ly, gidx, NID = [a[ok] for a in (ea, eb, L, C, F, MH, MW, OW, SP, fx, fy, lx, ly, gidx, NID)]
# inverti gli archi oneway=-1
rev = OW == -1
ea[rev], eb[rev] = eb[rev].copy(), ea[rev].copy(); fx[rev], lx[rev] = lx[rev].copy(), fx[rev].copy(); fy[rev], ly[rev] = ly[rev].copy(), fy[rev].copy(); OW[rev] = 1
# velocità camion (km/h) per classe, limitata dal maxspeed
VB = np.array(json.loads(os.environ.get("VB","[80,72,55,45,38,28]")), dtype=np.float64)
v = VB[C]
lim = (SP > 0) & (SP * 0.95 < v); v[lim] = SP[lim] * 0.95
v = np.maximum(v, 10)
T = L / (v / 3.6)
T[F == 2] += 600  # solo destinazione: penalità 10 minuti
# rinumera nodi
ids, inv = np.unique(np.concatenate([ea, eb]), return_inverse=True)
m = len(ea); a = inv[:m].astype(np.int64); b = inv[m:].astype(np.int64)
n = len(ids)
X = np.zeros(n, np.int64); Y = np.zeros(n, np.int64)
X[a] = fx; Y[a] = fy; X[b] = lx; Y[b] = ly
print('nodes', n, 'edges', m, flush=True)

# --- fusione delle catene: nodi con esattamente 2 archi incidenti verso 2 vicini distinti
deg = np.bincount(a, minlength=n) + np.bincount(b, minlength=n)
inc = [[] for _ in range(0)]
order = np.argsort(np.concatenate([a, b]), kind='stable')
ends = np.concatenate([a, b])[order]
starts = np.searchsorted(ends, np.arange(n + 1))
def incident(u):
    return [int(e) % m for e in order[starts[u]:starts[u + 1]]]
def other(e, u):
    return int(b[e]) if a[e] == u else int(a[e])
def same(e1, e2):
    return F[e1] == F[e2] and OW[e1] == OW[e2] and MH[e1] == MH[e2] and MW[e1] == MW[e2]
used = np.zeros(m, bool)
mergeable = np.zeros(n, bool)
for u in np.nonzero(deg == 2)[0]:
    es = incident(u)
    if len(es) != 2: continue
    e1, e2 = es
    if other(e1, u) == other(e2, u): continue
    if not same(e1, e2): continue
    if OW[e1] == 1:  # serve continuità di direzione: uno entra, l'altro esce
        if not ((b[e1] == u and a[e2] == u) or (b[e2] == u and a[e1] == u)): continue
    mergeable[u] = True
print('mergeable', int(mergeable.sum()), flush=True)
NA, NB, NL, NT, NF, NH, NW, NO, NC = [], [], [], [], [], [], [], [], []
NNA, NNB = [], []
NG = []  # geometria: lista di indici di nodi lungo la catena
for e0 in range(m):
    if used[e0]: continue
    # parti da un estremo non fondibile
    u0, v0 = int(a[e0]), int(b[e0])
    # risali la catena all'indietro fino a un nodo non fondibile
    chain = [e0]; used[e0] = True
    # estendi in avanti da v0 e indietro da u0
    def walk(start, prev_e):
        seq = []; nodes = []
        u = start; pe = prev_e
        while mergeable[u]:
            es = incident(u); nx = es[0] if es[1] == pe else es[1]
            if used[nx]: break
            used[nx] = True; seq.append(nx); nodes.append(u)
            u = other(nx, u); pe = nx
        return seq, u
    fwd, endB = walk(v0, e0)
    bwd, endA = walk(u0, e0)
    # sequenza di nodi da endA a endB
    path_nodes = [endA]
    cur = endA
    for e in reversed(bwd):
        cur = other(e, cur); path_nodes.append(cur)
    # ora cur == u0
    path_nodes.append(v0); cur = v0
    for e in fwd:
        cur = other(e, cur); path_nodes.append(cur)
    es = list(reversed(bwd)) + [e0] + fwd
    if endA == endB and len(es) > 1 and len(set(path_nodes)) <= 2: pass
    NA.append(endA); NB.append(cur); NL.append(L[es].sum()); NT.append(T[es].sum()); NF.append(F[e0]); NH.append(MH[e0]); NW.append(MW[e0]); NO.append(OW[e0]); NC.append(int(C[es].min()))
    NG.append(path_nodes); NNA.append(int(NID[es[0]])); NNB.append(int(NID[es[-1]]))
NA = np.array(NA); NB = np.array(NB)
print('merged edges', len(NA), flush=True)
# nodi usati
used_n = np.unique(np.concatenate([NA, NB]))
remap = -np.ones(n, np.int64); remap[used_n] = np.arange(len(used_n))
np.savez('graph2.npz', nna=np.array(NNA), nnb=np.array(NNB), x=X[used_n], y=Y[used_n], a=remap[NA], b=remap[NB], len=np.array(NL), t=np.array(NT), f=np.array(NF), mh=np.array(NH), mw=np.array(NW), ow=np.array(NO), c=np.array(NC),
         gnodes_off=np.cumsum([0] + [len(p) for p in NG]), gnodes=np.concatenate([np.array(p) for p in NG]), allx=X, ally=Y)
print('done nodes', len(used_n), flush=True)
