#!/usr/bin/env python3
"""Posizione stimata dei civici che non hanno coordinate (ANNCSU senza coordinate e niente su OpenStreetMap).
Per ogni via con meno di 2 civici con coordinate cerca la via OSM con lo stesso nome dentro il comune,
ne prende l'asse (il percorso più lungo) e mette i civici in ordine di numero lungo la via, a partire
dal capo più vicino al centro del paese (o della frazione), come dice la regola della numerazione civica;
se la via ha già un civico con coordinate, il verso è quello che lo mette più vicino al suo posto.

Il nome della via su OSM può essere scritto in un altro modo; si accetta, in quest'ordine:
 1. stesso nome (come mkciv);
 2. stesse parole in altro ordine, se su ANNCSU non c'è un'altra via così: "Via Cossa Pietro" = "Via Pietro Cossa";
 3. senza il nome di battesimo o il titolo, se nel comune c'è una sola via così sia su ANNCSU sia su OSM:
    "Via Guglielmo Marconi" = "Via Marconi" (solo nomi di persona e titoli, vedi NOMI);
 4. Via al posto di Viale (o il contrario), se è l'unica: "Viale XXV Aprile" = "Via Venticinque Aprile".
Prima i civici veri presi da OSM con la via scritta in altro ordine ("Via Pietro Cossa 8") vanno sulla via di ANNCSU.
Con EVAL=1 non scrive niente: prova le regole 2-4 sulle vie che hanno già i civici con coordinate e dice quante volte
la via trovata è quella giusta (civici veri vicini all'asse della via trovata).

Legge civ/<ISTAT>.json e scrive ESTOUT/<ISTAT>.json con un sesto elemento per via:
 [nome, località, [altri nomi], [civ,dx,dy,...], [civici senza posizione], [civ,dx,dy,... stimati]]
(dx,dy come per i civici veri: differenze in 1e-5 gradi, il primo dall'origine "o")."""
import json, os, sys, math, collections, time, re, pickle, csv
import numpy as np, shapely
from shapely import wkb as W
from shapely.geometry import LineString, MultiLineString, Point
import civnorm as cn
from civgeo import StreetGeo, cum, at, dm

t0 = time.time()
SRC = os.environ.get('CIVIN', 'civ'); DST = os.environ.get('ESTOUT', 'civ_est')
ONLY = set(x for x in os.environ.get('ONLY', '').split(',') if x)
EVAL = bool(os.environ.get('EVAL'))
if not EVAL: os.makedirs(DST, exist_ok=True)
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
D = pickle.load(open('/home/user/osm/places.pkl', 'rb'))
poly_of = {}
for lvl, t, g, oid, fw in D['areas']:
    if lvl != '8' or not t.get('ref:ISTAT'): continue
    try: geom = W.loads(g, hex=True)
    except Exception:
        try: geom = W.loads(g)
        except Exception: continue
    poly_of.setdefault(t['ref:ISTAT'].zfill(6), geom)
del D
print('poligoni', len(poly_of), round(time.time() - t0), flush=True)
G = StreetGeo()
print('geometria', round(time.time() - t0), flush=True)
stats = collections.Counter()
EV = collections.defaultdict(list)

