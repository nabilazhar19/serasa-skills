#!/usr/bin/env node
/* ruang.cjs: ruang tiap lantai dibaca dari dinding di model, namanya dicatat ke _serasa/ruang.json. Dipakai "Pilih ruang" di Lihat dalam.

   node ruang.cjs <folder _serasa>                                   daftar ruang, luas, dan titiknya (cm, sumbu model)
   node ruang.cjs <folder _serasa> --nama "1:794,1651=Dapur" ...     beri nama. Lantai mulai dari 1. Titiknya di mana saja di dalam ruang itu
   node ruang.cjs <folder _serasa> --hapus "Dapur" ...               buang nama
   node ruang.cjs <folder _serasa> --sah "Rani"                      PA sudah mengonfirmasi namanya

   Satu ruang terbuka boleh punya beberapa nama (dapur, ruang keluarga). Ruang tanpa nama tetap muncul di web dengan nama sementara.
   Mesinnya sama dengan web (web/src/ruang.js), jadi dijalankan dari repo. Butuh viewport/model.json dari paket.py (dibuat waktu sync atau terbit). */
const fs=require('fs'),path=require('path'),R=require(path.join(__dirname,'..','..','..','web','src','ruang.js'));
const [d,...a]=process.argv.slice(2);if(!d){console.error('node ruang.cjs <folder _serasa> [--nama "1:x,y=Nama"] [--hapus Nama] [--sah PA]');process.exit(2)}
const baca=(f,x)=>fs.existsSync(path.join(d,f))?JSON.parse(fs.readFileSync(path.join(d,f),'utf8')):x,m=baca('viewport/model.json'),E=baca('viewport/elemen.json');
if(!m||!E){console.error('viewport/model.json belum ada. Jalankan paket.py dulu.');process.exit(2)}
const T=R.urai(m),L0=((baca('project.json',{}).level||[]).find(l=>l&&l.kode==='L+000')||{}).elev||0,Z=R.lantai(E,L0),L=Z.map(z=>R.bacaLantai(T,E,z)),j=baca('ruang.json',{nama:[],sah:null});
let mode='',ubah=0;for(const x of a){if(x.startsWith('--')){mode=x.slice(2);if(!['nama','hapus','sah'].includes(mode)){console.error('tidak kenal --'+mode);process.exit(2)}continue}
 if(mode==='nama'){const q=x.match(/^(\d+):(-?[\d.]+),(-?[\d.]+)=(.+)$/);if(!q||!Z[q[1]-1]&&Z[q[1]-1]!==0){console.error(`tidak kebaca: ${x}. Tulis "1:794,1651=Dapur", lantai 1 sampai ${Z.length}.`);process.exit(2)}const b=[q[4].trim(),+q[2],+q[3],q[1]-1];j.nama=j.nama.filter(n=>!(n[0]===b[0]&&n[3]===b[3]));j.nama.push(b);j.sah=null;ubah=1}
 else if(mode==='hapus'){const n=j.nama.length;j.nama=j.nama.filter(q=>q[0]!==x);if(j.nama.length===n){console.error('nama tidak ada: '+x);process.exit(2)}j.sah=null;ubah=1}
 else if(mode==='sah'){if(/^(ai|claude|codex)$/i.test(x)){console.error('nama ruang dikonfirmasi PA, bukan AI');process.exit(2)}j.sah={oleh:x,tgl:new Date().toISOString().slice(0,10)};ubah=1}}
if(ubah)fs.writeFileSync(path.join(d,'ruang.json'),JSON.stringify(j,null,1));
let s=0;L.forEach((l,i)=>{console.log(`Lantai ${i+1}, elevasi ${Math.round(Z[i])} cm`);for(const r of R.beriNama(l,i,E,j.nama)){if(r.sementara)s++;console.log(`  ${r.n}${r.sementara?' (sementara)':''}${r.luas?`, ${r.luas} m2`:r.g?'':', area terbuka'}  titik ${i+1}:${Math.round(r.x)},${Math.round(r.y)}`)}});
console.log(s?`${s} ruang masih bernama sementara. Cocokkan ke denah, usulkan namanya ke PA.`:j.sah?`Semua bernama, dikonfirmasi ${j.sah.oleh}.`:'Semua bernama, tinggal konfirmasi PA.');
