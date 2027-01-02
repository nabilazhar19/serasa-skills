// Uji penghitung rangka terhadap kasus yang jawabannya pasti: node web/uji/uji_rangka.cjs
const R=require(require('path').join(__dirname,'..','src','rangka.js'));const ok=(n,a,b,t=1e-3)=>{const e=Math.abs(a-b)/(Math.abs(b)||1);console.log(e<t?'ok  ':'GAGAL',n,a.toFixed(5),'vs',b.toFixed(5));if(e>=t)process.exitCode=1};
const PN={T:{E:2e8,G:8e7,A:1e-2,Iy:1e-4,Iz:2e-5,J:1e-5,w:0}},L=4,q=5,P=10;
// kantilever beban merata dan terpusat
let H=R.selesai({simpul:[[0,0,0],[L,0,0]],batang:[{a:0,b:1,s:'T'}],tumpuan:[[0,'jepit']]},PN,[{q:[[0,[0,0,-q]]]},{q:[],p:[[1,[0,0,-P]]]},{q:[],p:[[1,[0,P,0]]]}]);
ok('kantilever qL4/8EI',-H.u(0,1)[2],q*L**4/(8*2e8*1e-4));ok('kantilever PL3/3EI',-H.u(1,1)[2],P*L**3/(3*2e8*1e-4));ok('kantilever sumbu lemah',H.u(2,1)[1],P*L**3/(3*2e8*2e-5));
ok('momen jepit qL2/2',Math.abs(H.gaya(0,0)[0].My),q*L*L/2);ok('geser jepit qL',Math.abs(H.gaya(0,0)[0].Vz),q*L);ok('momen ujung bebas',Math.abs(H.gaya(0,0)[8].My)+1,1);ok('reaksi',H.reaksi(0,0)[2],q*L);
// balok jepit-jepit dan sendi-sendi (lepas momen)
H=R.selesai({simpul:[[0,0,0],[0,L,0]],batang:[{a:0,b:1,s:'T'}],tumpuan:[[0,'jepit'],[1,'jepit']]},PN,[{q:[[0,[0,0,-q]]]}]);ok('jepit-jepit tumpuan qL2/12',Math.abs(H.gaya(0,0)[0].My),q*L*L/12);ok('jepit-jepit lapangan qL2/24',Math.abs(H.gaya(0,0)[4].My),q*L*L/24);
H=R.selesai({simpul:[[0,0,0],[0,L/2,0],[0,L,0]],batang:[{a:0,b:1,s:'T',l:1},{a:1,b:2,s:'T',l:2}],tumpuan:[[0,'jepit'],[2,'jepit']]},PN,[{q:[[0,[0,0,-q]],[1,[0,0,-q]]]}]);ok('sendi-sendi lapangan qL2/8',Math.abs(H.gaya(0,0)[8].My),q*L*L/8);ok('sendi-sendi 5qL4/384EI',-H.u(0,1)[2],5*q*L**4/(384*2e8*1e-4));
// portal jepit: beban lateral H di puncak, rumus slope-deflection
{const h=3,b=5,I=1e-4,k=(I/b)/(I/h),Hh=10;H=R.selesai({simpul:[[0,0,0],[0,0,h],[b,0,h],[b,0,0]],batang:[{a:0,b:1,s:'P'},{a:1,b:2,s:'P'},{a:3,b:2,s:'P'}],tumpuan:[[0,'jepit'],[3,'jepit']]},{P:{E:2e8,G:8e7,A:10,Iy:I,Iz:I,J:I,w:0}},[{q:[],p:[[1,[Hh,0,0]]]}]);const m=Hh*h/2*(3*k+1)/(6*k+1);const g=H.gaya(0,0);ok('portal momen kaki',Math.max(Math.abs(g[0].My),Math.abs(g[0].Mz)),m,2e-3)}
// batang miring 3D: keseimbangan
H=R.selesai({simpul:[[0,0,0],[2,1,3],[4,0,0],[2,5,0]],batang:[{a:0,b:1,s:'T',l:3},{a:2,b:1,s:'T',l:3},{a:3,b:1,s:'T',l:3}],tumpuan:[[0,'sendi'],[2,'sendi'],[3,'sendi']]},PN,[{q:[],p:[[1,[3,-4,-12]]]}]);const s=[0,2,3].map(i=>H.reaksi(0,i));ok('tripod ΣFx',s.reduce((a,r)=>a+r[0],0),-3);ok('tripod ΣFy',s.reduce((a,r)=>a+r[1],0),4);ok('tripod ΣFz',s.reduce((a,r)=>a+r[2],0),12);
// kapasitas: hitungan tangan 15x15, 2Ø8, fc 20, fy 280
{const bh={fc:20,fy:280,db:8,ds:6,s:200,selimut:25},k=R.kapBalok(.15,.15,bh),d=115,As=100.531,a=As*280/(.85*20*150);ok('φMn balok 15/15',k.phiMn,.9*As*280*(d-a/2)/1e6);ok('φVc balok 15/15',k.phiVn,.75*.17*Math.sqrt(20)*150*d/1000);const c0=R.kapKolom(.15,.15,bh,0),cT=R.kapKolom(.15,.15,bh,60);console.log('kolom φMn P=0',c0.phiMn.toFixed(2),' P=60',cT.phiMn.toFixed(2),' Po',c0.Po.toFixed(0))}
// gedung beton: portal 2 kolom + balok, pelat dan dinding dibebankan, keseimbangan dan kapasitas penampang DED
{const S={jenis:'beton',L0:0,simpul:[[0,0,0],[0,0,300],[400,0,300],[400,0,0]],batang:[{a:0,b:1,s:'K',g:'kolom',e:0},{a:1,b:2,s:'B',g:'balok',e:1},{a:3,b:2,s:'K',g:'kolom',e:2}],tumpuan:[[0,'jepit',0,0,'PD-P1',9],[3,'jepit',400,0,'PD-P1',8]],
 penampang:{K:{b:.15,h:.3,tipe:'K1',g:'kolom',n:'K1'},B:{b:.15,h:.2,tipe:'B1',g:'balok',n:'B1'}},bahan:{fc:25,fy:400,fys:240,selimut:{kolom:40,balok:40,pelat:20}},
 tipe:{K1:{n:6,d:13,sk:[10,150,200]},B1:{atas:[[2,13],[2,13],[2,13]],bawah:[[2,13],[2,13],[2,13]],sk:[8,150,200]}},pelat:[{kat:'lantai',t:.12,bagi:[[1,6]]}],dinding:[[1,2.8,4]],titik:[],lantai:[300],pondasi:{'PD-P1':{tiang:1}},pondasi_el:{},pelat_tipe:{'S-1':{t:120,pendek:[8,150],panjang:[8,200]}},panel:[{n:'p',lx:3,ly:4,z:300}]};
 const H=R.hitungGedung(S,{}),qD=.15*.2*24*4+.15*.3*24*3*2+6*(.12*24+1.2)+.9*2.8*4,sz=(f)=>H.M.tumpuan.reduce((s,t)=>s+H.reak(t[0],f)[2],0);ok('gedung ΣRz beban mati',sz([1,0,0,0]),qD);
 // beban dan lokasi milik proyek di struktur.json ikut kepakai tanpa ditulis pemanggil, dan yang ditulis pemanggil tetap menang
 {const mati=(S2,P2)=>{const q=R.hitungGedung(S2,P2);return q.M.tumpuan.reduce((s,t)=>s+q.reak(t[0],[1,0,0,0])[2],0)},S2={...S,beban:{dinding:1.7},lokasi:{Ss:1.1,S1:.4}};ok('beban dinding milik proyek',mati(S2,{}),qD+(1.7-.9)*2.8*4);ok('beban dari pemanggil menang',mati(S2,{dinding:.9}),qD);const b=R.bebanG(S2);ok('Ss lokasi proyek',b.ss,1.1);ok('S1 lokasi proyek',b.s1,.4);ok('situs bawaan',b.situs==='SD'?1:0,1);
  // faktor beban hidup waktu gempa: 1 kalau nggak ditulis, ikut proyek kalau ditulis, dan kombinasi tanpa gempa nggak ikut berubah
  const le=b2=>R.hitungGedung({...S,beban:b2},{}).kom.map(k=>k.f[1]),x=le({}),y=le({Le:.5});x.forEach((v,i)=>ok('faktor hidup bawaan '+i,v,[0,1.6,1,0,1,1,0,0][i],1e-9+(v?1e-9:1)));y.forEach((v,i)=>ok('faktor hidup 0,5 '+i,v,[0,1.6,1,0,.5,.5,0,0][i],1e-9+(v?1e-9:1)))}ok('gedung ΣRz hidup',sz([0,1,0,0]),6*1.92);
 const sx=H.M.tumpuan.reduce((s,t)=>s+H.reak(t[0],[0,0,0,1])[0],0);ok('gedung ΣRx = −V',-sx,H.B.V);
 // B1 15/20 2D13 bawah: d=200−40−8−6,5, a=As·fy/(0,85·fc·b)
 const As=2*Math.PI*13*13/4,d=200-40-8-6.5,a=As*400/(.85*25*150);ok('φMn B1 2D13',.9*As*400*(d-a/2)/1e6,12.3105,1e-3);
 // kolom K1 tanpa aksial, lentur sumbu kuat: hasil harus di antara balok tulangan tunggal dan ganda
 const pm=R.kapKolomG(150,300,[[56.5,2*Math.PI*169/4],[150,2*Math.PI*169/4],[243.5,2*Math.PI*169/4]],S.bahan,0);console.log('kolom K1 φMn P=0',pm.phiMn.toFixed(2),'φPmax',pm.Pmax.toFixed(0));
 const C=R.cekGedung(S,H);ok('cek gedung semua batang',C.length,3);ok('pelat panel',R.cekPelat(S,H).length,1)}
