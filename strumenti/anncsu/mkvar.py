"""Indirizzi veri ANNCSU scritti come li scriverebbe una persona (abbreviati, senza nome, con errori...).
Uscita: lista {q, x, y, ist, kind, orig} per civtest.js"""
import json, os, random, re, sys
random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 11)
N_OUT = int(sys.argv[1]) if len(sys.argv) > 1 else 1200
L = json.load(open('/home/user/osm/italia-luoghi.json'))
com = {}
for r in L:
    if len(r) > 5 and r[5] and not isinstance(r[5], str):
        com[str(r[5]).zfill(6)] = (r[0], r[1])
FRAZ = {}
for r in L:
    if len(r) > 5 and isinstance(r[5], str):
        FRAZ.setdefault((r[5], r[1]), []).append(r[0])
NOMI = set("""ADRIANO AGOSTINO ALBERTO ALDO ALESSANDRO ALESSANDRA ALFREDO AMEDEO ANDREA ANGELO ANNA ANTONIO ARMANDO ARTURO
AUGUSTO BENEDETTO BENITO BRUNO CAMILLO CARLO CARLA CESARE CLAUDIO CORRADO COSIMO CRISTOFORO DANIELE DARIO DAVIDE DOMENICO
EDMONDO EDOARDO ELENA ELIO EMILIO ENRICO ENZO ERNESTO ETTORE EUGENIO FABIO FEDERICO FELICE FERDINANDO FILIPPO FRANCESCO
FRANCESCA FRANCO GABRIELE GAETANO GIACOMO GIANNI GIORGIO GIOVANNI GIROLAMO GIULIO GIULIANO GIUSEPPE GIUSEPPINA GRAZIA
GUGLIELMO GUIDO IGNAZIO ITALO LEONARDO LORENZO LUCA LUCIANO LUIGI MARCO MARIA MARIO MASSIMO MATTEO MAURIZIO MICHELE
NICOLA NICOLO NINO PAOLO PIETRO PIERO PIO RAFFAELE RAIMONDO RENATO RICCARDO ROBERTO ROCCO ROMANO ROSA SALVATORE SANDRO
SANTE SERGIO SILVIO SIMONE STEFANO TERESA TOMMASO UGO UMBERTO VINCENZO VITTORIO""".split())
TIPI = {'VIA': ['V.', 'V'], 'VIALE': ['V.le', 'Vle'], 'PIAZZA': ['P.zza', 'P.za', 'Pza'], 'CORSO': ['C.so'], 'LARGO': ['L.go'],
        'PIAZZALE': ['P.le'], 'LOCALITA\'': ['Loc.'], 'LOCALITA': ['Loc.'], 'FRAZIONE': ['Fraz.'], 'STRADA': ['Str.']}
PREP = {'DI', 'DEL', 'DELLA', 'DELLE', 'DEI', 'DEGLI', 'DELLO', 'DA', 'DAL', 'DALLA', 'AL', 'ALLA', 'AI', 'ALLE'}
ROMAN = {'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XX', 'XXIII', 'XXIV', 'XXV'}
ROM2N = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7, 'VIII': 8, 'IX': 9, 'X': 10, 'XI': 11, 'XII': 12, 'XIII': 13,
         'XIV': 14, 'XV': 15, 'XX': 20, 'XXIII': 23, 'XXIV': 24, 'XXV': 25}
ORD = {'PRIMO': 'I', 'SECONDO': 'II', 'TERZO': 'III'}
TITOLI = {'DOTTOR', 'DOTTORE', 'DOTT', 'PROFESSOR', 'PROFESSORE', 'PROF', 'DON', 'PADRE', 'MONSIGNOR', 'GENERALE', 'CAPITANO',
          'ONOREVOLE', 'AVVOCATO', 'INGEGNER', 'INGEGNERE', 'MAESTRO', 'CARDINALE', 'PAPA', 'BEATO', 'BEATA', 'TENENTE', 'SINDACO', 'COMMENDATORE'}
KEYN = 'qwertyuiopasdfghjklzxcvbnm'


def tit(s):
    s = s.title().replace("'", "' ").replace("' ", "'")
    return re.sub(r"\b(Di|Del|Della|Delle|Dei|Degli|Dello|Da|Dal|Dalla|Al|Alla|Ai|Alle|E|In|La|Le|Lo)\b", lambda m: m.group(1).lower(), s)


def typo(w):
    w = list(w)
    k = random.choice(['swap', 'del', 'sub', 'dbl'])
    i = random.randrange(1, len(w) - 1)
    if k == 'swap':
        w[i], w[i + 1] = w[i + 1], w[i]
    elif k == 'del':
        del w[i]
    elif k == 'sub':
        w[i] = random.choice(KEYN)
    else:
        w.insert(i, w[i])
    return ''.join(w)


