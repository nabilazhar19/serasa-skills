# Bunyi dibuat dari nol (tanpa rekaman orang lain): modal besi, kawat, kapur, kayu, pita meteran, gempa, dan musiknya
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, sosfiltfilt
SR=48000; R=np.random.default_rng(7)
n_=lambda d:int(round(d*SR)); t_=lambda d:np.arange(n_(d))/SR
def lp(x,f,o=4): return sosfilt(butter(o,min(f,SR*0.49)/(SR/2),'low',output='sos'),x)
def hp(x,f,o=4): return sosfilt(butter(o,f/(SR/2),'high',output='sos'),x)
def bp(x,a,b,o=3): return sosfilt(butter(o,[a/(SR/2),min(b,SR*0.49)/(SR/2)],'band',output='sos'),x)
def env(d,a=0.002,r=None,k=5.0):
    t=t_(d); e=np.exp(-k*t/(r or d)); m=max(1,n_(a)); e[:m]*=np.linspace(0,1,m); f=min(len(e),n_(0.004)); e[-f:]*=np.linspace(1,0,f); return e
def norm(x,p=1.0): m=np.max(np.abs(x)) or 1; return x/m*p
def derau(d): return R.standard_normal(n_(d))
# ruang: ekor pendek luar ruang, stereo
def ruang(d=0.9,terang=5200,benih=3):
    r=np.random.default_rng(benih); L=[]
    for _ in range(2): x=r.standard_normal(n_(d))*np.exp(-6.2*t_(d)/d); x=lp(hp(x,220),terang); x[:n_(0.012)]*=np.linspace(0,1,n_(0.012)); L.append(x/np.sqrt((x**2).sum()))
    return np.stack(L)
RU=ruang(); RB=ruang(1.9,3800,9)
def basah(x,g=0.18,ir=None):
    ir=RU if ir is None else ir; x=np.atleast_2d(x); x=np.repeat(x,2,0) if x.shape[0]==1 else x; w=np.stack([fftconvolve(x[i],ir[i]) for i in range(2)]); o=np.zeros_like(w); o[:,:x.shape[1]]+=x; return o+w*g
# besi beton: batang bebas-bebas, rasio nada 1 : 2,76 : 5,40 : 8,93 : 13,3
def besi(f0=1100,d=0.7,keras=1.0,redam=1.0,benih=None):
    r=np.random.default_rng(benih) if benih is not None else R; t=t_(d); x=np.zeros_like(t)
    for q,a,k in ((1,1,3.2),(2.756,0.85,4.6),(5.404,0.62,7.0),(8.933,0.40,10),(13.34,0.22,15)):
        for s in (-1,1): f=f0*q*(1+s*0.0016*(1+r.random())); 
        x+=a*np.exp(-t*k*redam*(1+0.3*r.random())*1.6)*np.sin(2*np.pi*f*t+r.random()*6)
        x+=0.5*a*np.exp(-t*k*redam*2.1)*np.sin(2*np.pi*f*1.006*t+r.random()*6)
    c=derau(0.012)*np.exp(-t_(0.012)*420); x[:len(c)]+=c*1.3*keras; m=n_(0.0012); x[:m]*=np.linspace(0,1,m); return norm(hp(x,300))
