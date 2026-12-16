/* rangka.js: analisis rangka ruang elastis linier (kekakuan langsung, matriks pita) + pembebanan SNI 1727/1726 + cek SNI 2847.
   Satuan: kN, m. Tanpa ketergantungan. Dipakai di peramban dan di Node (uji/uji_rangka.mjs). */
const Rangka=(()=>{
const PNL=(fc,retak)=>{const E=4700*Math.sqrt(fc)*1000;return{E,G:E/2.4}};
/* penampang: b sejajar sumbu-y lokal, h sejajar sumbu-z lokal (tegak untuk balok) */
const penampang=(fc)=>{const B=PNL(fc),seg=(b,h,r,g)=>({...B,A:b*h,Iy:r*b*h**3/12,Iz:r*h*b**3/12,J:.2*b*h*Math.min(b,h)**2,b,h,w:24*b*h,beton:1,n:g}),S={E:2e8,G:7.7e7};
 return{K15:seg(.15,.15,.7,'Kolom 15/15'),RB15:seg(.15,.15,.35,'Ring 15/15'),RB10:seg(.1,.15,.35,'Ring 10/15'),
 C10:{...S,A:157e-6,Iy:14.9e-8,Iz:2.6e-8,J:6e-9,S:3.97e-6,w:157e-6*77,baja:1,n:'C75×1,0'},C075:{...S,A:118e-6,Iy:11.3e-8,Iz:2e-8,J:4e-9,S:3.01e-6,w:118e-6*77,baja:1,n:'C75×0,75'},
 '2C10':{...S,A:314e-6,Iy:29.8e-8,Iz:23.3e-8,J:2e-7,S:7.95e-6,w:314e-6*77,baja:1,n:'2C75×1,0'},RENG:{...S,A:60e-6,Iy:.7e-8,Iz:.7e-8,J:1e-9,w:60e-6*77,n:'Reng'},
 KAKU:{...S,A:2e-3,Iy:4e-6,Iz:4e-6,J:4e-6,w:0,n:'Sambungan'},DDG:{E:1.5e6,G:6e5,A:.075,Iy:1e-4,Iz:1e-4,J:1e-4,w:0,n:'Gunungan'}}};
const sumbu=(p,q)=>{const d=[q[0]-p[0],q[1]-p[1],q[2]-p[2]],L=Math.hypot(...d),x=d.map(v=>v/L),r=Math.abs(x[2])>.95?[1,0,0]:[0,0,1];let y=[r[1]*x[2]-r[2]*x[1],r[2]*x[0]-r[0]*x[2],r[0]*x[1]-r[1]*x[0]];const n=Math.hypot(...y);y=y.map(v=>v/n);const z=[x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0]];return{L,R:[x,y,z]}};
const kLokal=(s,L)=>{const k=Array.from({length:12},()=>new Float64Array(12)),a=s.E*s.A/L,t=s.G*s.J/L,f=(I,u,r,g)=>{const c=s.E*I/L**3,A=12*c,B=6*c*L,C=4*c*L*L,D=2*c*L*L;const set=(i,j,v)=>{k[i][j]+=v;if(i!==j)k[j][i]+=v};set(u,u,A);set(u+6,u+6,A);set(u,u+6,-A);set(u,r,g*B);set(u,r+6,g*B);set(u+6,r,-g*B);set(u+6,r+6,-g*B);set(r,r,C);set(r+6,r+6,C);set(r,r+6,D)};
 k[0][0]=k[6][6]=a;k[0][6]=k[6][0]=-a;k[3][3]=k[9][9]=t;k[3][9]=k[9][3]=-t;f(s.Iz,1,5,1);f(s.Iy,2,4,-1);return k};
/* lepas momen ujung: bit 1 = ujung awal, bit 2 = ujung akhir (kondensasi statis) */
const lepas=(k,f,l)=>{const D=[];if(l&1)D.push(4,5);if(l&2)D.push(10,11);for(const d of D){const p=k[d][d];if(Math.abs(p)<1e-12)continue;const row=Float64Array.from(k[d]),fd=f.map(v=>v[d]);for(let i=0;i<12;i++){const c=k[i][d]/p;if(!c)continue;for(let j=0;j<12;j++)k[i][j]-=c*row[j];f.forEach((v,q)=>v[i]-=c*fd[q])}for(let i=0;i<12;i++)k[i][d]=k[d][i]=0;f.forEach(v=>v[d]=0)}};
/* model: {simpul:[[x,y,z] m], batang:[{a,b,s,l}], tumpuan:[[i,'jepit'|'sendi']]}
   kasus: [{q:[[batang,[qx,qy,qz] global kN/m]], p:[[simpul,[Fx,Fy,Fz]]]}] */
const selesai=(M,PN,kasus)=>{const n=M.simpul.length,U=M.simpul.map((p,i)=>i).sort((a,b)=>M.simpul[a][1]-M.simpul[b][1]||M.simpul[a][0]-M.simpul[b][0]||a-b),pos=new Int32Array(n);U.forEach((v,i)=>pos[v]=i);
 let w=0;for(const m of M.batang)w=Math.max(w,Math.abs(pos[m.a]-pos[m.b]));w=(w+1)*6;const N=n*6,K=new Float64Array(N*w),F=kasus.map(()=>new Float64Array(N)),el=[];
 M.batang.forEach((m,im)=>{const s=PN[m.s],{L,R}=sumbu(M.simpul[m.a],M.simpul[m.b]),k=kLokal(s,L),f=kasus.map(c=>{const v=new Float64Array(12);for(const[j,q]of c.q)if(j===im){const u=R.map(r=>r[0]*q[0]+r[1]*q[1]+r[2]*q[2]);v[0]-=u[0]*L/2;v[6]-=u[0]*L/2;v[1]-=u[1]*L/2;v[7]-=u[1]*L/2;v[5]-=u[1]*L*L/12;v[11]+=u[1]*L*L/12;v[2]-=u[2]*L/2;v[8]-=u[2]*L/2;v[4]+=u[2]*L*L/12;v[10]-=u[2]*L*L/12}return v});
  lepas(k,f,m.l||0);const dof=[];for(const e of[m.a,m.b])for(let q=0;q<6;q++)dof.push(pos[e]*6+q);const T=(i,j)=>{const b=(i/3)|0;return((j/3)|0)===b?R[i%3][j%3]:0};
  const g=Array.from({length:12},()=>new Float64Array(12));for(let i=0;i<12;i++)for(let j=0;j<12;j++){let v=0;for(let p=((i/3)|0)*3;p<((i/3)|0)*3+3;p++)for(let q=((j/3)|0)*3;q<((j/3)|0)*3+3;q++)v+=T(p,i)*k[p][q]*T(q,j);g[i][j]=v}
  for(let i=0;i<12;i++){const a=dof[i];for(let j=0;j<12;j++){const b=dof[j];if(b<=a)K[a*w+(a-b)]+=g[i][j]}f.forEach((v,c)=>{let s1=0;const b=((i/3)|0)*3;for(let p=b;p<b+3;p++)s1+=T(p,i)*v[p];F[c][a]-=s1})}
  el.push({L,R,k,f,dof,T})});
 kasus.forEach((c,i)=>{for(const[j,p]of c.p||[])for(let q=0;q<3;q++)F[i][pos[j]*6+q]+=p[q]});
 const beban=F.map(f=>Float64Array.from(f)),jepit=new Uint8Array(N);for(const[i,t]of M.tumpuan)for(let q=0;q<(t==='sendi'?3:6);q++)jepit[pos[i]*6+q]=1;
 for(let i=0;i<N;i++)if(i%6>2)K[i*w]+=1e-5;const K0=Float64Array.from(K);for(let i=0;i<N;i++){if(jepit[i]){for(let j=0;j<w;j++){K[i*w+j]=0;if(i+j<N)K[(i+j)*w+j]=0}K[i*w]=1;F.forEach(f=>f[i]=0)}else if(K[i*w]<1e-9)K[i*w]=1}
 for(let i=0;i<N;i++){const lo=Math.max(0,i-w+1);for(let j=lo;j<=i;j++){let s=K[i*w+(i-j)];const l2=Math.max(lo,j-w+1);for(let p=l2;p<j;p++)s-=K[i*w+(i-p)]*K[j*w+(j-p)];if(i===j){if(s<=0)throw Error('rangka tidak stabil di simpul '+U[(i/6)|0]+' arah '+i%6);K[i*w]=Math.sqrt(s)}else K[i*w+(i-j)]=s/K[j*w]}}
 const X=F.map(f=>{const x=Float64Array.from(f);for(let i=0;i<N;i++){let s=x[i];for(let p=Math.max(0,i-w+1);p<i;p++)s-=K[i*w+(i-p)]*x[p];x[i]=s/K[i*w]}for(let i=N-1;i>=0;i--){let s=x[i];for(let p=i+1;p<Math.min(N,i+w);p++)s-=K[p*w+(p-i)]*x[p];x[i]=s/K[i*w]}return x});
 return{w:w/6,pos,
  u:(c,i)=>X[c].subarray(pos[i]*6,pos[i]*6+6),
  reaksi:(c,i)=>{const r=new Float64Array(6);for(let q=0;q<6;q++){const a=pos[i]*6+q;let s=0;for(let j=Math.max(0,a-w+1);j<Math.min(N,a+w);j++)s+=(j<=a?K0[a*w+(a-j)]:K0[j*w+(j-a)])*X[c][j];r[q]=s-beban[c][a]}return r},
  /* gaya ujung lokal lalu nilai di ns titik: N tarik +, V, M */
  gaya:(c,im,ns=9)=>{const e=el[im],x=X[c],d=new Float64Array(12);for(let i=0;i<12;i++){const b=((i/3)|0)*3;for(let j=b;j<b+3;j++)d[i]+=e.T(i,j)*x[e.dof[j]]}const f=Float64Array.from(e.f[c]);for(let i=0;i<12;i++)for(let j=0;j<12;j++)f[i]+=e.k[i][j]*d[j];
   let q=[0,0,0];for(const[j,g]of kasus[c].q)if(j===im)q=q.map((v,r)=>v+e.R[r][0]*g[0]+e.R[r][1]*g[1]+e.R[r][2]*g[2]);const o=[];for(let i=0;i<ns;i++){const t=e.L*i/(ns-1);o.push({x:t,N:-f[0]-q[0]*t,Vy:-f[1]-q[1]*t,Vz:-f[2]-q[2]*t,T:-f[3],My:-f[4]-f[2]*t-q[2]*t*t/2,Mz:-f[5]+f[1]*t+q[1]*t*t/2})}return o},L:im=>el[im].L,R:im=>el[im].R}};
/* ---------- beban ---------- */
const BAWAAN={Lr:0,v:32,ss:.968,situs:'SD',Rs:3,Ie:1,asbes:.11,rangka:.03,hebel:6.5,acian:.1,qa:100,arah:'x'};
const KOMBO=[['1,4D',{D:1.4}],['1,2D + 1,6Lr + 0,5W',{D:1.2,L:1.6,W:.5}],['1,2D + 1,0W + 0,5Lr',{D:1.2,W:1,L:.5}],['0,9D + 1,0W',{D:.9,W:1}],['1,2D + 1,0E',{D:1.2,E:1}],['0,9D − 1,0E',{D:.9,E:-1}]];
/* beban hidup atap tereduksi, SNI 1727:2020 4.8.2 */
const lrAtap=(sudut,At)=>{const R1=At<=18.58?1:At<55.74?1.2-.011*At:.6,F=12*Math.tan(sudut*Math.PI/180),R2=F<=4?1:F<12?1.2-.05*F:.6;return Math.max(.58,Math.min(.96,.96*R1*R2))};
/* koefisien situs Fa, SNI 1726:2019 Tabel 6 */
const FA={SB:[.9,.9,.9,.9,.9,.9],SC:[1.3,1.3,1.2,1.2,1.2,1.2],SD:[1.6,1.4,1.2,1.1,1,1],SE:[2.4,1.7,1.3,1.1,.9,.8]},fa=(ss,k)=>{const x=[.25,.5,.75,1,1.25,1.5],y=FA[k];if(ss<=x[0])return y[0];for(let i=1;i<6;i++)if(ss<=x[i])return y[i-1]+(y[i]-y[i-1])*(ss-x[i-1])/(x[i]-x[i-1]);return y[5]};
const gempa=P=>{const Fa=fa(P.ss,P.situs),sds=2/3*Fa*P.ss;return{Fa,sds,cs:Math.max(.044*sds*P.Ie,.01,sds/(P.Rs/P.Ie))}};
const bebanRumah=(S,M,PN,P)=>{const gm=gempa(P);const c={D:{q:[],p:[]},L:{q:[],p:[]},W:{q:[],p:[]},E:{q:[],p:[]}},rin={},tambah=(k,v)=>rin[k]=(rin[k]||0)+v,massa=new Float64Array(M.simpul.length),Lb=m=>{const a=M.simpul[m.a],b=M.simpul[m.b];return Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2])};
 M.batang.forEach((m,i)=>{const w=PN[m.s].w;if(!w)return;const L=Lb(m);c.D.q.push([i,[0,0,-w]]);tambah(PN[m.s].beton?'Beton rangka':'Baja ringan',w*L);massa[m.a]+=w*L/2;massa[m.b]+=w*L/2});
 const q=.613*.57*.85*P.v**2/1000,lr={kiri:P.Lr||lrAtap(S.sudut.kiri,10),kanan:P.Lr||lrAtap(S.sudut.kanan,10)},WA={};
 for(const[i,sisi,k,w]of S.atap){const m=M.batang[i],a=M.simpul[m.a],b=M.simpul[m.b],L=Lb(m),t=w/100,dx=Math.abs(b[0]-a[0]),cos=dx/L,sin=Math.abs(b[2]-a[2])/L,g=(P.asbes+P.rangka)*t;c.D.q.push([i,[0,0,-g]]);tambah('Asbes, reng, foil',g*L);massa[m.a]+=g*L/2;massa[m.b]+=g*L/2;
  c.L.q.push([i,[0,0,-lr[sisi]*t*cos]]);tambah('Hidup atap',lr[sisi]*t*dx);
  const cp=sisi==='kiri'?-.3:-.6,p=q*(.85*cp-.18)*t,nx=sisi==='kiri'?-sin:sin;c.W.q.push([i,[-p*nx,0,-p*cos]]);tambah('Angin atap',Math.abs(p)*L)}
 for(const[i,atas,bawah,t]of S.dinding){const m=M.batang[i],L=Lb(m),g=P.hebel*t+P.acian,w=g*atas;if(w){c.D.q.push([i,[0,0,-w]]);tambah('Gunungan hebel',w*L)}const mm=g*(atas+bawah/2)*L;massa[m.a]+=mm/2;massa[m.b]+=mm/2;tambah('_massa dinding',mm);
  const a=M.simpul[m.a],b=M.simpul[m.b];if(Math.abs(a[0]-b[0])<.01){const kiri=a[0]<1.5,pw=q*(kiri?.8*.85+.18:.5*.85-.18)*(bawah/2+atas);if(a[2]>2.3||kiri){c.W.q.push([i,[Math.max(0,pw),0,0]]);tambah('Angin dinding',Math.max(0,pw)*L)}}}
 let W=0;massa.forEach((g,i)=>{if(M.simpul[i][2]>1.2)W+=g});const V=gm.cs*W;massa.forEach((g,i)=>{if(M.simpul[i][2]>1.2&&g){const f=gm.cs*g;c.E.p.push([i,P.arah==='x'?[f,.3*f,0]:[.3*f,f,0]])}});
 return{kasus:c,rin,lr,q,W,V,massa,gm}};
