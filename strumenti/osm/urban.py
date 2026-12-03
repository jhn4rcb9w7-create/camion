#!/usr/bin/env python3
"""Quanto di ogni arco del navigatore è dentro un paese: celle di ~250 m con strade residenziali."""
import numpy as np, time
t0=time.time()
D=np.load('it.edges.npz')
cls=D['cls'];goff=D['goff'];gx=D['gx'];gy=D['gy']
res=np.nonzero((cls==6)|(cls==7))[0]
# vertici delle strade residenziali
idx=np.concatenate([np.arange(goff[e],goff[e+1]) for e in res[:: 1]])
CX,CY=3000,2250  # 1e-6 gradi: ~240 m x 250 m
cx=(gx[idx]//CX).astype(np.int64);cy=(gy[idx]//CY).astype(np.int64)
key=cx*1000000+cy
u,c=np.unique(key,return_counts=True)
print('residential vertices',len(idx),'cells',len(u),round(time.time()-t0),flush=True)
built=u[c>=3]
# archi del navigatore
nx=np.fromfile('out/cam-nx.bin','<i4');ny=np.fromfile('out/cam-ny.bin','<i4');ea=np.fromfile('out/cam-ea.bin','<u4');eb=np.fromfile('out/cam-eb.bin','<u4')
go=np.fromfile('out/cam-go.bin','<u4');px=np.fromfile('out/cam-gx.bin','<i4');py=np.fromfile('out/cam-gy.bin','<i4')
m=len(ea);U=np.zeros(m,np.float32);SIN=np.zeros(m,np.float32)
bs=set(built.tolist())
for e in range(m):
    xs=np.concatenate([[nx[ea[e]]],px[go[e]:go[e+1]],[nx[eb[e]]]]).astype(np.float64)*10
    ys=np.concatenate([[ny[ea[e]]],py[go[e]:go[e+1]],[ny[eb[e]]]]).astype(np.float64)*10
    k=np.cos(np.radians(ys[0]/1e6))
    seg=np.hypot(np.diff(xs)*k,np.diff(ys))*0.111  # metri
    L=seg.sum()
    if L<=0: continue
    # punti ogni ~60 m
    n=max(2,int(L/60)+1);t=np.linspace(0,L,n);cum=np.concatenate([[0],np.cumsum(seg)])
    sx=np.interp(t,cum,xs);sy=np.interp(t,cum,ys)
    kk=(sx//CX).astype(np.int64)*1000000+(sy//CY).astype(np.int64)
    U[e]=np.mean([q in bs for q in kk.tolist()])
    D2=np.hypot((xs[-1]-xs[0])*k,ys[-1]-ys[0])*0.111
    SIN[e]=L/D2 if D2>1 else 1
    if e%200000==0: print(e,round(time.time()-t0),flush=True)
np.save('cam-urban.npy',U);np.save('cam-sin.npy',SIN)
print('done',round(time.time()-t0),'urban mean',float(U.mean()))
