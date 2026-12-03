#!/usr/bin/env python3
import pickle, json, math, re, collections
from shapely import wkb as W
from shapely.strtree import STRtree
from shapely.geometry import Point
D=pickle.load(open('/home/user/osm/places.pkl','rb'))
A=D['areas']; P=D['places']
prov=[];com=[];reg=[]
for lvl,t,g,oid,fw in A:
    try: geom=W.loads(g,hex=True)
    except Exception:
        try: geom=W.loads(g)
        except Exception: continue
    if lvl=='6': prov.append((t,geom))
    elif lvl=='8': com.append((t,geom))
    else: reg.append((t,geom))
print('prov',len(prov),'com',len(com),'reg',len(reg))
for t,g in prov[:200]:
    pass
def sigla(t):
    for k in ('ref','short_name','ISO3166-2'):
        v=t.get(k)
        if v:
            v=v.split('-')[-1]
            if re.fullmatch(r'[A-Z]{2}',v): return v
    return None
PS=[(sigla(t),g,t.get('name')) for t,g in prov]
bad=[n for s,g,n in PS if not s]; print('province senza sigla',bad[:20])
ptree=STRtree([g for s,g,n in PS])
def prov_of(pt):
    for i in ptree.query(pt,predicate='intersects'):
        s=PS[i][0]
        if s: return s
    # Valle d'Aosta senza provincia
    for t,g in reg:
        if g.intersects(pt) and 'Aost' in (t.get('name') or ''): return 'AO'
    return None
def primary(t):
    n=t.get('name:it') or t.get('name') or ''
    return n
def variants(t):
    out=set()
    for k in ('name','name:it','name:de','alt_name','official_name','short_name','name:fur','name:sl','name:lld'):
        v=t.get(k)
        if not v: continue
        for part in re.split(r'\s+[-/]\s+|;',v):
            part=part.strip()
            if part: out.add(part)
    return out
# luoghi per nome dentro i comuni
ctree=STRtree([g for t,g in com])
pl_by=collections.defaultdict(list)
for pid,typ,name,nit,x,y in P: pl_by[name].append((typ,x,y)); 
out=[];seen=set()
def rkm(g,x,y):
    cx=math.cos(math.radians(y));b=g.bounds
    return round(max(math.hypot((bx-x)*cx,(by-y))*111.2 for bx in (b[0],b[2]) for by in (b[1],b[3])),1)
cname={}
for i,(t,g) in enumerate(com):
    n=primary(t)
    if not n: continue
    # centro: il nodo place con lo stesso nome dentro il comune, altrimenti un punto interno
    c=None
    for nm in variants(t)|{n}:
        for typ,x,y in pl_by.get(nm,[]):
            if typ in('city','town','village') and g.contains(Point(x,y)): c=(x,y);break
        if c: break
    if not c:
        rp=g.representative_point(); c=(rp.x,rp.y)
    s=prov_of(Point(c))
    if not s: continue
    r=min(40,rkm(g,c[0],c[1]))
    al=sorted(v for v in variants(t) if v!=n)
    row=[n,s,round(c[0]*1e4),round(c[1]*1e4),r,int(t.get('ref:ISTAT') or 0)]
    if al: row+=[al]
    out.append(row); cname[i]=n
print('comuni',len(out))
nf=0
KEEP={'city','town','village','hamlet','suburb','quarter'}
for pid,typ,name,nit,x,y in P:
    if typ not in KEEP: continue
    pt=Point(x,y);ci=None
    for i in ctree.query(pt,predicate='intersects'):
        ci=i;break
    if ci is None or ci not in cname: continue
    n=nit or name
    cn=cname[ci]
    if n==cn or name==cn: continue
    s=out and None
    s=prov_of(pt)
    if not s: continue
    r=2 if typ in('hamlet','quarter') else 3
    row=[n,s,round(x*1e4),round(y*1e4),r,cn]
    al=[v for v in re.split(r'\s+[-/]\s+',name) if v and v!=n]
    if al: row.append(al)
    out.append(row);nf+=1
print('frazioni',nf)
json.dump(out,open('/home/user/osm/italia-luoghi.json','w'),ensure_ascii=False,separators=(',',':'))
import os;print('MB',os.path.getsize('/home/user/osm/italia-luoghi.json')/1e6)