const keMeter=S=>({simpul:S.simpul.map(p=>[p[0]/100,p[1]/100,(p[2]-S.L0)/100]),batang:S.batang.map(m=>({...m})),tumpuan:S.tumpuan});
const hitung=(S,P)=>{P={...BAWAAN,...P};const M=keMeter(S),PN=penampang(S.bahan.fc),B=bebanRumah(S,M,PN,P),nama=['D','L','W','E'],ks=nama.map(k=>B.kasus[k]),R=selesai(M,PN,ks),ns=9,G=M.batang.map((_,i)=>ks.map((_,c)=>R.gaya(c,i,ns)));
 const kom=KOMBO.map(([n,f])=>({n,f:nama.map(k=>f[k]||0)})),gab=(i,k)=>{const f=kom[k].f,o=[];for(let q=0;q<ns;q++){const r={x:G[i][0][q].x};for(const j of['N','Vy','Vz','T','My','Mz'])r[j]=f.reduce((s,v,c)=>s+v*G[i][c][q][j],0);o.push(r)}return o};
 const reak=(i,f)=>{const r=new Float64Array(6);f.forEach((v,c)=>{if(v){const x=R.reaksi(c,i);for(let q=0;q<6;q++)r[q]+=v*x[q]}});return r};
 return{M,PN,B,R,P,gab,kom,reak,ns,lendut:(i,f)=>{const r=[0,0,0];f.forEach((v,c)=>{const u=R.u(c,i);for(let q=0;q<3;q++)r[q]+=v*u[q]});return r}}};
