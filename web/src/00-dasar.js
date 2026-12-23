/* ============ alat umum ============ */
const $=(s,a=document)=>a.querySelector(s);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const nf=(n,d=2)=>(+n).toLocaleString('id-ID',{maximumFractionDigits:d});
const fx=(n,d=2)=>(+n).toLocaleString('id-ID',{minimumFractionDigits:d,maximumFractionDigits:d});
// TH: tampilan tanpa harga (link lapangan). Datanya memang tidak dikirim, jadi angka uang
// apa pun jadi strip, bukan RpNaN.
let TH=0;const th=()=>TH;
const rp=n=>Number.isFinite(+n)?'Rp'+Math.round(n).toLocaleString('id-ID'):'—';
const rpj=n=>!Number.isFinite(+n)?'—':Math.abs(n)>=1e9?`Rp${nf(n/1e9,2)} miliar`:Math.abs(n)>=1e6?`Rp${nf(n/1e6,1)} juta`:rp(n);
const jt=(n,d=1)=>Number.isFinite(+n)?nf(n/1e6,d):'—';
const peil=m=>(m<-.0005?'−':m<.0005?'±':'+')+fx(Math.abs(m),3);
const BLN=['Jan','Feb','Mar','Apr','Mei','Jun','Jul','Agu','Sep','Okt','Nov','Des'];
const tgl=s=>{if(!s)return'';const[y,m,d]=s.split('-');return`${+d} ${BLN[m-1]} ${y}`};
const jam=h=>String(Math.floor(h)).padStart(2,'0')+'.'+String(Math.round(h%1*60)).padStart(2,'0');
const jumlah=(a,f)=>a.reduce((s,x)=>s+(f?f(x):x),0);
const kelompok=(a,f)=>{const m=new Map();for(const x of a){const k=f(x);if(!m.has(k))m.set(k,[]);m.get(k).push(x)}return m};
const reda=()=>matchMedia('(prefers-reduced-motion:reduce)').matches;
const hp=()=>innerWidth<=860;
const simpanan={ambil(k,d){try{const v=localStorage.getItem('serasa-os:'+k);return v?JSON.parse(v):d}catch(e){return d}},taruh(k,v){try{localStorage.setItem('serasa-os:'+k,JSON.stringify(v))}catch(e){}}};
let rotiT;const roti=t=>{let r=$('.roti');if(!r){r=document.createElement('div');r.className='roti';r.setAttribute('role','status')}($('dialog[open]')||document.body).append(r);r.textContent=t;r.hidden=false;clearTimeout(rotiT);rotiT=setTimeout(()=>r.hidden=true,2600)};
const salin=async t=>{try{await navigator.clipboard.writeText(t);roti('Tersalin')}catch(e){const a=document.createElement('textarea');a.value=t;($('dialog[open]')||document.body).append(a);a.select();let ok=0;try{ok=document.execCommand('copy')}catch(x){}a.remove();roti(ok?'Tersalin':'Belum bisa menyalin di sini. Blok teksnya lalu salin manual.')}};

