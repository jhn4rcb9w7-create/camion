#!/usr/bin/env python3
"""Un file per comune con tutte le vie e tutti i numeri civici:
ANNCSU (Agenzia delle Entrate - ISTAT, CC BY 4.0) + numeri civici di OpenStreetMap (ODbL)
+ località minori di OpenStreetMap (cascine, case sparse, località) dentro il comune.

Formato civ/<ISTAT a 6 cifre>.json:
 {"o":[x0,y0],                       origine in 1e-5 gradi
  "s":[[nome, località, [altri nomi], [civ,dx,dy, civ,dx,dy, ...], [civici senza coordinate]], ...],
  "p":[[nome, dx, dy], ...]}         località minori (dx,dy dall'origine)
 civ: numero intero, oppure stringa ("6a", "6/1", "6bis", "13r"); dx,dy: differenza dal civico precedente
 della stessa via (il primo dall'origine), in 1e-5 gradi (circa 1 m)."""
import csv, json, os, pickle, re, sys, time, unicodedata, collections, math
import numpy as np, shapely
from shapely import wkb as W
from shapely.strtree import STRtree

OUT = os.environ.get('CIVOUT', 'civ')
ONLY = set(x for x in os.environ.get('ONLY', '').split(',') if x)
os.makedirs(OUT, exist_ok=True)
t0 = time.time()

