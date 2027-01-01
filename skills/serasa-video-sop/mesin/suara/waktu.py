# Potong narasi per shot dari jedanya, taksir waktu tiap kata, tentukan lama tiap shot. Tanpa pengenal suara, tanpa internet.
#   python3 waktu.py <folder proyek>      butuh: sop.js, suara/narasi.(wav|mp3|m4a)   hasil: waktu.js, suara/waktu.json
import sys, os, json, re, subprocess, glob, numpy as np
F=os.path.abspath(sys.argv[1]); SR=16000; H=160
S=json.loads(subprocess.run(['node','-e',f"globalThis.window=globalThis;require({json.dumps(F+'/sop.js')});process.stdout.write(JSON.stringify(globalThis.SOPD))"],capture_output=True,text=True,check=True).stdout)
DR=next((json.load(open(q)) for q in (os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','resep','daftar.json'),) if os.path.exists(q)),{}); mn=lambda s:max(3.0,DR.get(s['resep'],{}).get('minimal',3.0))
K=[(i+1,s['suara'],s.get('lama',0)) for i,s in enumerate(S['shot']) if s.get('suara')]; f=(glob.glob(F+'/suara/narasi.*') or sys.exit('suara/narasi belum ada'))[0]
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32); n=len(x)//H; e=20*np.log10(np.sqrt((x[:n*H].reshape(n,H)**2).mean(1))+1e-6); e=np.convolve(e,np.ones(3)/3,'same')
pk=np.percentile(e,95); diam=e<pk-27; G=[]; i=0
while i<n:
    if diam[i]:
        j=i
        while j<n and diam[j]: j+=1
        if j-i>=12: G.append((i,j))
        i=j
    else: i+=1
awal=G.pop(0)[1] if G and G[0][0]<=3 else 0; akhir=G.pop()[0] if G and G[-1][1]>=n-3 else n
suku=lambda t:max(1,len(re.findall(r'[aiueoé]+',t.lower()))); bobot=[sum(suku(w) for w in t.split())+1.6*len(re.findall(r'[,.?!]',t[:-1])) for _,t,_ in K]
# pilih batas kalimat: jeda panjang yang letaknya cocok dengan panjang kalimatnya (pemrograman dinamis)
m=len(K)-1
if len(G)<m: sys.exit(f'Jedanya cuma {len(G)}, butuh {m}. Bikin ulang narasinya dengan jeda 0,7 detik di tiap baris.')
tot=(akhir-awal)/sum(bobot); C=np.full((m+1,len(G)+1),1e9); B=np.zeros((m+1,len(G)+1),int); C[0,0]=0; L=[(awal,awal)]+G
biaya=lambda a,b,w:abs((b-a)-w*tot)/(w*tot+20)
for q in range(1,m+1):
    for g in range(q,len(G)+1):
        pj=(L[g][1]-L[g][0])/100; c=[C[q-1,h]+biaya(L[h][1],L[g][0],bobot[q-1])*1.4-min(pj,1.0)*1.6 for h in range(q-1,g)]; k=int(np.argmin(c)); C[q,g]=c[k]; B[q,g]=k+q-1
g=min(range(m,len(G)+1),key=lambda g:C[m,g]+biaya(L[g][1],akhir,bobot[m])*1.4) if m else 0; P=[]
for q in range(m,0,-1): P.append(g); g=B[q,g]
P=[L[g] for g in P[::-1]]; T=list(zip([awal]+[b for _,b in P],[a for a,_ in P]+[akhir]))
lama,kata,potong,aw,s={}, {}, [], {}, 0.0; J=dict((no,(t,l,u)) for (no,t,l),u in zip(K,T))
for i,sh in enumerate(S['shot']):
    no=i+1; aw[no]=round(s,3); d=sh.get('lama') or mn(sh)
    if no in J:
        t,l,(a,b)=J[no]; dur=(b-a)/100; m0=0.50; d=max(l or 0,mn(sh),np.ceil((m0+dur+0.42)/0.6)*0.6); W=t.split(); w=np.array([suku(z)+(1.6 if re.search(r'[,.?!;:]$',z) and q<len(W)-1 else 0) for q,z in enumerate(W)],float); c=np.concatenate([[0],np.cumsum(w)])/w.sum()*dur
        kata[no]=[round(m0+z,3) for z in c[:-1]]+[round(m0+dur,3)]; potong.append(dict(shot=no,mulai=round(s+m0,3),a=a/100,b=b/100,teks=t))
    lama[no]=round(float(d),3); s+=d
json.dump(dict(potong=potong,kata=kata,awal=aw,lama=lama,total=round(s,3)),open(F+'/suara/waktu.json','w'),ensure_ascii=False); open(F+'/waktu.js','w').write('globalThis.WAKTU='+json.dumps(dict(lama=lama,kata=kata))+';\n')
print(f"{len(K)} kalimat, total {s:.1f} detik"); [print(f"  {p['shot']:2d} {p['a']:6.2f}-{p['b']:6.2f} → {lama[p['shot']]:.1f} dtk  {p['teks'][:48]}") for p in potong]
