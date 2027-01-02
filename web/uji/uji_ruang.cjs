/* uji pembaca ruang: rumah 2 ruang dengan lubang pintu, satu void, satu area terbuka.  node web/uji/uji_ruang.cjs */
const R=require('../src/ruang.js');let gagal=0;const ok=(n,b)=>{console.log(b?'ok   ':'GAGAL',n);if(!b){gagal++;process.exitCode=1}};
const kotak=([a,b,c,d,e,f])=>{const v=[[a,b,c],[d,b,c],[d,e,c],[a,e,c],[a,b,f],[d,b,f],[d,e,f],[a,e,f]];return new Float32Array([[0,1,2],[0,2,3],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]].flat().flatMap(i=>v[i]))};
/* 800 x 400, dinding tengah di x 400 dengan pintu 90 cm setinggi 210; semua dinding satu elemen, seperti model tanpa kode */
const D=[[0,0,0,800,10,300],[0,390,0,800,400,300],[0,0,0,10,400,300],[790,0,0,800,400,300],[395,0,0,405,150,300],[395,240,0,405,400,300],[395,150,210,405,240,300]],P=[0,0,-12,800,400,0];
const E=[{i:0,c:'dinding',b:[0,0,0,800,400,300]},{i:1,c:'plat',b:P},{i:2,c:'sanitair',t:'SN-KJ',b:[600,100,0,650,160,40]},{i:3,c:'perabot',b:[100,0,0,105,400,300]}],T=[...D.map(k=>[0,kotak(k)]),[1,kotak(P)],[2,kotak(E[2].b)],[3,kotak(E[3].b)]];
const Z=R.lantai(E),L=R.bacaLantai(T,E,Z[0]);ok('satu lantai di 0',Z.length===1&&Z[0]===0);ok('dua ruang walau dindingnya satu elemen dan ada pintu',L.ruang.length===2);
ok('luas sekitar 15 m2',L.ruang.every(r=>Math.abs(r.luas-14.4)<1.2));ok('titiknya di dalam ruangnya sendiri',L.ruang.every(r=>L.di(r.x,r.y)===r.n));ok('perabot tidak membelah ruang',L.di(50,200)===L.di(300,200));
const N=R.beriNama(L,0,E);ok('kamar mandi ditebak dari kloset, sisanya nama sementara',N.map(r=>r.n).sort().join()==='Kamar mandi,Ruang 1'&&N.every(r=>r.sementara));
const M=R.beriNama(L,0,E,[['Dapur',100,100,0],['Ruang makan',300,300,0],['Teras',900,200,0],['Kamar',100,100,1]]);ok('ruang terbuka boleh dua nama, area luar tetap ada, lantai lain tidak ikut',M.map(r=>r.n).sort().join()==='Dapur,Kamar mandi,Ruang makan,Teras');
const V=R.bacaLantai(T.filter(t=>t[0]!==1),E,0);ok('tanpa pelat = void, bukan ruang',V.ruang.length===0);
console.log(gagal?gagal+' GAGAL':'semua lulus');
