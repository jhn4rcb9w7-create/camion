import re, unicodedata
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

