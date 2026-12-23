/* tulangan_bawah.cjs: tulangan pile cap, pondasi telapak, tiang bor, dan pelat tangga. Dipanggil tulangan.cjs.
   Satuan: gaya kN dan m, penampang mm dan MPa. Status tiap rumus terhadap sumber ada di references/rujukan-struktur.md. */
const luas=d=>Math.PI*d*d/4,bulat=(v,n=2)=>Math.round(v*10**n)/10**n,SP=[300,250,200,175,150,125,100,75,50],hyp=Math.hypot;
const JENIS_TIANG='tiang',b1=fc=>fc<=28?.85:Math.max(.65,.85-.05*(fc-28)/7);
/* As perlu (mm2) untuk Mu di lebar b, tinggi efektif d */
const asPerlu=(Mu,b,d,fc,fy)=>{const R=2*Mu*1e6/(.9*.85*fc*b*d*d);return R>=1?Infinity:.85*fc*b*d/fy*(1-Math.sqrt(1-R))};
/* susut dan suhu 24.4.3.2, dipakai juga untuk pondasi 7.6.1.1 */
const asMin=(b,h,fy)=>(fy<420?.002:Math.max(.0014,.0018*420/fy))*b*h;
const tulis=(db,s)=>`${db>=10?'D':'Ø'}${db}-${s}`;
/* pasangan diameter dan jarak paling ringan per meter lebar */
const pilih=(As,sMaks,ds)=>ds.flatMap(d=>SP.filter(s=>s<=sMaks&&s>=75).map(s=>[d,s])).sort((a,b)=>luas(a[0])/a[1]-luas(b[0])/b[1]).find(([d,s])=>luas(d)*1000/s>=As)||null;

/* geser dua arah 22.6.5.2: persegi cx x cy, atau bo dan beta langsung */
const vc2=(fc,bo,d,beta,as=40)=>.75*Math.min(.33,.17*(1+2/beta),.083*(as*d/bo+2))*Math.sqrt(fc)*bo*d/1e3;
/* bagian reaksi tiang yang ikut dihitung di potongan kritis 13.4.2.5: penuh kalau pusatnya D/2 di luar, nol kalau D/2 di dalam */
const ikut=(jarak,D)=>Math.max(0,Math.min(1,jarak/D+.5));

