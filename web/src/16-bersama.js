/* ============ data bersama di server: catatan bertitik, log perubahan, gambar kartu ============ */
/* Alamatnya relatif, jadi sama untuk tim (os.serasa.cloud) dan link lapangan. Haknya dibatasi di server. */
const Bs=(()=>{
 const data={},galat={};let sibuk='',ulang=0;
 const waktu=t=>t?Date.parse(t.replace(' ','T')+'Z'):0;
 const kirim=async(u,isi,cara)=>{const biner=isi instanceof Blob,r=await fetch(`api/bersama/${u}`,isi===undefined&&!cara?{}:{method:cara||'POST',...(isi===undefined?{}:{headers:{'content-type':biner?isi.type:'application/json'},body:biner?isi:JSON.stringify(isi)})}),j=await r.json().catch(()=>null);
  if(r.status===401){roti('Sesinya habis. Halaman dimuat ulang.');setTimeout(()=>location.reload(),900);throw Error('Sesinya habis.')}
  if(!r.ok||!j)throw Error(j&&j.galat?j.galat[0].toUpperCase()+j.galat.slice(1)+'.':'Server belum bisa dihubungi.');return j};
 const muat=async(p=S.p)=>{if(!p||klien()||sibuk===p)return;sibuk=p;try{const d=await kirim(p);for(const x of d.catatan)x.at=waktu(x.dibuat);for(const x of d.perubahan)x.at=waktu(x.dibuat);d.awal=data[p]?data[p].awal:d.rilis;const s=JSON.stringify(d),beda=!data[p]||data[p].s!==s;d.s=s;data[p]=d;delete galat[p];if(beda&&S.p===p)segar()}catch(e){if(!data[p]&&!galat[p]){galat[p]=e.message;if(S.p===p)segar()}}finally{sibuk=''}};
 /* jangan menggambar ulang waktu orang sedang mengetik */
 const segar=()=>{const f=document.activeElement;if(f&&/INPUT|TEXTAREA|SELECT/.test(f.tagName)&&f.type!=='range')return;if(S.hal==='proyek')render()};
 const rutin=()=>{if(ulang)return;ulang=setInterval(()=>{if(!document.hidden&&S.hal==='proyek')muat()},45e3);document.addEventListener('visibilitychange',()=>{if(!document.hidden&&S.hal==='proyek')muat()})};
 const aksi=async(u,isi,cara)=>{try{const r=await kirim(`${S.p}/${u}`,isi,cara);sibuk='';await muat();return r}catch(e){roti(e.message);return null}};
 /* akun masuk dipakai bareng, jadi nama orangnya dipilih sekali per perangkat */
 const nama=()=>simpanan.ambil('nama','');
 const tanyaNama=()=>new Promise(y=>{let d=$('#siapa');if(!d){d=document.createElement('dialog');d.id='siapa';d.setAttribute('aria-label','Nama lu');document.body.append(d)}
  d.innerHTML=`<form method="dialog"><h2>Nama lu siapa?</h2><p class="mut">Dipakai di catatan dan tanda sudah dibaca. Diisi sekali di perangkat ini.</p><label class="fld">Nama<input id="siapaN" maxlength="60" autocomplete="name" value="${esc(nama())}"></label><div class="btr"><button class="pill hit" value="ok">Simpan</button><button class="pill" value="" formnovalidate>Batal</button></div></form>`;
  d.onclose=()=>{const v=$('#siapaN').value.trim();if(d.returnValue==='ok'&&v){simpanan.taruh('nama',v);y(v)}else y('')};d.returnValue='';d.showModal();$('#siapaN').focus()});
 const siapa=async()=>nama()||tanyaNama();
 /* foto HP bisa belasan MB, jadi dikecilkan dulu */
 const kecilkan=async(f,maks=1600)=>{const im=await createImageBitmap(f).catch(()=>null);if(!im)throw Error('Berkasnya bukan gambar yang bisa dibuka.');const k=Math.min(1,maks/Math.max(im.width,im.height)),c=document.createElement('canvas');c.width=Math.round(im.width*k);c.height=Math.round(im.height*k);const x=c.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,c.width,c.height);x.drawImage(im,0,0,c.width,c.height);return new Promise(y=>c.toBlob(y,'image/jpeg',.84))};
 return{muat,rutin,aksi,kirim,nama,siapa,tanyaNama,kecilkan,d:()=>data[S.p]||null,galat:()=>galat[S.p]||'',
  catatan:()=>((data[S.p]||{}).catatan||[]).filter(x=>!x.gedung||x.gedung===S.g),
  log:()=>(data[S.p]||{}).perubahan||[],
  dibaca:x=>x.dibaca.some(q=>q.nama===nama()),
  modelBaru:()=>{const d=data[S.p];return !!(d&&d.awal&&d.rilis&&d.rilis!==d.awal)},
  foto:n=>`api/bersama/${S.p}/foto/${n}`}})();
/* halaman klien: cuma analisis lingkungan */
const klien=()=>!!(D.daftar&&D.daftar.klien);
