# Campur narasi + efek per resep + musik 100 bpm → suara/campuran.wav (48 kHz stereo, -14 LUFS)
#   python3 campur.py <folder proyek>     butuh: sop.js, suara/narasi.*, suara/waktu.json (dari waktu.py)
# Efek nempel ke nama resep. Resep baru: tambahkan satu fungsi dan daftarkan di EFEK.
import sys, os, json, glob, subprocess, numpy as np, soundfile as sf, pyloudnorm as pyln
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from alat_suara import *; import alat_suara as A
F=os.path.abspath(sys.argv[1]); W=json.load(open(F+'/suara/waktu.json')); TOT=W['total']; N=n_(TOT); AW={int(k):v for k,v in W['awal'].items()}; LM={int(k):v for k,v in W['lama'].items()}
SH=json.loads(subprocess.run(['node','-e',f"globalThis.window=globalThis;require({json.dumps(F+'/sop.js')});process.stdout.write(JSON.stringify(SOPD.shot))"],capture_output=True,text=True,check=True).stdout)
def tempel(B,x,t,g=1.0,pan=0.0):
    x=np.atleast_2d(x); x=np.repeat(x,2,0) if x.shape[0]==1 else x; i=n_(max(0,t)); m=min(x.shape[1],B.shape[1]-i)
    if m<=0: return
    a=(pan+1)*np.pi/4; B[0,i:i+m]+=x[0,:m]*g*np.cos(a)*1.414; B[1,i:i+m]+=x[1,:m]*g*np.sin(a)*1.414
dB=lambda d:10**(d/20)
# ---------------- narasi ----------------
v0=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',glob.glob(F+'/suara/narasi.*')[0],'-ac','1','-ar','48000','-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).astype(float); v0=hp(v0,78,2); v0=v0+0.28*bp(v0,2600,5200,2)-0.18*bp(v0,220,420,2)
VO=np.zeros((2,N)); MAJU=[]
# batas asli tiap potongan dicari dari kerasnya suara, supaya huruf depan & ekornya gak kepotong
hv=240; ev=np.sqrt(np.convolve(v0**2,np.ones(480)/480,'same'))[::hv]; EV=20*np.log10(ev+1e-6); P_=W['potong']
for i,p in enumerate(P_):
    ia,ib=int(p['a']*SR/hv),int(p['b']*SR/hv); pk=EV[ia:ib].max(); lo=int((P_[i-1]['b'] if i else 0)*SR/hv); hi=int((P_[i+1]['a'] if i+1<len(P_) else len(v0)/SR)*SR/hv); lo=max(lo,ia-int(0.42*SR/hv)); hi=min(hi,ib+int(0.45*SR/hv),len(EV)-1)
    j=ia; diam=0
    while j>lo:
        diam=diam+1 if EV[j]<pk-38 else 0
        if diam>=5: j+=4; break
        j-=1
    k=ib; diam=0
    while k<hi:
        diam=diam+1 if EV[k]<pk-42 else 0
        if diam>=6: k-=4; break
        k+=1
    # kalau dua kalimat nempel, pakai titik paling sunyi di antaranya
    if j<=lo and i: q=np.argmin(EV[lo:ia+1]); j=lo+q
    a=max(0,j*hv/SR-0.012); b=min(len(v0)/SR,k*hv/SR+0.02); x=v0[n_(a):n_(b)].copy(); f=n_(0.006); x[:f]*=np.linspace(0,1,f); g=n_(0.03); x[-g:]*=np.linspace(1,0,g); r=np.sqrt(np.mean(x[np.abs(x)>0.02]**2)); x*=0.125/r; tempel(VO,x,p['mulai']-(p['a']-a)); MAJU.append(round(p['a']-a,3))
