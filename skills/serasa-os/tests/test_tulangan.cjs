// Uji tulangan.cjs: hitungan tangan dan gedung contoh. node skills/serasa-os/tests/test_tulangan.cjs
const T=require('../scripts/tulangan.cjs'),R=T.Rangka;let gagal=0;
const ok=(n,b,x='')=>{console.log(b?'ok   ':'GAGAL',n,x);if(!b){gagal++;process.exitCode=1}},dekat=(n,a,b,t=2e-3)=>ok(n,Math.abs(a-b)<=t*Math.abs(b),`${a.toFixed(3)} vs ${b.toFixed(3)}`);
const D=d=>Math.PI*d*d/4;
/* balok 200x400, 3D16, fc 25, fy 400, d 340: As 603,19; a 56,77; Mn 75,19; φMn 67,67 (hitungan tangan) */
{const m=T.lentur(200,340,3*D(16),25,400);dekat('φMn balok 3D16',m.phiMn,67.67);dekat('regangan tarik',m.et,.003*(340-56.77/.85)/(56.77/.85));}
/* kolom 300x300 8D16 tekan murni: 0,65·0,8·(0,85·25·(90000−1608,5)+1608,5·400) = 1311,3 kN; tarik murni 0,9·As·fy = 579,1 kN */
{const l=T.lapis(8,16,300,300,40,10,true),k=T.interaksi(300,300,l,25,400);dekat('φPn maks kolom',k.Pmax,1311.3);dekat('φPn tarik kolom',-k.Pt,579.1);const g=R.kapKolomG(300,300,l,{fc:25,fy:400},300);dekat('interaksi sama dengan mesin tab Struktur',k.M(300),g.phiMn,1e-2)}
/* dua lapis: titik berat turun (16+25)/2 = 20,5 mm */
dekat('d dua lapis',T.dBalok(400,40,10,16,2),400-40-10-8-20.5);dekat('jarak bersih 3D16 di 200',T.jarakBersih(200,40,10,16,3),26);
/* kait D16 fc 25 fy 400: biasa 0,24·400·16/5 = 307,2; khusus 400·16/(5,4·5) = 237,0 */
dekat('kait biasa',T.kait(16,25,400,false),307.2);dekat('kait khusus',T.kait(16,25,400,true),237.04);
ok('sistem per KDS',['A','B','C','D'].map(T.sistemUntuk).join()==='biasa,biasa,menengah,khusus');

/* gedung contoh: 2 lantai, 2x2 bentang */
const gedung=o=>{const{bx=4,by=4,kb=.35,kh=.35,bb=.25,bh=.4,h=3.2,ss=.75,s1=.35,t=.13}=o||{},S={jenis:'beton',L0:0,simpul:[],batang:[],tumpuan:[],penampang:{'K1':{b:kb,h:kh,g:'kolom',n:'K1',tipe:null},'B1':{b:bb,h:bh,g:'balok',n:'B1',tipe:null}},tipe:{},pelat_tipe:{'S-1':{t:t*1000}},bahan:{fc:25,fy:400,fys:240,selimut:{kolom:40,balok:40,pelat:20}},lokasi:{Ss:ss,S1:s1,situs:'SD'},pelat:[],panel:[],dinding:[],titik:[],lantai:[h*100,h*200],pondasi:{'PD-1':{tiang:2}},pondasi_el:{}};
 const id=(i,j,k)=>k*9+j*3+i;let e=0;for(let k=0;k<3;k++)for(let j=0;j<3;j++)for(let i=0;i<3;i++)S.simpul.push([i*bx*100,j*by*100,k*h*100]);for(let q=0;q<9;q++)S.tumpuan.push([q,'jepit',S.simpul[q][0],S.simpul[q][1],'PD-1',900+q]);
 for(let k=0;k<2;k++)for(let q=0;q<9;q++)S.batang.push({a:k*9+q,b:k*9+9+q,s:'K1',g:'kolom',e:e++});
 for(let k=1;k<3;k++){const bg=[];for(let j=0;j<3;j++)for(let i=0;i<2;i++){bg.push([S.batang.length,bx*by/4*(j===1?2:1)]);S.batang.push({a:id(i,j,k),b:id(i+1,j,k),s:'B1',g:'balok',e:e++})}for(let i=0;i<3;i++)for(let j=0;j<2;j++){bg.push([S.batang.length,bx*by/4*(i===1?2:1)]);S.batang.push({a:id(i,j,k),b:id(i,j+1,k),s:'B1',g:'balok',e:e++})}
  S.pelat.push({kat:k===2?'dak':'lantai',t,bagi:bg});for(let q=0;q<4;q++)S.panel.push({n:`L${k} #${q+1}`,lx:Math.min(bx,by),ly:Math.max(bx,by),z:k*h*100})}
 return S};
