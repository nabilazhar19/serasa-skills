#!/usr/bin/env node
/* tulangan.cjs: menentukan tulangan kolom, balok, sloof, pelat, pondasi, dan tangga dari gaya hasil analisis rangka, tanpa tabel tulangan DED.

   node tulangan.cjs <folder _serasa>              hitung, tulis _serasa/tulangan.json, cetak ringkasan
   node tulangan.cjs <folder _serasa> --pakai      sekalian isi tipe tulangan di struktur.json (tab Struktur dan DED memakainya)

   Masukan: struktur.json dari rangka_beton.py. Gaya dihitung mesin yang sama dengan tab Struktur (web/src/rangka.js).
   Acuan: SNI 2847:2019 (nomor pasal ditulis di tiap cek), SNI 1726:2019, SNI 1727:2020. Satuan gaya kN, m; penampang mm, MPa.
   Keluar 0 = semua lulus, 1 = ada yang belum lulus, 2 = data kurang. */
const fs=require('fs'),path=require('path');
const cariRangka=()=>{const c=[process.env.SERASA_RANGKA,path.join(__dirname,'..','..','..','web','src','rangka.js'),path.join(__dirname,'rangka.js')].filter(Boolean).find(f=>fs.existsSync(f));if(!c){console.error('rangka.js tidak ketemu. Jalankan dari repo serasa-skills, atau isi SERASA_RANGKA.');process.exit(2)}return require(c)};
const Rangka=cariRangka(),Bawah=require('./tulangan_bawah.cjs');
const luas=d=>Math.PI*d*d/4,bulat=(v,n=2)=>Math.round(v*10**n)/10**n,OMEGA=3;
const ATURAN={biasa:{R:3,Cd:2.5},menengah:{R:5,Cd:4.5},khusus:{R:8,Cd:5.5}};   // SNI 1726:2019 Tabel 12, rangka beton pemikul momen
const sistemUntuk=kds=>kds==='D'?'khusus':kds==='C'?'menengah':'biasa';
/* pemakaian kapasitas paling tinggi. Kolom lebih rendah karena gagalnya mendadak. Per proyek: `batas` di struktur_desain.json atau struktur_ded.json,
   kuncinya kelompok (kolom, balok, sloof), kode tipe (mis. SL-TB1), atau penampang (SL-TB1:15x40). Sloof lama yang diperkuat: tulis tipenya 0,9 */
const BATAS={kolom:.9,balok:1,sloof:1};
const batasUntuk=(S,s,g)=>{const b=S.batas||{};return b[s]??b[s.split(':')[0]]??b[g]??BATAS[g]??1};
const DAGG=20,JARAK_LAPIS=25;

/* ================= penampang ================= */
/* tinggi efektif balok: tulangan dibagi rata ke 1 atau 2 lapis */
const dBalok=(h,cv,ds,db,lapis)=>h-cv-ds-db/2-(lapis===2?(db+JARAK_LAPIS)/2:0);
const jarakBersih=(b,cv,ds,db,n)=>n<2?1e9:(b-2*cv-2*ds-n*db)/(n-1);
/* lentur tulangan tunggal: {Mn, phiMn, et}. kf = pengali fy (1,25 untuk Mpr) */
const lentur=(b,d,As,fc,fy,kf=1,dt=d)=>{const b1=fc<=28?.85:Math.max(.65,.85-.05*(fc-28)/7),a=As*fy*kf/(.85*fc*b),c=a/b1,et=.003*(dt-c)/c,ey=fy/2e5,phi=et>=.005?.9:et<=ey?.65:.65+.25*(et-ey)/(.005-ey),Mn=As*fy*kf*(d-a/2)/1e6;return{Mn,phiMn:phi*Mn,et}};
/* diagram interaksi kolom; lp = [[jarak dari serat tekan, As]]. Hasil: fungsi P (kN, tekan +) -> momen (kNm) */
const interaksi=(B,H,lp,fc,fy,nominal=false,kf=1)=>{const Fy=fy*kf,ey=Fy/2e5,b1=fc<=28?.85:Math.max(.65,.85-.05*(fc-28)/7),dt=Math.max(...lp.map(l=>l[0])),Ast=lp.reduce((s,l)=>s+l[1],0),f0=nominal?1:.65,Pmax=f0*.8*(.85*fc*(B*H-Ast)+Ast*Fy)/1e3,Pt=-(nominal?1:.9)*Ast*Fy/1e3,T=[[Pt,0]];
 for(let i=0;i<=90;i++){const c=H*.02*Math.pow(150,i/90),a=Math.min(b1*c,H),Cc=.85*fc*a*B;let P=Cc,M=Cc*(H/2-a/2);for(const[d,As]of lp){let f=Math.max(-Fy,Math.min(Fy,600*(c-d)/c));if(d<a)f-=.85*fc;P+=As*f;M+=As*f*(H/2-d)}const et=.003*(dt-c)/c,phi=nominal?1:et>=ey+.003?.9:et<=ey?.65:.65+.25*(et-ey)/.003;T.push([phi*P/1e3,Math.max(0,phi*M/1e6)])}
 T.sort((x,y)=>x[0]-y[0]);const M=P=>{if(P>Pmax||P<Pt)return 0;let lo=0,hi=T.length-1;if(P>=T[hi][0])return T[hi][1];while(hi-lo>1){const m=(lo+hi)>>1;if(T[m][0]<=P)lo=m;else hi=m}const[x0,y0]=T[lo],[x1,y1]=T[hi];return y0+(y1-y0)*(P-x0)/Math.max(1e-9,x1-x0)};
 return{M,Pmax,Pt,maks:Math.max(...T.filter(t=>t[0]<=Pmax).map(t=>t[1]))}};
/* n batang di dua sisi panjang kolom, n/2 baris searah sisi panjang (sama dengan yang digambar tab Struktur) */
const lapis=(n,db,B,H,cv,ds,panjang)=>{const c=cv+ds+db/2,A=luas(db);return panjang?Array.from({length:n/2},(_,i)=>[c+(H-2*c)*i/Math.max(1,n/2-1),2*A]):[[c,n/2*A],[H-c,n/2*A]]};
/* panjang kait 90 derajat, SNI 25.4.3.1 (tanpa pengurangan) dan 18.8.5.1 */
const kait=(db,fc,fy,khusus)=>khusus?Math.max(fy*db/(5.4*Math.sqrt(fc)),8*db,150):Math.max(.24*fy*db/Math.sqrt(fc),8*db,150);
/* sambungan lewatan tarik kelas B, 25.4.2.2 dan 25.5.2.1; atas = batang atas dengan beton segar > 300 mm di bawahnya */
const lewatan=(db,fc,fy,atas)=>Math.ceil(Math.max(300,1.3*fy*(atas?1.3:1)*db/((db<=19?2.1:1.7)*Math.sqrt(fc)))/50)*50;
const SPASI=[300,275,250,225,200,175,150,125,100,75,50];

