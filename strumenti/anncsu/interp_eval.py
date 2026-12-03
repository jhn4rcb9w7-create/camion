"""Prova: dove metto un civico senza coordinate? Sui comuni con tutte le coordinate nascondo la posizione
e la stimo lungo la via OSM (numerazione dal capo della via più vicino al centro), poi misuro l'errore."""
import json, random, collections, csv, math, sys, time, re
import numpy as np
import civnorm as cn
from civgeo import StreetGeo, cum, at, dm

t0 = time.time()
NCOM = int(sys.argv[1]) if len(sys.argv) > 1 else 250
cov = json.load(open('coverage.json'))
comtot = cov['comtot']; comxy = cov['comxy']
L = json.load(open('/home/user/osm/italia-luoghi.json'))
centre = {}; ist_by_name = {}
for r in L:
    if len(r) > 5 and r[5] and not isinstance(r[5], str):
        k = str(r[5]).zfill(6); centre[k] = (r[2] / 1e4, r[3] / 1e4); ist_by_name[(r[0], r[1])] = k
frz = collections.defaultdict(dict)
for r in L:
    if len(r) > 5 and isinstance(r[5], str):
        k = ist_by_name.get((r[5], r[1]))
        if k: frz[k][cn.norm(r[0])] = (r[2] / 1e4, r[3] / 1e4)
random.seed(5)
cands = sorted(c for c in comtot if 300 <= comtot[c] <= 30000 and comxy.get(c, 0) >= 0.97 * comtot[c] and c in centre)
sel = set(random.sample(cands, min(NCOM, len(cands))))
S = collections.defaultdict(dict)
with open('INDIR_ITA_20261201.csv', encoding='latin-1', newline='') as f:
    rd = csv.reader(f, delimiter=';'); next(rd)
    for row in rd:
        if row[1] not in sel: continue
        st = S[row[1]].get(row[2])
        if st is None: st = S[row[1]][row[2]] = {'name': row[4].strip(), 'loc': row[5].strip(), 'civ': {}}
        m = re.match(r'0*(\d+)', row[10] or '')
        if not m: continue
        n = int(m.group(1))
        if n <= 0: continue
        xy = None
        if row[15] and row[16]:
            try: xy = (float(row[15].replace(',', '.')), float(row[16].replace(',', '.')))
            except ValueError: pass
        if n not in st['civ'] or (xy and not st['civ'][n]): st['civ'][n] = xy
print('ANNCSU letto', len(S), 'comuni', round(time.time() - t0), flush=True)
G = StreetGeo()
print('geometria pronta', round(time.time() - t0), flush=True)
E = collections.defaultdict(list)  # metodo -> errori
cnt = collections.Counter()
for code, streets in S.items():
    xs = [p[0] for s in streets.values() for p in s['civ'].values() if p]
    ys = [p[1] for s in streets.values() for p in s['civ'].values() if p]
    if not xs: continue
    idx = G.index_box(min(xs) - 0.005, min(ys) - 0.005, max(xs) + 0.005, max(ys) + 0.005)
    for sid, s in streets.items():
        known = {n: p for n, p in s['civ'].items() if p}
        if len(known) < 3: continue
        cnt['vie'] += 1
        ks = [G.KID.get(('n', cn.nkey(s['name']))), G.KID.get(('c', cn.ltype(s['name']), cn.core2(s['name'])))]
        edges = sorted(set(e for k in ks if k is not None for e in idx.get(k, [])))
        if not edges: cnt['senza_geo'] += 1; continue
        comps = G.components(edges)
        ctr = centre[code]
        if s['loc'] and cn.norm(s['loc']) in frz[code]: ctr = frz[code][cn.norm(s['loc'])]; cnt['con_frazione'] += 1
        comp = comps[0][1]
        if len(comps) > 1: cnt['piu_pezzi'] += 1
        pts, Lp = G.longest_path(comp)
        if len(pts) < 2 or Lp < 1: cnt['corta'] += 1; continue
        if dm(pts[0], ctr) > dm(pts[-1], ctr): pts = pts[::-1]
        c = cum(pts); Lp = c[-1]
        # vicino al centro: il punto della via più vicino al centro del paese (come fa l'app ora)
        bnear = min(pts, key=lambda p: dm(p, ctr)); bmid = at(pts, c, Lp / 2)
        cls = 'corta<300' if Lp < 300 else 'media<1000' if Lp < 1000 else 'lunga'
        allnums = sorted(s['civ'])
        for par in (0, 1):
            nums = [n for n in allnums if n % 2 == par]
            if not nums: continue
            lo, hi = nums[0], nums[-1]
            for r, n in enumerate(nums):
                p = s['civ'][n]
                if not p: continue
                fnum = (n - lo) / (hi - lo) if hi > lo else 0.5
                frank = r / (len(nums) - 1) if len(nums) > 1 else 0.5
                e1 = dm(at(pts, c, fnum * Lp), p); e1r = dm(at(pts, c, (1 - fnum) * Lp), p)
                e2 = dm(at(pts, c, frank * Lp), p)
                for k, v in (('numero', e1), ('rango', e2), ('numero_verso_giusto', min(e1, e1r)),
                             ('app_ora_vicino_centro', dm(bnear, p)), ('meta_via', dm(bmid, p))):
                    E[k].append(v); E[k + '|' + cls].append(v)
print(dict(cnt), round(time.time() - t0))
def rep(k):
    a = np.array(E[k])
    if not len(a): return
    print(f"{k:34s} n={len(a):7d} mediana {np.median(a):6.0f} m  p75 {np.percentile(a,75):6.0f}  p90 {np.percentile(a,90):6.0f}  <=50m {100*np.mean(a<=50):4.0f}%  <=100m {100*np.mean(a<=100):4.0f}%  <=200m {100*np.mean(a<=200):4.0f}%")
for k in sorted(E): rep(k)
