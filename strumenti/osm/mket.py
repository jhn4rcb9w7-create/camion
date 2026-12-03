# nuovi tempi per arco (secondi, senza penalità "solo destinazione": la mette l'app nel costo)
import json, numpy as np
el=np.fromfile('out/cam-el.bin','<f4').astype(float); et=np.fromfile('out/cam-et.bin','<f4').astype(float); ef=np.fromfile('out/cam-ef.bin','u1')
U=np.load('cam-urban.npy').astype(float); SN=np.load('cam-sin.npy').astype(float)
CLS=ef>>3; DEST=((ef&3)==2).astype(float)
VBO=np.array([80,72,55,45,38,28.])
vE=el/np.maximum(et-DEST*600,0.01)*3.6
CAP=np.where(vE<VBO[CLS]-0.5,vE/0.95,0.0)
p=json.load(open(__import__('sys').argv[1]))
Vr=np.array(p[0:6]); Vu=Vr*np.concatenate([[1,1],p[6:10]]); J,kl,kh,ks=p[10:14]
vr=Vr[CLS]; vu=Vu[CLS]; m=CAP>0
vr=np.where(m,np.minimum(vr,CAP*kh),vr); vu=np.where(m,np.minimum(vu,CAP*kl),vu)
vr=np.maximum(vr,8); vu=np.maximum(vu,8)
T=el*3.6*((1-U)/vr+U/vu)*(1+ks*np.maximum(SN-1,0))
print('J',J,'edges',len(T),'old mean v (no dest)',np.round(np.sum(el)/np.sum(et-DEST*600)*3.6,1),'new',np.round(np.sum(el)/np.sum(T)*3.6,1))
for c in range(6):
    mm=CLS==c; print(c,'km',int(el[mm].sum()/1000),'v old',round(el[mm].sum()/np.sum((et-DEST*600)[mm])*3.6,1),'new',round(el[mm].sum()/T[mm].sum()*3.6,1))
T.astype('<f4').tofile('out/cam-et2.bin')
