/* ============ data bersama: catatan, tanda periksa, peran, keputusan bentrok ============ */
const K=(()=>{let db=null,user=null,room=null,aku='',profil={},dengan=[];const J=['catatan','cek','peran','putus'],d={catatan:{},cek:{},peran:{},putus:{}};
 const lokal=()=>{const x=simpanan.ambil('kolab',null);if(x)for(const j of J)Object.assign(d[j],x[j]||{})};lokal();
 let tunda;const ubah=()=>{clearTimeout(tunda);tunda=setTimeout(()=>{const f=document.activeElement;if(f&&/INPUT|TEXTAREA|SELECT/.test(f.tagName)&&f.type!=='range'&&f.type!=='search')return;if(typeof render==='function')render(1)},60)};
 const taruh=async(j,id,v)=>{const lama=d[j][id];if(v===null)delete d[j][id];else d[j][id]=v;ubah();if(!db){simpanan.taruh('kolab',d);return true}
  try{const r=db.doc(j+'/'+id);await(v===null?r.delete():r.set(v));return true}catch(e){if(lama===undefined)delete d[j][id];else d[j][id]=lama;ubah();roti('Belum tersimpan. Akun ini belum punya izin mengisi di halaman ini.');return false}};
 const orang=async()=>{const id=[...new Set([...J.flatMap(j=>Object.values(d[j]).map(x=>x.oleh)),...dengan.map(x=>x.id)].filter(x=>x&&x!=='lokal'))];if(!user||!id.length)return;try{const p=await user.profiles(id);let beda=0;for(const i of id){const n=p[i]&&p[i].name||'';if((profil[i]||{}).n!==n){profil[i]={n,f:p[i]&&p[i].avatarUrl};beda=1}}if(beda)ubah()}catch(e){}};
 const hidup=async()=>{if(!window.claude||!claude.use)return;
  claude.use('user').then(async u=>{if(!u)return;user=u;try{aku=await u.id()||''}catch(e){}orang()}).catch(()=>{});
  claude.use('db').then(x=>{if(!x)return;db=x;for(const j of J)try{db.collection(j).onSnapshot(s=>{const n={};for(const q of s.docs)n[q.id]=q.data();d[j]=n;orang();ubah()},()=>{})}catch(e){}ubah()}).catch(()=>{});
  claude.use('room').then(r=>{if(!r)return;room=r;try{r.onPeers(ps=>{dengan=(Array.isArray(ps)?ps:Object.values(ps||{})).map(q=>({id:q.userId||q.id||'',anda:!!q.you,s:q.presence||q.state||q.data||{}}));orang();ubah()})}catch(e){}hadir()}).catch(()=>{})};
 const hadir=()=>{if(room)try{room.presence({p:S.p||'',m:S.mode})}catch(e){}};
 const id=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,6);
 return{d,hidup,hadir,taruh,id,bersama:()=>!!db,aku:()=>aku||'lokal',nama:i=>i==='lokal'||!i?'di perangkat ini':(i===aku?'lu':profil[i]&&profil[i].n||'anggota tim'),profil:i=>profil[i],
  hadirDi:p=>dengan.filter(x=>x.s&&x.s.p===p),
  catatan:(p,g)=>Object.entries(d.catatan).map(([i,x])=>({id:i,...x})).filter(x=>x.p===p&&(!g||x.g===g)).sort((a,b)=>b.at-a.at),
  ditandai:k=>d.cek[k]&&d.cek[k].on?d.cek[k]:null,tandai:k=>taruh('cek',k,{on:!(d.cek[k]&&d.cek[k].on),oleh:aku||'lokal',at:Date.now()}),
  peran:(p,k)=>(d.peran[p+'-'+k]||{}).nama||'',putus:k=>d.putus[k]}})();
const kapan=t=>{const s=(Date.now()-t)/6e4;return s<1?'barusan':s<60?`${Math.round(s)} menit lalu`:s<1440?`${Math.round(s/60)} jam lalu`:new Date(t).toLocaleDateString('id-ID',{day:'numeric',month:'short'})};
const PERAN=[['arsitek','Arsitek'],['struktur','Struktur'],['rab','RAB'],['mep','MEP'],['lapangan','Site manager'],['prinsipal','Prinsipal']];