/* ================= gaya ================= */
/* kasus beban terpisah: D, L, angin x/y, gempa x/y, torsi tak terduga 5% (SNI 1726 7.8.4.2) */
const gaya=(S,P)=>{const Hx=Rangka.hitungGedung(S,{...P,arah:'x'}),Hy=Rangka.hitungGedung(S,{...P,arah:'y'}),M=Hx.M,X=M.simpul,fx=Hx.B.fx,rx=[Math.min(...X.map(p=>p[0])),Math.max(...X.map(p=>p[0]))],ry=[Math.min(...X.map(p=>p[1])),Math.max(...X.map(p=>p[1]))];
 const lantai=[];for(const[i,f]of fx){let g=lantai.find(g=>Math.abs(g.z-X[i][2])<.4);if(!g)lantai.push(g={z:X[i][2],a:[]});g.a.push([i,f])}
 const puntir=lebar=>{const p=[];for(const g of lantai){const F=g.a.reduce((s,a)=>s+a[1],0),cx=g.a.reduce((s,[i,f])=>s+f*X[i][0],0)/F,cy=g.a.reduce((s,[i,f])=>s+f*X[i][1],0)/F,J=g.a.reduce((s,[i,f])=>s+f*((X[i][0]-cx)**2+(X[i][1]-cy)**2),0);if(J<1e-9)continue;const Mt=.05*lebar*F;for(const[i,f]of g.a)p.push([i,[-Mt*f*(X[i][1]-cy)/J,Mt*f*(X[i][0]-cx)/J,0]])}return p};
 const K=[Hx.B.kasus.D,Hx.B.kasus.L,Hx.B.kasus.W,Hy.B.kasus.W,{q:[],p:fx.map(([i,f])=>[i,[f,0,0]])},{q:[],p:fx.map(([i,f])=>[i,[0,f,0]])},{q:[],p:puntir(ry[1]-ry[0])},{q:[],p:puntir(rx[1]-rx[0])}];
 const R=Rangka.tanpaBantuan(M,Rangka.selesai(M,Hx.PN,K)),ns=9,G=M.batang.map((_,i)=>K.map((_,c)=>R.gaya(c,i,ns))),gm=Hx.B.gm,d1=1.2+.2*gm.sds,d2=.9-.2*gm.sds,r=P.rho,kom=[{n:'1,4D',g:[1.4,0],e:null},{n:'1,2D+1,6L',g:[1.2,1.6],e:null}];
 for(const[a,b,n]of[[1.2,1,'1,2D+L'],[.9,0,'0,9D']])for(const[k,w]of[[0,1],[0,-1],[1,1],[1,-1]])kom.push({n:`${n}${w>0?'+':'−'}W${'xy'[k]}`,g:[a,b,k?0:w,k?w:0],e:null});
 for(const[a,b,n]of[[d1,1,'D+L'],[d2,0,'D']])for(const[ex,ey]of[[1,.3],[.3,1]])for(const sx of[1,-1])for(const sy of[1,-1])for(const t of[1,-1])kom.push({n:`${bulat(a)}${n} ${sx>0?'+':'−'}${ex}Ex ${sy>0?'+':'−'}${ey}Ey`,g:[a,b],e:[0,0,0,0,r*ex*sx,r*ey*sy,ex===1?r*t:0,ey===1?r*t:0]});
 const J=['N','Vy','Vz','T','My','Mz'];
 /* satu titik, satu kombinasi; me = pengali gempa (faktor kuat lebih) */
 const di=(i,q,k,me=1)=>{const o={};for(const j of J){let s=0;k.g.forEach((v,c)=>{if(v)s+=v*G[i][c][q][j]});if(k.e)k.e.forEach((v,c)=>{if(v)s+=me*v*G[i][c][q][j]});o[j]=s}return o};
 return{H:Hx,M,PN:Hx.PN,R,G,kom,ns,di,gm,K,lantai,layan:{g:[1,1],e:null}}};

/* geser sebidang pelat akibat gempa: nilai yang cuma dilewati 5% luas pelat, karena puncak di titik temu balok bergantung ukuran sel */
const diafragma=(S,F)=>(F.M.diafragma||[]).map(d=>{const g=F.K.map((_,c)=>c<4?null:d.geser(d.simpul.flatMap(i=>{const u=F.R.u(c,i);return[u[0],u[1]]})));let v=[];for(const k of F.kom){if(!k.e)continue;const a=g[4].map((_,i)=>Math.abs(k.e.reduce((s,f,c)=>f?s+f*g[c][i].v:s,0)));a.sort((p,q)=>p-q);v.push(a[Math.floor(a.length*.95)])}const vu=Math.max(0,...v),kap=.75*.17*Math.sqrt(S.bahan.fc)*d.t*1000;
 return{z:bulat(d.z),luas:bulat(d.luas,1),geser:bulat(vu,1),kapasitas:bulat(kap,0),cukup:vu<=kap,syarat:['pelat dicor menyatu dengan baloknya, tanpa lubang susulan','besi pelat menerus dan masuk ke balok tepi','besi tambahan di keliling void dan tangga, dan di bagian pelat yang menyempit di antara dua lubang']}});

/* bentang bersih balok: batang satu elemen dirangkai, diputus di simpul yang ada kolomnya */
const bentang=(F)=>{const{M,PN,R}=F,adaKolom=new Map();M.batang.forEach((m,i)=>{if(m.g==='kolom')for(const s of[m.a,m.b]){if(!adaKolom.has(s))adaKolom.set(s,[]);adaKolom.get(s).push(i)}});
 const arah=i=>{const m=M.batang[i],a=M.simpul[m.a],b=M.simpul[m.b];return Math.abs(b[0]-a[0])>=Math.abs(b[1]-a[1])?0:1},out=new Array(M.batang.length).fill(null),per=new Map();
 M.batang.forEach((m,i)=>{if(m.g==='kolom'||m.g==='kaku')return;const k=m.e??'b'+i;if(!per.has(k))per.set(k,[]);per.get(k).push(i)});
 for(const L of per.values()){const x=arah(L[0]),pos=i=>Math.min(M.simpul[M.batang[i].a][x],M.simpul[M.batang[i].b][x]);L.sort((p,q)=>pos(p)-pos(q));let grup=[];const tutup=()=>{if(!grup.length)return;const Lt=grup.reduce((s,i)=>s+R.L(i),0),uj=[M.batang[grup[0]],M.batang[grup[grup.length-1]]].map((m,j)=>{const a=M.simpul[m.a][x]<=M.simpul[m.b][x]?[m.a,m.b]:[m.b,m.a];return a[j]}),kol=uj.map(s=>(adaKolom.get(s)||[])),pot=kol.reduce((s,k)=>s+(k.length?Math.max(...k.map(q=>x?PN[M.batang[q].s].b:PN[M.batang[q].s].h))/2:0),0);let s0=0;for(const i of grup){out[i]={L:Lt,ln:Math.max(.3,Lt-pot),s0,uj,kol,x};s0+=R.L(i)}grup=[]};
  for(const i of L){grup.push(i);const m=M.batang[i],akhir=M.simpul[m.a][x]<=M.simpul[m.b][x]?m.b:m.a;if(adaKolom.has(akhir))tutup()}tutup()}
 return{bt:out,adaKolom,arah}};