/* ---------- kapasitas beton, SNI 2847:2019 ---------- */
const kapBalok=(b,h,bh)=>{const d=h-(bh.selimut+bh.ds+bh.db/2)/1000,As=2*Math.PI*bh.db**2/4,a=As*bh.fy/(.85*bh.fc*b*1000),Mn=As*bh.fy*(d*1000-a/2)/1e6,Vc=.17*Math.sqrt(bh.fc)*b*1000*d*1000/1e3,Av=2*Math.PI*bh.ds**2/4,Vs=bh.s<=d*1000/2?Av*bh.fy*d*1000/bh.s/1e3:0;return{d,phiMn:.9*Mn,phiVn:.75*(Vc+Vs),Vc,Vs}};
/* interaksi kolom persegi 4 tulangan sudut: φMn untuk Pu (tekan +) */
const kapKolom=(b,h,bh,Pu)=>{const d1=(bh.selimut+bh.ds+bh.db/2),H=h*1000,B=b*1000,d2=H-d1,As=2*Math.PI*bh.db**2/4,b1=bh.fc<=28?.85:.65,pm=c=>{const a=Math.min(b1*c,H),Cc=.85*bh.fc*a*B,fs=d=>Math.max(-bh.fy,Math.min(bh.fy,600*(c-d)/c)),s1=fs(d1),s2=fs(d2),P=Cc+As*(s1+s2),Mm=Cc*(H/2-a/2)+As*s1*(H/2-d1)-As*s2*(d2-H/2),et=.003*(d2-c)/c,phi=et>=.005?.9:et<=bh.fy/2e5?.65:.65+.25*(et-bh.fy/2e5)/(.005-bh.fy/2e5);return[phi*P/1e3,phi*Mm/1e6]};
 const Po=.65*.8*(.85*bh.fc*(B*H-2*As)+2*As*bh.fy)/1e3;if(Pu>=Po)return{phiMn:0,Po};let lo=1,hi=3*H;for(let i=0;i<50;i++){const c=(lo+hi)/2;if(pm(c)[0]<Pu)lo=c;else hi=c}return{phiMn:Math.max(0,pm((lo+hi)/2)[1]),Po}};