# nomi di persona e titoli: le sole parole che possono mancare ("Via Guglielmo Marconi" = "Via Marconi").
# Parole come vicinale, comunale, nuova, vecchia, monte no: a Napoli "Via Vicinale Molino Vetere" e "Via Molino Vetere" sono due vie.
NOMI = set("""giuseppe francesco giovanni antonio luigi pietro carlo vincenzo domenico mario angelo paolo salvatore michele giacomo
gaetano nicola enrico alessandro andrea filippo cesare pasquale raffaele vittorio giulio tommaso guido alberto antonino giorgio emilio
lorenzo stefano alfredo umberto ettore bruno nicolo niccolo aldo bartolomeo maria federico gino girolamo gerolamo agostino eugenio ernesto
franco vito alfonso ugo guglielmo ferdinando matteo marco augusto sebastiano leonardo benedetto attilio camillo renato achille silvio
armando ignazio roberto luciano carmelo emanuele arturo riccardo gaspare giacinto gabriele edoardo amedeo adolfo adriano alcide amilcare
anselmo aurelio baldassarre basilio bernardino bernardo biagio bonaventura calogero ciro claudio clemente corrado cosimo costantino
cristoforo damiano dante dario davide diego dino egidio elia elio enzo ercole ezio fabio fausto ferruccio filiberto fiorenzo flavio fulvio
gennaro germano giacchino gioacchino gian giambattista giovanbattista giovan battista giuliano gregorio italo ivo lamberto leone leopoldo
liborio lino livio lodovico ludovico luca lucio manlio marcello mariano marino martino massimo massimiliano mattia mauro natale nazario
nello nino orazio oreste orlando osvaldo ottavio ottorino pellegrino pio placido pompeo prospero quintino raimondo remo renzo rinaldo
rocco rodolfo rolando romolo rosario ruggero ruggiero sabatino sandro sante saverio sergio severino silvestro simone stanislao tancredi
teodoro tito tiziano tullio ubaldo ulisse valentino valerio virgilio walter zaccaria alessio alberico alfio amerigo angiolo antonello
arnaldo arrigo carmine cataldo celestino crescenzo demetrio donato elvio emidio erminio ettore eusebio evaristo fedele fortunato
galileo gerardo gesualdo gianni giorgio giosue goffredo guerino innocenzo ippolito lazzaro leandro lelio luigino menotti modesto
nunzio olindo onorato pasqualino pierluigi piero pier pierdomenico pierpaolo raffaello sesto settimio severo silvano teofilo tomaso
venanzio vladimiro anna giuseppina rosa angela giovanna teresa lucia carmela caterina francesca antonietta carla elena grazia elisabetta
margherita rita laura luisa paola adele adelaide agnese alba alessandra alice amalia angelina antonia assunta beatrice bianca carolina
chiara cristina clara dora elsa emma ester eleonora elvira emilia eugenia filomena flora franca gemma gina giulia giuliana ida ines irene
isabella lidia lina livia lucrezia luigia marta matilde nella nina olga pia rachele rina rosalia rosaria sara silvia sofia vittoria
don padre suor fra frate generale dottor dottore professor professore monsignor monsignore cardinale ingegnere ingegner avvocato onorevole
maestro maestra parroco canonico sacerdote beato beata capitano tenente colonnello maresciallo sergente ammiraglio commendatore
cavaliere senatore deputato sindaco papa presidente re regina principe principessa conte contessa marchese duca santo""".split())


def wds(nm):
    """parole del nome senza tipo, in ordine alfabetico: "Via Cossa Pietro" -> ('cossa', 'pietro')"""
    return tuple(sorted(x for x in cn.core2(str(nm).replace('-', ' ')).split(' ') if x))


def solo_nomi(ws):
    return all(x in NOMI or len(x) == 1 for x in ws)


# le vie vere di ANNCSU (STRAD_ITA, senza le vie aggiunte da OSM): quante vie per chiave, per comune
GP = collections.defaultdict(collections.Counter); GW = collections.defaultdict(collections.Counter)
GIDX = collections.defaultdict(lambda: collections.defaultdict(set)); GN = collections.defaultdict(set)
def load_strad():
    with open(os.environ.get('STRAD', 'STRAD_ITA_20261201.csv'), encoding='latin-1', newline='') as f:
        rd = csv.reader(f, delimiter=';'); next(rd)
        for row in rd:
            code = row[1]
            if ONLY and code not in ONLY: continue
            keys = {(cn.ltype(x), wds(x)) for x in (row[4], row[7], row[8]) if x and x.strip()}
            for x in (row[4], row[7], row[8]):
                if x and x.strip(): GN[code].add(cn.norm(x))
            keys = {k for k in keys if k[1]}
            for k in keys:
                GP[code][k] += 1
                for w in k[1]: GIDX[code][w].add(k)
            for w in {k[1] for k in keys}: GW[code][w] += 1


def sig(ws):
    return any(len(x) >= 4 and not x.isdigit() for x in ws)


def base_num(c):
    m = re.match(r'(\d+)', str(c))
    return int(m.group(1)) if m else 0


load_strad()
print('STRAD_ITA', len(GP), round(time.time() - t0), flush=True)


