/* ruang.js: baca ruang dan garis denah tiap lantai langsung dari model 3D, tanpa atribut apa pun di SketchUp.
   Satuan cm, sumbu model (x, y, z ke atas). Dipakai di peramban dan di Node (skills/serasa-os/scripts/ruang.cjs). */
const Ruang=(()=>{
const SEL=5,MEP=['plumbing','listrik','mep','ac','hydrant'],BUKAN=[...MEP,'perabot','sanitair','luar','urugan','pondasi','bore','rangka'];
/* ---------- segitiga dari berkas model terbitan ---------- */
const urai=(m,teks=globalThis.atob)=>{const s=teks(m.b),bin=new Uint8Array(s.length);for(let i=0;i<s.length;i++)bin[i]=s.charCodeAt(i);const pos=new Int16Array(bin.buffer,0,m.np/2),idx=new Uint16Array(bin.buffer.slice(m.np)),o=[];let pv=0,pi=0;
 for(const[i,,nv,ni]of m.ch){const t=new Float32Array(ni*3);for(let k=0;k<ni;k++){const v=(idx[pi+k]+pv)*3;for(let q=0;q<3;q++)t[k*3+q]=m.o[q]+pos[v+q]*m.u}o.push([i,t]);pv+=nv;pi+=ni}return o};
/* ---------- lantai: pelat dan lantai yang ada dinding di atasnya ---------- */
const lantai=(E,L0=0)=>{const L=[];
 for(const e of E){if(!e||!e.b||!['lantai','plat','sloof'].includes(e.c))continue;const a=(e.b[3]-e.b[0])*(e.b[4]-e.b[1]),z=e.b[5];if(e.c!=='sloof'&&a<1e4)continue;const g=L.find(x=>Math.abs(x.z-z)<90),w=e.c==='sloof'?1:a*(e.c==='lantai'?1.5:1);if(g){g.w+=w;if(w>g.m){g.m=w;g.z=z}}else L.push({z,w,m:w})}
 const o=L.filter(x=>E.some(e=>e&&e.c==='dinding'&&e.b&&e.b[2]<x.z+80&&e.b[5]>x.z+150)).map(x=>x.z).sort((a,b)=>a-b);return o.length?o:[L0]};
/* garis potong segitiga di ketinggian z */
const iris=(T,E,z,pakai)=>{const o=[];for(const[i,t]of T){const e=E[i];if(!e||!pakai(e))continue;for(let k=0;k<t.length;k+=9){const h=[t[k+2]-z,t[k+5]-z,t[k+8]-z];if((h[0]>0)===(h[1]>0)&&(h[1]>0)===(h[2]>0))continue;const p=[];for(let a=0;a<3;a++){const b=(a+1)%3;if((h[a]>0)===(h[b]>0))continue;const f=h[a]/(h[a]-h[b]);p.push(t[k+a*3]+(t[k+b*3]-t[k+a*3])*f,t[k+a*3+1]+(t[k+b*3+1]-t[k+a*3+1])*f)}if(p.length===4&&Math.hypot(p[0]-p[2],p[1]-p[3])>.3)o.push([...p,e.c])}}return o};
/* ruang satu lantai: dinding diiris setinggi 130 cm dan 225 cm (di atas daun pintu, supaya lubang pintu tertutup),
   lalu daerah yang terkurung dipisah satu-satu. Yang tidak punya lantai (void) dan celah sempit dibuang. */
const bacaLantai=(T,E,z)=>{const pakai=e=>!BUKAN.includes(e.c)&&e.c!=='tangga',D1=iris(T,E,z+130,pakai),S=[...D1,...iris(T,E,z+225,e=>pakai(e)&&e.c!=='atap')];if(!S.length)return{z,denah:[],ruang:[],di:()=>0};
 let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;for(const s of S){x0=Math.min(x0,s[0],s[2]);x1=Math.max(x1,s[0],s[2]);y0=Math.min(y0,s[1],s[3]);y1=Math.max(y1,s[1],s[3])}x0-=3*SEL;y0-=3*SEL;
 const w=Math.ceil((x1-x0)/SEL)+4,h=Math.ceil((y1-y0)/SEL)+4,G=new Int16Array(w*h),F=new Uint8Array(w*h),sel=(x,y)=>Math.floor((y-y0)/SEL)*w+Math.floor((x-x0)/SEL);
 for(const s of S){const n=Math.ceil(Math.hypot(s[2]-s[0],s[3]-s[1])/(SEL*.45))+1;for(let k=0;k<=n;k++)G[sel(s[0]+(s[2]-s[0])*k/n,s[1]+(s[3]-s[1])*k/n)]=-1}
 /* permukaan yang bisa diinjak di sekitar elevasi lantai ini */
 for(const[i,t]of T){const e=E[i];if(!e||MEP.includes(e.c)||['perabot','sanitair'].includes(e.c))continue;for(let k=0;k<t.length;k+=9){const zs=[t[k+2],t[k+5],t[k+8]],lo=Math.min(...zs),hi=Math.max(...zs);if(lo<z-60||hi>z+45||hi-lo>12)continue;
   const X=[t[k],t[k+3],t[k+6]],Y=[t[k+1],t[k+4],t[k+7]],d=(X[1]-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(Y[1]-Y[0]);if(Math.abs(d)<1)continue;const a=Math.max(0,Math.floor((Math.min(...X)-x0)/SEL)),b=Math.min(w-1,Math.ceil((Math.max(...X)-x0)/SEL)),c=Math.max(0,Math.floor((Math.min(...Y)-y0)/SEL)),g=Math.min(h-1,Math.ceil((Math.max(...Y)-y0)/SEL));
   for(let q=c;q<=g;q++)for(let p=a;p<=b;p++){const x=x0+(p+.5)*SEL,y=y0+(q+.5)*SEL,u=((x-X[0])*(Y[2]-Y[0])-(X[2]-X[0])*(y-Y[0]))/d,v=((X[1]-X[0])*(y-Y[0])-(x-X[0])*(Y[1]-Y[0]))/d;if(u>=-.02&&v>=-.02&&u+v<=1.02)F[q*w+p]=1}}}
 const isi=(m,n)=>{const st=[m],o=[];G[m]=n;while(st.length){const c=st.pop();o.push(c);const p=c%w;for(const q of[p?c-1:-1,p<w-1?c+1:-1,c-w,c+w])if(q>=0&&q<w*h&&!G[q]){G[q]=n;st.push(q)}}return o};
 isi(0,-2);const R=[];
 for(let m=0;m<w*h;m++){if(G[m])continue;const n=R.length+1,C=isi(m,n),luas=C.length*SEL*SEL/1e4,inj=C.reduce((s,c)=>s+F[c],0)/C.length;const buang=()=>{for(const c of C)G[c]=-3};if(luas<1.2||inj<.5){buang();continue}
  /* titik paling lega: sel berlantai yang paling jauh dari dinding */
  const jr=new Map();let gel=C.filter(c=>G[c-1]!==n||G[c+1]!==n||G[c-w]!==n||G[c+w]!==n);for(const c of gel)jr.set(c,1);let t=gel[0],tj=0;while(gel.length){const L=[];for(const c of gel){const j=jr.get(c);if(F[c]&&j>tj){tj=j;t=c}for(const q of[c-1,c+1,c-w,c+w])if(G[q]===n&&!jr.has(q)){jr.set(q,j+1);L.push(q)}}gel=L}
  if(tj*SEL<35){buang();continue}
  R.push({n,luas:Math.round(luas*10)/10,x:Math.round(x0+(t%w+.5)*SEL),y:Math.round(y0+(Math.floor(t/w)+.5)*SEL)})}
 R.sort((a,b)=>b.luas-a.luas);return{z,denah:D1,ruang:R,di:(x,y)=>{const p=Math.floor((x-x0)/SEL),q=Math.floor((y-y0)/SEL);if(p<0||q<0||p>=w||q>=h)return 0;const v=G[q*w+p];return v>0?v:0}}};
/* nama: titik nama dari PA [nama, x, y, lantai]. Satu ruang terbuka boleh punya beberapa nama (dapur, keluarga).
   Ruang tanpa nama tetap keluar dengan nama sementara, ditebak dari isinya. */
const beriNama=(L,l,E,titik=[])=>{const o=[],P=titik.filter(t=>(t[3]||0)===l),isi=(r,f)=>E.some(e=>e&&e.b&&f(e)&&Math.abs(e.b[2]-L.z)<130&&L.di((e.b[0]+e.b[3])/2,(e.b[1]+e.b[4])/2)===r.n);let k=0;
 for(const r of L.ruang){const A=P.filter(t=>L.di(t[1],t[2])===r.n);if(A.length)for(const[n,x,y]of A)o.push({n,x,y,g:r.n,luas:A.length>1?null:r.luas});else{const n=isi(r,e=>e.c==='sanitair'&&/KJ|kloset|closet|jongkok|WC/i.test((e.t||'')+' '+(e.n||'')))?'Kamar mandi':isi(r,e=>e.c==='tangga')&&r.luas<8?'Ruang tangga':null;o.push({n:n||`Ruang ${++k}`,x:r.x,y:r.y,g:r.n,luas:r.luas,sementara:1})}}
 for(const[n,x,y]of P)if(!L.di(x,y))o.push({n,x,y,g:0,luas:null});return o};
return{urai,lantai,iris,bacaLantai,beriNama}})();
if(typeof module!=='undefined')module.exports=Ruang;