/* ============ ikon ============ */
const ik=(p,w=1.7)=>`<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${p}</svg>`;
const IK={
 gantiG:ik('<path d="M3 4.500h14v11H3zM3 13l4-4 3.500 3.500L12.500 10.500 17 15"/><circle cx="12.700" cy="7.700" r="1"/>'),
 balik:ik('<path d="M12 4 6 10l6 6"/>'),silang:ik('<path d="M5 5l10 10M15 5 5 15"/>',2),cari:ik('<circle cx="9" cy="9" r="5.500"/><path d="m13.500 13.500 3.800 3.800"/>'),
 ringkas:ik('<path d="M3 9.200 10 3.500l7 5.700M5 8v8.500h10V8M8.500 16.500V12h3v4.500"/>'),putus:ik('<path d="M5 3.500h10v13H5zM7.500 7.500h5M7.500 10.500h5M7.500 13.500h3"/>'),gambar:ik('<path d="M2.500 4h15v12h-15zM13.500 4v12M13.500 12.500h4M5 12.500V8l3-2 3 2v4.500z"/>'),
 bentrok:ik('<path d="M3 7.500h9v9H3z"/><path d="M8 3.500h9v9H8z"/>'),tim:ik('<circle cx="7" cy="7.500" r="2.700"/><path d="M2.500 16c.4-2.700 2.200-4.200 4.500-4.200s4.100 1.500 4.500 4.200"/><path d="M12.700 5.200a2.500 2.500 0 0 1 0 4.700M14 12.200c1.900.4 3.100 1.700 3.500 3.800"/>'),
 rincian:ik('<path d="M4 5h1M8 5h8M4 10h1M8 10h8M4 15h1M8 15h8"/>'),rekap:ik('<path d="M4 16V9M10 16V4M16 16v-5M2.500 16.500h15"/>'),volume:ik('<path d="m10 2.800 6.500 3.600v7.200L10 17.200l-6.500-3.600V6.400zM10 10l6.500-3.600M10 10v7.200M10 10 3.500 6.400"/>'),harga:ik('<path d="M3 10.500V4h6.500l7.500 7.500-6.500 6.500z"/><circle cx="6.700" cy="7.700" r="1"/>'),audit:ik('<circle cx="10" cy="10" r="7.200"/><path d="m6.800 10.200 2.200 2.200 4.300-4.600"/>'),
 matahari:ik('<circle cx="10" cy="10" r="3.300"/><path d="M10 2.500v2M10 15.500v2M2.500 10h2M15.500 10h2M4.700 4.700l1.400 1.400M13.900 13.900l1.400 1.400M15.300 4.700l-1.400 1.400M6.100 13.900l-1.400 1.400"/>'),permukaan:ik('<path d="M3 5.500 13 3v11.500L3 17zM13 3l4 2.500v11L13 14.500"/>'),ruang:ik('<path d="M3 3.500h14v13H3zM10 3.500v6M3 9.500h7M13 16.500v-3"/>'),cahaya:ik('<path d="M4 3.500h12v13H4zM10 3.500v13M4 10h12"/>'),angin:ik('<path d="M2.500 8h9.200a2.200 2.200 0 1 0-2-3M2.500 11.500h12.700a2.200 2.200 0 1 1-2 3M2.500 15h6"/>'),energi:ik('<path d="M11 2.500 4.500 11.500H10l-1 6 6.500-9H10z"/>'),
 model:ik('<path d="M2.500 8 10 3l7.500 5zM10 3v5M6 8l4-2.500L14 8M4.500 8v9M15.500 8v9M2.500 17h15"/>'),beban:ik('<path d="M3 13.500h14M5 3.500v6M10 3.500v6M15 3.500v6M3.500 8 5 9.800 6.500 8M8.500 8l1.500 1.800L11.500 8M13.500 8l1.500 1.800L16.500 8M4 16.500h2M14 16.500h2"/>'),gaya:ik('<path d="M2.500 6h15M2.500 6c3 9 12 9 15 0"/>'),cek:ik('<path d="M3 14a7 7 0 0 1 14 0M10 14l3.500-4.500"/><circle cx="10" cy="14" r="1"/>'),besi:ik('<rect x="3.500" y="3.500" width="13" height="13" rx="1.500"/><circle cx="6.800" cy="6.800" r=".9"/><circle cx="13.200" cy="6.800" r=".9"/><circle cx="6.800" cy="13.200" r=".9"/><circle cx="13.200" cy="13.200" r=".9"/>'),
 tahap:ik('<path d="M3 16.500h4v-4h4v-4h4v-4h2"/>'),letak:ik('<path d="M10 17.500s5.500-5 5.500-9a5.500 5.500 0 0 0-11 0c0 4 5.500 9 5.500 9z"/><circle cx="10" cy="8.500" r="2"/>'),periksa:ik('<path d="M3.500 3.500h13v13h-13zM6.800 10.200l2.200 2.200 4.300-4.600"/>'),material:ik('<path d="M2.500 12h7v4.500h-7zM10.500 12h7v4.500h-7zM6.500 6.500h7V11h-7z"/>')};