class Comune:
    """vie OSM del comune e nomi ANNCSU, per cercare la via OSM di una via ANNCSU"""
    def __init__(self, code, j, e, e0=()):
        self.code = code
        self.in0 = set(int(i) for i in e0)
        self.idx = collections.defaultdict(list)
        self.onames = collections.defaultdict(list)
        for i in e:
            if G.kn[i] >= 0: self.idx[int(G.kn[i])].append(int(i))
            if G.kc[i] >= 0: self.idx[int(G.kc[i])].append(int(i))
            nm = G.NAMES[int(G.nid[i])]
            if nm: self.onames[nm].append(int(i))
        self.oinfo = {}
        self.by_perm = collections.defaultdict(set); self.by_W = collections.defaultdict(set)
        self.word_idx = collections.defaultdict(set)
        for nm in self.onames:
            t, ws = cn.ltype(nm), wds(nm)
            if not ws: continue
            self.oinfo[nm] = (t, ws)
            self.by_perm[(t, ws)].add(nm); self.by_W[ws].add(nm)
            for x in ws: self.word_idx[x].add(nm)
        self.ainfo = []
        self.aword = collections.defaultdict(set)
        for k, s in enumerate(j['s']):
            keys = [(cn.ltype(nm), wds(nm)) for nm in [s[0]] + list(s[2] or [])]
            self.ainfo.append(keys)
            for t, ws in keys:
                for x in ws: self.aword[x].add(k)
        self.locs = dict(frz.get(code, {}))
        ox, oy = j['o']
        for p in j.get('p', []):
            self.locs.setdefault(cn.norm(p[0]), ((ox + p[1]) / 1e5, (oy + p[2]) / 1e5))
        self.locs.pop('', None)

    def dentro(self, names):
        """la via è (quasi tutta) dentro il comune, non sul confine: per le regole 3 e 4"""
        ed = [i for nm in names for i in self.onames.get(nm, ())]
        return bool(ed) and sum(1 for i in ed if i in self.in0) >= 0.5 * len(ed)

    def edges_of(self, names, skip=()):
        out = set()
        for nm in names:
            if nm in skip: continue
            out.update(self.onames.get(nm, ()))
        return out

    def exact(self, names):
        edges = set()
        for nm in names:
            for key in (('n', cn.nkey(nm)), ('c', cn.ltype(nm), cn.core2(nm))):
                kid = G.KID.get(key)
                if kid is not None: edges.update(self.idx.get(kid, []))
        return edges

    def exact_names(self, names):
        """nomi OSM che la regola 1 troverebbe (per la prova)"""
        if not hasattr(self, 'kmap'):
            self.kmap = collections.defaultdict(set)
            for nm in self.onames:
                self.kmap[('n', cn.nkey(nm))].add(nm); self.kmap[('c', cn.ltype(nm), cn.core2(nm))].add(nm)
        out = set()
        for nm in names: out |= self.kmap.get(('n', cn.nkey(nm)), set()) | self.kmap.get(('c', cn.ltype(nm), cn.core2(nm)), set())
        return out

    def perm(self, keys, skip=()):
        names = set()
        for t, ws in keys:
            if ws and GP[self.code][(t, ws)] <= 1: names |= self.by_perm.get((t, ws), set())
        return names - set(skip)

    def subset(self, keys, me, skip=()):
        for t, ws in keys:
            if not ws or not sig(ws): continue
            S = set(ws); cand = set()
            for x in ws:
                for nm in self.word_idx.get(x, ()):
                    if nm in skip: continue
                    t2, w2 = self.oinfo[nm]
                    if t2 != t or w2 == ws: continue
                    S2 = set(w2)
                    if (S2 <= S or S <= S2) and sig(S & S2) and solo_nomi(S ^ S2): cand.add((t2, w2))
            if len(cand) != 1: continue
            (t2, w2), = cand; S2 = set(w2)
            # su ANNCSU una sola via (questa) che può essere quella di OSM
            n = 0
            for (t3, w3) in set().union(*(GIDX[self.code].get(x, set()) for x in w2)):
                if t3 != t2: continue
                S3 = set(w3)
                if (S3 <= S2 or S2 <= S3) and sig(S3 & S2): n += GP[self.code][(t3, w3)]
            if n <= 1 and self.dentro(self.by_perm[(t2, w2)]): return self.by_perm[(t2, w2)] - set(skip)
        return set()

    def othertype(self, keys, me, skip=()):
        for t, ws in keys:
            if not ws or not sig(ws): continue
            grp = self.by_W.get(ws, set()) - set(skip)
            types = {self.oinfo[nm][0] for nm in grp}
            if len(types) != 1: continue
            t2 = next(iter(types))
            # solo Via/Viale ("Viale XXV Aprile" = "Via Venticinque Aprile"): una piazza e una via con lo stesso nome possono essere lontane
            if {t, t2} != {'via', 'viale'}: continue
            if GW[self.code][ws] <= 1 and self.dentro(grp): return grp
        return set()

    def find(self, s, me, skip=()):
        """(regola, archi, centro della frazione o None)"""
        names = [s[0]] + list(s[2] or [])
        keys = self.ainfo[me]
        if not skip:
            e = self.exact(names)
            if e: return 'nome', e, None
        nm = self.perm(keys, skip)
        if nm: return 'ordine', self.edges_of(nm), None
        nm = self.subset(keys, me, skip)
        if nm: return 'parte', self.edges_of(nm), None
        nm = self.othertype(keys, me, skip)
        if nm: return 'tipo', self.edges_of(nm), None
        return None, set(), None


