import os
import cv2, numpy as np, json, sys
from scipy.stats import qmc
hdr, tm, out = sys.argv[1:4]
im=cv2.imread(hdr,cv2.IMREAD_UNCHANGED)[:,:,::-1].astype(np.float64); H,W,_=im.shape
v=(np.arange(H)+.5)/H; th=(0.5-v)*np.pi; phi=((np.arange(W)+.5)/W-0.5)*2*np.pi; dw=(np.pi/H)*(2*np.pi/W)*np.cos(th)[:,None]*np.ones((1,W)); L=im@[0.2126,0.7152,0.0722]
d=np.stack([np.cos(phi)[None]*np.cos(th)[:,None],np.sin(th)[:,None]*np.ones((1,W)),np.sin(phi)[None]*np.cos(th)[:,None]],-1)
m=L>np.percentile(L,99.95)*3; w=(L*dw*m)[...,None]; s=(d*w).sum((0,1)); s/=np.linalg.norm(s); E=(im*dw[...,None]*m[...,None]).sum((0,1)); print('matahari',s.round(4),'elev',np.degrees(np.arcsin(s[1])).round(1),'azimut',np.degrees(np.arctan2(s[2],s[0])).round(1),'E',E.round(2))
cap=np.percentile(L[th>0],99.5)*2.5; sky=im*np.minimum(1,cap/np.maximum(L,1e-9))[...,None]; g=(sky@[0.2126,0.7152,0.0722])[...,None]; sky=g+(sky-g)*0.70
up=th>0; P=(sky@[0.2126,0.7152,0.0722])*dw*(np.clip(np.sin(th),0,1)*0.75+0.25)[:,None]*up[:,None]; p=P/P.sum(); u=qmc.Sobol(2,scramble=False).random(1024)[1:]
row=p.sum(1); cr=np.cumsum(row); ri=np.minimum(np.searchsorted(cr,u[:,0]),H-1); cc=np.cumsum(p,1); ci=np.array([min(np.searchsorted(cc[r],x*row[r]),W-1) for r,x in zip(ri,u[:,1])]); q=d[ri,ci]; En=sky[ri,ci]/(p[ri,ci]/dw[ri,ci])[:,None]
for N in (16,64,512): print(N,'iradiansi',(En[:N]*np.maximum(q[:N,1:2],0)).mean(0).round(3))
json.dump(dict(matahari=s.tolist(),contoh=np.round(np.c_[q,En][:512],4).tolist()),open(out+'/langit.json','w'))
# belahan bawah env diganti warna tanah/lantai supaya pantulannya masuk akal
low=th<0; tanah=np.array([0.55,0.49,0.42]); e=sky.copy(); f=np.clip(-th/np.radians(6),0,1)[:,None,None]; e=e*(1-f)+tanah*f; e=cv2.resize(e.astype(np.float32),(512,256),interpolation=cv2.INTER_AREA); cv2.imwrite(out+'/env.hdr',e[:,:,::-1])
t=cv2.imread(tm); h=t.shape[0]; a,b=int(h*0.20),int(h*0.515); c=t[a:b]; cv2.imwrite(out+'/latar.webp',c,[cv2.IMWRITE_WEBP_QUALITY,84]); print('latar',c.shape,round(a/h,5),round(b/h,5)); cv2.imwrite('/tmp/latar_kecil.jpg',cv2.resize(c,(2000,int(2000*c.shape[0]/c.shape[1]))))