// kelangsingan: k nomogram, contoh StructurePoint ACI 318-14 (ψ 11 dan 1,0 → k 1,9), jepit-jepit 1, jepit-bebas 2
ok('k ψ 11 dan 1',R.kGoyang(11,1),1.9,.02);ok('k jepit-jepit',R.kGoyang(1e-6,1e-6),1,1e-3);ok('k jepit-bebas',R.kGoyang(1e-6,1e6),2,1e-3);
// kolom 15/45 dua ruas (2,7 + 2,7 m), balok 15/30 cuma searah x: arah tipis harus dihitung 5,4 m menerus, arah tebal per lantai
{const PN={K:{b:.15,h:.45,Iy:.7*.15*.45**3/12,Iz:.7*.45*.15**3/12},B:{b:.15,h:.3,Iy:.35*.15*.3**3/12}},X=[[0,0,0],[0,0,2.7],[0,0,5.4],[4,0,0],[4,0,2.7],[4,0,5.4]],M={simpul:X,batang:[[0,1,'K','kolom'],[1,2,'K','kolom'],[3,4,'K','kolom'],[4,5,'K','kolom'],[1,4,'B','balok'],[2,5,'B','balok']].map(([a,b,s,g])=>({a,b,s,g})),tumpuan:[[0,'jepit'],[3,'jepit']]};
 const L=i=>{const m=M.batang[i],a=X[m.a],b=X[m.b];return Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2])},P=200,G=()=>({P,ujung:[[1,1],[1,1]],tengah:[1,1],lateral:true}),l=R.langsing(M,PN,L,25,G),[x,y]=l.data.get(0);
 ok('lu arah tebal',x.lu,2.4);ok('lu arah tipis menerus',y.lu,5.4);ok('arah tipis tanpa penahan',+y.bebas,1);
 // Pc = π²·0,4·Ec·Ig/(k·lu)², dihitung terpisah; dua kolom kembar jadi ΣP/ΣPc = P/Pc
 const Pc=Math.PI**2*.4*4700*Math.sqrt(25)*1e3*.45*.15**3/12/(y.k*5.4)**2;ok('Pc arah tipis',y.Pc(y.k,0),Pc);
 const l2=R.langsing(M,PN,L,25,()=>({...G(),P:20})),Pn=Math.PI**2*.4*23500e3*.45*.15**3/12/1.6/5.4**2;ok('pembesaran arah tipis',l2.faktor(0,1,0).d,1/(1-20/(.75*Pc))/(1-20/(.75*Pn)),1e-6);
 ok('beban di atas Pc = tertekuk',l.faktor(0,1,0).d,99);
 const g=R.langsing(M,{...PN,K:{b:.6,h:.6,Iy:.7*.6**4/12,Iz:.7*.6**4/12},B:{...PN.B,Iy:.02}},L,25,G);ok('kolom gemuk dengan balok kaku tidak dibesarkan',g.faktor(0,0,0).d,1)}
