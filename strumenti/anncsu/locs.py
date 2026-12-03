import csv, json, collections, unicodedata, re
def norm(s):
    s=''.join(c for c in unicodedata.normalize('NFD',str(s or '')) if unicodedata.category(c)!='Mn').lower().replace("'",' ').replace('’',' ')
    s=re.sub(r'[.,;]',' ',s);return re.sub(r'\s+',' ',s).strip()
L=json.load(open('/home/user/osm/italia-luoghi.json'))
com={};fr=collections.defaultdict(set)
for r in L:
    if len(r)>5 and isinstance(r[5],str): fr[(r[5],r[1])].add(norm(r[0])); [fr[(r[5],r[1])].add(norm(a)) for a in (r[6] if len(r)>6 else [])]
for r in L:
    if not (len(r)>5 and isinstance(r[5],str)) and len(r)>5 and r[5]: com[str(r[5]).zfill(6)]=(r[0],r[1])
acc=collections.defaultdict(lambda:[None,0,0.0,0.0,0])
with open('INDIR_ITA_20261201.csv',encoding='latin-1',newline='') as f:
    rd=csv.reader(f,delimiter=';');next(rd)
    for row in rd:
        loc=row[5].strip()
        if not loc: continue
        k=(row[1],norm(loc));a=acc[k]
        if a[0] is None:a[0]=loc
        a[1]+=1
        if row[15]:
            a[2]+=float(row[15].replace(',','.'));a[3]+=float(row[16].replace(',','.'));a[4]+=1
print('distinct (comune,località)',len(acc))
miss=[];have=0;noist=0
for (ist,ln),(name,n,sx,sy,nc) in acc.items():
    if ist not in com: noist+=1;continue
    cn,pr=com[ist]
    known=fr.get((cn,pr),set())|{norm(cn)}
    ln2=re.sub(r'^(localita|loc|frazione|fraz|borgo|contrada|c da|case|cascina)\s+','',ln)
    if ln in known or ln2 in known: have+=1
    else: miss.append((ist,cn,pr,name,n,(sx/nc,sy/nc) if nc else None))
print('già presenti',have,'mancanti',len(miss),'senza istat',noist,'mancanti con coordinate',sum(1 for m in miss if m[5]))
json.dump(miss,open('loc_missing.json','w'),ensure_ascii=False)
import random;random.seed(1)
for m in random.sample(miss,25): print(m)