/* ============ keadaan ============ */
const TAB={
 proyek:[['ringkas','Ringkas'],['putus','Keputusan'],['gambar','Gambar'],['bentrok','Bentrok'],['tim','Tim']],
 rab:[['rincian','Rincian'],['rekap','Rekap'],['volume','Volume'],['harga','Harga'],['audit','Audit'],['bentrok','Bentrok']],
 // tanpa harga: Rekap, Harga, dan Audit isinya uang semua, jadi tidak ditampilkan

 env:[['matahari','Matahari'],['permukaan','Permukaan'],['ruang','Ruang'],['cahaya','Cahaya'],['angin','Angin'],['energi','Energi'],['bentrok','Bentrok']],
 struktur:[['model','Model'],['beban','Beban'],['gaya','Gaya'],['cek','Cek'],['besi','Besi'],['bentrok','Bentrok']],
 konstruksi:[['tahap','Tahap'],['gambar','Gambar'],['letak','Letak'],['periksa','Periksa'],['material','Material'],['bentrok','Bentrok']]};
const MODE=[['proyek','Proyek'],['rab','RAB'],['env','Env'],['struktur','Struktur'],['konstruksi','Konstruksi']];
const pasangTanpaHarga=()=>{TH=1;TAB.rab=[['rincian','Pekerjaan'],['volume','Volume'],['bentrok','Bentrok']];
 if(!TAB.rab.some(([k])=>k===S.tab.rab))S.tab.rab='rincian'};
// Konfigurasi tiap proyek (bangunan, as, ruang, potongan, berkas yang ada) datang dari data/proyek.json,
// diisi penerbit di komputer kantor. Kosong = proyek belum pernah diterbitkan.
const PROY={};
const pasangProy=d=>{for(const p of (d&&d.proyek)||[])if(p.cfg&&Object.keys(p.cfg).length)PROY[p.id]={nama:p.nama,ged:{rumah:'Rumah'},L0:0,tanah:0,stat:'',as:{},ruang:{},iris:{},berkas:[],ukuran:{},...p.cfg}};
const S={hal:'depan',p:null,g:'rumah',mode:'proyek',tab:{proyek:'ringkas',rab:'rincian',env:'matahari',struktur:'model',konstruksi:'tahap'},view:'iso',sel:null,fok:null,fokNama:'',tb:null,fokWarna:'#0071e3',
 atap:1,dinding:1,xray:0,label:1,bayang:1,tepi:1,pt:null,alat:null,ukur:[],lembar:null,titik:0,q:'',cari:'',saring:'semua'};