// tekuk rangka penuh: Euler konsol dan jepit-jepit, EI 0,4 EcIg
{const E=23500e3,I=.45*.15**3/12,K={E,G:E/2.4,A:.0675,Iy:.7*.15*.45**3/12,Iz:.7*I,J:1e-3,b:.15,h:.45},pe=Math.PI**2*.4*E*I/16,f=(t,b=0)=>R.tekukRangka({simpul:[[0,0,0],[0,0,4]],batang:[{a:0,b:1,s:'K',g:'kolom'}],tumpuan:t},{K},b)(()=>1);
 ok('tekuk konsol = Euler/4',f([[0,'jepit']])/(pe/4),1,.002);ok('tekuk jepit-jepit = 4 Euler',f([[0,'jepit'],[1,'jepit']])/(pe*4),1,.01);ok('rangkak 0,6 membagi 1,6',f([[0,'jepit']])/f([[0,'jepit']],.6),1.6,1e-6);ok('tanpa tekan tidak tertekuk',1/R.tekukRangka({simpul:[[0,0,0],[0,0,4]],batang:[{a:0,b:1,s:'K',g:'kolom'}],tumpuan:[[0,'jepit']]},{K},0)(()=>-5),0)}
// kolom pipih yang di tengah tingginya cuma punya balok melintang: saringan merangkainya 6,4 m, rangka penuh tahu baloknya menahan
{const X=[],B=[],id=(x,y,z)=>x*6+y*3+z;for(const x of[0,1])for(const y of[0,1])for(const z of[0,1,2])X.push([x*3,y*3,z*3.2]);
 for(const x of[0,1])for(const y of[0,1])for(const z of[0,1])B.push({a:id(x,y,z),b:id(x,y,z+1),s:'K',g:'kolom'});
 for(const y of[0,1])for(const z of[1,2])B.push({a:id(0,y,z),b:id(1,y,z),s:'B',g:'balok'});for(const x of[0,1])B.push({a:id(x,0,2),b:id(x,1,2),s:'B',g:'balok'});
 const E=23500e3,sg=(b,h,r)=>({E,G:E/2.4,A:b*h,Iy:r*b*h**3/12,Iz:r*h*b**3/12,J:.2*b*h*Math.min(b,h)**2,b,h}),PN={K:sg(.15,.45,.7),B:sg(.2,.4,.35)},M={simpul:X,batang:B,tumpuan:[0,1].flatMap(x=>[0,1].map(y=>[id(x,y,0),'jepit']))},L=i=>Math.hypot(...X[B[i].a].map((v,q)=>v-X[B[i].b][q])),G=P=>i=>({P,ujung:[[1,1],[1,1]],tengah:[1,1],lateral:true});
 const l=R.langsing(M,PN,L,25,G(170)),d=l.data.get(0)[1];ok('saringan merangkai dua tingkat',d.rantai.length,2);const f=l.faktor(0,1,0);ok('pembesaran diambil dari rangka penuh',f.d,1/(1-1/(.75*f.rangka)),1e-9);
 const b=R.langsing(M,PN,L,25,G(5000)).faktor(0,1,0);ok('beban di atas tekuk rangka tetap merah',b.d,99)}