def kompres(x,th=-20,rt=3.2,at=0.006,rl=0.14,mk=0):
    e=np.max(np.abs(x),0); ka=np.exp(-1/(SR*at)); kr=np.exp(-1/(SR*rl)); y=np.zeros_like(e); s=0.0; H=16; q=e[:len(e)//H*H].reshape(-1,H).max(1); ka**=H; kr**=H; o=np.zeros_like(q)
    for i,z in enumerate(q): k=ka if z>s else kr; s=k*s+(1-k)*z; o[i]=s
    L=20*np.log10(np.maximum(o,1e-6)); G=np.where(L>th,(th-L)*(1-1/rt),0)+mk; g=np.interp(np.arange(x.shape[1]),np.arange(len(G))*H+H/2,10**(G/20)); return x*g
VO=kompres(VO); M=pyln.Meter(SR); VO*=dB(-15.5-M.integrated_loudness(VO.T))
# selubung suara buat menurunkan musik
e=np.max(np.abs(VO),0); H=240; q=e[:len(e)//H*H].reshape(-1,H).max(1); s=0; en=[]
for z in q: k=0.55 if z>s else 0.955; s=k*s+(1-k)*z; en.append(s)
duck=np.interp(np.arange(N),np.arange(len(en))*H,np.clip(np.array(en)/0.10,0,1)); 
# ---------------- efek ----------------
FX=np.zeros((2,N)); add=lambda x,t,g,pan=0,r=0.16:tempel(FX,basah(x,r),t,dB(g),pan)
def e1(T,D):  # kolom.salah
    add(desir(0.7,240,1800,0.7),T(0),-20); add(besi(980,0.9,benih=4),T(0.02),-17,-0.2); add(salah_(),T(1.42),-6.5); add(desir(0.45,400,4200,0.85),T(1.0),-17)

def e2(T,D):  # kolom.pangkal
    add(muncul(620),T(0.36),-13); d=0.95; add(desir(d,260,6200,0.93),T(2.50),-9,0,0.25)
    for i in range(9): add(besi(700+R.random()*1500,0.35,redam=1.8),T(2.62+i*0.062),-21+i*0.6,R.random()*1.4-0.7)

def e3(T,D):  # besi.ukur
    add(gesek(0.42,4200,30),T(0.14),-26,-0.2); add(gesek(0.34,5200,120),T(0.74),-22,-0.1); add(klik(3600),T(1.12),-10,0.1); add(besi(2400,0.4,redam=2),T(1.12),-20,0.1); add(benar_(-2),T(1.30),-16)
    for b in range(5):
        for j in range(9): add(kapur(),T(2.30+j*0.13+b*0.035),-20-j*0.7-b*0.8,-0.3+b*0.15,0.08)

def e4(T,D):  # sengkang.gilir
    for j in range(6): ta=0.30+0.46*j; add(gesek(0.47,2500+120*j,70),T(max(0,ta-0.48)),-19.5,-0.5+0.1*j); add(besi(1180*2**((0,2,4,7,9,12)[j]/12),0.75,redam=1.2),T(ta),-9.5,-0.15+0.06*j,0.24); add(klik(2600),T(ta),-17)

def e5(T,D):  # rakit.ikat
    add(muncul(980),T(1.02),-17)
    for i in range(6): add(pilin(0.40,1350+R.random()*300),T(0.12+i*0.604),-24,-0.25)

def e6(T,D):  # sengkang.kait
    add(desir(0.45,900,5200,0.7),T(0.55),-22); add(muncul(980),T(1.46),-15)
    for i in range(7): add(pilin(0.42,1500+R.random()*350),T(0.02+i*0.604),-17.5,0.05,0.10)

def e7(T,D):  # kolom.angkat
    add(besi(520,0.6,redam=1.5),T(0.34),-13,-0.3)
    for i in range(11): add(besi(640+R.random()*1300,0.32,redam=1.9),T(0.36+i*0.085+R.random()*0.03),-23+4*np.sin(i/10*np.pi),R.random()*1.2-0.6)
    add(besi(760,0.5,redam=1.4),T(1.30),-17,0.3); add(muncul(900),T(1.16),-15); add(muncul(1080),T(1.41),-15)

def e8(T,D):  # kolom.tegak
    for i,(t,f,g) in enumerate(((0.76,420,-22),(1.70,500,-19),(1.90,580,-18),(2.10,680,-16))): add(muncul(f),T(t),g)
    add(derit(260,0.5),T(2.62),-21,-0.2); add(besi(560,0.6,redam=1.3),T(3.10),-12,-0.1); add(benar_(0),T(3.08),-13)

def e9(T,D):  # kolom.tahu
    add(kayu(520,0.12),T(0.93),-15,0.25); add(gesek(0.6,700,18),T(0.72),-25,-0.4); add(kayu(150,0.34),T(1.33),-8,-0.4,0.24); add(kayu(188,0.30),T(1.36),-11,0.2,0.24); add(muncul(980),T(1.47),-14)

def e10(T,D):  # kolom.kurang
    add(dentum(46,1.2,4),T(0.16),-12); add(muncul(520),T(0.22),-16); add(salah_(),T(1.15),-12)
    for i in range(5): add(muncul(520+90*i),T(1.30+i*0.12),-23)
    add(desir(0.85,240,5200,0.94),T(3.42),-13,0,0.2)

def e11(T,D):  # kolom.zona-ujung
    add(salah_(),T(1.06),-9.5); add(salah_(),T(2.63),-9.5)

def e12(T,D):  # kolom.zona-tengah
    add(benar_(0),T(0.14),-11); add(gempa(2.75),T(0.72),-7.5,0,0.10)
    for i in range(7): add(derit(210+R.random()*160,0.36),T(0.95+i*0.40),-24,(-1)**i*0.4)
    for i in range(12): add(besi(700+R.random()*1200,0.25,redam=2.2),T(0.9+i*0.2+R.random()*0.05),-26,R.random()*1.2-0.6)

def e13(T,D):  # kolom.tumpuk
    add(benar_(-5),T(0.18),-18); add(pita(3.22),T(0.32),-19.5,0.3,0.08); add(klik(2400),T(3.55),-9,0.3); add(kayu(620,0.09),T(3.55),-15,0.3); add(benar_(2),T(3.62),-13)

def e14(T,D):  # kolom.selang
    add(salah_(),T(0.14),-12.5); add(gesek(0.55,1900,60),T(1.72),-14,0,0.2); add(besi(880,0.8,redam=1.1),T(2.22),-9,0,0.26); add(benar_(0),T(2.36),-12)

def e15(T,D):  # kolom.rekap
    for i,t in enumerate((1.55,2.15,2.75)): add(marimba((76,79,83)[i],0.7),T(t),-10,0,0.24); add(klik(2600),T(t+0.06),-19)
    add(marimba(88,0.9),T(2.79),-15,0.2,0.3); add(muncul(900),T(3.44),-24); add(benar_(7),T(5.52),-15,0,0.3); add(besi(1318,1.2,redam=0.7,benih=8),T(5.50),-20,0.1,0.4)

EFEK={'kolom.salah':e1, 'kolom.pangkal':e2, 'besi.ukur':e3, 'sengkang.gilir':e4, 'rakit.ikat':e5, 'sengkang.kait':e6, 'kolom.angkat':e7, 'kolom.tegak':e8, 'kolom.tahu':e9, 'kolom.kurang':e10, 'kolom.zona-ujung':e11, 'kolom.zona-tengah':e12, 'kolom.tumpuk':e13, 'kolom.selang':e14, 'kolom.rekap':e15}
stop=next((i+1 for i,s in enumerate(SH) if s.get('berhenti') or s['resep']=='kolom.kurang'),None)
for i,s in enumerate(SH):
    no=i+1; T=lambda t,no=no:AW[no]+min(t,LM[no]-0.05)
    if i and no!=stop: add(desir(0.34,700,5200,0.62),AW[no]-0.20,-21,0,0.1)
    if s.get('judul'): add(muncul(760),T(0.10),-17)
    if s['resep'] in EFEK: EFEK[s['resep']](T,LM[no])
# ---------------- suasana lapangan ----------------
AM=np.zeros((2,N)); w=np.stack([lp(derau(TOT),520,2)*(0.7+0.3*np.interp(t_(TOT),np.arange(0,TOT+4,2.7),R.random(int((TOT+4)/2.7)+1))) for _ in range(2)]); AM+=norm(w)*dB(-37)
for i in range(int(TOT/3.8)): t=2+i*3.7+R.random()*1.8; k=int(2+R.random()*3); [tempel(AM,basah(lp(besi(900+R.random()*200,0.4,redam=2),1900),0.9,RB),t+j*0.42,dB(-41),0.8*(-1)**i) for j in range(k)]
# ---------------- musik: 100 bpm, dipotong pas di ketukan ----------------
B=0.6; MU=np.zeros((2,N)); DR=np.zeros((2,N)); J=lambda b:b*B
kick=dentum(50,0.42,11); hat=hp(derau(0.045),7600)*env(0.045,0.0005,k=7); buka=hp(derau(0.16),6800)*env(0.16,0.001,k=5); clap=norm(sum(np.pad(bp(derau(0.14),900,4200)*env(0.14,0.0005,k=9),(n_(0.011*i),n_(0.033-0.011*i))) for i in range(4))+0.55*np.pad(besi(1750,0.12,redam=3,benih=2),(0,n_(0.053))))
def bas(m,d): t=t_(d); f=hz(m); x=np.sin(2*np.pi*f*t)+0.34*np.sin(4*np.pi*f*t)+0.12*np.sin(6*np.pi*f*t); return np.tanh(1.5*x)*np.minimum(1,t/0.006)*np.exp(-t*2.4)*np.minimum(1,(d-t)/0.03)
def pad(ms,d):
    t=t_(d); x=np.zeros((2,len(t)))
    for m in ms:
        for c,dt in ((0,-0.09),(1,0.09),(0,0.03),(1,-0.03)): f=hz(m+dt); x[c]+=2*((f*t+R.random())%1)-1
    x=np.stack([lp(y,1150,2) for y in x]); return x/np.max(np.abs(x))*np.minimum(1,t/0.35)*np.minimum(1,(d-t)/0.4)
# Dm - Bb - F - C : 4 ketuk per akor
AK=[(38,(62,65,69)),(34,(58,62,65)),(41,(60,65,69)),(36,(60,64,67))]; POLA=[0,2,1,2,0,2,1,2]; berhentiA,berhentiB=(AW[stop]+0.12,AW[stop]+LM[stop]) if stop else (1e9,1e9); mulaiB=next((AW[i+1] for i,s in enumerate(SH) if s.get('bab')),AW[min(3,len(SH))]); UJ=int(round((TOT-1.2)/B))
nb=int(np.ceil(TOT/B))
for b in range(0,nb,4):
    root,ch=AK[(b//4)%4]; t0=J(b); akhir=b>=UJ-8
    if t0>=TOT: break
    intro=t0<mulaiB-0.2; dalam=berhentiA-0.05<=t0<berhentiB-0.05
    if akhir and b>=UJ: ch=(62,65,69,74); root=38
    if dalam: continue
    tempel(MU,pad(ch,min(4*B+0.3,TOT-t0)),t0,dB(-24 if intro else -22.5))
    for i in range(8):
        t=t0+i*B/2
        if t>=TOT-0.2 or (berhentiA-0.02<=t<berhentiB-0.02): continue
        if not intro or i%4==0: tempel(MU,basah(marimba(ch[POLA[i]%len(ch)]+12*(i in(3,7)),0.5),0.22),t,dB(-20 if i%2==0 else -23),(-0.35,0.35)[i%2])
        if i in ((0,3,6) if not intro else (0,)): tempel(MU,bas(root,B*(1.4 if i!=6 else 0.9)),t,dB(-14.5 if not intro else -17))
for b in range(nb):
    t=J(b); 
    if t>=TOT-1.3 or (berhentiA-0.02<=t<berhentiB-0.02): continue
    intro=t<mulaiB-0.1; tutup=t>=J(UJ)
    if tutup: continue
    if b%2==0 or (not intro and b%8==7): tempel(DR,kick,t,dB(-11.5 if not intro else -14))
    if b%2==1 and not intro: tempel(DR,basah(clap,0.2),t,dB(-19))
    for q in (0,0.5): tempel(DR,hat,t+q*B,dB((-29 if q==0 else -25)-(3 if intro else 0)),0.25)
    if not intro and b%4==3: tempel(DR,buka,t+0.5*B,dB(-29),0.25)
    if not intro and b%4==2: tempel(DR,basah(besi(1568,0.22,redam=2.5,benih=5),0.2),t+0.75*B,dB(-27),-0.4)
tempel(DR,kick,J(UJ),dB(-10)); tempel(MU,basah(besi(587,1.2,redam=0.7,benih=6),0.5,RB),J(UJ),dB(-25))
# musik direm waktu semuanya berhenti
i0=n_(berhentiA) if stop else 0; L=n_(0.62)
for X in ((MU,DR) if stop else ()): seg=X[:,i0-L:i0].copy(); X[:,i0:n_(berhentiB)-n_(0.02)]=0; y=berhenti(seg,0.46); X[:,i0:i0+y.shape[1]]+=y*0.9
fd=n_(1.1); MU[:,-fd:]*=np.linspace(1,0,fd)**1.4; DR[:,-fd:]*=np.linspace(1,0,fd)**1.4
mus=(MU+DR*0.95)*(1-0.56*duck)*dB(-1.6)
# ---------------- gabung ----------------
mix=VO+FX*(1-0.22*duck)+mus+AM; mix=kompres(mix,-13,2.0,0.004,0.10); mix*=dB(-14.0-M.integrated_loudness(mix.T)); pk=dB(-1.2); mix=np.where(np.abs(mix)>pk*0.82,np.sign(mix)*(pk*0.82+pk*0.18*np.tanh((np.abs(mix)-pk*0.82)/(pk*0.18))),mix)
f=n_(0.35); mix[:,-f:]*=np.linspace(1,0,f)
sf.write(F+'/suara/campuran.wav',mix.T,SR,subtype='PCM_16')
print('LUFS',' '.join(f"{n} {M.integrated_loudness(x.T):.1f}" for n,x in (('narasi',VO),('efek',FX),('musik',mus),('campuran',mix))),f"| puncak {20*np.log10(np.abs(mix).max()+1e-9):.1f} dB | {mix.shape[1]/SR:.2f} detik")