/* pile cap. g: {bx,by,t,D,xy:[[x,y] mm dari pusat kolom],cx,cy,dbk}; P: [[reaksi tiap tiang]] per kombinasi (kN, sudah termasuk berat cap) */
const pileCap=(g,P,bh,opsi={})=>{const{fc,fy}=bh,cv=(bh.selimut.pondasi??75)+(opsi.tanam??75),gagal=[],n=g.xy.length,dbs=[13,16,19,22,25],t=g.t,d=t-cv-19*1.5,o={};
 if(d<300)gagal.push(['13.4.2.1',`tinggi efektif ${bulat(d,0)} mm, minimal 300 mm (tebal cap minimal ${Math.ceil((300+cv+28.5)/50)*50} mm)`]);
 const maks=f=>Math.max(0,...P.map(f)),sisi=(k,s)=>g.xy.map((p,i)=>[p[k]*s,i]).filter(([a])=>a>1);
 /* lentur di muka kolom 13.2.7.1, dua arah, tulangan bawah dan atas (tarik di tiang) */
 for(const[k,nm,c,B]of[[0,'x',g.cx,g.by],[1,'y',g.cy,g.bx]]){let Mb=0,Ma=0,V1=0,V0=0;for(const s of[1,-1]){const L=sisi(k,s);Mb=Math.max(Mb,maks(p=>L.reduce((m,[a,i])=>m+Math.max(0,p[i])*Math.max(0,a-c/2)/1e3,0)));Ma=Math.max(Ma,maks(p=>L.reduce((m,[a,i])=>m+Math.max(0,-p[i])*Math.max(0,a-c/2)/1e3,0)));V1=Math.max(V1,maks(p=>L.reduce((m,[a,i])=>m+Math.max(0,p[i])*ikut(a-c/2-d,g.D),0)));V0=Math.max(V0,maks(p=>L.reduce((m,[a,i])=>m+Math.max(0,p[i])*ikut(a-c/2,g.D),0)))}
  const kap1=.75*.17*Math.sqrt(fc)*B*d/1e3,kap0=.75*.83*Math.sqrt(fc)*B*d/1e3;if(V1>kap1)gagal.push(['22.5.5.1',`geser satu arah ${nm} ${bulat(V1,0)} kN > ${bulat(kap1,0)} kN`]);if(V0>kap0)gagal.push(['9.9.2.1',`geser di muka kolom arah ${nm} ${bulat(V0,0)} kN > ${bulat(kap0,0)} kN`]);
  const sm=Math.min(3*t,450),bw=pilih(Math.max(asPerlu(Mb,B,d,fc,fy),asMin(B,t,fy)/2)/B*1000,sm,dbs),at=pilih(Math.max(asPerlu(Ma,B,t-cv+(opsi.tanam??75)-28.5,fc,fy),asMin(B,t,fy)/2)/B*1000,sm,dbs);if(!bw||!at)gagal.push(['22.2',`lentur arah ${nm} butuh cap lebih tebal`]);o[nm]={bawah:bw,atas:at,Mu:bulat(Mb,1),geser:bulat(Math.max(V1/kap1,V0/kap0),3)}}
 /* pons kolom di d/2 dari muka kolom */
 const bo=2*(g.cx+g.cy+2*d),luar=P.map(p=>g.xy.reduce((s,[x,y],i)=>s+Math.max(0,p[i])*ikut(Math.max(Math.abs(x)-g.cx/2,Math.abs(y)-g.cy/2)-d/2,g.D),0)),Vp=Math.max(0,...luar),kp=vc2(fc,bo,d,Math.max(g.cx,g.cy)/Math.min(g.cx,g.cy));if(Vp>kp)gagal.push(['22.6.5.2',`pons kolom ${bulat(Vp,0)} kN > ${bulat(kp,0)} kN`]);
 /* pons tiang: keliling lingkaran, atau terpotong tepi cap. Satu tiang tepat di bawah kolom meneruskan beban langsung */
 let rp=0;if(n>1)for(let i=0;i<n;i++){const[x,y]=g.xy[i],ex=g.bx/2-Math.abs(x+(g.ox||0)),ey=g.by/2-Math.abs(y+(g.oy||0)),u=Math.min(Math.PI*(g.D+d),Math.PI*(g.D+d)/2+2*Math.min(ex,ey),Math.PI*(g.D+d)/4+ex+ey),v=maks(p=>p[i]),k=vc2(fc,u,d,1,20);rp=Math.max(rp,v/k);if(v>k){gagal.push(['22.6.5.2',`pons tiang ${bulat(v,0)} kN > ${bulat(k,0)} kN`]);break}}
 /* penyaluran tulangan kolom ke cap: tekan 25.4.9.2 dan kait 25.4.3.1 */
 if(g.dbk){const p=Math.ceil(Math.max(.24*fy*g.dbk/Math.sqrt(fc),.043*fy*g.dbk,8*g.dbk,200)),ada=t-cv-38;if(p>ada)gagal.push(['25.4.9.2',`tulangan kolom D${g.dbk} butuh ${p} mm ke dalam cap, adanya ${bulat(ada,0)} mm`])}
 return{gagal,tipe:o,d:bulat(d,0),pons:bulat(Math.max(Vp/kp,rp),3)}};