/* ================= balok ================= */
const rancangBalok=(F,id,sp,ctx,ub)=>{const{fc,fy,fys}=ctx.bh,bts=ctx.batas(F.M.batang[id[0]].s,F.M.batang[id[0]].g),b=ub?ub[0]:sp.b*1000,h=ub?ub[1]:sp.h*1000,cv=ctx.bh.selimut.balok,rf=Math.sqrt(fc),kh=ctx.sistem==='khusus',mn=ctx.sistem==='menengah',gagal=[],peringatan=[];
 /* tuntutan per zona: 0 tumpuan awal, 1 lapangan, 2 tumpuan akhir. Titik dekat ujung batang ikut dihitung tumpuan supaya sama dengan cek tab Struktur */
 const Z=[0,1,2].map(()=>({atas:[],bawah:[],V:[],T:0})),mk={r:0,k:''};let Nmax=0,lnMin=1e9;
 for(const i of id){const B=ctx.bt.bt[i],L=F.R.L(i);lnMin=Math.min(lnMin,B.ln);const over=ctx.transfer.has(i)?OMEGA:1;
  for(let q=0;q<F.ns;q++){const x=L*q/(F.ns-1),s=B.s0+x,z1=x<L/4?0:x>3*L/4?2:1,z2=s<Math.max(B.L/4,2*h/1000)?0:s>B.L-Math.max(B.L/4,2*h/1000)?2:1,zs=z1===z2?[z1]:[z1,z2];
   for(const k of F.kom){const g=F.di(i,q,k,over);let V=Math.abs(g.Vz),Vg=V;
    if(k.e&&mn)V=Math.max(V,Math.abs(F.di(i,q,k,2*over).Vz));if(k.e&&kh){Vg=Math.abs(F.di(i,q,{g:k.g,e:null}).Vz)}
    Nmax=Math.max(Nmax,Math.abs(g.N));for(const z of zs){const D=Z[z];D[g.My>=0?'atas':'bawah'].push([Math.abs(g.My)/bts,Math.abs(g.Mz)/bts,k.n,Math.max(0,g.N)/bts]);D.V.push([V/bts,k.e?Vg/bts:null,B.ln,k.n]);D.T=Math.max(D.T,Math.abs(g.T))}}}}
 /* lingkup momen: cukup titik yang tidak dikalahkan titik lain */
 const pareto=a=>{a.sort((p,q)=>q[0]-p[0]);const o=[];for(const p of a)if(!o.some(q=>q[1]>=p[1]-1e-6&&q[3]>=p[3]-1e-6))o.push(p);return o};
 for(const D of Z){D.atas=pareto(D.atas);D.bawah=pareto(D.bawah)}
 if(Nmax*1e3>.1*b*h*fc)peringatan.push(`gaya aksial ${bulat(Nmax,0)} kN > 0,1·Ag·fc, balok ini perlu dihitung sebagai balok-kolom (18.6.4.7)`);
 if(kh){if(b<Math.min(.3*h,250))gagal.push(['18.6.2.1',`lebar ${b} mm kurang dari ${bulat(Math.min(.3*h,250),0)} mm`]);if(lnMin*1000<4*(h-60)&&id.some(i=>ctx.bt.bt[i].kol.every(k=>k.length)))peringatan.push(`bentang bersih ${bulat(lnMin)} m kurang dari 4d (18.6.2.1)`)}
 const Asmin=d=>Math.max(.25*rf/fy,1.4/fy)*b*d;let best=null,alasan='tulangan tidak muat atau penampang kurang tinggi';
 for(const ds of[8,10,13])for(const db of[13,16,19,22,25]){if(db>22&&b<250)continue;const fyt=ds>=10?fy:fys,phZ=2*luas(db),dz=b-cv-ds-db/2,Mz=lentur(h,dz,phZ,fc,fy).phiMn,cari=(D,lo,AsT)=>{for(let n=lo;n<=12;n++){let l=1;const perlu=Math.max(25,db,4/3*DAGG);if(jarakBersih(b,cv,ds,db,n)<perlu){l=2;if(jarakBersih(b,cv,ds,db,Math.ceil(n/2))<perlu)return null}const d=dBalok(h,cv,ds,db,l),As=n*luas(db)-AsT;if(d<h*.5||As<=0)continue;const m=lentur(b,d,As,fc,fy,1,h-cv-ds-db/2);if(m.et<.005)return null;if(As<Asmin(d))continue;if(kh&&n*luas(db)>.025*b*d)return null;let r=0,k='';for(const p of D){/* tarik sepanjang balok dipikul tulangan sisi ini dan paling sedikit 2 batang sisi seberangnya */const v=p[0]/m.phiMn+p[1]/Mz+p[3]*1e3/(.9*(n+2)*luas(db)*fy);if(v>r){r=v;k=p[2]}}if(r<=1)return{n,l,d,r,k,Mn:lentur(b,d,n*luas(db),fc,fy).Mn,Mpr:lentur(b,d,n*luas(db),fc,fy,1.25).Mn,phiMn:m.phiMn}}return null};
  if(Math.max(...Z.flatMap(D=>[...D.atas,...D.bawah]).map(p=>p[1]))/Mz>=1){alasan='momen arah samping melebihi kapasitas sisi lemah, perlu dilebarkan';continue}
  /* puntir, 22.7: di bawah ambang diabaikan; di atasnya dirancang, dibatasi φTcr karena redistribusi (22.7.3.2) */
  const Acp=b*h,pcp=2*(b+h),x1=b-2*cv-ds,y1=h-2*cv-ds,Aoh=x1*y1,ph=2*(x1+y1);let Tu=Math.max(...Z.map(D=>D.T));const Tth=.75*.083*rf*Acp*Acp/pcp/1e6,Tcr=.75*.33*rf*Acp*Acp/pcp/1e6;let At=0,Al=0;if(Tu>Tth){Tu=Math.min(Tu,Tcr);At=Tu*1e6/(.75*2*.85*Aoh*fyt);const a2=Math.max(At,.175*b/fyt);Al=Math.max(At*ph*fyt/fy,.42*rf*Acp/fy-a2*ph*fyt/fy)}else Tu=0;
  const tz=[];let ok=true;for(const z of[0,1,2]){const a=cari(Z[z].atas,2,Al/2),w=cari(Z[z].bawah,2,Al/2);if(!a||!w){ok=false;break}tz.push({a,w})}if(!ok)continue;
  /* tumpuan kiri dan kanan disamakan: satu kode tipe dipasang di dua arah */
  const ta=[tz[0].a,tz[2].a].sort((p,q)=>q.n-p.n)[0],tw=[tz[0].w,tz[2].w].sort((p,q)=>q.n-p.n)[0];tz[0]={a:ta,w:tw};tz[2]={a:ta,w:tw};
  const naik=(z,s,batas)=>{for(let g=0;g<12&&tz[z][s].Mn<batas-1e-6;g++){const x=cari(Z[z][s==='a'?'atas':'bawah'],tz[z][s].n+1,Al/2);if(!x)return false;tz[z][s]=x}return tz[z][s].Mn>=batas-1e-6};
  if(kh||mn){const f=kh?.5:1/3,g=kh?.25:.2;if(!naik(0,'w',f*tz[0].a.Mn))continue;const mx=Math.max(tz[0].a.Mn,tz[0].w.Mn);if(!naik(1,'a',g*mx)||!naik(1,'w',g*mx))continue;tz[2]={a:tz[0].a,w:tz[0].w}}
  /* geser, 22.5 dan 9.7.6.2.2; khusus: dari momen ujung mungkin Mpr dan Vc = 0 di zona sendi (18.6.5) */
  const dmin=Math.min(...tz.flatMap(t=>[t.a.d,t.w.d])),Vc=.17*rf*b*dmin/1e3,Vsm=.66*rf*b*dmin/1e3,Vpr=kh?tz[0].a.Mpr+tz[0].w.Mpr:0,Av=2*luas(ds),sk=[],vr=[];
  for(const z of[0,1]){const Zs=z?[Z[1]]:[Z[0],Z[2]];let Vu=0,kn='';for(const D of Zs)for(const[v,vg,ln,k]of D.V){const x=kh&&vg!==null?Math.max(v,vg+Vpr/ln):v;if(x>Vu){Vu=x;kn=k}}
   const vc=kh&&!z?0:Vc,Vs=Math.max(0,Vu/.75-vc);if(Vs>Vsm)break;if(Tu){const s1=Math.hypot(Vu*1e3/(b*dmin),Tu*1e6*ph/(1.7*Aoh*Aoh)),s2=.75*(.17*rf+.66*rf);if(s1>s2)break}
   let sm=Vs>.33*rf*b*dmin/1e3?Math.min(dmin/4,300):Math.min(dmin/2,600);if(kh&&!z)sm=Math.min(sm,dmin/4,6*db,150);if(mn&&!z)sm=Math.min(sm,dmin/4,8*db,24*ds,300);if(Tu)sm=Math.min(sm,ph/8,300);
   const perlu=Math.max(Vs*1e3/(fyt*dmin)+2*At,Math.max(.062*rf,.35)*b/fyt);sm=Math.min(sm,Av/perlu);const s=SPASI.find(v=>v<=sm+1e-6);if(!s)break;sk.push(s);vr.push({Vu,k:kn,r:Vu/(.75*(vc+Math.min(Vsm,Av*fyt*dmin/s/1e3)))})}
  if(sk.length<2){alasan='geser atau puntir melebihi batas penampang';continue}
  const berat=(2*(tz[0].a.n+tz[0].w.n)/4+(tz[1].a.n+tz[1].w.n)/2)*luas(db)+Av/2*(2*(b+h)-8*cv)*(.5/sk[0]+.5/sk[1])*1;
  if(!best||berat<best.berat){const e=[tz[0].a,tz[0].w,tz[1].a,tz[1].w].sort((p,q)=>q.r-p.r)[0];best={berat,db,ds,sk,tz,Tu,rL:e.r,kL:e.k,rV:Math.max(...vr.map(v=>v.r)),kV:vr[0].k,Vu:vr[0].Vu,d:dmin}}}
 if(!best){gagal.push(['kekuatan',alasan]);return{gagal,peringatan}}
 const q=x=>x.l===2?[x.n,best.db,2]:[x.n,best.db],t=best.tz;
 return{gagal,peringatan,tipe:{atas:[q(t[0].a),q(t[1].a),q(t[0].a)],bawah:[q(t[0].w),q(t[1].w),q(t[0].w)],sk:[best.ds,...best.sk]},rasio:{lentur:bulat(best.rL*bts,3),geser:bulat(best.rV*bts,3)},menentukan:{lentur:best.kL,geser:best.kV},Vu:bulat(best.Vu*bts,1),puntir:best.Tu?bulat(best.Tu,2):0,Mn:{atas:t[0].a.Mn,bawah:t[0].w.Mn},Mpr:{atas:t[0].a.Mpr,bawah:t[0].w.Mpr},zona_tumpuan_mm:Math.round(Math.max(2*h,...id.map(i=>ctx.bt.bt[i].L*250))),lewatan:{atas:lewatan(best.db,fc,fy,h>350),bawah:lewatan(best.db,fc,fy,false)}}};