const cetak=r=>{for(const[k,h]of Object.entries(r.elemen))console.log('      ',k,T.tul(h),JSON.stringify(h.rasio),JSON.stringify(h.gagal),h.usul||'');console.log('       pelat',JSON.stringify(r.pelat),'umum',JSON.stringify(r.umum))};
{const S=gedung(),r=T.rancang(S);cetak(r);ok('gedung KDS D memakai rangka khusus',r.gempa.kds==='D'&&r.sistem==='khusus');ok('gedung lulus',r.lulus);
 ok('cek ulang mesin tab Struktur ≤ 100%',r.cek_ulang>0&&r.cek_ulang<=1.001,r.cek_ulang);ok('masukan tidak diubah',Object.keys(S.tipe).length===0&&S.penampang.K1.tipe===null);
 const b=r.elemen.B1.tipe,k=r.elemen.K1.tipe,As=a=>a[0]*D(a[1]);ok('momen positif tumpuan ≥ ½ negatif (18.6.3.2)',r.elemen.B1.Mn===undefined&&As(b.bawah[0])>=.49*As(b.atas[0]));ok('sengkang tumpuan balok ≤ d/4 dan 150',b.sk[1]<=Math.min(150,350/4));ok('rasio kolom 1–6%',r.elemen.K1.rho>=1&&r.elemen.K1.rho<=6);ok('sengkang kolom ≤ sisi/4',k.sk[1]<=350/4)}
/* batas kapasitas: kolom 90% bawaan, bisa diubah per kelompok, tipe, atau penampang */
{const S=gedung();ok('batas bawaan',T.batasUntuk(S,'K1','kolom')===.9&&T.batasUntuk(S,'B1','balok')===1);S.batas={kolom:.8,'SL-1':.9};ok('batas per proyek dan per tipe',T.batasUntuk(S,'K1','kolom')===.8&&T.batasUntuk(S,'SL-1:15x40','sloof')===.9&&T.batasUntuk(S,'SL-2:15x40','sloof')===1);
 for(const b of[1,.75]){const S=gedung();S.batas={kolom:b,balok:b};const r=T.rancang(S),e=r.elemen;ok(`pemakaian tidak lewat batas ${b}`,r.lulus&&Object.values(e.K1.rasio).every(v=>v<=b+.001)&&Object.values(e.B1.rasio).every(v=>v<=b+.001)&&r.cek_ulang<=b*1.001,JSON.stringify([e.K1.rasio,e.B1.rasio,r.cek_ulang]))}}