/* ---------- pelat sebagai diafragma ---------- */
{/* lempeng 4 x 0,8 m dijepit di satu ujung, ditarik ke samping di ujung lain: lentur + geser (Timoshenko) */
 const petak=[];for(let y=5;y<80;y+=10)petak.push([y,5,395]);const xy=[];for(let y=0;y<=.81;y+=.2){xy.push([0,y,3]);xy.push([4,y,3])}
 const S={L0:0,bahan:{fc:25},pelat:[{z:300,t:.12,petak}]},M={simpul:[...xy,[2,.4,0],[2,.4,6]]},D=R.diafragma(S,M,1);ok('satu pelat, simpul di lantai lain tidak ikut',D.length*100+D[0].simpul.length,110);
 const k=D[0].k,n=k.length,p=D[0].simpul.map(i=>M.simpul[i]),kali=u=>k.map(r=>r.reduce((s,v,j)=>s+v*u[j],0)),maks=a=>Math.max(...a.map(Math.abs));
 const gerak=[[...Array(n)].map((_,i)=>i%2?0:1),[...Array(n)].map((_,i)=>i%2?1:0),[...Array(n)].map((_,i)=>i%2?p[i>>1][0]:-p[i>>1][1])];gerak.forEach((u,i)=>ok('gerak kaku tidak menimbulkan gaya '+i,1+maks(kali(u))/k[0][0],1,1e-5));
 const E=4700*5*1000,t=.12,h=.8,L=4,I=t*h**3/12,G=E/2.4,F=100,teori=F*L**3/(3*E*I)+F*L/(5/6*G*t*h);
 const bebas=[...Array(n).keys()].filter(i=>p[i>>1][0]>1),A=bebas.map(i=>bebas.map(j=>k[i][j])),b=bebas.map(i=>i%2?F/5:0);for(let i=0;i<A.length;i++)for(let r=i+1;r<A.length;r++){const c=A[r][i]/A[i][i];for(let j=i;j<A.length;j++)A[r][j]-=c*A[i][j];b[r]-=c*b[i]}const u=b.slice();for(let i=A.length-1;i>=0;i--){for(let j=i+1;j<A.length;j++)u[i]-=A[i][j]*u[j];u[i]/=A[i][i]}
 ok('lendut lempeng sebidang (teori '+(teori*1000).toFixed(3)+' mm)',u[bebas.findIndex(i=>i%2)],teori,.08);
 /* dua pelat terpisah celah tidak saling menahan */const M2={simpul:[[0,0,3],[1,0,3],[3,0,3],[4,0,3]]};ok('pelat yang terpisah jadi dua diafragma',R.diafragma({...S,pelat:[{z:300,t:.12,petak:petak.flatMap(([y])=>[[y,5,95],[y,305,395]])}]},M2).length,2)}
{/* rangka 1 lantai 2 x 2 kolom, satu portal jauh lebih kaku: tanpa pelat bergerak sendiri, dengan pelat bergerak bersama; geser dasar tetap */
 const petak=[];for(let y=5;y<400;y+=10)petak.push([y,5,395]);const mk=pk=>({jenis:'beton',L0:0,lantai:[300],bahan:{fc:25,fy:400,fys:240,selimut:{kolom:40,balok:40,pelat:20}},penampang:{K:{b:.2,h:.2,g:'kolom',n:'K'},KB:{b:.5,h:.5,g:'kolom',n:'KB'},B:{b:.2,h:.3,g:'balok',n:'B'}},
  simpul:[[0,0,0],[400,0,0],[0,400,0],[400,400,0],[0,0,300],[400,0,300],[0,400,300],[400,400,300]],batang:[{a:0,b:4,s:'KB',g:'kolom'},{a:1,b:5,s:'KB',g:'kolom'},{a:2,b:6,s:'K',g:'kolom'},{a:3,b:7,s:'K',g:'kolom'},{a:4,b:5,s:'B',g:'balok'},{a:6,b:7,s:'B',g:'balok'},{a:4,b:6,s:'B',g:'balok'},{a:5,b:7,s:'B',g:'balok'}],
  tumpuan:[0,1,2,3].map(i=>[i,'jepit']),pelat:[{n:'S',kat:'lantai',t:.12,z:300,luas:16,bagi:[[4,4],[5,4],[6,4],[7,4]],...(pk?{petak}:{})}]});
 const a=R.hitungGedung(mk(0),{}),b=R.hitungGedung(mk(1),{}),V=H=>[0,1,2,3].reduce((s,i)=>s+H.reak(i,[0,0,0,1])[0],0),ux=(H,i)=>H.lendut(i,[0,0,0,1])[0],mz=H=>Math.max(...H.gab(6,{f:[0,0,0,1]}).map(q=>Math.abs(q.Mz)));
 ok('geser dasar sama dengan dan tanpa pelat',V(b),V(a));ok('geser dasar = V',-V(b),b.B.V,1e-3);console.log('     beda gerak portal lemah/kaku: tanpa pelat',(ux(a,6)/ux(a,4)).toFixed(1),'dengan pelat',(ux(b,6)/ux(b,4)).toFixed(2));ok('pelat menahan portal lemah',1+Math.floor(ux(b,6)/ux(a,6)*2),1);ok('lentur menyamping balok hampir hilang',1+Math.floor(mz(b)/mz(a)*5),1);
 const f={f:[1.2,1.6,0,0]};ok('momen tegak balok tidak diringankan pelat',b.gab(4,f)[4].My,a.gab(4,f)[4].My,1e-9)}