/* pondasi telapak. g: {bx,by,t,cx,cy,dbk}; Lay: [[N,Mx,My]] layan, Ult: [[N,Mx,My]] terfaktor tanpa berat telapak; qa kPa */
const tekanan=(N,Mx,My,B,L)=>{const ex=Math.abs(My)/Math.max(N,1e-9),ey=Math.abs(Mx)/Math.max(N,1e-9);if(N<=0)return Infinity;if(ex/B+ey/L<=1/6)return N/(B*L)*(1+6*ex/B+6*ey/L);const bx=B-2*ex,by=L-2*ey;return bx<=0||by<=0?Infinity:Math.max(4/3*N/(bx*by),N/(B*L)*(1+6*ex/B+6*ey/L))};
const telapak=(g,Lay,Ult,qa,bh)=>{const{fc,fy}=bh,cv=bh.selimut.pondasi??75,B=g.bx/1e3,L=g.by/1e3,W=24*B*L*g.t/1e3,d=g.t-cv-19*1.5,gagal=[],o={};if(d<150)gagal.push(['13.3.1.2',`tinggi efektif ${bulat(d,0)} mm, minimal 150 mm`]);
 const q=Math.max(...Lay.map(([N,a,b])=>tekanan(N+W,a,b,B,L)));if(q>qa)gagal.push(['daya dukung tanah',q===Infinity?'telapak terguling, eksentrisitas keluar dari tapak':`tekanan ${bulat(q,0)} kPa > izin ${qa} kPa`]);
 const qu=Math.max(...Ult.map(([N,a,b])=>tekanan(N,a,b,B,L)));if(!isFinite(qu)){gagal.push(['stabilitas','eksentrisitas beban terfaktor keluar dari tapak']);return{gagal}}
 for(const[nm,c,p,w]of[['x',g.cx,g.bx,g.by],['y',g.cy,g.by,g.bx]]){const a=(p-c)/2/1e3,M=qu*w/1e3*a*a/2,V=qu*w/1e3*Math.max(0,a-d/1e3),k=.75*.17*Math.sqrt(fc)*w*d/1e3;if(V>k)gagal.push(['22.5.5.1',`geser satu arah ${nm} ${bulat(V,0)} kN > ${bulat(k,0)} kN`]);const bw=pilih(Math.max(asPerlu(M,w,d,fc,fy),asMin(w,g.t,fy))/w*1000,Math.min(3*g.t,450),[10,13,16,19,22]);if(!bw)gagal.push(['22.2',`lentur arah ${nm} butuh telapak lebih tebal`]);o[nm]={bawah:bw,Mu:bulat(M,1),geser:bulat(V/k,3)}}
 const bo=2*(g.cx+g.cy+2*d),Vp=qu*(B*L-(g.cx+d)*(g.cy+d)/1e6),kp=vc2(fc,bo,d,Math.max(g.cx,g.cy)/Math.min(g.cx,g.cy));if(Vp>kp)gagal.push(['22.6.5.2',`pons ${bulat(Vp,0)} kN > ${bulat(kp,0)} kN`]);
 return{gagal,tipe:o,d:bulat(d,0),q:bulat(q,0),qa,pons:bulat(Vp/kp,3)}};

/* interaksi P-M penampang bulat diameter D, n batang di lingkaran jari-jari r (mm). M(P) kNm, P tekan + kN */
const bulatPM=(D,r,n,db,fc,fy)=>{const A=luas(db),y=Array.from({length:n},(_,i)=>r*Math.cos(2*Math.PI*(i+.5)/n)),Ag=luas(D),Ast=n*A,Pmax=.65*.8*(.85*fc*(Ag-Ast)+Ast*fy)/1e3,Pt=-.9*Ast*fy/1e3,ey=fy/2e5,T=[[Pt,0]],m=60;
 for(let i=0;i<=80;i++){const c=D*.03*Math.pow(100,i/80),a=Math.min(D,b1(fc)*c);let P=0,M=0;for(let k=0;k<m;k++){const z=D/2-(k+.5)*a/m,w=2*Math.sqrt(Math.max(0,D*D/4-z*z)),f=.85*fc*w*a/m;P+=f;M+=f*z}let et=-1;for(const z of y){const dd=D/2-z;let f=Math.max(-fy,Math.min(fy,600*(c-dd)/c));et=Math.max(et,.003*(dd-c)/c);if(dd<a)f-=.85*fc;P+=A*f;M+=A*f*z}const phi=et>=ey+.003?.9:et<=ey?.65:.65+.25*(et-ey)/.003;T.push([phi*P/1e3,Math.max(0,phi*M/1e6)])}
 T.sort((p,q)=>p[0]-q[0]);return{Pmax,Pt,M:P=>{if(P>Pmax||P<Pt)return 0;for(let i=1;i<T.length;i++)if(T[i][0]>=P){const[x0,y0]=T[i-1],[x1,y1]=T[i];return y0+(y1-y0)*(P-x0)/Math.max(1e-9,x1-x0)}return 0}}};