/* pelat ikut dihitung kalau bentuknya ada */
{const S=gedung();ok('tanpa bentuk pelat disebut belum dihitung',T.rancang(S).belum_dihitung[0].startsWith('diafragma'));S.pelat.forEach((p,k)=>{p.z=(k+1)*320;p.petak=[];for(let y=5;y<800;y+=10)p.petak.push([y,5,795])});const r=T.rancang(S);ok('pelat jadi diafragma per lantai',r.diafragma.length===2&&r.diafragma.every(d=>d.cukup&&d.geser>0)&&!r.belum_dihitung.some(b=>b.startsWith('diafragma')),JSON.stringify(r.diafragma.map(d=>[d.z,d.luas,d.geser,d.kapasitas])))}
/* beban makin berat tidak boleh menghasilkan tulangan makin sedikit */
{const As=o=>{const b=T.rancang(gedung(o)).elemen.B1.tipe;return b?b.atas[0][0]*D(b.atas[0][1]):Infinity};ok('bentang lebih panjang, tulangan tidak berkurang',As({bx:5,by:5})>=As({bx:3.5,by:3.5}))}
/* kolom 150 mm di KDS D: harus gagal dan disebut, bukan disembunyikan */
{const r=T.rancang(gedung({kb:.15,kh:.3}));ok('kolom 150 mm ditolak di KDS D',!r.lulus&&r.elemen.K1.gagal.some(g=>g[0]==='18.7.2.1'),JSON.stringify(r.elemen.K1.gagal));ok('ukuran usulan minimal 300 mm',r.elemen.K1.usul&&Math.min(...r.elemen.K1.usul)>=300,r.elemen.K1.usul)}
/* kolom tinggi dan tipis: gagal karena langsing disebut dengan arah dan tingginya */
{const r=T.rancang(gedung({kb:.15,kh:.45,h:5.4}));ok('kolom 15/45 tinggi 5,4 m disebut terlalu langsing',r.elemen.K1.gagal.some(g=>g[0]==='6.2.6'),JSON.stringify(r.elemen.K1.gagal));ok('kolom normal tidak kena',!T.rancang(gedung()).elemen.K1.gagal.some(g=>g[0]==='6.2.6'))}
/* gempa rendah: sistem biasa, bukan dipaksa khusus */
{const r=T.rancang(gedung({ss:.1,s1:.04}));ok('KDS A/B memakai rangka biasa',r.sistem==='biasa'&&'AB'.includes(r.gempa.kds),r.gempa.kds)}
/* pelat tipis dan tiang lemah */
{ok('pelat 80 mm bentang 5 m ditolak',T.rancang(gedung({bx:5,by:5,t:.08})).pelat.gagal.length>0);const S=gedung();for(let q=0;q<9;q++)S.pondasi_el[900+q]={tiang:1,kap:50,berat:0};ok('tiang kurang kuat disebut',T.rancang(S).umum.some(u=>u[0]==='pondasi'))}
/* data kurang: bertanya, tidak menebak */
{const S=gedung();delete S.lokasi.situs;delete S.bahan.fys;const r=T.rancang(S);ok('data kurang jadi pertanyaan',r.kurang&&r.kurang.length===2,JSON.stringify(r.kurang))}
/* ---------- pondasi dan tangga ---------- */
{const B=T.Bawah,bh={fc:25,fy:400,fys:240,selimut:{kolom:40,balok:40,pelat:20}};
 /* 2 tiang di ±600, kolom 300, 400 kN per tiang: Mu di muka kolom 400·(0,6−0,15) = 180 kNm */
 const g={bx:1800,by:900,t:600,D:300,xy:[[-600,0],[600,0]],cx:300,cy:300,dbk:16},c=B.pileCap(g,[[400,400]],bh);dekat('momen pile cap 2 tiang',c.tipe.x.Mu,180);
 {const[db,s]=c.tipe.x.bawah,As=D(db)/s*900,d=c.d,a=As*400/(.85*25*900);ok('tulangan pile cap kuat memikul Mu',.9*As*400*(d-a/2)/1e6>=179)}
 ok('pile cap tipis ditolak',B.pileCap({...g,t:350},[[400,400]],bh).gagal.some(x=>x[0]==='13.4.2.1'));ok('beban besar gagal geser',B.pileCap(g,[[2500,2500]],bh).gagal.some(x=>x[0].startsWith('22.')));
 ok('tiang tertarik memunculkan momen atas',D(B.pileCap(g,[[-900,1200]],bh).tipe.x.atas[0])/B.pileCap(g,[[-900,1200]],bh).tipe.x.atas[1]>D(c.tipe.x.atas[0])/c.tipe.x.atas[1]);
 ok('reaksi di potongan kritis',B.ikut(-150,300)===0&&B.ikut(0,300)===.5&&B.ikut(150,300)===1);
 /* tekanan tanah 2x2 m, N 100: e=0 → 25; e=L/6 → 50; e=0,5 m → 2N/(3L(B/2−e)) = 66,7 kPa */
 dekat('tekanan tanah merata',B.tekanan(100,0,0,2,2),25);dekat('tekanan tanah di batas inti',B.tekanan(100,0,33.333,2,2),50);dekat('tekanan tanah segitiga',B.tekanan(100,0,50,2,2),66.667);ok('telapak terguling',B.tekanan(100,0,120,2,2)===Infinity);
 const tl=B.telapak({bx:1500,by:1500,t:350,cx:300,cy:300},[[200,0,0]],[[280,0,0]],150,bh);ok('telapak lulus',!tl.gagal.length,JSON.stringify(tl.gagal));dekat('momen telapak',tl.tipe.x.Mu,280/2.25*1.5*.6*.6/2,5e-3);ok('tanah lemah ditolak',B.telapak({bx:1500,by:1500,t:350,cx:300,cy:300},[[200,0,0]],[[280,0,0]],60,bh).gagal[0][0]==='daya dukung tanah');
 /* lingkaran D500 8D19: pembanding dihitung terpisah dengan 4000 pias */
 const k=B.bulatPM(500,155.5,8,19,25,400);dekat('P-M tiang P=0',k.M(0),140.46,5e-3);dekat('P-M tiang P=500',k.M(500),182.79,5e-3);dekat('P-M tiang P=1500',k.M(1500),178.23,5e-3);
 const t=B.tiang({D:300,L:6,kepala:'jepit',qc:10},[[150,8,0],[-20,8,0]],bh,'D');ok('tiang D300 KDS D lulus',!t.gagal.length,JSON.stringify(t));ok('rasio tiang min 0,5%, panjang min 3 m',t.rho>=.5&&t.tipe.panjang_pokok>=3);dekat('kedalaman jepit 1,4R',t.Lf,1.47,5e-3);ok('tanpa sondir dicatat asumsi',!!B.tiang({D:300,L:6,kepala:'jepit'},[[150,8,0]],bh,'D').asumsi);
 /* tangga 3 m datar, naik 1,8 m, t 150: wu 12,07, M = wu·9/8 = 13,58 */
 const q={L:1.92,sidl:1.2};dekat('momen tangga',B.tangga({datar:3,tinggi:1.8,lebar:1,t:150},bh,q).Mu,13.58);ok('tangga tipis ditolak',B.tangga({datar:4,tinggi:2.4,lebar:1,t:120},bh,q).gagal[0][0]==='7.3.1.1')}