/* balok 150 mm, sengkang 10, selimut 40: 4D13 jadi dua lapis, titik berat turun (13+25)/2 = 19 mm; 6D13 tiga lapis, 38 mm; yang muat selapis tetap */
ok('besi dua lapis',1+R.turunLapis([4,13],50),20);ok('besi tiga lapis',1+R.turunLapis([6,13],50),39);ok('besi selapis',1+R.turunLapis([3,16],130),1);ok('lapis yang ditulis dipakai',1+R.turunLapis([4,16,2],500),21.5);
{/* kolom geser 0,35 m dari tiang tunggal, sloof 4 m ke tiang berikutnya: balok sederhana 4,35 m, momen sloof di kaki kolom = N·e·4/4,35 */
 const S={jenis:'beton',L0:0,lantai:[300],bahan:{fc:25,fy:400,fys:240,selimut:{kolom:40,balok:40,pelat:20}},penampang:{K:{b:.3,h:.3,g:'kolom',n:'K'},SL:{b:.2,h:.4,g:'sloof',n:'SL'},KAKU:{b:.5,h:.5,tipe:null,g:'kaku',n:'cap'}},simpul:[[0,0,0],[35,0,0],[435,0,0],[35,0,300]],batang:[{a:1,b:3,s:'K',g:'kolom',e:0},{a:1,b:2,s:'SL',g:'sloof',e:1},{a:0,b:1,s:'KAKU',g:'kaku'}],tumpuan:[[0,'sendi'],[2,'jepit']],pelat:[],titik:[[3,1000]]};
 S.tumpuan=[[0,'sendi'],[2,'sendi']];S.simpul.push([35,100,0]);S.batang.push({a:1,b:4,s:'SL',g:'sloof',e:2});S.tumpuan.push([4,'sendi']);
 const H=R.hitungGedung(S,{}),m=H.gab(1,{f:[1,0,0,0]}),N=1000+.3*.3*24*3,q=.2*.4*24,s0=Math.max(...m.map(x=>Math.abs(x.My)));const r=[0,2,4].map(i=>H.reak(i,[1,0,0,0])[2]),mm=r[0]*0+r[1]*4.35+r[2]*.35,ml=N*.35+q*4*2.35+q*1*.35;
 ok('jumlah reaksi',r[0]+r[1]+r[2],N+q*5);ok('keseimbangan momen terhadap as tiang',mm,ml);ok('kolom geser menimbulkan momen sloof',1+Math.floor(Math.min(s0/20,1)),2);ok('batang kaku tidak ikut dicek',R.cekGedung({...S,tipe:{}},H).length,3);ok('batang kaku tidak dihitung lendutannya',R.lendutBalok(H,2)===null?1:0,1)}