/* ================= kolom ================= */
const calonKolom=()=>{const o=[];for(const db of[13,16,19,22,25])for(const n of[4,6,8,10,12,14,16])o.push([n,db]);return o.sort((a,b)=>a[0]*luas(a[1])-b[0]*luas(b[1])||a[0]-b[0])};
const rancangKolom=(F,id,sp,ctx,mulai=0,ub)=>{const{fc,fy,fys}=ctx.bh,B=ub?ub[0]:sp.b*1000,H=ub?ub[1]:sp.h*1000,cv=ctx.bh.selimut.kolom,bts=ctx.batas(F.M.batang[id[0]].s,'kolom'),rf=Math.sqrt(fc),kh=ctx.sistem==='khusus',mn=ctx.sistem==='menengah',Ag=B*H,pj=H>=B,kecil=Math.min(B,H),besar=Math.max(B,H),gagal=[],peringatan=[];
 if(kh){if(kecil<300)gagal.push(['18.7.2.1',`sisi terkecil ${kecil} mm, minimal 300 mm untuk rangka khusus (KDS D)`]);if(kecil/besar<.4)gagal.push(['18.7.2.1',`rasio sisi ${bulat(kecil/besar)}, minimal 0,4`])}
 const nama=F.M.batang[id[0]].s,Lg=ctx.langsing(ub?{...F.PN,[nama]:{...sp,b:B/1e3,h:H/1e3,Iy:.7*B*H**3/12e12,Iz:.7*H*B**3/12e12}}:F.PN);let besar1=1,arahL=null;const T=[];let Pmaks=-1e9,Pmin=1e9;for(const i of id){const kaki=ctx.kakiKolom.has(i),lu=kaki?null:ctx.tinggiBersih(i);for(const q of[0,F.ns-1])for(const k of F.kom){const g=F.di(i,q,k),v=k.e&&(mn||kaki||ctx.diBalok.has(i))?F.di(i,q,k,OMEGA):g;T.push([-g.N,Math.abs(g.My),Math.abs(g.Mz),Math.abs(v.Vz),Math.abs(v.Vy),k.n,lu,Rangka.momenLangsing(Lg,i,F.kom.indexOf(k),g.My,g.Mz)]);{const p=T[T.length-1][7];if(p.d>besar1){besar1=p.d;arahL=i}}Pmaks=Math.max(Pmaks,-g.N);Pmin=Math.min(Pmin,-g.N)}}
 /* kelangsingan 6.2.5 dan 6.6.4: dihitung mesin yang sama dengan tab Struktur (Rangka.langsing) */
 if(besar1>1.4){const D=Lg.data.get(arahL),d=D[0].lamda>D[1].lamda?0:1,q=D[d];gagal.push(['6.2.6',`kolom terlalu langsing ke arah ${'xy'[d]}: tinggi bebas ${bulat(q.lu)} m, tebal ${bulat(q.t*1000,0)} mm, k ${bulat(q.k)}, pembesaran momen ${besar1>=99?'tak terhingga (tertekuk)':bulat(besar1)}, batas 1,4 (tekuk rangka penuh sudah ikut dicek)${q.bebas?'. Ujungnya tidak ditahan balok':''}`])}
 const calon=calonKolom(),dds=[10,13];let alasan='penampang tidak cukup: tulangan 1% ke atas tidak muat dengan jarak bersih 40 mm (25.2.3)';
 for(let c=mulai;c<calon.length;c++){const[n,db]=calon[c],Ast=n*luas(db);if(Ast<.01*Ag)continue;if(Ast>(kh?.06:.08)*Ag)break;
  for(const ds of dds){const bersih=Math.min((kecil-2*cv-2*ds-2*db),n>4?(besar-2*cv-2*ds-n/2*db)/(n/2-1):1e9);if(bersih<Math.max(40,1.5*db,4/3*DAGG))continue;
   const ly=lapis(n,db,B,H,cv,ds,pj),lz=lapis(n,db,H,B,cv,ds,!pj),ky=interaksi(B,H,ly,fc,fy),kz=interaksi(H,B,lz,fc,fy);let r=0,kn='',ok=true;for(const t of T){if(t[0]>ky.Pmax*bts||t[0]<ky.Pt*bts){ok=false;break}const a=ky.M(t[0]),b=kz.M(t[0]),v=a>0&&b>0?Math.max(...t[7].M.map(([y,z])=>y/a+z/b)):9;if(v>r){r=v;kn=t[5];if(r>bts){ok=false;break}}}
   if(!ok){alasan='kekuatan aksial dan lentur kurang, penampang perlu diperbesar';continue}
   const fyt=fy,dy=H-cv-ds-db/2,dz=B-cv-ds-db/2,kaki=[2,2],ny=interaksi(B,H,ly,fc,fy,true,1.25),nz=interaksi(H,B,lz,fc,fy,true,1.25),hx=Math.max(kecil-2*cv-2*ds-db,n>4?(besar-2*cv-2*ds-db)/(n/2-1):besar-2*cv-2*ds-db);
   const berat=kh&&Pmaks*1e3>.3*Ag*fc,hxMaks=berat?200:350;if(kh&&hx>hxMaks){alasan=`jarak antar tulangan yang dikekang lebih dari ${hxMaks} mm (18.7.5.2)`;continue}
   if(n>4){if(pj)kaki[0]=n/2;else kaki[1]=n/2}   // [searah b, searah h]: tiap pasang batang tengah diberi pengikat silang
   const s0=Math.min(16*db,48*ds,kecil),Ash=(()=>{if(!kh)return 1e9;const bc=[H-2*cv,B-2*cv],Ach=bc[0]*bc[1];let s=1e9;[0,1].forEach(j=>{const pr=Math.max(.3*(Ag/Ach-1)*fc/fyt,.09*fc/fyt,berat?.2*Math.max(1,fc/175+.6)*n/Math.max(1,n-2)*Pmaks*1e3/(fyt*Ach):0);s=Math.min(s,kaki[j]*luas(ds)/(pr*bc[j]))});return s})();
   let st=s0;if(kh)st=Math.min(kecil/4,6*db,Math.max(100,Math.min(150,100+(350-hx)/3)),Ash);if(mn)st=Math.min(8*db,24*ds,kecil/2,300,s0);
   const sl=kh?Math.min(6*db,150,s0):s0;const geser=(s,z)=>{let m=0;for(const t of T){const f=1+Math.max(0,t[0])*1e3/(14*Ag),sisi=[[B,dy,t[3],kaki[1],ny.maks],[H,dz,t[4],kaki[0],nz.maks]];for(const[bw,d,V,k,Mp]of sisi){const Vu=kh&&t[6]?Math.max(V,2*Mp/t[6]):V,Vc=kh&&z?0:.17*f*rf*bw*d/1e3,Vs=Math.min(.66*rf*bw*d/1e3,k*luas(ds)*fyt*d/s/1e3);m=Math.max(m,Vu/(.75*(Vc+Vs)))}}return m};
   const a=SPASI.find(s=>s<=st+1e-6&&geser(s,true)<=bts),b=SPASI.find(s=>s<=sl+1e-6&&s>=(a||0)&&geser(s,false)<=bts);if(!a||!b){alasan='sengkang tidak cukup rapat untuk geser atau pengekangan';continue}
   const nom=[interaksi(B,H,ly,fc,fy,true),interaksi(H,B,lz,fc,fy,true)];
   return{gagal,peringatan,c,tipe:{n,d:db,sk:[ds,a,b]},kaki,rasio:{'P-M':bulat(r,3),geser:bulat(Math.max(geser(a,true),geser(b,false)),3)},menentukan:{'P-M':kn},rho:bulat(Ast/Ag*100),Pu:[bulat(Pmin,0),bulat(Pmaks,0)],pembesaran:bulat(besar1),nom,zona_tumpuan_mm:Math.round(kh||mn?Math.max(besar,Math.max(...id.map(i=>F.R.L(i)))*1000/6,450):besar),lewatan:lewatan(db,fc,fy,false)}}}
 gagal.push(['kekuatan',alasan]);return{gagal,peringatan}};