def variants(via):
    """tutte le varianti possibili di questo nome: [(kind, testo)]"""
    W = via.replace("'", "' ").split()
    W = [w for w in W if w]
    out = []
    t = W[0] if W else ''
    rest = W[1:]
    if t in TIPI and rest:
        out.append(('abbr', random.choice(TIPI[t]) + ' ' + tit(' '.join(rest))))
    if t in ('VIA', 'VIALE', 'PIAZZA', 'CORSO', 'LARGO', 'VICOLO') and len(rest) >= 1 and not rest[0].isdigit() and rest[0] not in ROMAN:
        out.append(('notype', tit(' '.join(rest))))
    if len(rest) >= 2 and rest[0] in NOMI and rest[1] not in PREP and len(rest[-1]) > 3:
        out.append(('nofirst', tit(' '.join([t] + rest[1:]))))
    if len(rest) >= 2 and rest[0] in TITOLI:
        out.append(('notitle', tit(' '.join([t] + rest[1:]))))
    if len(rest) >= 2 and rest[0] in PREP:
        out.append(('noprep', tit(' '.join([t] + rest[1:]))))
    if any(w in ROMAN for w in rest[1:]) or any(w in ORD for w in rest[1:]):
        out.append(('noroman', tit(' '.join([t] + [w for w in rest if w not in ROMAN and w not in ORD]))))
        out.append(('romannum', tit(' '.join([t] + [str(ROM2N[w]) if w in ROM2N else (str(ROM2N[ORD[w]]) if w in ORD else w) for w in rest]))))
    if rest and rest[0] in ROM2N and len(rest) >= 2:
        out.append(('numfirst', tit(' '.join([t, str(ROM2N[rest[0]])] + rest[1:]))))
    if 'VITTORIO' in rest and 'EMANUELE' in rest and not any(w in ROMAN or w in ORD for w in rest):
        out.append(('addroman', tit(via) + ' II'))
    if any(w in ('SAN', 'SANTA', 'SANTO') for w in rest) or "SANT'" in via:
        out.append(('santo', tit(re.sub(r"\bSANT' ?|\bSANTA |\bSANTO |\bSAN ", 'S. ', via))))
    if "'" in via:
        out.append(('apos', tit(via).replace("'", ' ')))
        out.append(('apos2', tit(via).replace("'", '')))
    longw = [w for w in rest if len(w) >= 6 and w.isalpha()]
    if longw:
        w = random.choice(longw)
        out.append(('typo', tit(' '.join(typo(x) if x == w else x for x in W))))
    return out


rows = []
sz = os.path.getsize('INDIR_ITA_20261201.csv')
with open('INDIR_ITA_20261201.csv', 'rb') as f:
    tries = 0
    while len(rows) < N_OUT * 6 and tries < N_OUT * 40:
        tries += 1
        f.seek(random.randrange(200, sz - 2000))
        f.readline()
        row = f.readline().decode('latin-1').rstrip('\n').split(';')
        if len(row) < 17 or not row[15] or row[10] in ('', '0') or row[1] not in com:
            continue
        rows.append(row)
random.shuffle(rows)
T = []
cnt = {}
CAP = N_OUT // 12 + 5
for row in rows:
    via = row[4].strip()
    vs = variants(via)
    random.shuffle(vs)
    # sceglie il tipo meno usato finora, così ci sono tutti i tipi
    vs.sort(key=lambda kv: cnt.get(kv[0], 0))
    if not vs or cnt.get(vs[0][0], 0) >= CAP:
        continue
    kind, q = vs[0]
    nome, pr = com[row[1]]
    civ = row[10].lstrip('0') + (row[11].lower() if row[11] and not row[11].isdigit() else ('/' + row[11] if row[11] else ''))
    loc = (row[5] or '').strip()
    paese = nome
    if loc and random.random() < 0.25:
        fr = [x for x in FRAZ.get((nome, pr), []) if x.upper() == loc.upper()]
        if fr:
            paese = fr[0]
            kind += '+fraz'
    x = float(row[15].replace(',', '.'))
    y = float(row[16].replace(',', '.'))
    T.append({'q': f"{q} {civ}, {paese}", 'x': x, 'y': y, 'ist': row[1], 'kind': kind, 'orig': f"{via} {civ}, {nome} ({pr})"})
    cnt[kind.split('+')[0]] = cnt.get(kind.split('+')[0], 0) + 1
    if len(T) >= N_OUT:
        break
out = sys.argv[3] if len(sys.argv) > 3 else './vartest.json'
json.dump(T, open(out, 'w'), ensure_ascii=False)
print(len(T), cnt)
for t in T[:25]:
    print(t['kind'], '|', t['q'], '|', t['orig'])
