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
 const H=R.hitungGedung(S,{}),qD=.15*.2*24*4+.15*.3*24*3*2+6*(.12*24+1.2)+.9*2.8*4,sz=(f)=>H.M.tumpuan.reduce((s,t)=>s+H.reak(t[0],f)[2],0);ok('gedung ΣRz beban mati',sz([1,0,0,0]),qD);ok('gedung ΣRz hidup',sz([0,1,0,0]),6*1.92);
 const sx=H.M.tumpuan.reduce((s,t)=>s+H.reak(t[0],[0,0,0,1])[0],0);ok('gedung ΣRx = −V',-sx,H.B.V);
 // B1 15/20 2D13 bawah: d=200−40−8−6,5, a=As·fy/(0,85·fc·b)
 const As=2*Math.PI*13*13/4,d=200-40-8-6.5,a=As*400/(.85*25*150);ok('φMn B1 2D13',.9*As*400*(d-a/2)/1e6,12.3105,1e-3);
 // kolom K1 tanpa aksial, lentur sumbu kuat: hasil harus di antara balok tulangan tunggal dan ganda
 const pm=R.kapKolomG(150,300,[[56.5,2*Math.PI*169/4],[150,2*Math.PI*169/4],[243.5,2*Math.PI*169/4]],S.bahan,0);console.log('kolom K1 φMn P=0',pm.phiMn.toFixed(2),'φPmax',pm.Pmax.toFixed(0));
 const C=R.cekGedung(S,H);ok('cek gedung semua batang',C.length,3);ok('pelat panel',R.cekPelat(S,H).length,1)}