def line_dist(edges, pts):
    """distanza in metri di ogni punto dalla via (archi)"""
    k = math.cos(math.radians(pts[0][1]))
    lines = [LineString([(x * k, y) for x, y in G.edge_pts(i)]) for i in edges if G.goff[i + 1] - G.goff[i] >= 2]
    if not lines: return None
    ml = MultiLineString(lines)
    return [ml.distance(Point(p[0] * k, p[1])) * 111195 for p in pts]


def do(code):
    j = json.load(open(os.path.join(SRC, code + '.json'), encoding='utf-8'))
    ox, oy = j['o']
    need = [s for s in j['s'] if len(s) > 4 and s[4] and len(s[3]) < 6]
    if (not need and not EVAL) or code not in poly_of:
        return j, False
    poly = poly_of[code]
    x0, y0, x1, y1 = poly.bounds
    e = G.in_box(x0 - 0.002, y0 - 0.002, x1 + 0.002, y1 + 0.002)
    if len(e):
        # solo gli archi dentro il comune (con 150 m di margine): le vie con lo stesso nome dei paesi vicini non contano
        inside = shapely.contains_xy(poly.buffer(0.0015), G.mx[e], G.my[e])
        e = e[inside]
    e0 = e[shapely.contains_xy(poly, G.mx[e], G.my[e])] if len(e) else e
    C = Comune(code, j, e, e0)
    C.all_names = [s[0] for s in j['s']]
    ctr0 = centre.get(code) or (poly.centroid.x, poly.centroid.y)
    if EVAL:
        for me, s in enumerate(j['s']):
            if len(s[3]) < 9: continue
            known = []; x, y = ox, oy
            for k in range(0, len(s[3]) - 2, 3):
                x += s[3][k + 1]; y += s[3][k + 2]; known.append((x / 1e5, y / 1e5))
            names = [s[0]] + list(s[2] or [])
            if C.exact(names): continue
            stats['prova_vie_senza_nome_osm'] += 1
            rule, edges, _ = C.find(s, me)
            if not rule: continue
            d = line_dist(edges, known)
            if d is None: continue
            EV[rule].append(float(np.median(d)))
            if os.environ.get('DEBUG') and np.median(d) > 150:
                print('  sbagliata?', code, rule, s[0], '->', sorted({G.NAMES[int(G.nid[i])] for i in edges})[:4], round(float(np.median(d))))
        return j, False
    changed = False
    # vie gemelle: la stessa via scritta con le parole in altro ordine, con i civici presi da OSM
    # ("Via Pietro Cossa" con i civici veri, "Via Cossa Pietro" di ANNCSU senza coordinate)
    by_pk = collections.defaultdict(list)
    for k2, s2 in enumerate(j['s']):
        if len(s2[3]) >= 3:
            for key in set(C.ainfo[k2]):
                if key[1]: by_pk[key].append(k2)
    for me, s in enumerate(j['s']):
        if len(s) < 5 or not s[4] or len(s[3]) >= 6: continue
        stats['vie'] += 1
        known = []
        x, y = ox, oy
        for k in range(0, len(s[3]) - 2, 3):
            x += s[3][k + 1]; y += s[3][k + 2]; known.append((s[3][k], x / 1e5, y / 1e5))
        twins = set()
        for key in set(C.ainfo[me]):
            if GP[code][key] > 1: continue
            for k2 in by_pk.get(key, ()):
                s2 = j['s'][k2]
                # solo le vie che ANNCSU non ha (aggiunte dai civici OSM)
                if k2 == me or cn.norm(s2[0]) == cn.norm(s[0]) or cn.norm(s2[0]) in GN[code]: continue
                if s[1] and s2[1] and cn.norm(s[1]) != cn.norm(s2[1]): continue
                twins.add(k2)
        if twins:
            have = {k[0] for k in known}; add = []
            for k2 in sorted(twins):
                s2 = j['s'][k2]; x, y = ox, oy
                for k in range(0, len(s2[3]) - 2, 3):
                    x += s2[3][k + 1]; y += s2[3][k + 2]
                    if s2[3][k] in have: continue
                    have.add(s2[3][k]); add.append((s2[3][k], x / 1e5, y / 1e5))
            if add:
                known += add
                arr = []; px, py = ox, oy
                for cv, xx, yy in sorted(known, key=lambda t: cn.civ_key(t[0])):
                    ix, iy = round(xx * 1e5), round(yy * 1e5); arr += [cv, ix - px, iy - py]; px, py = ix, iy
                s[3] = arr
                s[4] = [v for v in s[4] if v not in have]
                stats['vie_gemelle'] += 1; stats['civ_gemelle'] += len(add)
                changed = True
                if not s[4] or len(s[3]) >= 6: continue  # con 2 civici veri l'app fa da sé: "tra il 8 e il 12"
        rule, edges, lctr = C.find(s, me)
        if not edges:
            stats['vie_senza_mappa'] += 1; stats['civ_senza_mappa'] += len(s[4])
            if os.environ.get('DEBUG'): print('  senza mappa:', code, s[0], '|', s[1], '|', len(s[4]))
            continue
        stats['vie_' + rule] += 1; stats['civ_' + rule] += len(s[4])
        comps = G.components(sorted(edges))
        ctr = ctr0
        if s[1] and cn.norm(s[1]) in frz[code]: ctr = frz[code][cn.norm(s[1])]
        if lctr: ctr = lctr
        # quale pezzo: quello con il civico che c'è, altrimenti quello vicino alla frazione, altrimenti il più lungo
        if len(comps) > 1:
            if known:
                ref = known[0][1:]
            elif lctr or (s[1] and cn.norm(s[1]) in frz[code]):
                ref = ctr
            else:
                ref = None
            if ref is not None:
                def cd(cp):
                    return min(dm(G.edge_pts(i)[0], ref) for i in cp[1])
                comp = min(comps, key=cd)[1]
            else:
                comp = comps[0][1]
        else:
            comp = comps[0][1]
        if lctr and min(dm(G.edge_pts(i)[0], lctr) for i in comp) > 3000:
            stats['vie_frazione_lontana'] += 1; continue
        pts, Lp = G.longest_path(comp)
        if len(pts) < 2 or Lp < 5:
            stats['vie_corte'] += 1; continue
        c = cum(pts); Lp = c[-1]
        nums = sorted(set(base_num(v) for v in list(s[4]) + [k[0] for k in known] if base_num(v) > 0))
        rng = {}
        for par in (0, 1):
            ns = [n for n in nums if n % 2 == par]
            if ns: rng[par] = (ns[0], ns[-1])
        def pos(n, rev):
            lo, hi = rng.get(n % 2, (n, n))
            f = (n - lo) / (hi - lo) if hi > lo else 0.5
            if rev: f = 1 - f
            return at(pts, c, f * Lp)
        if known and base_num(known[0][0]) > 0:
            kn0 = known[0]; n0 = base_num(kn0[0])
            rev = dm(pos(n0, True), kn0[1:]) < dm(pos(n0, False), kn0[1:])
        else:
            rev = dm(pts[0], ctr) > dm(pts[-1], ctr)
        est = []; noc = []; px, py = ox, oy
        for v in sorted(s[4], key=cn.civ_key):
            n = base_num(v)
            if n <= 0: noc.append(v); continue
            ex, ey = pos(n, rev)
            ix, iy = round(ex * 1e5), round(ey * 1e5)
            est += [v, ix - px, iy - py]; px, py = ix, iy
        stats['civ_stimati'] += len(est) // 3; stats['civ_senza_numero'] += len(noc)
        s[4] = noc
        while len(s) < 6: s.append([])
        s[5] = est
        changed = True
    return j, changed


files = sorted(f[:-5] for f in os.listdir(SRC) if f.endswith('.json'))
if ONLY: files = [f for f in files if f in ONLY]
for k, code in enumerate(files):
    j, ch = do(code)
    if not EVAL:
        with open(os.path.join(DST, code + '.json'), 'w', encoding='utf-8') as f:
            json.dump(j, f, ensure_ascii=False, separators=(',', ':'))
    if k % 500 == 0: print(k, dict(stats), round(time.time() - t0), flush=True)
print(dict(stats), round(time.time() - t0), flush=True)
if EVAL:
    for r, a in sorted(EV.items()):
        a = np.array(a)
        print(f"{r:10s} vie {len(a):6d}  giusta (<=50 m) {100*np.mean(a<=50):5.1f}%  <=150 m {100*np.mean(a<=150):5.1f}%  sbagliata (>500 m) {100*np.mean(a>500):5.1f}%")
else:
    tot = sum(e.stat().st_size for e in os.scandir(DST))
    print('files', len(os.listdir(DST)), 'MB', round(tot / 1e6, 1))
