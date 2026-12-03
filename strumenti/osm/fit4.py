import json, numpy as np, sys
from scipy.optimize import minimize
el=np.fromfile('out/cam-el.bin','<f4').astype(float); et=np.fromfile('out/cam-et.bin','<f4').astype(float); ef=np.fromfile('out/cam-ef.bin','u1')
U=np.load('cam-urban.npy').astype(float); SN=np.load('cam-sin.npy').astype(float)
CLS=ef>>3; DEST=((ef&3)==2).astype(float)
VBO=np.array([80,72,55,45,38,28.]);
vE=el/np.maximum(et-DEST*600,0.01)*3.6
CAP=np.where(vE<VBO[CLS]-0.5,vE/0.95,0.0)
legs=[]
D=json.load(open('fit1000e.json'))
for d in D:
    if not d or abs(d['km']/d['ttkm']-1)>=0.03 or d['snap']>=1500: continue
    E=np.array([x[0] for x in d['E']],int); F=np.array([x[6] for x in d['E']],float)
    legs.append((E,F,d['tts'],1.0,'naz',d['snap']))
K=json.load(open('kroutes.json')); TT=json.load(open('ktt.json'))
RW=float(sys.argv[1]) if len(sys.argv)>1 else 6.0
for i,k in enumerate(K):
    t=TT.get(str(i))
    if not t or abs(k['km']*1000/t[0]-1)>=0.035: continue
    E=np.array([x[0] for x in k['E']],int); F=np.array([x[1] for x in k['E']],float)
    legs.append((E,F,t[1],RW,'reg',0.0))
n=len(legs)
li=np.concatenate([np.full(len(l[0]),i) for i,l in enumerate(legs)]); EE=np.concatenate([l[0] for l in legs]); FF=np.concatenate([l[1] for l in legs])
TG=np.array([l[2] for l in legs]); W0=np.array([l[3] for l in legs]); G=np.array([l[4] for l in legs]); SNAP=np.array([l[5] for l in legs])
c=CLS[EE]; L=el[EE]*FF; cap=CAP[EE]; u=U[EE]; s=SN[EE]
# position of each edge in leg: within first/last 2 km?
pos=np.zeros(len(EE)); 
off=0
for i,l in enumerate(legs):
    m=len(l[0]); Lc=np.cumsum(el[l[0]]*l[1]); tot=Lc[-1]; pos[off:off+m]=np.minimum(Lc-el[l[0]]*l[1]/2, tot-(Lc-el[l[0]]*l[1]/2)); off+=m
end=pos<2000
for cc in range(6):
    m=c==cc; print('class',cc,'km tot',int(L[m].sum()/1000),'rural(u<.3)',int(L[m&(u<.3)].sum()/1000),'urban(u>.7)',int(L[m&(u>.7)].sum()/1000),'ends<2km',int(L[m&end].sum()/1000))
PRI=np.array([80,72,55,45,38,30, .7,.8,.7,.6])
def edge_time(p,c,L,cap,u,s,f):
    Vr=np.array(p[0:6]); Vu=Vr*np.concatenate([[1,1],p[6:10]]); J,kl,kh,ks=p[10:14]
    vr=Vr[c]; vu=Vu[c]; m=cap>0
    vr=np.where(m,np.minimum(vr,cap*kh),vr); vu=np.where(m,np.minimum(vu,cap*kl),vu)
    vr=np.maximum(vr,8); vu=np.maximum(vu,8)
    return L*3.6*((1-u)/vr+u/vu)*(1+ks*np.maximum(s-1,0))+J*f*(c>=2)
def model(p): return np.bincount(li,weights=edge_time(p,c,L,cap,u,s,FF),minlength=n)+p[14]+SNAP*1.3/(30/3.6)
lam=float(sys.argv[2]) if len(sys.argv)>2 else 0.0
p0=[80,72,55,45,38,28, .8,.8,.8,.8, 4,0.95,0.95,0.0, 0]
bnds=[(60,90),(50,90),(35,85),(30,85),(25,80),(15,70),(0.3,1),(0.3,1),(0.3,1),(0.3,1),(0,30),(0.4,1.1),(0.6,1.1),(0,1.5),(0,300)]
def fit(W):
    def loss(p): r=np.log(model(p)/TG); return np.sum(W*r*r)/np.sum(W)+lam*np.sum(np.log(np.array(p[:10])/PRI)**2)
    r=minimize(loss,p0,method='L-BFGS-B',bounds=bnds); return r.x
p=fit(W0)
Vr=p[0:6]; Vu=Vr*np.concatenate([[1,1],p[6:10]])
print('lam',lam,'Vr',np.round(Vr,1),'Vu',np.round(Vu,1),'J kl kh ks a0',np.round(p[10:],2))
R=model(p)/TG
for g in ('naz','reg'):
    m=G==g
    print(g,'n',m.sum(),'after median %.3f p90 %.3f mean|log| %.3f'%(np.median(R[m]),np.percentile(np.abs(np.log(R[m])),90),np.mean(np.abs(np.log(R[m])))))
print('reg after',np.round(R[G=='reg'],2))
if len(sys.argv)>3:
    ri=np.where(G=='reg')[0]; lo=[]
    for i in ri:
        W=W0.copy(); W[i]=0; q=fit(W); lo.append(model(q)[i]/TG[i])
    lo=np.array(lo); print('LOO reg',np.round(lo,2),'median %.3f mean|log| %.3f'%(np.median(lo),np.mean(np.abs(np.log(lo)))))
json.dump(list(map(float,p)),open('fit4params.json','w'))
m=np.isin(li,np.where(G=='reg')[0])
for cc in range(6):
    mm=m&(c==cc); print('REG class',cc,'km',round(L[mm].sum()/1000,1),'rural',round(L[mm&(u<.3)].sum()/1000,1),'urban',round(L[mm&(u>.7)].sum()/1000,1))