/* kedalaman jepit tiang: 1,4R dengan modulus tanah 67su dan su = qc/17; tanpa sondir dipakai 6D dan dicatat sebagai asumsi */
const jepit=(D,fc,qc)=>{if(!(qc>0))return{Lf:6*D/1e3,asumsi:'kedalaman jepit tiang 6D karena data sondir belum ada'};const EI=.5*4700*Math.sqrt(fc)*1e3*Math.PI*(D/1e3)**4/64,k=67*qc*98.1/17;return{Lf:1.4*(EI/k)**.25}};
/* tiang bor. g: {D,L m,kepala:'bebas'|'jepit',qc}; T: [[P,V,M tambahan]] per kombinasi per tiang */
const tiang=(g,T,bh,kds)=>{const{fc,fy}=bh,D=g.D,cv=bh.selimut.tiang??75,Ag=luas(D),gagal=[],{Lf,asumsi}=jepit(D,fc,g.qc),kD=kds==='D',kC=kds==='C',rmin=kD?.005:.0025,ds=D<=500?10:13,fk=g.kepala==='bebas'?1:.5,U=T.map(([P,V,M])=>[P,V,V*Lf*fk+(M||0)]);let ok=null;
 for(const[n,db]of[13,16,19,22,25].flatMap(d=>[4,6,8,10,12].map(n=>[n,d])).sort((a,b)=>a[0]*luas(a[1])-b[0]*luas(b[1]))){const As=n*luas(db),r=D/2-cv-ds-db/2;if(As<rmin*Ag||r<=0)continue;if(As>.04*Ag)break;if(2*r*Math.sin(Math.PI/n)-db<Math.max(50,1.5*db))continue;const k=bulatPM(D,r,n,db,fc,fy);let m=0;for(const[P,,M]of U){const c=k.M(P);m=Math.max(m,P>k.Pmax?P/k.Pmax:P<k.Pt?P/k.Pt:c>0?M/c:9)}if(m<=1){ok={n,db,r:m,As};break}}
 if(!ok){gagal.push(['kekuatan tiang','aksial dan lentur tidak terpenuhi, perbesar diameter atau tambah tiang']);return{gagal,Lf:bulat(Lf),asumsi}}
 const Dc=D-2*cv,V=Math.max(...U.map(u=>u[1])),Vc=.17*Math.sqrt(fc)*D*.8*D/1e3,Vs=Math.max(0,V/.75-Vc),{n,db}=ok;let pakai=null;
 for(const s of SP){for(const e of[ds,...(ds<13?[13]:[])]){let sm=kD?Math.min(D/4,6*db,150):kC?Math.min(8*db,150):Math.min(16*db,300);const rs=kD?.5*Math.max(.12*fc/fy,.45*(Ag/luas(Dc)-1)*fc/fy):0;if(s>sm||s<40)continue;if(4*luas(e)/(Dc*s)<rs)continue;if(2*luas(e)*fy*.8*D/s/1e3<Vs)continue;pakai={ds:e,s};break}if(pakai)break}
 if(!pakai)gagal.push(['18.7.5.4','spiral atau sengkang kepala tiang tidak bisa cukup rapat, perbesar diameter']);
 const sb=SP.find(s=>s<=Math.min(12*db,D/2,300)),Lt=Math.min(g.L||1e9,Math.max(3,3*D/1e3,(g.L||0)*(kD?.5:1/3),3*Lf));
 return{gagal,asumsi,Lf:bulat(Lf),tipe:{n,d:db,kepala:pakai&&[pakai.ds,pakai.s],bawah:[ds,sb],panjang_kepala:bulat(3*D/1e3),panjang_pokok:g.L?bulat(Lt):null},rasio:bulat(ok.r,3),rho:bulat(ok.As/Ag*100)}};

