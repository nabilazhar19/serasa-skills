/* ============ dashboard perencanaan: 7 tahap, checklist, langkah berikutnya ============ */
/* Isinya tahapan.json di rilis, dinilai scripts/tahapan.py waktu terbit. Halaman ini cuma menampilkan:
   butir ditandai lewat Claude, supaya tiap tanda punya bukti dan nama orangnya. */
const Thp={pilih:0,lihat:'',jawab:'',galat:0,
 NAMA:['Validasi denah dan 3D arsitektur','Struktur','MEP','Cek bentrok semua disiplin','Gambar kerja dan detail','Finalisasi model, spek, dan tampilan','RAB final'],
 PENDEK:['Arsitektur','Struktur','MEP','Bentrok','Gambar kerja','Finalisasi','RAB'],
 BAHAN:[['denah','Denah'],['skp','Model SketchUp'],['dwg','DWG'],['ded','DED'],['struktur','Struktur'],['mep','MEP'],['rab','RAB lama'],['bangun','Sedang dibangun'],['renovasi','Renovasi']],
 /* [tahap, bahan (minus = kalau bahan itu tidak ada), yang ditambahkan ke tahap itu] */
 TAMBAH:[[1,'-skp','Model 3D dibuat dari denah atau brief'],[1,'-denah','Denah diambil dari 3D'],[1,'dwg','Layer dan skala DWG dicek'],[1,'ded','DED dibandingkan dengan 3D'],[1,'bangun','Bagian yang sudah jadi dikunci'],[1,'renovasi','Elemen lama, bongkar, dan baru dipisah'],[2,'struktur','Struktur lama dihitung ulang dan dibandingkan'],[3,'mep','MEP lama diaudit'],[7,'rab','RAB lama jadi pembanding']],
 /* tahap -> tampilan 3D: [alamat, lapisan, tulisan tombol] */
 LIHAT3D:[null,['proyek/ringkas','ars','Lihat arsitektur di 3D'],['struktur/cek','semua','Lihat struktur di 3D'],['proyek/ringkas','mep','Lihat MEP di 3D'],['proyek/bentrok','semua','Lihat bentrok di 3D'],['proyek/gambar','semua','Lihat gambar kerja'],['proyek/ringkas','semua','Lihat model gabungan'],['rab/rincian','semua','Buka RAB']],
 STAT:{lulus:['Lulus','o'],tidak_perlu:['Tidak perlu',''],pengecualian:['Pengecualian','w'],gagal:['Ada temuan','b'],cek_ulang:['Cek ulang','w'],ditunda:['Ditunda','w'],belum:['Belum','']},
 SIAPA:{pa:'Keputusan PA',ai:'Dikerjakan AI',otomatis:'Dinilai dari data'},
 d:()=>(D.thp||{})[S.p],
 r:()=>(cariP(S.p)||{}).tahap,
 keadaan:t=>!t||!t.dicatat?'belum':t.kini?'jalan':'selesai',
 garis(t){const k=Thp.keadaan(t);return `<span class="kt">${k==='belum'?'Tahap belum dicatat':k==='selesai'?'7 tahap perencanaan lengkap':`Tahap ${t.kini}, ${esc(Thp.PENDEK[t.kini-1])}: ${t.per[t.kini-1][0]} dari ${t.per[t.kini-1][1]} butir`}</span><span class="tg" aria-hidden="true">${Thp.NAMA.map((_,i)=>{const p=k!=='belum'&&t.per[i];return `<i class="${!p?'':p[2]?'ok':i+1===t.kini?'kini':''}"></i>`}).join('')}</span>`},
 baris(){const t=Thp.r();return Thp.keadaan(t)==='jalan'?`Tahap ${t.kini} dari 7, ${esc(Thp.PENDEK[t.kini-1])}`:'Tahap perencanaan'},
 async buka(p,n){const baru=S.p!==p||S.hal!=='tahap';bersih();S.lembar=null;S.hal='tahap';if(S.p!==p){S.p=p;S.g='rumah';S.langkah=null}Thp.pilih=n>=1&&n<=7?n:0;if(baru){Thp.lihat='';Thp.jawab='';Thp.galat=0}
  render();if(baru){$('#isi').scrollTop=0;$('#depan').scrollTop=0;scrollTo(0,0)}K.hadir();
  if(adaBerkas('tahapan')&&!Thp.d())try{const d=await ambil(p+'/tahapan.json');(D.thp=D.thp||{})[p]=d}catch(e){console.error(e);Thp.galat=1}
  if(S.hal==='tahap'&&S.p===p)render()},
 ke3D(n){const[a,l]=Thp.LIHAT3D[n];if(l==='ars'){Lap.preset('semua');Lap.S.str.on=0;Lap.S.mep.on=0;Lap.simpan()}else Lap.preset(l);aksi.ke(`#/${S.p}/${a}`)},
 ket:b=>b.ket.replace(/\d{4}-\d\d-\d\d(?=\))/,tgl),
 semua:d=>d.tahap.flatMap(t=>t.butir),
 kini(d){return d.tahap.find(t=>t.n===(Thp.pilih||d.kini||7))},
 next(d){return Thp.semua(d).find(b=>b.id===d.berikut)},
 perintah(){const d=Thp.d(),b=d&&Thp.next(d),n=PP().nama,j=Thp.jawab.trim();
  if(!d||!d.punya)return `Buka proyek ${n}. Pakai skill serasa-os: tanya gua bahan apa aja yang udah ada, catat, lalu jalanin \`tahap\`.`;
  if(!b)return `Buka proyek ${n}. Pakai skill serasa-os: jalanin \`tahap\`. Kalau semuanya lulus, siapin rilis konstruksi.`;
  return b.jenis==='pa'?`Proyek ${n}, butir ${b.id} ${b.judul}.\nPertanyaan: ${b.langkah}\nJawaban gua: ${j||'(isi di sini)'}\n\nPakai skill serasa-os: catat jawaban ini atas nama gua, lalu lanjut ke langkah berikutnya.`:`Lanjut proyek ${n}. Pakai skill serasa-os: jalanin \`tahap\`, lalu kerjain butir ${b.id} ${b.judul}.`},
 kepala(){const p=PP();return `<header class="phead"><button class="balik" data-a="ke" data-v="#/" aria-label="Kembali ke semua proyek">${IK.balik}</button><div style="flex:1"><p class="eyebrow">Perencanaan</p><h1>${esc(p.nama)}</h1><div class="status"><span class="dot"></span><span>${esc(p.stat)}</span></div></div><button class="pill" data-a="ke" data-v="#/${S.p}/proyek/ringkas">Buka model 3D</button></header>`},
 kosong(){return Thp.galat?'<section class="card"><p class="verdict bad">Checklist gagal dimuat. Coba muat ulang halaman ini.</p></section>':adaBerkas('tahapan')?'<section class="card"><p class="verdict">Memuat checklist…</p></section>':''},
 kiri(){const d=Thp.d();if(!d&&adaBerkas('tahapan'))return Thp.kosong();
  if(!d||!d.punya)return `<section class="card"><p class="verdict warn">Tahap proyek ini belum dicatat.</p><p style="font-size:14px">Claude perlu tahu dulu bahan apa yang sudah ada: denah, model SketchUp, DED, struktur, MEP, RAB, dan apakah sudah dibangun.</p><div class="btr"><button class="pill hit" data-a="thpSalin">Salin perintah buat Claude</button></div></section>`;
  const B=Thp.semua(d),ok=B.filter(b=>b.ok).length,b=Thp.next(d),t=d.tahap.find(x=>x.n===d.kini),L=(j,a,k,ket)=>a.length?`<section class="card rapat"><div class="gh">${j} · ${a.length}</div>${ket?`<p class="mut" style="padding:0 10px 6px">${ket}</p>`:''}${a.map(x=>`<button class="row" data-a="thpN" data-v="${x.id.split('.')[0]}"><b>${esc(x.judul)}</b><span class="mut num">${x.id}</span>${x.ket?`<small>${esc(Thp.ket(x))}</small>`:''}</button>`).join('')}</section>`:'';
  return `<section class="card"><div class="posisi"><div><p class="h3">${t?'Posisi sekarang':'Perencanaan'}</p><p class="besarT">${t?`Tahap ${t.n} dari 7`:'Lengkap'}</p><p>${t?esc(t.nama):'Siap disiapkan jadi rilis konstruksi'}</p></div><div class="kananA"><b class="num">${ok}</b><span class="mut">dari ${B.length} butir lulus</span></div></div><span class="bar"><i style="width:${100*ok/B.length}%;background:#34c759"></i></span></section>
  ${b?`<section class="card"><div class="ch"><p class="h3">${b.jenis==='pa'?'Perlu jawaban PA':'Langkah berikutnya'}</p><span class="mut num">${b.id}</span></div><p class="langkah">${esc(b.langkah)}</p>${b.ket?`<p class="verdict ${b.status==='gagal'?'bad':'warn'}" style="font-size:13px">${esc(Thp.ket(b))}</p>`:''}${b.jenis==='pa'?`<label class="fld">Jawaban lu<textarea id="thpJawab" rows="3" placeholder="Tulis di sini, lalu salin ke Claude">${esc(Thp.jawab)}</textarea></label>`:''}<div class="btr"><button class="pill hit" data-a="thpSalin">${b.jenis==='pa'?'Salin jawaban buat Claude':'Salin perintah buat Claude'}</button></div></section>`:''}
  ${L('Ada temuan',B.filter(x=>x.status==='gagal'&&+x.id.split('.')[0]<=(d.kini||7)&&(!b||x.id!==b.id)))}
  ${L('Ditunda',B.filter(x=>x.status==='ditunda'),0,`Harus beres sebelum tahap ${d.batas_tunda}, ${Thp.PENDEK[d.batas_tunda-1].toLowerCase()}.`)}
  ${L('Pengecualian',B.filter(x=>x.status==='pengecualian'))}`},
 jejak(d){return `<nav class="jejak" aria-label="Tujuh tahap perencanaan">${Thp.PENDEK.map((n,i)=>{const t=d&&d.punya&&d.tahap[i],a=t?t.butir.filter(b=>b.ok).length:0,k=!t?'':t.lulus?'ok':t.n===d.kini?'kini':'',on=(Thp.pilih||d&&d.kini||(d&&d.punya?7:1))===i+1;
   return `<button data-a="thpN" data-v="${i+1}" class="${k}${on?' on':''}" aria-pressed="${on}"><span class="no">${t&&t.lulus?ik('<path d="m4.500 10.500 3.700 3.700 7.300-8"/>',2.4):i+1}</span><b>${n}</b><span class="mut num">${!t?'Belum dinilai':t.lulus?'Lulus':`${a} dari ${t.butir.length}`}</span>${t?`<span class="bar"><i style="width:${100*a/t.butir.length}%"></i></span>`:''}</button>`}).join('')}</nav>`},
 butir(b){const[s,c]=Thp.STAT[b.status],sip=b.status==='lulus';return `<details class="btir ${b.status}"><summary><i class="tnd" aria-hidden="true"></i><span class="jd"><b>${esc(b.judul)}</b><span class="mut">${Thp.SIAPA[b.jenis]}${!sip&&b.ket?`. ${esc(Thp.ket(b))}`:''}</span></span><span class="tag ${c}">${s}</span></summary><dl class="kv"><dt>Lulus kalau</dt><dd>${esc(b.syarat)}</dd>${b.ket?`<dt>${sip?'Bukti':'Catatan'}</dt><dd>${esc(Thp.ket(b))}</dd>`:''}${sip?'':`<dt>${b.jenis==='pa'?'Pertanyaan':'Caranya'}</dt><dd>${esc(b.langkah)}</dd>`}<dt>Nomor</dt><dd class="num">${b.id}</dd></dl>${b.id==='1.12'?`<div class="btr"><button class="pill kcl" data-a="ke" data-v="#/${S.p}/env/${G().env||adaBerkas('env')?'ruang':'matahari'}">Buka analisis lingkungan</button></div>`:''}</details>`},
 kanan(){const d=Thp.d();if(!d&&adaBerkas('tahapan'))return '';
  if(!d||!d.punya)return Thp.jejak(null);
  const t=Thp.kini(d),F={'':()=>1,sisa:b=>!b.ok,pa:b=>b.jenis==='pa'},B=t.butir.filter(F[Thp.lihat]||F['']),L=B.filter(b=>!b.ok),O=B.filter(b=>b.ok),urut={gagal:0,cek_ulang:1,belum:2,ditunda:3};L.sort((a,b)=>urut[a.status]-urut[b.status]);
  const ada=t.butir.some(b=>b.status!=='belum'),kt=t.lulus?['ok','Tahap ini lulus.']:t.n===d.kini?null:!t.siap?['warn',ada?`Sebagian sudah dikerjakan, tapi belum sah sebelum tahap ${d.kini} beres.`:`Dibuka setelah tahap ${d.kini} beres.`]:['warn',t.butir.every(b=>b.ok||b.status==='ditunda')?'Boleh lanjut, tapi belum sah sampai yang ditunda beres.':'Tahap ini terbuka, tinggal dikerjakan.'],lh=Thp.LIHAT3D[t.n];
  return `${Thp.jejak(d)}<section class="card isiT"><div class="ch"><div><h2>${t.n}. ${esc(t.nama)}</h2><p class="mut" style="font-size:13px">Dari ${esc(t.masukan)}. Hasilnya ${esc(t.keluaran)}.</p></div><button class="pill" data-a="thpKe" data-v="${t.n}">${lh[2]}</button></div>
  ${kt?`<p class="verdict ${kt[0]}">${kt[1]}</p>`:''}<div class="sg" style="align-self:flex-start">${pilihan([['','Semua'],['sisa','Belum lulus'],['pa','Keputusan PA']],Thp.lihat,'thpS')}</div>
  ${L.length?`<div><p class="gh">Belum lulus · ${L.length}</p>${L.map(Thp.butir).join('')}</div>`:''}${O.length?`<div><p class="gh">Sudah lulus · ${O.length}</p>${O.map(Thp.butir).join('')}</div>`:''}${B.length?'':'<p class="mut">Tidak ada butir di pilihan ini.</p>'}</section>`}};