/* ================= pelat ================= */
const rancangPelat=(S,F,ctx,t)=>{const fc=S.bahan.fc,fy=S.bahan.fys,cv=S.bahan.selimut.pelat,P=F.H.P,gagal=[];if(!(S.panel||[]).length)return null;const smin=(fy<420?.002:.0018)*1000*t;
 const muat=p=>{const dak=(S.lantai||[]).length&&p.z===Math.max(...S.lantai),qu=1.2*(t/1000*24+(dak?P.sidlDak:P.sidl))+1.6*(dak?P.Ldak:P.L1),kx=p.ly**4/(p.lx**4+p.ly**4);return{qu,mx:kx*qu*p.lx**2/10,my:(1-kx)*qu*p.ly**2/10}};
 /* tebal minimum 8.3.1.2, αfm dari balok terkecil di elevasi panel (sayap diabaikan) */
 let tb=0,tp=null;for(const p of S.panel){const bl=F.M.batang.filter(m=>m.g==='balok'&&Math.abs(F.M.simpul[m.a][2]*100+S.L0-p.z)<40).map(m=>F.PN[m.s]),I=bl.length?Math.min(...bl.map(s=>s.b*s.h**3)):0,af=I/((p.lx+p.ly)/2*(t/1000)**3),be=p.ly/p.lx,ln=p.ly*1000-150,k=ln*(.8+fy/1400),hm=af>2?Math.max(90,k/(36+9*be)):af>.2?Math.max(125,k/(36+5*be*(af-.2))):Math.max(125,k/33);if(hm>tb){tb=hm;tp=p.n}}
 if(t<tb-.5)gagal.push(['8.3.1.2',`tebal ${t} mm kurang dari ${Math.ceil(tb)} mm di panel ${tp}`]);
 const mu=S.panel.map(p=>({p,...muat(p)})),MX=mu.reduce((a,b)=>b.mx>a.mx?b:a),MY=mu.reduce((a,b)=>b.my>a.my?b:a),pilih=(M,d0)=>{for(const[db,s]of[8,10,12].flatMap(d=>[200,175,150,125,100].map(s=>[d,s])).sort((a,b)=>luas(a[0])/a[1]-luas(b[0])/b[1])){const As=luas(db)*1000/s,m=lentur(1000,d0-db/2,As,fc,fy);if(As>=smin/2&&s<=Math.min(2*t,450)&&m.et>=.005&&m.phiMn>=M)return{db,s,r:M/m.phiMn}}return null};
 const x=pilih(MX.mx,t-cv),y=x&&pilih(MY.my,t-cv-x.db);if(!x||!y){gagal.push(['kekuatan',`panel ${(x?MY:MX).p.n} butuh pelat lebih tebal atau balok anak`]);return{gagal}}
 return{gagal,tipe:{t,pendek:[x.db,x.s],panjang:[y.db,y.s]},rasio:{lentur:bulat(Math.max(x.r,y.r),3)},menentukan:{lentur:MX.p.n}}};

