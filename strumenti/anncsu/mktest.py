import random, json, csv
random.seed(7)
L=json.load(open('/home/user/osm/italia-luoghi.json'))
com={}
for r in L:
    if not isinstance(r[5] if len(r)>5 else None,str) and len(r)>5 and r[5]: com[str(r[5]).zfill(6)]=(r[0],r[1])
print('comuni con istat',len(com))
# campione: righe a caso con coordinate
N=27427853; pick=set(random.sample(range(1,N),6000))
rows=[]
with open('INDIR_ITA_20261201.csv',encoding='latin-1',newline='') as f:
    for i,line in enumerate(f):
        if i in pick:
            row=line.rstrip('\n').split(';')
            if row[15] and row[10] and row[10]!='0' and row[1] in com: rows.append(row)
random.shuffle(rows); rows=rows[:400]
T=[]
for k,row in enumerate(rows):
    nome,pr=com[row[1]]
    via=row[4].title().replace("'","' ").replace("' ","'")
    civ=row[10].lstrip('0')+(row[11].lower() if row[11] and not row[11].isdigit() else ('/'+row[11] if row[11] else ''))
    x=float(row[15].replace(',','.'));y=float(row[16].replace(',','.'))
    fmt=k%3
    q=f"{via} {civ}, {nome}" if fmt==0 else (f"{nome} {via.lower()} n {civ}" if fmt==1 else f"{via}, {civ} {nome} ({pr})")
    T.append({'q':q,'x':x,'y':y,'ist':row[1]})
json.dump(T,open('./civtest.json','w'),ensure_ascii=False)
print(len(T)); print([t['q'] for t in T[:8]])