/* pelat tangga lurus satu arah, ditumpu di kedua ujung. g: {datar,tinggi,lebar m,t mm,bordes m}; beban kPa */
const tangga=(g,bh,q)=>{const{fc}=bh,cv=bh.selimut.pelat,ln=g.datar+(g.bordes||0),mir=Math.atan2(g.tinggi,g.datar),tj=.175,wD=24*g.t/1e3/Math.cos(mir)+24*tj/2+q.sidl,wu=1.2*wD+1.6*q.L,M=wu*ln*ln/8,V=wu*ln/2,gagal=[],u=d=>d>=10?bh.fy:bh.fys;
 const hm=ln*1000/20*(.4+bh.fy/700);if(g.t<hm-.5)gagal.push(['7.3.1.1',`tebal ${g.t} mm kurang dari ${Math.ceil(hm)} mm untuk bentang ${bulat(ln)} m`]);
 const cari=(Mu,dd)=>[8,10,13,16].flatMap(d=>SP.filter(s=>s<=Math.min(3*g.t,450)&&s>=75).map(s=>[d,s])).sort((a,b)=>luas(a[0])/a[1]-luas(b[0])/b[1]).find(([d,s])=>luas(d)*1000/s>=Math.max(asPerlu(Mu,1000,dd-d/2,fc,u(d)),asMin(1000,g.t,u(d)))),d=g.t-cv-8,pk=cari(M,g.t-cv),bg=cari(0,g.t-cv),k=.75*.17*Math.sqrt(fc)*1000*d/1e3;if(!pk)gagal.push(['22.2','lentur butuh pelat tangga lebih tebal']);if(V>k)gagal.push(['22.5.5.1',`geser ${bulat(V,1)} kN/m > ${bulat(k,1)} kN/m`]);
 return{gagal,tipe:{t:g.t,pokok:pk||null,bagi:bg,atas:bg},Mu:bulat(M,2),bentang:bulat(ln)}};