def klik(f=3200,d=0.05,k=9): return norm(bp(derau(d),f*0.6,f*1.7)*env(d,0.0005,k=k)+0.7*np.sin(2*np.pi*f*t_(d))*env(d,0.0005,k=14))
def desir(d=0.5,a=500,b=5000,naik=0.6,q=1.6):   # whoosh: pita frekuensi bergeser
    N=n_(d); x=derau(d); u=np.arange(N)/N; o=np.zeros(N); B=1024; h=np.hanning(B); 
    for i in range(0,N-B,B//4):
        w=u[i+B//2]; f=a*(b/a)**np.sin(np.pi*min(1,w/(2*naik)) if w<naik else np.pi/2+ (w-naik)/(1-naik)*np.pi/2)**1.0; X=np.fft.rfft(x[i:i+B]*h); F=np.fft.rfftfreq(B,1/SR); X*=np.exp(-(np.log((F+1)/f)/ (0.62/q*1.6))**2); o[i:i+B]+=np.fft.irfft(X)*h
    e=np.where(u<naik,(u/naik)**2.2,((1-u)/(1-naik))**1.6); return norm(o*e)
def gesek(d=0.4,f=2600,kasar=60):   # besi digeser di atas besi
    t=t_(d); x=bp(derau(d),f*0.5,f*2.4); g=0.55+0.45*np.abs(np.sin(np.cumsum(kasar*(1.25-0.8*t/d))/SR*np.pi)); y=x*g; y+=0.35*bp(derau(d),5200,9000)*g; return norm(y*np.minimum(1,t/0.03)*np.minimum(1,(d-t)/0.05)**0.8)
def pilin(d=0.42,f=1500):   # kawat dipilin tang: derit kecil + butiran
    t=t_(d); x=np.zeros_like(t); k=0
    while k<d-0.02: g=besi(f*(0.8+0.5*R.random()),0.03,redam=9)*(0.25+0.75*R.random()); i=n_(k); x[i:i+len(g)]+=g[:len(x)-i]; k+=0.012+0.03*R.random()
    s=np.sin(2*np.pi*np.cumsum(f*0.52*(1+0.10*np.sin(2*np.pi*3.1*t)+0.12*t/d))/SR)*bp(derau(d),30,240)*0.6; return norm((x+0.35*norm(s))*np.minimum(1,t/0.02)*np.minimum(1,(d-t)/0.08))
def kapur(d=0.075): x=bp(derau(d),2600,8800)*env(d,0.004,k=3.2); return norm(x*(0.6+0.4*np.sign(np.sin(2*np.pi*95*t_(d)))))
def kayu(f=210,d=0.28): t=t_(d); x=np.sin(2*np.pi*f*t)*np.exp(-t*26)+0.6*np.sin(2*np.pi*f*2.31*t)*np.exp(-t*38)+0.35*np.sin(2*np.pi*f*3.9*t)*np.exp(-t*52); return norm(x+0.8*bp(derau(d),400,2600)*np.exp(-t*85))
def dentum(f=52,d=0.9,k=5): t=t_(d); p=2*np.pi*np.cumsum(f*(1+1.8*np.exp(-t*26)))/SR; return norm(np.tanh(1.6*np.sin(p)*np.exp(-t*k))+0.25*lp(derau(d),900)*np.exp(-t*60))
def salah_(): # tanda salah: dentum + dengung besi sumbang
    d=0.75; t=t_(d); x=dentum(58,d,5.5)*0.9; y=np.sign(np.sin(2*np.pi*146.8*t))+np.sign(np.sin(2*np.pi*155.6*t)); y=lp(y,1500)*np.exp(-t*7.5)*0.22; return norm(x+y+0.35*np.pad(besi(620,0.6,redam=1.6),(0,n_(d)-n_(0.6))))
def benar_(n=0): # tanda benar: dua nada marimba naik
    o=np.zeros(n_(0.75)); 
    for i,m in enumerate((76+n,83+n)): x=marimba(m,0.6); k=n_(0.075*i); o[k:k+len(x)]+=x*(0.8 if i==0 else 1)
    return norm(o)
def muncul(f=900): d=0.10; t=t_(d); return norm(np.sin(2*np.pi*np.cumsum(f*(1+0.9*np.exp(-t*60)))/SR)*env(d,0.001,k=6.5)+0.25*klik(4200,d)) 
hz=lambda m:440*2**((m-69)/12)
def marimba(m,d=0.5): t=t_(d); f=hz(m); return (np.sin(2*np.pi*f*t)*np.exp(-t*7.5)+0.42*np.sin(2*np.pi*f*3.93*t)*np.exp(-t*20)+0.16*np.sin(2*np.pi*f*9.6*t)*np.exp(-t*46)+0.10*bp(derau(d),1500,5200)*np.exp(-t*190))*np.minimum(1,t/0.0015)
def gempa(d=2.9): t=t_(d); x=lp(derau(d),78,3)*3.2; x*=0.55+0.45*np.sin(2*np.pi*1.25*t)**2; y=bp(derau(d),90,260)*0.35*(0.5+0.5*np.sin(2*np.pi*2.5*t+1)**2); return norm((x+y)*np.minimum(1,t/0.35)*np.minimum(1,(d-t)/0.7))
def derit(f=310,d=0.5): t=t_(d); p=2*np.pi*np.cumsum(f*(1+0.12*np.sin(2*np.pi*1.3*t)+0.03*R.standard_normal(len(t)).cumsum()/np.sqrt(np.arange(1,len(t)+1))))/SR; x=np.tanh(3*np.sin(p))*0.4+np.sin(p*2.02)*0.3; x*=(0.6+0.4*np.sign(np.sin(2*np.pi*47*t))); return norm(bp(x,240,3600)*np.sin(np.pi*t/d)**0.7)
def pita(d=3.2): # pita meteran ditarik
    t=t_(d); v=np.interp(t,[0,0.3,d*0.7,d],[0.35,1,0.8,0.12]); x=bp(derau(d),1800,7800); g=0.6+0.4*np.sign(np.sin(2*np.pi*np.cumsum(150*v)/SR)); return norm(x*g*v*np.minimum(1,t/0.05)*np.minimum(1,(d-t)/0.05))
def berhenti(x,d=0.42): # musik "direm" seperti piringan distop
    N=n_(d); u=np.arange(N)/N; pos=np.cumsum((1-u)**1.4); pos=pos[pos<x.shape[-1]-2]; i=pos.astype(int); f=pos-i; return (x[...,i]*(1-f)+x[...,i+1]*f)*np.linspace(1,0.55,len(pos))
