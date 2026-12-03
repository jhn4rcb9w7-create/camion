import json,sys
def load(ist): return json.load(open('civ/%06d.json'%ist))
def streets(ist,sub):
    j=load(ist); ox,oy=j['o']; out=[]
    for s in j['s']:
        if sub.lower() in s[0].lower():
            x,y=ox,oy; f=s[3]; pts=[]
            for i in range(0,len(f)-2,3):
                x+=f[i+1]; y+=f[i+2]; pts.append((f[i],round(x/1e5,5),round(y/1e5,5)))
            out.append((s[0],s[1],s[2],pts,s[4] if len(s)>4 else []))
    return out
if __name__=='__main__':
    ist=int(sys.argv[1]); sub=sys.argv[2]; want=sys.argv[3] if len(sys.argv)>3 else None
    for name,loc,alts,pts,noc in streets(ist,sub):
        sel=[p for p in pts if want is None or str(p[0])==want]
        xs=sorted(p[1] for p in pts); ys=sorted(p[2] for p in pts)
        print(name,'|',loc,'|',alts,'n',len(pts),'median',xs[len(xs)//2] if xs else None,ys[len(ys)//2] if ys else None,'sel',sel[:5])