/* ================= semua pondasi dan tangga ================= */
const bawah=(S,F,hasil)=>{const bh=S.bahan,el=S.pondasi_el||{},tanya=[],asumsi=new Set(),out={},P0=F.H.P,kasus=[0,1,2,3,4,5,6,7],reak=(i,k)=>{const r=[0,0,0,0,0,0],f=[...k.g,...(k.g.length<4?Array(4-k.g.length).fill(0):[])];kasus.forEach(c=>{const v=c<4?f[c]||0:(k.e||[])[c]||0;if(v){const x=F.R.reaksi(c,i);for(let q=0;q<6;q++)r[q]+=v*x[q]}});return r},per=new Map(),rinci=S.pondasi||{};
 for(const t of F.M.tumpuan){const k=t[5]??t[4];if(!per.has(k))per.set(k,{tipe:t[4],e:el[k]||{},id:[]});per.get(k).id.push(t[0])}
 const kol=n=>{const m=F.M.batang.find(m=>m.g==='kolom'&&(m.a===n||m.b===n));return m?{p:F.PN[m.s],h:hasil[m.s]}:null},grup=new Map();
 for(const[k,o]of per){const e=o.e;if(e.jenis==='batu kali')continue;const j=e.jenis||(rinci[o.tipe]||{}).jenis,u=e.ukuran,kg=[o.tipe,...(u||[])].join(':');if(!u||!j){tanya.push(`${o.tipe}: ${!j?'pondasinya pakai tiang atau telapak? Kalau tiang, modelkan tiangnya':'ukuran pondasinya berapa?'}`);continue}
  /* cap satu tiang: kolomnya dihubungkan batang kaku ke tiang (rangka_beton.py). Letak kolom dibaca di ujung batang itu, momennya sudah masuk ke sloof */
  const kk=F.M.batang.filter(m=>m.g==='kaku').flatMap(m=>o.id.includes(m.a)?[m.b]:o.id.includes(m.b)?[m.a]:[]),kaki=kk.length?[...kk,...o.id.filter(kol)]:o.id,rata=q=>n=>n.reduce((s,i)=>s+F.M.simpul[i][q],0)/n.length*1e3,c=kaki.map(kol).find(Boolean),cx=c?c.p.h*1e3:200,cy=c?c.p.b*1e3:200,x0=rata(0)(kaki),y0=rata(1)(kaki),xR=rata(0)(o.id),yR=rata(1)(o.id),g={bx:u[0]*10,by:u[1]*10,t:u[2]*10,cx,cy,dbk:c&&c.h&&c.h.tipe?c.h.tipe.d:0,ox:x0-e.pusat[0]*10,oy:y0-e.pusat[1]*10};
  /* N tekan +, momen dan geser dasar kolom, digabung kalau satu pondasi memikul lebih dari satu kolom */
  const R=q=>{const r=[0,0,0,0,0,0];for(const i of o.id){const x=reak(i,q),dx=F.M.simpul[i][0]-xR/1e3,dy=F.M.simpul[i][1]-yR/1e3;for(let a=0;a<6;a++)r[a]+=x[a];r[3]+=dy*x[2];r[4]-=dx*x[2]}return r};
  if(!grup.has(kg))grup.set(kg,{tipe:o.tipe,jenis:j,g,a:[]});grup.get(kg).a.push({k,e,g,R,kaku:kk.length>0})}
 for(const[kg,o]of grup){const n=o.a.length,r={jenis:o.jenis,jumlah:n,ukuran:[o.g.bx,o.g.by,o.g.t]};
  if(o.jenis===JENIS_TIANG){const cap=[],Tt=[],D=o.a[0].e.tiang_xy&&o.a[0].e.tiang_xy[0]?o.a[0].e.tiang_xy[0][2]*10:((rinci.tiang||{}).D||0);if(!D||o.a.some(a=>!(a.e.tiang_xy||[]).length&&(a.e.tiang||1)>1)){tanya.push(`${o.tipe}: ${D?'posisi tiangnya belum ada di model':'diameter tiangnya berapa?'}`);continue}
   let xy0=null,Ln=0,qc=Infinity;for(const a of o.a){const xs=(a.e.tiang_xy||[]).length?a.e.tiang_xy.map(p=>[p[0]*10-(a.e.pusat[0]*10+a.g.ox),p[1]*10-(a.e.pusat[1]*10+a.g.oy)]):[[-a.g.ox,-a.g.oy]],m=xs.length,mx=xs.reduce((s,p)=>s+p[0],0)/m,my=xs.reduce((s,p)=>s+p[1],0)/m,Sx=xs.reduce((s,p)=>s+(p[0]-mx)**2,0)/1e6,Sy=xs.reduce((s,p)=>s+(p[1]-my)**2,0)/1e6,tb=o.g.t/1e3,W=24*o.g.bx*o.g.by*o.g.t/1e9;Ln=Math.max(Ln,...(a.e.tiang_xy||[]).map(p=>p[3]/100));if(a.e.qc_atas>0)qc=Math.min(qc,a.e.qc_atas);
    const reaksi=[];for(const kb of F.kom){const x=a.R(kb),N=x[2]+W*kb.g[0],Mx=Math.abs(x[3])+Math.abs(x[1])*tb+(a.kaku?0:Math.abs(x[2]*my/1e3)),My=Math.abs(x[4])+Math.abs(x[0])*tb+(a.kaku?0:Math.abs(x[2]*mx/1e3)),V=hyp(x[0],x[1])/m,sx=Sx>.01,sy=Sy>.01,extra=hyp(sx?0:My,sy?0:Mx)/m;
     for(const[u,v]of[[1,1],[1,-1],[-1,1],[-1,-1]]){const p=xs.map(q=>N/m+(sx?u*My*(q[0]-mx)/1e3/Sx:0)+(sy?v*Mx*(q[1]-my)/1e3/Sy:0));reaksi.push(p);for(const z of p)Tt.push([z,V,extra])}}
    cap.push(pileCap({...a.g,D,xy:xs},reaksi,bh));xy0=xy0||xs}
   /* cap yang paling menuntut menentukan satu tipe */
   const g0=cap.flatMap(c=>c.gagal).filter((x,i,a)=>a.findIndex(y=>y[0]===x[0]&&y[1].split(/\d/)[0]===x[1].split(/\d/)[0])===i),berat=x=>x?luas(x[0])/x[1]:Infinity,ar=nm=>['bawah','atas'].reduce((q,s)=>({...q,[s]:cap.map(c=>c.tipe[nm][s]).sort((p,z)=>berat(z)-berat(p))[0]}),{});r.cap={gagal:g0,tipe:{x:ar('x'),y:ar('y')},d:cap[0].d,pons:Math.max(...cap.map(c=>c.pons))};
   r.tiang={D,jumlah:xy0.length,...tiang({D,L:Ln||null,kepala:xy0.length>1?'jepit':'bebas',qc:isFinite(qc)?qc:0},Tt,bh,F.gm.kds)};if(r.tiang.asumsi)asumsi.add(r.tiang.asumsi);if(xy0.length>1){const jr=Math.min(...xy0.flatMap((p,i)=>xy0.slice(i+1).map(q=>hyp(p[0]-q[0],p[1]-q[1]))));if(jr<2.5*D)r.cap.gagal.push(['jarak tiang',`jarak antar tiang ${bulat(jr,0)} mm kurang dari 2,5D (${2.5*D} mm)`])}
   r.lulus=!r.cap.gagal.length&&!r.tiang.gagal.length}
  else{const qa=(rinci[o.tipe]||{}).qa||rinci.qa;if(!qa){tanya.push(`${o.tipe}: daya dukung izin tanah di dasar telapak berapa kPa? Ada laporan sondir atau SPT?`);continue}
   const Ul=o.a.flatMap(a=>F.kom.map(k=>{const x=a.R(k),h=o.g.t/1e3;return[x[2],Math.abs(x[3])+Math.abs(x[1])*h+Math.abs(x[2]*a.g.oy)/1e3,Math.abs(x[4])+Math.abs(x[0])*h+Math.abs(x[2]*a.g.ox)/1e3]})),
    /* kombinasi layan SNI 1727 2.4: D+L, D+0,6W, D+0,7E, 0,6D+0,7E */
    lay=[{g:[1,1],e:null},...F.kom.filter(k=>k.e).flatMap(k=>[1,.6].map(d=>({g:[d,0],e:k.e.map(v=>.7*v)}))),...[[.6,0],[-.6,0],[0,.6],[0,-.6]].map(w=>({g:[1,0,...w],e:null}))],La=o.a.flatMap(a=>lay.map(k=>{const x=a.R(k),h=o.g.t/1e3;return[x[2],Math.abs(x[3])+Math.abs(x[1])*h+Math.abs(x[2]*a.g.oy)/1e3,Math.abs(x[4])+Math.abs(x[0])*h+Math.abs(x[2]*a.g.ox)/1e3]}));r.telapak=telapak(o.g,La,Ul,qa,bh);r.lulus=!r.telapak.gagal.length}
  out[kg]=r}
 const tg={};for(const t of S.tangga||[]){const a=(S.tangga_desain||{})[t.tipe]||{},g={datar:a.datar??t.datar,tinggi:a.tinggi??t.tinggi,lebar:a.lebar??t.lebar,t:a.t??t.t,bordes:a.bordes??0};if(!(g.datar>0&&g.tinggi>0&&g.t>0)){tanya.push(`${t.k||t.tipe}: panjang datar, tinggi, dan tebal pelat tiap lari tangga berapa? Bentuknya tidak bisa dibaca dari model.`);continue}const r=tangga(g,bh,{L:P0.Ltangga,sidl:P0.sidl});tg[t.k||t.tipe]={lulus:!r.gagal.length,...r}}
 return{lulus:!tanya.length&&[...Object.values(out),...Object.values(tg)].every(x=>x.lulus),pondasi:out,tangga:tg,tanya:[...new Set(tanya)],asumsi:[...asumsi]}};
module.exports={bawah,pileCap,telapak,tiang,tangga,bulatPM,asPerlu,asMin,vc2,ikut,jepit,tekanan,tulis};