# ---------- nomi: normalizzazione per confrontare (come nell'app) ----------
def strip_acc(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')
def norm(s):
    s = strip_acc(str(s or '')).lower().replace('’', ' ').replace("'", ' ')
    s = re.sub(r'[.,;]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()
UNITS = {'zero':0,'uno':1,'un':1,'due':2,'tre':3,'quattro':4,'cinque':5,'sei':6,'sette':7,'otto':8,'nove':9,'dieci':10,
         'undici':11,'dodici':12,'tredici':13,'quattordici':14,'quindici':15,'sedici':16,'diciassette':17,'diciotto':18,'diciannove':19}
TENS = {'venti':20,'trenta':30,'quaranta':40,'cinquanta':50,'sessanta':60,'settanta':70,'ottanta':80,'novanta':90}
ORD = {'primo':1,'prima':1,'secondo':2,'seconda':2,'terzo':3,'terza':3,'quarto':4,'quarta':4,'quinto':5,'quinta':5,'sesto':6,'sesta':6,
       'settimo':7,'settima':7,'ottavo':8,'ottava':8,'nono':9,'nona':9,'decimo':10,'decima':10}
def word_num(w):
    """'venti' -> 20, 'ventitre' -> 23, 'ventitreesimo' -> 23, 'diciottesimo' -> 18, 'centenario' -> None"""
    if w in UNITS: return UNITS[w]
    if w in TENS: return TENS[w]
    if w in ORD: return ORD[w]
    if w in ('cento', 'centesimo'): return 100
    x = w
    ordinal = x.endswith('esimo') or x.endswith('esima')
    if ordinal: x = x[:-5]
    def base(s, exact):
        for k, v in list(UNITS.items()) + list(TENS.items()):
            if s == k or (not exact and (s == k[:-1] or s + 'e' == k)): return v
        return None
    if ordinal:
        b = base(x, False)
        if b is not None: return b
    for k, v in TENS.items():
        for pre in (k, k[:-1]):
            if x.startswith(pre) and len(x) > len(pre):
                r = x[len(pre):]
                u = UNITS.get(r) if not ordinal else base(r, False)
                if r in ('tr', 'tre'): u = 3
                if u is not None and 0 < u < 10: return v + u
    return None
def roman(w):
    if not re.fullmatch(r'x{0,3}(ix|iv|v?i{0,3})', w) or not w: return None
    v = {'i':1,'v':5,'x':10}; n = 0
    for k, c in enumerate(w):
        a = v[c]; b = v[w[k+1]] if k + 1 < len(w) else 0
        n += -a if a < b else a
    return n if 0 < n < 40 else None
TYPES = set("via viale piazza piazzale piazzetta corso strada stradone stradella vicolo largo localita frazione contrada borgo borgata lungomare lungolago lungotevere lungarno salita scesa discesa traversa rampa calle campo fondamenta ponte galleria circonvallazione regione cascina case vico vicoletto passaggio sentiero rotonda str statale provinciale sp ss sr zona quartiere parco rione riva rua ruga viottolo".split())
STOP = set("di de del dei degli della delle dello dell d da dal dalla dai al alla ai agli alle a e ed in la il lo le gli l i".split())
ABBR = {'v':'via','p':'','g':'','f':'','s':'san','ss':'santissimo','sant':'san','santa':'san','santo':'san','santi':'san','gen':'generale','dott':'dottor','prof':'professor','card':'cardinale','mons':'monsignor','lli':'fratelli','naz':'nazionale','prov':'provinciale','com':'comunale','vic':'vicinale','reg':'regionale','loc':'localita','fraz':'frazione'}
def tok(w):
    if re.fullmatch(r'[0-9]+', w): return str(int(w))
    n = word_num(w)
    if n is not None: return str(n)
    r = roman(w)
    if r is not None and len(w) <= 5 and w not in ('vi', 'li', 'i'): return str(r)
    return ABBR.get(w, w)
def core(name):
    w = norm(name).split(' ')
    i = 0
    while i < len(w) - 1 and w[i] in TYPES: i += 1
    out = [tok(x) for x in w[i:] if x not in STOP]
    return ' '.join(x for x in out if x)

# ---------- nomi: maiuscole/minuscole all'italiana ----------
LOWER = set("di del della delle dei degli dello da dal dalla dalle dai dagli dallo e ed a al alla alle ai agli allo in nel nella nelle nei negli nello sul sulla sulle sui sugli sullo per con tra fra la le lo il i gli su".split())
APOS_LOW = {'dell', 'dall', 'all', 'nell', 'sull', 'l', 'quell', 'coll', 'dell'}
def cap1(w):
    if not w: return w
    if w.upper().startswith('F.LLI'): return 'F.lli' + w[5:].lower()
    # F.LLI -> F.lli ; S.ANTONIO -> S.Antonio
    parts = re.split(r'(\.|-)', w)
    return ''.join(p[:1].upper() + p[1:].lower() if p not in ('.', '-') else p for p in parts)
ACC = {'A': 'à', 'E': 'è', 'I': 'ì', 'O': 'ò', 'U': 'ù'}
def pretty(name):
    if not name: return name
    if name != name.upper(): return name  # già scritto bene
    out = []
    ws = name.split()
    # "LIBERTA'" -> "LIBERTà", ma "CA'" resta
    ws = [w[:-2] + ACC[w[-2]] if len(w) > 3 and w.endswith("'") and w[-2] in ACC and "'" not in w[:-1] else w for w in ws]
    for k, w in enumerate(ws):
        lw = w.lower()
        if re.fullmatch(r'x{0,3}(ix|iv|v?i{0,3})', lw) and lw and lw not in ('i',) and k > 0:
            out.append(w.upper()); continue
        if "'" in w:
            a, b = w.split("'", 1)
            al = a.lower()
            if al in APOS_LOW and k > 0: out.append(al + "'" + cap1(b))
            elif al == 'sant': out.append("Sant'" + cap1(b))
            else: out.append(cap1(a) + "'" + cap1(b))
            continue
        if lw in LOWER and k > 0: out.append(lw); continue
        out.append(cap1(w))
    return ' '.join(out)

def nkey(name):
    return ' '.join(t for t in (tok(x) for x in norm(name).split(' ') if x not in STOP) if t)
def core2(name):
    w = [x for x in norm(name).split(' ') if x]
    if len(w) > 1 and w[0] in TYPES: w = w[1:]
    return ' '.join(t for t in (tok(x) for x in w if x not in STOP) if t)
def ltype(name):
    w = norm(name).split(' ')
    return w[0] if w and w[0] in TYPES else ''
def civ_str(civ, esp, spec):
    c = (civ or '').strip().lstrip('0') or ('0' if (civ or '').strip() else '')
    if not c: return None
    c = c.lower().replace(' ', '')
    e = (esp or '').strip().lower().replace(' ', '')
    if e:
        if re.fullmatch(r'[0-9]+', e): c += '/' + e
        elif e.startswith('/'): c += e
        else: c += e
    s = (spec or '').strip().lower()
    if s in ('r', 'rosso'): c += 'r'
    return int(c) if re.fullmatch(r'[0-9]+', c) else c

def civ_key(c):
    s = str(c); m = re.match(r'(\d+)(.*)', s)
    return (int(m.group(1)), m.group(2)) if m else (10**9, s)

# ---------- poligoni dei comuni (OSM, ref:ISTAT) ----------
D = pickle.load(open('/home/user/osm/places.pkl', 'rb'))
polys, codes = [], []
for lvl, t, g, oid, fw in D['areas']:
    if lvl != '8' or not t.get('ref:ISTAT'): continue
    try: geom = W.loads(g, hex=True)
    except Exception:
        try: geom = W.loads(g)
        except Exception: continue
    polys.append(geom); codes.append(t['ref:ISTAT'].zfill(6))
tree = STRtree(polys)
poly_of = {}
for g, c in zip(polys, codes): poly_of.setdefault(c, g)
for g in polys: shapely.prepare(g)
print('comuni poligoni', len(polys), round(time.time() - t0), flush=True)
def assign(xs, ys):
    pts = shapely.points(xs, ys)
    res = np.full(len(xs), -1, np.int64)
    pi, gi = tree.query(pts, predicate='intersects')
    res[pi] = gi
    return res

# ---------- geometria delle vie OSM con nome (per scartare civici con posizione sbagliata) ----------
from scipy.spatial import cKDTree
_E = np.load('/home/user/osm/it.edges.npz')
_nid = _E['nid']; _goff = _E['goff']
_NAMES = pickle.load(open('/home/user/osm/it.names.pkl', 'rb'))
_REF = re.compile(r'^(?:[A-Z]{1,3}\d+[A-Za-z]*(?:;[^ ]+)?)\s+')
KID = {}
_kn = np.full(len(_NAMES), -1, np.int32); _kc = np.full(len(_NAMES), -1, np.int32)
for i, nm in enumerate(_NAMES):
    if not nm: continue
    ss = _REF.sub('', nm).strip()
    if not ss: continue
    k = nkey(ss)
    if k: _kn[i] = KID.setdefault(('n', k), len(KID))
    c2 = core2(ss)
    if c2: _kc[i] = KID.setdefault(('c', ltype(ss), c2), len(KID))
_pn = np.repeat(_nid, np.diff(_goff))
_px = (_E['gx'] // 10).astype(np.int64); _py = (_E['gy'] // 10).astype(np.int64)
_ok = (_kn[_pn] >= 0) | (_kc[_pn] >= 0)
_px, _py, _pn = _px[_ok], _py[_ok], _pn[_ok]
GCELL = 2000
_cell = (_px // GCELL) * 100000 + (_py // GCELL)
_o = np.argsort(_cell, kind='stable')
GC = _cell[_o]; GX = _px[_o].astype(np.int32); GY = _py[_o].astype(np.int32); GN = _kn[_pn[_o]]; GK = _kc[_pn[_o]]
del _E, _nid, _goff, _pn, _px, _py, _ok, _cell, _o
print('geometria vie', len(GC), 'punti', len(KID), 'nomi', round(time.time() - t0), flush=True)
def street_geo(code):
    """chiave nome -> indici dei punti delle vie OSM con quel nome, nel riquadro del comune (+1 km)"""
    poly = poly_of.get(code)
    if poly is None: return {}
    x0, y0, x1, y1 = poly.bounds
    a0 = int((x0 - 0.01) * 1e5) // GCELL; a1 = int((x1 + 0.01) * 1e5) // GCELL
    b0 = int((y0 - 0.01) * 1e5) // GCELL; b1 = int((y1 + 0.01) * 1e5) // GCELL
    parts = []
    for a in range(a0, a1 + 1):
        lo = np.searchsorted(GC, a * 100000 + b0, 'left'); hi = np.searchsorted(GC, a * 100000 + b1, 'right')
        if hi > lo: parts.append(np.arange(lo, hi))
    if not parts: return {}
    sel = np.concatenate(parts)
    geo = {}
    for arr in (GN[sel], GK[sel]):
        o = np.argsort(arr, kind='stable'); srt = arr[o]
        u, st = np.unique(srt, return_index=True)
        en = np.append(st[1:], len(srt))
        for k, s0, s1 in zip(u, st, en):
            if k >= 0: geo[int(k)] = sel[o[s0:s1]]
    return geo

# ---------- civici OSM per comune ----------
A = pickle.load(open('/home/user/osm/it.addr.pkl', 'rb'))
rows = A['rows']; strs = A['strs']
xs = np.array([r[4] for r in rows], np.float64) / 1e5; ys = np.array([r[5] for r in rows], np.float64) / 1e5
ci = assign(xs, ys)
osm = collections.defaultdict(list)
for k, r in enumerate(rows):
    if ci[k] < 0: continue
    osm[codes[ci[k]]].append((strs[r[0]], r[1], r[4], r[5]))
del A, rows
print('civici OSM assegnati', sum(len(v) for v in osm.values()), round(time.time() - t0), flush=True)

# ---------- località minori OSM per comune ----------
PLM = {'locality', 'isolated_dwelling', 'neighbourhood', 'hamlet', 'village', 'suburb', 'quarter', 'town', 'city'}
P = [p for p in D['places'] if p[1] in PLM]
pc = assign(np.array([p[4] for p in P]), np.array([p[5] for p in P]))
places = collections.defaultdict(list)
for k, p in enumerate(P):
    if pc[k] < 0: continue
    places[codes[pc[k]]].append((p[3] or p[2], round(p[4] * 1e5), round(p[5] * 1e5)))
del D
print('località assegnate', sum(len(v) for v in places.values()), round(time.time() - t0), flush=True)

# ---------- ANNCSU, un comune alla volta (il file è ordinato per comune) ----------
stats = collections.Counter()
def flush(code, streets):
    if not code: return
    if ONLY and code not in ONLY: return
    # coordinate ANNCSU fuori dal comune (oltre 400 m): sbagliate, le tolgo
    poly = poly_of.get(code)
    if poly is not None:
        refs = [(s, c) for s in streets.values() for c, v in s['civ'].items() if v]
        if refs:
            xs = np.array([s['civ'][c][0][0] for s, c in refs], float) / 1e5
            ys = np.array([s['civ'][c][0][1] for s, c in refs], float) / 1e5
            ins = shapely.contains_xy(poly, xs, ys)
            if not ins.all():
                out = np.nonzero(~ins)[0]
                d = shapely.distance(poly, shapely.points(xs[out], ys[out]))
                for k, dd in zip(out, d):
                    if dd > 0.004:
                        s, c = refs[k]; s['civ'][c] = []; stats['anncsu_fuori'] += 1
    geo = street_geo(code)
    cosl = math.cos(math.radians(poly.centroid.y)) if poly is not None else 0.75
    gtree = {}
    def gdist(sid, pts):
        """distanza in metri di ogni punto dalla via OSM con lo stesso nome (None se la via non è sulla mappa)"""
        if sid not in gtree:
            s = streets[sid]; ids = set()
            for nm in [s['name']] + s['alt']:
                for k in (('n', nkey(nm)), ('c', ltype(nm), core2(nm))):
                    i = KID.get(k)
                    if i is not None and i in geo: ids.add(i)
            if ids:
                ix = np.unique(np.concatenate([geo[i] for i in ids]))
                gtree[sid] = cKDTree(np.c_[GX[ix] * cosl, GY[ix]])
            else: gtree[sid] = None
        t = gtree[sid]
        if t is None: return None
        P = np.asarray(pts, float).reshape(-1, 2)
        d, _ = t.query(np.c_[P[:, 0] * cosl, P[:, 1]])
        return d * 1.112
    by_key = collections.defaultdict(list); by_core = collections.defaultdict(list)
    for sid, s in streets.items():
        for nm in [s['name']] + s['alt']:
            k = nkey(nm)
            if k: by_key[k].append(sid)
            k2 = (ltype(nm), core2(nm))
            if k2[1]: by_core[k2].append(sid)
    def nn(cv, c, p):
        best = 1e12
        for c2, v in cv.items():
            if c2 == c or not v: continue
            d = abs(v[0][0] - p[0]) * 0.71 + abs(v[0][1] - p[1])
            if d < best: best = d
        return best
    from_osm = set()
    for nm, hn, x, y in osm.get(code, []):
        c = civ_str(re.sub(r'\s', '', hn.split(';')[0]).replace('-', '/'), '', '')
        if c is None: continue
        if isinstance(c, str):
            c = re.sub(r'^(\d+)/([a-z])$', r'\1\2', c)
            c = int(c) if re.fullmatch(r'[0-9]+', c) else c
        sids = by_key.get(nkey(nm)) or by_core.get((ltype(nm), core2(nm)))
        if not sids:
            sid = ('osm', nkey(nm) or nm)
            if sid not in streets:
                streets[sid] = {'name': nm, 'loc': '', 'alt': [], 'civ': {}}
                by_key[nkey(nm)].append(sid)
            sids = [sid]
        tgt = None
        for sid in sids:
            if c in streets[sid]['civ']: tgt = sid; break
        if tgt is None:
            best = None
            for sid in sids:
                pts = [p for p in streets[sid]['civ'].values() if p]
                d = min((abs(p[0][0] - x) + abs(p[0][1] - y) for p in pts), default=1e12)
                if best is None or d < best[0]: best = (d, sid)
            tgt = best[1]
        cv = streets[tgt]['civ']
        if c in cv and cv[c]:
            ax, ay = cv[c][0]
            d = ((ax - x) * 0.71) ** 2 + (ay - y) ** 2
            d = d ** 0.5 * 1.112
            stats['dup_le30' if d <= 30 else 'dup_le100' if d <= 100 else 'dup_le300' if d <= 300 else 'dup_gt300'] += 1
            # posizioni diverse: tengo quella più vicina alla via con quel nome (se è sulla mappa),
            # altrimenti quella più vicina agli altri civici della stessa via
            if d > 150:
                gd = gdist(tgt, [(x, y), (ax, ay)])
                if gd is not None: osm_better = gd[0] < gd[1]; stats['dup_geo'] += 1
                else: osm_better = nn(cv, c, (x, y)) < nn(cv, c, (ax, ay))
                if osm_better:
                    cv[c] = [(x, y)]; stats['dup_osm_wins'] += 1; from_osm.add((tgt, c))
            continue
        if c in cv: stats['osm_fill'] += 1
        else: stats['osm_new'] += 1
        cv[c] = [(x, y)]; from_osm.add((tgt, c))
    # civici ANNCSU lontani dalla loro via (oltre 700 m) quando quasi tutti gli altri sono vicini: posizione sbagliata
    for sid, s in streets.items():
        cs = [c for c, v in s['civ'].items() if v]
        if len(cs) < 3: continue
        gd = gdist(sid, [s['civ'][c][0] for c in cs])
        if gd is None: continue
        nearf = float(np.mean(gd <= 250))
        if nearf < 0.6: stats['vie_geo_incerte'] += 1; continue
        stats['vie_geo_ok'] += 1
        for c, dd in zip(cs, gd):
            if dd > 700 and (sid, c) not in from_osm:
                s['civ'][c] = []; stats['anncsu_lontani'] += 1
    allx = [p[0] for s in streets.values() for v in s['civ'].values() if v for p in v[:1]]
    ally = [p[1] for s in streets.values() for v in s['civ'].values() if v for p in v[:1]]
    pl = places.get(code, [])
    allx += [p[1] for p in pl]; ally += [p[2] for p in pl]
    x0 = min(allx) if allx else 0; y0 = min(ally) if ally else 0
    S = []
    for sid, s in sorted(streets.items(), key=lambda kv: kv[1]['name']):
        flat = []; noc = []; px, py = x0, y0
        for c in sorted(s['civ'], key=civ_key):
            v = s['civ'][c]
            if v:
                # più ingressi con lo stesso civico: il primo
                x, y = v[0]
                flat += [c, x - px, y - py]; px, py = x, y
                stats['civ_xy'] += 1
            else:
                noc.append(c); stats['civ_noxy'] += 1
        row = [pretty(s['name']), pretty(s['loc']) if s['loc'] else '', [pretty(a) for a in s['alt']], flat, noc]
        S.append(row)
    Pl = [[n, x - x0, y - y0] for n, x, y in pl]
    with open(os.path.join(OUT, code + '.json'), 'w', encoding='utf-8') as f:
        json.dump({'o': [x0, y0], 's': S, 'p': Pl}, f, ensure_ascii=False, separators=(',', ':'))
    stats['comuni'] += 1; stats['vie'] += len(S)

f = open('INDIR_ITA_20261201.csv', encoding='latin-1', newline='')
r = csv.reader(f, delimiter=';'); next(r)
cur = None; streets = {}
for row in r:
    code = row[1]
    if code != cur:
        flush(cur, streets); cur = code; streets = {}
        if stats['comuni'] % 500 == 0: print(stats['comuni'], round(time.time() - t0), flush=True)
    sid = row[2]
    s = streets.get(sid)
    if s is None:
        alt = [a for a in (row[6].strip(), row[7].strip()) if a and a != row[4].strip()]
        s = streets[sid] = {'name': row[4].strip(), 'loc': row[5].strip(), 'alt': alt, 'civ': {}}
    c = civ_str(row[10], row[11], row[12])
    if c is None: continue
    xy = None
    if row[15] and row[16]:
        try: xy = (round(float(row[15].replace(',', '.')) * 1e5), round(float(row[16].replace(',', '.')) * 1e5))
        except ValueError: xy = None
    v = s['civ'].get(c)
    if v is None: s['civ'][c] = [xy] if xy else []
    elif xy and not v: s['civ'][c] = [xy]
flush(cur, streets)
# comuni senza ANNCSU ma con civici OSM
for code in (set(osm) | set(places)) - (set() if not ONLY else set(osm) | set(places)):
    if not os.path.exists(os.path.join(OUT, code + '.json')): flush(code, {})
print(dict(stats), round(time.time() - t0), flush=True)
tot = sum(e.stat().st_size for e in os.scandir(OUT))
print('files', len(os.listdir(OUT)), 'MB', round(tot / 1e6, 1))