const D={},janji={};
const ambil=u=>janji[u]||(janji[u]=fetch('data/'+u).then(r=>{if(!r.ok)throw Error(u+' '+r.status);return r.json()}).catch(e=>{delete janji[u];throw e}));
const ambilBesar=async(u,prog)=>{const r=await fetch('data/'+u);if(!r.ok)throw Error(u+' '+r.status);if(!r.body||!r.body.getReader)return r.json();const rd=r.body.getReader(),c=[];let n=0;for(;;){const{done,value}=await rd.read();if(done)break;c.push(value);n+=value.length;prog(n)}return JSON.parse(await new Blob(c).text())};
const G=()=>D[S.p+'/'+S.g]||{};          // data per bangunan: el, rab, bentrok, env, struktur
const PP=()=>PROY[S.p]||{};
const tabKini=()=>S.tab[S.mode];
const elDari=i=>(G().el||[])[i];
const namaEl=e=>!e?'':S.p==='jrm'?(KLS[e.kls]||e.kls||'Elemen')+' '+e.k.split(':')[0].slice(-4)+'·'+(e.k.split(':')[1]??''):e.k&&(!e.n||/^(Component|Group|Komponen)#?\d*$/i.test(e.n))?e.k:(e.n||'').replace(/ \([^)]*\)$/,'');
const GRUP={pondasi:['Pondasi','#8c7a66'],sloof:['Sloof','#8f98a3'],kolom:['Kolom','#5f7390'],ring:['Ring balok','#86a0c4'],latei:['Latei','#c2a878'],tiang:['Tiang','#3a3a3c'],balok:['Balok','#66707e'],rangka:['Rangka atap','#9db2c8'],dinding:['Dinding','#e6dfd2'],atap:['Penutup atap','#b4babf'],kusen:['Kusen, pintu, jendela','#3d9be0'],lantai:['Lantai','#cdc6b8'],keramik:['Keramik dinding','#d4e2ea'],urugan:['Urugan dan pasir','#c9b48a'],plumbing:['Plumbing','#2f9e8f'],listrik:['Listrik','#f0a020'],sanitair:['Sanitair','#a9dad6'],perabot:['Perabot','#d6d6db'],meja:['Meja dan dudukan beton','#b3ab9c'],luar:['Luar','#b9b3a6'],roster:['Roster','#d9a37c'],tangga:['Tangga','#a7a29a'],lain:['Lain-lain','#c7c7cc'],pagar:['Pagar','#8b8f96'],plafon:['Plafon','#ececec'],kaca:['Kaca','#7cbfe4'],railing:['Railing','#7d8188'],plat:['Pelat','#a9b4bf']};
const KLS={dinding:'Dinding',roster:'Roster',balok_listplank:'Balok atau listplank',pintu:'Pintu',kusen_rangka:'Kusen',jendela:'Jendela',kaca:'Kaca',atap:'Atap',lantai:'Lantai',dak:'Dak',kolom:'Kolom',tangga:'Tangga',railing:'Railing',kaca_jendela:'Kaca jendela',kaca_kecil:'Kaca kecil',kaca_pintu:'Kaca pintu',kaca_bouven:'Kaca bouven',kaca_skylight:'Skylight',atap_genteng:'Atap genteng',lantai_dak:'Lantai atau dak',grating:'Grating',lain:'Elemen lain'};
const STRUK=['pondasi','sloof','kolom','ring','latei','tiang','balok','rangka','plat','tangga'];

/* ============ kartu kecil ============ */
const kartu=(v,u,k,s,c='')=>`<div class="stat ${c}"><div class="k">${k}</div><div class="v">${v}${u?`<small>${u}</small>`:''}</div><div class="s">${s}</div></div>`;
const lipat=(j,m,isi,buka)=>`<details class="card fold"${buka?' open':''}><summary>${j}${m?` <span class="mut">${m}</span>`:''}</summary><div>${isi}</div></details>`;
const daftar=a=>a.map(([t,d,w])=>`<div class="li ${w===1?'w':w||''}"><i></i><div><b>${esc(t)}</b>${d?`<span>${esc(d)}</span>`:''}</div></div>`).join('');
const kvs=a=>`<dl class="kv">${a.map(([k,v,s])=>`<dt>${esc(k)}</dt><dd>${esc(v)}${s?`<small>${esc(s)}</small>`:''}</dd>`).join('')}</dl>`;
const pilihan=(a,sel,k)=>a.map(([v,t])=>`<button data-a="${k}" data-v="${esc(v)}" aria-pressed="${v===sel}" class="${v===sel?'on':''}">${t}</button>`).join('');
const geser=(id,n,v,min,max,step,tampil)=>`<label class="sld"><span>${n}</span><b id="${id}-v">${tampil}</b><input type="range" id="${id}" min="${min}" max="${max}" step="${step}" value="${v}"></label>`;
const batangan=(a,maks,w)=>a.map(([n,v,t,c])=>`<div style="display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 10px;font-size:13px;padding:5px 0"><span>${esc(n)}</span><span class="num">${t}</span><span class="bar" style="grid-column:1/-1"><i style="width:${Math.max(0,Math.min(100,100*v/maks))}%;background:${c||w||'var(--acc)'}"></i></span></div>`).join('');