/* ================= semuanya ================= */
const kurang=S=>{const o=[],b=S.bahan||{},l=S.lokasi||{};for(const k of['fc','fy','fys'])if(!(b[k]>0))o.push(`bahan.${k}: mutu ${k==='fc'?'beton':k==='fy'?'besi ulir':'besi polos'} berapa MPa?`);for(const k of['kolom','balok','pelat'])if(!((b.selimut||{})[k]>0))o.push(`bahan.selimut.${k}: selimut beton ${k} berapa mm?`);for(const[k,t]of[['ss','percepatan gempa Ss dari peta gempa'],['s1','percepatan gempa S1 dari peta gempa'],['situs','kelas situs tanah dari sondir atau SPT']])if(l[k]===undefined&&l[k[0].toUpperCase()+k.slice(1)]===undefined&&(S.beban||{})[k]===undefined)o.push(`lokasi.${k}: ${t} berapa?`);return o};
const rancang=(S0,opsi={})=>{const S=JSON.parse(JSON.stringify(S0)),kr=kurang(S);if(kr.length)return{kurang:kr};
 /* cap satu tiang tidak bisa menahan momen kaki kolom: tumpuannya dihitung sendi, momennya masuk ke sloof */
 const satu=t=>{const e=(S.pondasi_el||{})[t[5]]||{};return e.jenis==='tiang'&&(e.tiang||1)===1};let sendi=0;for(const t of S.tumpuan)if(t[1]==='jepit'&&satu(t)){t[1]='sendi';sendi++}
const l=S.lokasi||{},dasar={ss:l.ss??l.Ss,s1:l.s1??l.S1,situs:l.situs??l.Situs,...(S.beban||{}),...opsi.beban};
 const awal=Rangka.hitungGedung(S,{...Rangka.BAWAAN_G,...dasar}),sistem=opsi.sistem||(S.beban||{}).sistem||sistemUntuk(awal.B.gm.kds),A=ATURAN[sistem];if(!A)return{kurang:[`sistem ${sistem} tidak dikenal, pilih biasa, menengah, atau khusus`]};
 const P={...Rangka.BAWAAN_G,...dasar,Rs:A.R,rho:dasar.rho||(awal.B.gm.kds==='D'?1.3:1)},F=gaya(S,P),bt=bentang(F),tumpu=new Set(F.M.tumpuan.map(t=>t[0])),umum=[],per=new Map();
 if({D:3,C:2}[F.gm.kds]>({khusus:3,menengah:2,biasa:1})[sistem])umum.push(['SNI 1726 Tabel 12',`rangka momen ${sistem} tidak diizinkan di KDS ${F.gm.kds}`]);
 /* kolom yang tidak menerus ke pondasi: balok penyangganya memakai faktor kuat lebih (SNI 1726 7.3.3.3) */
 const transfer=new Set(),diBalok=new Set(),zs=F.M.simpul;F.M.batang.forEach((m,i)=>{if(m.g!=='kolom')return;const b=zs[m.a][2]<zs[m.b][2]?m.a:m.b;if(tumpu.has(b))return;if(F.M.batang.some((q,j)=>j!==i&&q.g==='kolom'&&(q.a===b||q.b===b)&&Math.max(zs[q.a][2],zs[q.b][2])<=zs[b][2]+.01))return;diBalok.add(i);F.M.batang.forEach((q,j)=>{if(q.g!=='kolom'&&q.g!=='kaku'&&(q.a===b||q.b===b))transfer.add(j)})});
 for(const i of[...transfer])F.M.batang.forEach((q,j)=>{if(q.g!=='kolom'&&q.g!=='kaku'&&q.e!==undefined&&q.e===F.M.batang[i].e)transfer.add(j)});
 /* tinggi bersih kolom: simpul ada di muka atas balok, jadi dikurangi tinggi balok di ujung atasnya.
    Kaki kolom pendek antara pondasi dan sloof tidak melentur bebas: gesernya dari analisis kali faktor kuat lebih, bukan 2Mpr/lu */
 const kakiKolom=new Set(),tinggiBersih=i=>{const m=F.M.batang[i],a=zs[m.a][2]>zs[m.b][2]?m.a:m.b;return Math.max(.3,F.R.L(i)-Math.max(0,...F.M.batang.filter(q=>q.g!=='kolom'&&q.g!=='kaku'&&(q.a===a||q.b===a)).map(q=>F.PN[q.s].h)))};
 F.M.batang.forEach((m,i)=>{if(m.g==='kolom'&&(tumpu.has(m.a)||tumpu.has(m.b))&&F.R.L(i)<3*Math.max(F.PN[m.s].b,F.PN[m.s].h)&&F.M.batang.some(q=>q.g==='sloof'&&[m.a,m.b].some(n=>!tumpu.has(n)&&(q.a===n||q.b===n))))kakiKolom.add(i)});
 const gayaKolom=(i,k)=>{const a=Array.from({length:F.ns},(_,q)=>F.di(i,q,F.kom[k])),n=F.ns-1;return{P:Math.max(...a.map(g=>-g.N)),ujung:[[a[0].My,a[0].Mz],[a[n].My,a[n].Mz]],tengah:['My','Mz'].map(j=>Math.max(...a.map(g=>Math.abs(g[j])))),lateral:!!F.kom[k].e||F.kom[k].g.length>2}},ingatG=new Map(),gk=(i,k)=>{const q=i+'|'+k;if(!ingatG.has(q))ingatG.set(q,gayaKolom(i,k));return ingatG.get(q)};let LgPN=null;
 const ctx={bh:S.bahan,batas:(s,g)=>batasUntuk(S,s,g),sistem,bt,transfer,diBalok,kakiKolom,tinggiBersih,langsing:PN=>PN===F.PN?LgPN||(LgPN=Rangka.langsing(F.M,PN,i=>F.R.L(i),S.bahan.fc,gk)):Rangka.langsing(F.M,PN,i=>F.R.L(i),S.bahan.fc,gk)};F.M.batang.forEach((m,i)=>{if(m.g==='kaku')return;if(!per.has(m.s))per.set(m.s,[]);per.get(m.s).push(i)});
 const hasil={};for(const[s,id]of per){const sp=F.PN[s],g=F.M.batang[id[0]].g;hasil[s]={g,b:sp.b*1000,h:sp.h*1000,jumlah:id.length,...(g==='kolom'?rancangKolom(F,id,sp,ctx):rancangBalok(F,id,sp,ctx))}}
 /* rangka khusus: kolom kuat balok lemah 18.7.3.2 dan geser joint 18.8.4 */
 /* gaya tekan terkecil dan terbesar satu kolom di simpul n */
 const tekan=(i,n)=>{const q=F.M.batang[i].a===n?0:F.ns-1,p=F.kom.map(k=>-F.di(i,q,k).N);return[Math.min(...p),Math.max(...p)]};
 const joint=()=>{const o=[];for(const[n,kol]of bt.adaKolom){const bl=F.M.batang.map((m,i)=>[m,i]).filter(([m])=>m.g==='balok'&&(m.a===n||m.b===n));if(!bl.length||tumpu.has(n))continue;for(const x of[0,1]){const q=bl.filter(([m,i])=>bt.arah(i)===x);if(!q.length)continue;const hb=q.map(([m])=>hasil[m.s]),hk=kol.map(i=>hasil[F.M.batang[i].s]);if([...hb,...hk].some(h=>!h.tipe))continue;
   const Mb=hb.length>1?Math.max(hb[0].Mn.atas+hb[1].Mn.bawah,hb[0].Mn.bawah+hb[1].Mn.atas):Math.max(hb[0].Mn.atas,hb[0].Mn.bawah),Mc=kol.reduce((s,i)=>{const[p,q]=tekan(i,n),M=hasil[F.M.batang[i].s].nom[x];return s+Math.min(M.M(p),M.M(q))},0);/* 18.7.3.1: kolom yang tidak menerus ke atas dan tekanannya < Ag·fc/10 dibebaskan */const bebas=kol.length===1&&zs[n][2]>=Math.max(zs[F.M.batang[kol[0]].a][2],zs[F.M.batang[kol[0]].b][2])-.01&&tekan(kol[0],n)[1]*1e3<hk[0].b*hk[0].h*S.bahan.fc/10;o.push({n,x,Mb,Mc,r:bebas?0:1.2*Mb/Mc,kol:kol.map(i=>F.M.batang[i].s),bl:q.map(([m])=>m.s),sisi:bl.length,hb,hk})}}return o};
 if(sistem==='khusus'){for(let g=0;g<60;g++){const b=joint().filter(j=>j.r>1).sort((p,q)=>q.r-p.r)[0];if(!b)break;const s=b.kol.sort((p,q)=>hasil[p].c-hasil[q].c)[0],h=hasil[s],id=per.get(s),bar=rancangKolom(F,id,F.PN[s],ctx,h.c+1);if(!bar.tipe){h.gagal.push(['18.7.3.2',`kolom lebih lemah dari balok (butuh ${bulat(b.r)}x kekuatan sekarang)`]);break}Object.assign(h,bar)}
  for(const j of joint()){if(j.r>1&&!hasil[j.kol[0]].gagal.some(g=>g[0]==='18.7.3.2'))hasil[j.kol[0]].gagal.push(['18.7.3.2',`kolom lebih lemah dari balok (butuh ${bulat(j.r)}x kekuatan sekarang)`]);
   for(const h of j.hb){const D=j.x===0?j.hk[0].h:j.hk[0].b,db=h.tipe.atas[0][1];if(j.hb.length>1&&D<20*db&&!h.gagal.some(g=>g[0]==='18.8.2.3'))h.gagal.push(['18.8.2.3',`D${db} yang menerus lewat kolom butuh kolom minimal ${20*db} mm, adanya ${D} mm`])}
   const k=j.hk[0],bk=j.x===0?k.b:k.h,hk=j.x===0?k.h:k.b,bb=Math.min(...j.hb.map(h=>h.b)),Aj=Math.min(bk,bb+hk)*hk,f=j.sisi>=4&&bb>=.75*bk?1.7:j.sisi>=3&&bb>=.75*bk?1.2:1,As=h=>[h.tipe.atas[0],h.tipe.bawah[0]].map(a=>a[0]*luas(a[1])),V=1.25*S.bahan.fy*(j.hb.length>1?Math.max(As(j.hb[0])[0]+As(j.hb[1])[1],As(j.hb[0])[1]+As(j.hb[1])[0]):Math.max(...As(j.hb[0])))/1e3,Vn=.85*f*Math.sqrt(S.bahan.fc)*Aj/1e3;if(V>Vn){const h=k;if(!h.gagal.some(g=>g[0]==='18.8.4.1'))h.gagal.push(['18.8.4.1',`geser sambungan balok-kolom ${bulat(V,0)} kN > ${bulat(Vn,0)} kN`])}}}
 /* kait balok harus muat di kolom ujungnya */
 F.M.batang.forEach((m,i)=>{const h=hasil[m.s];if(m.g!=='balok'||!h.tipe)return;const B=bt.bt[i],db=h.tipe.atas[0][1];B.uj.forEach((n,j)=>{if(!B.kol[j].length)return;const terus=F.M.batang.some((q,k)=>k!==i&&q.g==='balok'&&(q.a===n||q.b===n)&&bt.arah(k)===B.x&&!(bt.bt[k]===B)&&q.e!==m.e||k!==i&&q.e===m.e&&bt.bt[k].uj.includes(n)&&bt.bt[k].s0!==B.s0&&bt.bt[k].L!==B.L);if(terus)return;const ks=B.kol[j].map(k=>hasil[F.M.batang[k].s]),D=Math.max(...ks.map(k=>B.x===0?k.h:k.b)),ada=D-S.bahan.selimut.kolom-10,perlu=Math.ceil(kait(db,S.bahan.fc,S.bahan.fy,sistem==='khusus'));if(perlu>ada){const lama=h.gagal.find(g=>g[0].startsWith('25.4.3'));if(!lama)h.gagal.push(['25.4.3.1',`kait D${db} butuh ${perlu} mm, di kolom ${D} mm cuma ada ${ada} mm`])}})});
 const tb=Object.values(S.pelat_tipe||{})[0],pel=rancangPelat(S,F,ctx,(tb&&tb.t)||120);
 /* usul ukuran untuk yang gagal: gaya tetap, jadi cuma titik awal sebelum dihitung ulang */
 for(const[s,h]of Object.entries(hasil)){if(!h.gagal.length)continue;const kol=h.g==='kolom',b0=Math.ceil(h.b/50)*50,h0=Math.ceil(h.h/50)*50;let u=null;for(let j=0;j<14&&!u;j++)for(let k=0;k<=j&&!u;k++){const w=[b0+50*k,h0+50*(j-k)];if(!kol&&w[1]<w[0])continue;const r=kol?rancangKolom(F,per.get(s),F.PN[s],ctx,0,w):rancangBalok(F,per.get(s),F.PN[s],ctx,w);if(r.tipe&&!r.gagal.length)u=w}if(u&&(u[0]!==h.b||u[1]!==h.h))h.usul=u}
 /* cek ulang dengan mesin tab Struktur, lalu lendutan dan simpangan */
 S.tipe={...S.tipe};for(const[s,h]of Object.entries(hasil))if(h.tipe){const p=S.penampang[s];p.tipe_ded=p.tipe_ded??p.tipe;p.tipe=s;S.tipe[s]=h.tipe}if(pel&&pel.tipe)S.pelat_tipe={'S-1':pel.tipe};
 const ulang=[],lewat=[];for(const arah of['x','y']){const H=Rangka.hitungGedung(S,{...P,arah});for(const c of Rangka.cekGedung(S,H))if(c.r!==null){const m=H.M.batang[c.i];ulang.push(c.r);lewat.push(c.r/batasUntuk(S,m.s,m.g))}}
 const lend=[];F.M.batang.forEach((m,i)=>{if(m.g!=='balok')return;const x=Rangka.lendutBalok(F.H,i);if(x&&x.d>x.batas)lend.push(`${m.s} ${bulat(x.d,1)} mm > ${bulat(x.batas,1)} mm`)});
 const simp=[];for(const[c,ax,t]of[[4,0,6],[5,1,7]]){let up=0,zp=0;for(const z of F.H.LV){const id=zs.map((p,i)=>Math.abs(p[2]-z)<.4?i:-1).filter(i=>i>=0);if(!id.length)continue;const u=Math.max(...id.map(i=>Math.abs(F.R.u(c,i)[ax])+Math.abs(F.R.u(t,i)[ax]))),d=Math.abs(u-up)*A.Cd/P.Ie*1000,b=.02*(z-zp)*1000/(F.gm.kds==='D'?P.rho:1);simp.push({arah:'xy'[ax],z:bulat(z),d:bulat(d,1),batas:bulat(b,1),ok:d<=b});up=u;zp=z}}
 const pon=Rangka.pondasiGedung(S,F.H).map(p=>({k:p.tipe,beban:bulat(p.perTiang,0),kap:p.kap||null,ok:p.kap?p.perTiang<=p.kap:null}));
 for(const x of new Set(lend))umum.push(['lendutan L/240',x]);for(const x of simp)if(!x.ok)umum.push(['SNI 1726 7.12.1',`simpangan arah ${x.arah} di +${x.z} m: ${x.d} mm > ${x.batas} mm`]);for(const p of pon)if(p.ok===false)umum.push(['pondasi',`${p.k}: ${p.beban} kN per tiang > ${p.kap} kN`]);
 if(Math.max(0,...lewat)>1.001)umum.push(['cek ulang',`mesin tab Struktur menemukan pemakaian ${bulat(Math.max(...lewat)*100,0)}% dari batas kapasitasnya`]);
 const dia=diafragma(S,F);
 const bw=Bawah.bawah(S,F,hasil),belum=[dia.length?'dinding pengisi':'diafragma (bentuk pelat belum ada di struktur.json, jalankan ulang rangka_beton.py) dan dinding pengisi'];if(pon.some(p=>p.ok===null))belum.push('daya dukung pondasi (data tanah belum ada)');
 const bersih=o=>{const{c,nom,Mn,Mpr,...r}=o;return r},el=Object.fromEntries(Object.entries(hasil).map(([k,h])=>[k,{lulus:!!h.tipe&&!h.gagal.length,...bersih(h)}]));
 return{sidik:S.sidik||null,lulus:!umum.length&&dia.every(d=>d.cukup)&&Object.values(el).every(h=>h.lulus)&&(!pel||!pel.gagal.length),sistem,gempa:{kds:F.gm.kds,sds:bulat(F.gm.sds,3),sd1:bulat(F.gm.sd1,3),R:A.R,rho:P.rho,Cs:bulat(F.gm.cs,4),V:bulat(F.H.B.V,1),W:bulat(F.H.B.W,1)},beban:Object.fromEntries(['L1','Ldak','Lkanopi','Ltangga','sidl','sidlDak','dinding','ss','s1','situs','Ie','v'].map(k=>[k,P[k]])),bahan:S.bahan,elemen:el,pelat:pel,umum,simpangan:simp,pondasi:pon,cek_ulang:bulat(Math.max(0,...ulang),3),batas:Object.fromEntries(Object.entries(hasil).map(([k,h])=>[k,batasUntuk(S,k,h.g)])),diafragma:dia,kolom_di_balok:diBalok.size,bawah:bw,tumpuan_sendi:sendi,belum_dihitung:belum,catatan:S.catatan||[],S}};