const cek=(S,H)=>{const bh=S.bahan,out=[];H.M.batang.forEach((m,i)=>{const s=H.PN[m.s];if(!s.beton&&!s.baja)return;let best=null;for(let k=0;k<H.kom.length;k++)for(const g of H.gab(i,k)){let r,j;
   if(s.beton&&m.g==='kolom'){const x=kapKolom(s.b,s.h,bh,-g.N),y=x,mr=x.phiMn>0?Math.abs(g.My)/x.phiMn+Math.abs(g.Mz)/y.phiMn:9,v=kapBalok(s.b,s.h,bh),vr=Math.hypot(g.Vy,g.Vz)/v.phiVn;r=Math.max(mr,vr);j=mr>=vr?'P-M':'geser'}
   else if(s.beton){const v=kapBalok(s.b,s.h,bh),w=kapBalok(s.h,s.b,bh),mr=Math.abs(g.My)/v.phiMn+Math.abs(g.Mz)/w.phiMn,vr=Math.abs(g.Vz)/v.phiVn;r=Math.max(mr,vr);j=mr>=vr?'lentur':'geser'}
   else{const f=.9*.75*550e3;r=(Math.abs(g.N)/s.A+Math.abs(g.My)/s.S+Math.abs(g.Mz)/(s.Iz/.02))/f;j='tegangan'}
   if(!best||r>best.r)best={r,j,k,g}}
  out.push({i,...best})});return out};
/* tekanan tanah, beban layan D + Lr */
const tanah=(S,H)=>{const P=H.P,at=S.tumpuan,cari=(x,y)=>at.find(t=>Math.abs(t[3]-x)<1&&Math.abs(t[4]-y)<1),f=[1,1,0,0],out=[];for(const[n,pt,L,h,sl]of S.pondasi.menerus){const R=pt.reduce((s,[x,y])=>{const t=cari(x,y);return s+(t?H.reak(t[0],f)[2]:0)},0),dd=(P.hebel*.125+P.acian)*h,sf=24*.15*(sl==='S1'?.2:.15),pd=22*.1625;out.push({n,q:(R/L+dd+sf+pd)/S.pondasi.B,R,garis:dd+sf+pd,L,qa:P.qa})}
 for(const[n,[x,y]]of S.pondasi.setempat){const t=cari(x,y),R=t?H.reak(t[0],f)[2]:0;out.push({n,q:(R+22*.16*.4+24*.0225*.4)/.16,R,L:null,qa:P.qa})}return out};
return{selesai,penampang,hitung,cek,tanah,kapBalok,kapKolom,lrAtap,gempa,BAWAAN,KOMBO}})();
if(typeof module!=='undefined')module.exports=Rangka;