/* rantai penuh: jenis pondasi kosong jadi pertanyaan, telapak dan tiang tunggal dihitung */
{const S=gedung(),isi=f=>{for(let q=0;q<9;q++)S.pondasi_el[900+q]={ukuran:[180,180,45],pusat:[S.simpul[q][0],S.simpul[q][1]],berat:0,...f(q)}};ok('jenis pondasi ditanyakan',T.rancang(S).bawah.tanya.length>0);
 isi(()=>({jenis:'telapak'}));ok('daya dukung tanah ditanyakan',T.rancang(S).bawah.tanya.some(x=>x.includes('kPa')));S.pondasi.qa=200;const r=T.rancang(S);ok('telapak dihitung',!r.bawah.tanya.length&&!!Object.values(r.bawah.pondasi)[0].telapak,JSON.stringify(r.bawah));
 isi(q=>({jenis:'tiang',tiang:1,ukuran:[60,60,60],tiang_xy:[[S.simpul[q][0],S.simpul[q][1],40,600]]}));const u=T.rancang(S);ok('cap satu tiang dihitung sendi',u.tumpuan_sendi===9&&S.tumpuan[0][1]==='jepit');ok('tiang tunggal dihitung',!!Object.values(u.bawah.pondasi)[0].tiang,JSON.stringify(u.bawah.pondasi).slice(0,600))}
console.log(gagal?`${gagal} GAGAL`:'semua lulus');