const tul=h=>{const t=h.tipe;if(!t)return'belum ketemu';const sk=`${t.sk[0]>=10?'D':'Ø'}${t.sk[0]}-${t.sk[1]}/${t.sk[2]}`,z=a=>a.slice(0,2).map(x=>x[0]).join('/')+'D'+a[0][1];return t.n?`${t.n}D${t.d}, sengkang ${sk}`:`atas ${z(t.atas)}, bawah ${z(t.bawah)}, sengkang ${sk}`};
module.exports={Bawah,rancang,lentur,interaksi,lapis,dBalok,jarakBersih,kait,lewatan,sistemUntuk,tul,kurang,gaya,batasUntuk,BATAS,Rangka};
if(require.main===module){const d=process.argv[2]||'_serasa',f=path.join(d,'struktur.json');if(!fs.existsSync(f)){console.error('struktur.json belum ada: jalankan rangka_beton.py dulu');process.exit(2)}
 const S=JSON.parse(fs.readFileSync(f,'utf8')),r=rancang(S);if(r.kurang){console.log('Data kurang, tanyakan ke PA:\n'+r.kurang.map(x=>' - '+x).join('\n'));process.exit(2)}
 const ded=S.tipe_ded||S.tipe||{};for(const[k,h]of Object.entries(r.elemen)){const p=S.penampang[k]||{},t=ded[p.tipe_ded??p.tipe];if(t&&(t.n||t.atas))h.ded=tul({tipe:t})}
 const{S:baru,...keluar}=r;keluar.waktu=new Date().toISOString();fs.writeFileSync(path.join(d,'tulangan.json'),JSON.stringify(keluar,null,1));
 if(process.argv.includes('--pakai')){baru.tipe_ded=ded;fs.writeFileSync(f,JSON.stringify(baru))}
 console.log(`${r.lulus?'LULUS':'BELUM LULUS'} · rangka momen ${r.sistem}, KDS ${r.gempa.kds}, R ${r.gempa.R}, V ${r.gempa.V} kN`);for(const[k,h]of Object.entries(r.elemen))console.log(`${h.lulus?'ok  ':'GAGAL'} ${k} (${h.jumlah}): ${tul(h)}${h.ded?` | DED ${h.ded}`:''}${h.gagal.map(g=>`\n      ${g[0]}: ${g[1]}`).join('')}${h.usul?`\n      coba ${h.usul.join('x')} mm lalu hitung ulang`:''}${(h.peringatan||[]).map(p=>`\n      perhatikan: ${p}`).join('')}`);
 if(r.pelat)console.log(`${r.pelat.gagal.length?'GAGAL':'ok  '} pelat: ${r.pelat.tipe?`t${r.pelat.tipe.t}, Ø${r.pelat.tipe.pendek.join('-')} / Ø${r.pelat.tipe.panjang.join('-')}`:''}${r.pelat.gagal.map(g=>`\n      ${g[0]}: ${g[1]}`).join('')}`);for(const u of r.umum)console.log(`GAGAL ${u[0]}: ${u[1]}`);const w=x=>x?Bawah.tulis(...x):'-',g2=a=>(a||[]).map(g=>`\n      ${g[0]}: ${g[1]}`).join('');for(const[k,p]of Object.entries(r.bawah.pondasi)){console.log(`${p.lulus?'ok  ':'GAGAL'} ${k} (${p.jumlah}): `+(p.cap?`cap bawah ${w(p.cap.tipe.x.bawah)} / ${w(p.cap.tipe.y.bawah)}, atas ${w(p.cap.tipe.x.atas)} / ${w(p.cap.tipe.y.atas)}; ${p.tiang.jumlah} tiang Ø${p.tiang.D}: ${p.tiang.tipe?`${p.tiang.tipe.n}D${p.tiang.tipe.d}, sengkang ${w(p.tiang.tipe.kepala)} di kepala, ${w(p.tiang.tipe.bawah)} di bawahnya`:'belum ketemu'}`:p.telapak.tipe?`telapak ${w(p.telapak.tipe.x.bawah)} / ${w(p.telapak.tipe.y.bawah)}`:'belum ketemu')+g2(p.cap?[...p.cap.gagal,...p.tiang.gagal]:p.telapak.gagal))}for(const[k,t]of Object.entries(r.bawah.tangga))console.log(`${t.lulus?'ok  ':'GAGAL'} tangga ${k}: t${t.tipe.t}, pokok ${w(t.tipe.pokok)}, bagi ${w(t.tipe.bagi)}${g2(t.gagal)}`);for(const q of r.bawah.tanya)console.log('Tanya PA: '+q);for(const a of r.bawah.asumsi)console.log('Asumsi: '+a);
 for(const d of r.diafragma)console.log(`${d.cukup?'ok  ':'GAGAL'} pelat sebagai pengikat gempa di +${d.z} m (${d.luas} m2): geser ${d.geser} dari ${d.kapasitas} kN/m. Syarat gambar kerja: ${d.syarat.join('; ')}`);
 console.log('Belum dihitung skrip ini: '+r.belum_dihitung.join(', '));process.exit(r.lulus&&r.bawah.lulus?0:1)}
