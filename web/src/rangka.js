/* rangka.js: analisis rangka ruang elastis linier (kekakuan langsung, matriks pita) + pembebanan SNI 1727/1726 + cek SNI 2847.
   Satuan: kN, m. Tanpa ketergantungan. Dipakai di peramban dan di Node (uji/uji_rangka.mjs). */
const Rangka=(()=>{
const PNL=(fc,retak)=>{const E=4700*Math.sqrt(fc)*1000;return{E,G:E/2.4}};
/* penampang: b sejajar sumbu-y lokal, h sejajar sumbu-z lokal (tegak untuk balok) */
const penampang=(fc)=>{const B=PNL(fc),seg=(b,h,r,g)=>({...B,A:b*h,Iy:r*b*h**3/12,Iz:r*h*b**3/12,J:.2*b*h*Math.min(b,h)**2,b,h,w:24*b*h,beton:1,n:g}),S={E:2e8,G:7.7e7};
 return{K15:seg(.15,.15,.7,'Kolom 15/15'),RB15:seg(.15,.15,.35,'Ring 15/15'),RB10:seg(.1,.15,.35,'Ring 10/15'),
 C10:{...S,A:157e-6,Iy:14.9e-8,Iz:2.6e-8,J:6e-9,S:3.97e-6,w:157e-6*77,baja:1,n:'C75×1,0'},C075:{...S,A:118e-6,Iy:11.3e-8,Iz:2e-8,J:4e-9,S:3.01e-6,w:118e-6*77,baja:1,n:'C75×0,75'},
 '2C10':{...S,A:314e-6,Iy:29.8e-8,Iz:23.3e-8,J:2e-7,S:7.95e-6,w:314e-6*77,baja:1,n:'2C75×1,0'},RENG:{...S,A:60e-6,Iy:.7e-8,Iz:.7e-8,J:1e-9,w:60e-6*77,n:'Reng'},
 KAKU:{...S,A:2e-3,Iy:4e-6,Iz:4e-6,J:4e-6,w:0,n:'Sambungan'},DDG:{E:1.5e6,G:6e5,A:.075,Iy:1e-4,Iz:1e-4,J:1e-4,w:0,n:'Gunungan'}}};
const sumbu=(p,q)=>{const d=[q[0]-p[0],q[1]-p[1],q[2]-p[2]],L=Math.hypot(...d),x=d.map(v=>v/L),r=Math.abs(x[2])>.95?[1,0,0]:[0,0,1];let y=[r[1]*x[2]-r[2]*x[1],r[2]*x[0]-r[0]*x[2],r[0]*x[1]-r[1]*x[0]];const n=Math.hypot(...y);y=y.map(v=>v/n);const z=[x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0]];return{L,R:[x,y,z]}};
const kLokal=(s,L)=>{const k=Array.from({length:12},()=>new Float64Array(12)),a=s.E*s.A/L,t=s.G*s.J/L,f=(I,u,r,g)=>{const c=s.E*I/L**3,A=12*c,B=6*c*L,C=4*c*L*L,D=2*c*L*L;const set=(i,j,v)=>{k[i][j]+=v;if(i!==j)k[j][i]+=v};set(u,u,A);set(u+6,u+6,A);set(u,u+6,-A);set(u,r,g*B);set(u,r+6,g*B);set(u+6,r,-g*B);set(u+6,r+6,-g*B);set(r,r,C);set(r+6,r+6,C);set(r,r+6,D)};
 k[0][0]=k[6][6]=a;k[0][6]=k[6][0]=-a;k[3][3]=k[9][9]=t;k[3][9]=k[9][3]=-t;f(s.Iz,1,5,1);f(s.Iy,2,4,-1);return k};
/* lepas momen ujung: bit 1 = ujung awal, bit 2 = ujung akhir (kondensasi statis) */
const lepas=(k,f,l)=>{const D=[];if(l&1)D.push(4,5);if(l&2)D.push(10,11);for(const d of D){const p=k[d][d];if(Math.abs(p)<1e-12)continue;const row=Float64Array.from(k[d]),fd=f.map(v=>v[d]);for(let i=0;i<12;i++){const c=k[i][d]/p;if(!c)continue;for(let j=0;j<12;j++)k[i][j]-=c*row[j];f.forEach((v,q)=>v[i]-=c*fd[q])}for(let i=0;i<12;i++)k[i][d]=k[d][i]=0;f.forEach(v=>v[d]=0)}};
/* ---------- pelat sebagai diafragma (membran sebidang, setengah kaku) ----------
   Bentuk pelat dari model apa adanya: lubang void dan tangga ikut, bagian yang terpisah tidak saling menahan.
   Membran elemen persegi 20 cm dengan kekakuan retak, dipadatkan ke simpul rangka yang menempel di pelat.
   Yang ditahan cuma geser mendatar (x, y). Beban tegak dan putaran tetap dipikul balok dan kolom sepenuhnya. */
const RETAK_PELAT=.25,SEL_D=.2;
const diafragma=(S,M,retak=RETAK_PELAT)=>{const L0=S.L0||0,P=(S.pelat||[]).filter(p=>p.petak&&p.petak.length),out=[],tingkat=[];
 for(const p of P){const z=(p.z-L0)/100,g=tingkat.find(q=>Math.abs(q.z-z)<.15);if(g)g.p.push(p);else tingkat.push({z,p:[p]})}
 const E=4700*Math.sqrt(S.bahan.fc)*1000*retak,nu=.2,kons=1e8;
 /* kekakuan elemen persegi tegangan bidang, sisi sama, tebal 1, E = 1; simpul berlawanan jarum jam */
 const kE=(()=>{const k=[1/2-nu/6,1/8+nu/8,-1/4-nu/12,-1/8+3*nu/8,-1/4+nu/12,-1/8-nu/8,nu/6,1/8-3*nu/8],c=1/(1-nu*nu),I=[[0,1,2,3,4,5,6,7],[1,0,7,6,5,4,3,2],[2,7,0,5,6,3,4,1],[3,6,5,0,7,2,1,4],[4,5,6,7,0,1,2,3],[5,4,3,2,1,0,7,6],[6,3,4,1,2,7,0,5],[7,2,1,4,3,6,5,0]];return I.map(r=>r.map(i=>c*k[i]))})();
 for(const g of tingkat){const t=Math.min(...g.p.map(p=>p.t)),R=g.p.flatMap(p=>p.petak.map(([y,a,b])=>[y/100,a/100-.05,b/100+.05]));let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;for(const[y,a,b]of R){x0=Math.min(x0,a);x1=Math.max(x1,b);y0=Math.min(y0,y-.05);y1=Math.max(y1,y+.05)}
  const nx=Math.ceil((x1-x0)/SEL_D-1e-6),ny=Math.ceil((y1-y0)/SEL_D-1e-6),isi=new Float64Array(nx*ny);for(const[y,a,b]of R)for(let x=a+.05;x<b;x+=.1)isi[Math.min(ny-1,Math.floor((y-y0)/SEL_D))*nx+Math.min(nx-1,Math.floor((x-x0)/SEL_D+1e-9))]+=.25;
  /* bagian yang tersambung lewat sisi sel */
  const bag=new Int32Array(nx*ny);let nb=0;for(let s=0;s<nx*ny;s++){if(isi[s]<.5||bag[s])continue;nb++;const st=[s];bag[s]=nb;while(st.length){const c=st.pop(),x=c%nx;for(const q of[x?c-1:-1,x<nx-1?c+1:-1,c-nx,c+nx])if(q>=0&&q<nx*ny&&isi[q]>=.5&&!bag[q]){bag[q]=nb;st.push(q)}}}
  for(let b=1;b<=nb;b++){const no=new Map(),sudut=(x,y)=>y*(nx+1)+x,sel=[];for(let y=0;y<ny;y++)for(let x=0;x<nx;x++)if(bag[y*nx+x]===b)sel.push([x,y]);const T=new Set();for(const[x,y]of sel)for(const q of[sudut(x,y),sudut(x+1,y),sudut(x+1,y+1),sudut(x,y+1)])T.add(q);
   /* nomor simpul mengikuti sisi pendek supaya pitanya sempit */
   const lebar=nx<ny,U=[...T].sort((p,q)=>{const px=p%(nx+1),py=Math.floor(p/(nx+1)),qx=q%(nx+1),qy=Math.floor(q/(nx+1));return lebar?py-qy||px-qx:px-qx||py-qy});U.forEach((q,i)=>no.set(q,i));
   const tp=[];M.simpul.forEach((p,i)=>{if(Math.abs(p[2]-g.z)>.15)return;let d=.3,n=-1;const cx=Math.round((p[0]-x0)/SEL_D),cy=Math.round((p[1]-y0)/SEL_D);for(let y=cy-1;y<=cy+1;y++)for(let x=cx-1;x<=cx+1;x++){if(x<0||y<0||x>nx||y>ny)continue;const q=no.get(sudut(x,y));if(q===undefined)continue;const j=Math.hypot(x0+x*SEL_D-p[0],y0+y*SEL_D-p[1]);if(j<d){d=j;n=q}}if(n>=0)tp.push([i,n])});
   if(tp.length<2)continue;
   const N=U.length*2,el=sel.map(([x,y])=>[sudut(x,y),sudut(x+1,y),sudut(x+1,y+1),sudut(x,y+1)].map(q=>no.get(q)));let w=0;for(const e of el)w=Math.max(w,Math.max(...e)-Math.min(...e));w=(w+1)*2;const K=new Float64Array(N*w);
   for(const e of el)for(let i=0;i<8;i++)for(let j=0;j<8;j++){const a=e[i>>1]*2+(i&1),c=e[j>>1]*2+(j&1);if(c<=a)K[a*w+a-c]+=E*t*kE[i][j]}
   for(const[,n]of tp)for(let q=0;q<2;q++)K[(n*2+q)*w]+=kons;
   for(let i=0;i<N;i++){const lo=Math.max(0,i-w+1);for(let j=lo;j<=i;j++){let s=K[i*w+i-j];for(let p=Math.max(lo,j-w+1);p<j;p++)s-=K[i*w+i-p]*K[j*w+j-p];if(i===j)K[i*w]=Math.sqrt(s);else K[i*w+i-j]=s/K[j*w]}}
   /* S = kons I - kons^2 K^-1 di titik temu, jadi tidak perlu mengubah matriks rangkanya */
   const m=tp.length*2,k=Array.from({length:m},()=>new Float64Array(m)),X=[];for(let c=0;c<m;c++){const x=new Float64Array(N);x[tp[c>>1][1]*2+(c&1)]=1;for(let i=0;i<N;i++){let s=x[i];for(let p=Math.max(0,i-w+1);p<i;p++)s-=K[i*w+i-p]*x[p];x[i]=s/K[i*w]}for(let i=N-1;i>=0;i--){let s=x[i];for(let p=i+1;p<Math.min(N,i+w);p++)s-=K[p*w+p-i]*x[p];x[i]=s/K[i*w]}X.push(x);for(let r=0;r<m;r++)k[r][c]=(r===c?kons:0)-kons*kons*x[tp[r>>1][1]*2+(r&1)]}
   /* geser sebidang tiap elemen (kN/m) dari perpindahan titik temu u: [ux,uy] per simpul */
   const geser=u=>{const d=new Float64Array(N);for(let c=0;c<m;c++)if(u[c]){const x=X[c],f=kons*u[c];for(let i=0;i<N;i++)d[i]+=f*x[i]}const G=E/(2*(1+nu))*t;return el.map((e,i)=>{const v=q=>d[e[q]*2+1],h=q=>d[e[q]*2];return{x:x0+(sel[i][0]+.5)*SEL_D,y:y0+(sel[i][1]+.5)*SEL_D,v:G*((h(3)+h(2)-h(0)-h(1))+(v(1)+v(2)-v(0)-v(3)))/(2*SEL_D)}})};
   out.push({z:g.z,t,luas:sel.length*SEL_D*SEL_D,simpul:tp.map(q=>q[0]),k,geser})}}
 return out};
/* model: {simpul:[[x,y,z] m], batang:[{a,b,s,l}], tumpuan:[[i,'jepit'|'sendi']]}
   kasus: [{q:[[batang,[qx,qy,qz] global kN/m]], p:[[simpul,[Fx,Fy,Fz]]]}] */
const selesai=(M,PN,kasus)=>{const n=M.simpul.length,U=M.simpul.map((p,i)=>i).sort((a,b)=>M.simpul[a][1]-M.simpul[b][1]||M.simpul[a][0]-M.simpul[b][0]||a-b),pos=new Int32Array(n);U.forEach((v,i)=>pos[v]=i);
 let w=0;for(const m of M.batang)w=Math.max(w,Math.abs(pos[m.a]-pos[m.b]));w=(w+1)*6;const N=n*6,K=new Float64Array(N*w),F=kasus.map(()=>new Float64Array(N)),el=[];
 M.batang.forEach((m,im)=>{const s=PN[m.s],{L,R}=sumbu(M.simpul[m.a],M.simpul[m.b]),k=kLokal(s,L),f=kasus.map(c=>{const v=new Float64Array(12);for(const[j,q]of c.q)if(j===im){const u=R.map(r=>r[0]*q[0]+r[1]*q[1]+r[2]*q[2]);v[0]-=u[0]*L/2;v[6]-=u[0]*L/2;v[1]-=u[1]*L/2;v[7]-=u[1]*L/2;v[5]-=u[1]*L*L/12;v[11]+=u[1]*L*L/12;v[2]-=u[2]*L/2;v[8]-=u[2]*L/2;v[4]+=u[2]*L*L/12;v[10]-=u[2]*L*L/12}return v});
  lepas(k,f,m.l||0);const dof=[];for(const e of[m.a,m.b])for(let q=0;q<6;q++)dof.push(pos[e]*6+q);const T=(i,j)=>{const b=(i/3)|0;return((j/3)|0)===b?R[i%3][j%3]:0};
  const g=Array.from({length:12},()=>new Float64Array(12));for(let i=0;i<12;i++)for(let j=0;j<12;j++){let v=0;for(let p=((i/3)|0)*3;p<((i/3)|0)*3+3;p++)for(let q=((j/3)|0)*3;q<((j/3)|0)*3+3;q++)v+=T(p,i)*k[p][q]*T(q,j);g[i][j]=v}
  for(let i=0;i<12;i++){const a=dof[i];for(let j=0;j<12;j++){const b=dof[j];if(b<=a)K[a*w+(a-b)]+=g[i][j]}f.forEach((v,c)=>{let s1=0;const b=((i/3)|0)*3;for(let p=b;p<b+3;p++)s1+=T(p,i)*v[p];F[c][a]-=s1})}
  el.push({L,R,k,f,dof,T})});
 kasus.forEach((c,i)=>{for(const[j,p]of c.p||[])for(let q=0;q<3;q++)F[i][pos[j]*6+q]+=p[q]});
 const beban=F.map(f=>Float64Array.from(f)),jepit=new Uint8Array(N);for(const[i,t]of M.tumpuan)for(let q=0;q<(t==='sendi'?3:6);q++)jepit[pos[i]*6+q]=1;
 for(let i=0;i<N;i++)if(i%6>2)K[i*w]+=1e-5;const K0=Float64Array.from(K);for(let i=0;i<N;i++){if(jepit[i]){for(let j=0;j<w;j++){K[i*w+j]=0;if(i+j<N)K[(i+j)*w+j]=0}K[i*w]=1;F.forEach(f=>f[i]=0)}else if(K[i*w]<1e-9)K[i*w]=1}
 for(let i=0;i<N;i++){const lo=Math.max(0,i-w+1);for(let j=lo;j<=i;j++){let s=K[i*w+(i-j)];const l2=Math.max(lo,j-w+1);for(let p=l2;p<j;p++)s-=K[i*w+(i-p)]*K[j*w+(j-p)];if(i===j){if(s<=0)throw Error('rangka tidak stabil di simpul '+U[(i/6)|0]+' arah '+i%6);K[i*w]=Math.sqrt(s)}else K[i*w+(i-j)]=s/K[j*w]}}
 const maju=(f,dari=0)=>{const x=Float64Array.from(f);for(let i=dari;i<N;i++){const o=i*w+i;let s=x[i];for(let p=Math.max(dari,i-w+1);p<i;p++)s-=K[o-p]*x[p];x[i]=s/K[i*w]}return x},
  mundur=f=>{const x=Float64Array.from(f);for(let i=N-1;i>=0;i--){const o=i*w+i,v=x[i]/=K[i*w];for(let p=Math.max(0,i-w+1);p<i;p++)x[p]-=K[o-p]*v}return x};
 const Y=F.map(f=>maju(f)),X0=Y.map(mundur);
 /* pelat ditambahkan lewat rumus Woodbury: matriks rangka tetap sempit, dan hasil tanpa pelat ikut tersedia */
 const X=(()=>{const dia=M.diafragma||[];if(!dia.length)return X0;const s=dia.flatMap(d=>d.simpul.flatMap(i=>[pos[i]*6,pos[i]*6+1])),m=s.length,nx=X0.length,V=s.map(a=>{const f=new Float64Array(N);f[a]=1;return maju(f,a)}),C=Array.from({length:m},()=>new Float64Array(m)),A=Array.from({length:m},(_,i)=>{const r=new Float64Array(m+nx);r[i]=1;return r});
  for(let i=0;i<m;i++)for(let j=0;j<=i;j++){const a=V[i],b=V[j];let v=0;for(let q=Math.max(s[i],s[j]);q<N;q++)v+=a[q]*b[q];C[i][j]=C[j][i]=v}
  let o=0;for(const d of dia){const n=d.k.length;for(let i=0;i<n;i++){const r=A[o+i];for(let p=0;p<n;p++){const v=d.k[i][p],c=C[o+p];for(let j=0;j<m;j++)r[j]+=v*c[j];for(let j=0;j<nx;j++)r[m+j]+=v*X0[j][s[o+p]]}}o+=n}
  for(let i=0;i<m;i++){let b=i;for(let r=i+1;r<m;r++)if(Math.abs(A[r][i])>Math.abs(A[b][i]))b=r;[A[i],A[b]]=[A[b],A[i]];const p=A[i];for(let r=i+1;r<m;r++){const q=A[r],c=q[i]/p[i];if(c)for(let j=i;j<m+nx;j++)q[j]-=c*p[j]}}
  for(let i=m-1;i>=0;i--)for(let c=0;c<nx;c++){let v=A[i][m+c];for(let j=i+1;j<m;j++)v-=A[i][j]*A[j][m+c];A[i][m+c]=v/A[i][i]}
  return Y.map((y,c)=>{const g=Float64Array.from(y);for(let j=0;j<m;j++){const v=A[j][m+c],z=V[j];for(let i=s[j];i<N;i++)g[i]-=v*z[i]}return mundur(g)})})();
 const hasil=X=>({w:w/6,pos,
  u:(c,i)=>X[c].subarray(pos[i]*6,pos[i]*6+6),
  reaksi:(c,i)=>{const r=new Float64Array(6);for(let q=0;q<6;q++){const a=pos[i]*6+q;let s=0;for(let j=Math.max(0,a-w+1);j<Math.min(N,a+w);j++)s+=(j<=a?K0[a*w+(a-j)]:K0[j*w+(j-a)])*X[c][j];r[q]=s-beban[c][a]}return r},
  /* gaya ujung lokal lalu nilai di ns titik: N tarik +, V, M */
  gaya:(c,im,ns=9)=>{const e=el[im],x=X[c],d=new Float64Array(12);for(let i=0;i<12;i++){const b=((i/3)|0)*3;for(let j=b;j<b+3;j++)d[i]+=e.T(i,j)*x[e.dof[j]]}const f=Float64Array.from(e.f[c]);for(let i=0;i<12;i++)for(let j=0;j<12;j++)f[i]+=e.k[i][j]*d[j];
   let q=[0,0,0];for(const[j,g]of kasus[c].q)if(j===im)q=q.map((v,r)=>v+e.R[r][0]*g[0]+e.R[r][1]*g[1]+e.R[r][2]*g[2]);const o=[];for(let i=0;i<ns;i++){const t=e.L*i/(ns-1);o.push({x:t,N:-f[0]-q[0]*t,Vy:-f[1]-q[1]*t,Vz:-f[2]-q[2]*t,T:-f[3],My:-f[4]-f[2]*t-q[2]*t*t/2,Mz:-f[5]+f[1]*t+q[1]*t*t/2})}return o},L:im=>el[im].L,R:im=>el[im].R});return{...hasil(X),tanpaPelat:hasil(X0)}};
/* ---------- beban ---------- */
const BAWAAN={Lr:0,v:32,ss:.968,situs:'SD',Rs:3,Ie:1,asbes:.11,rangka:.03,hebel:6.5,acian:.1,qa:100,arah:'x'};
const KOMBO=[['1,4D',{D:1.4}],['1,2D + 1,6Lr + 0,5W',{D:1.2,L:1.6,W:.5}],['1,2D + 1,0W + 0,5Lr',{D:1.2,W:1,L:.5}],['0,9D + 1,0W',{D:.9,W:1}],['1,2D + 1,0E',{D:1.2,E:1}],['0,9D − 1,0E',{D:.9,E:-1}]];
/* beban hidup atap tereduksi, SNI 1727:2020 4.8.2 */
const lrAtap=(sudut,At)=>{const R1=At<=18.58?1:At<55.74?1.2-.011*At:.6,F=12*Math.tan(sudut*Math.PI/180),R2=F<=4?1:F<12?1.2-.05*F:.6;return Math.max(.58,Math.min(.96,.96*R1*R2))};
/* koefisien situs Fa, SNI 1726:2019 Tabel 6 */
const FA={SB:[.9,.9,.9,.9,.9,.9],SC:[1.3,1.3,1.2,1.2,1.2,1.2],SD:[1.6,1.4,1.2,1.1,1,1],SE:[2.4,1.7,1.3,1.1,.9,.8]},fa=(ss,k)=>{const x=[.25,.5,.75,1,1.25,1.5],y=FA[k];if(ss<=x[0])return y[0];for(let i=1;i<6;i++)if(ss<=x[i])return y[i-1]+(y[i]-y[i-1])*(ss-x[i-1])/(x[i]-x[i-1]);return y[5]};
const gempa=P=>{const Fa=fa(P.ss,P.situs),sds=2/3*Fa*P.ss;return{Fa,sds,cs:Math.max(.044*sds*P.Ie,.01,sds/(P.Rs/P.Ie))}};
const bebanRumah=(S,M,PN,P)=>{const gm=gempa(P);const c={D:{q:[],p:[]},L:{q:[],p:[]},W:{q:[],p:[]},E:{q:[],p:[]}},rin={},tambah=(k,v)=>rin[k]=(rin[k]||0)+v,massa=new Float64Array(M.simpul.length),Lb=m=>{const a=M.simpul[m.a],b=M.simpul[m.b];return Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2])};
 M.batang.forEach((m,i)=>{const w=PN[m.s].w;if(!w)return;const L=Lb(m);c.D.q.push([i,[0,0,-w]]);tambah(PN[m.s].beton?'Beton rangka':'Baja ringan',w*L);massa[m.a]+=w*L/2;massa[m.b]+=w*L/2});
 const q=.613*.57*.85*P.v**2/1000,lr={kiri:P.Lr||lrAtap(S.sudut.kiri,10),kanan:P.Lr||lrAtap(S.sudut.kanan,10)},WA={};
 for(const[i,sisi,k,w]of S.atap){const m=M.batang[i],a=M.simpul[m.a],b=M.simpul[m.b],L=Lb(m),t=w/100,dx=Math.abs(b[0]-a[0]),cos=dx/L,sin=Math.abs(b[2]-a[2])/L,g=(P.asbes+P.rangka)*t;c.D.q.push([i,[0,0,-g]]);tambah('Asbes, reng, foil',g*L);massa[m.a]+=g*L/2;massa[m.b]+=g*L/2;
  c.L.q.push([i,[0,0,-lr[sisi]*t*cos]]);tambah('Hidup atap',lr[sisi]*t*dx);
  const cp=sisi==='kiri'?-.3:-.6,p=q*(.85*cp-.18)*t,nx=sisi==='kiri'?-sin:sin;c.W.q.push([i,[-p*nx,0,-p*cos]]);tambah('Angin atap',Math.abs(p)*L)}
 for(const[i,atas,bawah,t]of S.dinding){const m=M.batang[i],L=Lb(m),g=P.hebel*t+P.acian,w=g*atas;if(w){c.D.q.push([i,[0,0,-w]]);tambah('Gunungan hebel',w*L)}const mm=g*(atas+bawah/2)*L;massa[m.a]+=mm/2;massa[m.b]+=mm/2;tambah('_massa dinding',mm);
  const a=M.simpul[m.a],b=M.simpul[m.b];if(Math.abs(a[0]-b[0])<.01){const kiri=a[0]<1.5,pw=q*(kiri?.8*.85+.18:.5*.85-.18)*(bawah/2+atas);if(a[2]>2.3||kiri){c.W.q.push([i,[Math.max(0,pw),0,0]]);tambah('Angin dinding',Math.max(0,pw)*L)}}}
 let W=0;massa.forEach((g,i)=>{if(M.simpul[i][2]>1.2)W+=g});const V=gm.cs*W;massa.forEach((g,i)=>{if(M.simpul[i][2]>1.2&&g){const f=gm.cs*g;c.E.p.push([i,P.arah==='x'?[f,.3*f,0]:[.3*f,f,0]])}});
 return{kasus:c,rin,lr,q,W,V,massa,gm}};
const keMeter=S=>({simpul:S.simpul.map(p=>[p[0]/100,p[1]/100,(p[2]-S.L0)/100]),batang:S.batang.map(m=>({...m})),tumpuan:S.tumpuan});
const hitung=(S,P)=>{P={...BAWAAN,...P};const M=keMeter(S),PN=penampang(S.bahan.fc),B=bebanRumah(S,M,PN,P),nama=['D','L','W','E'],ks=nama.map(k=>B.kasus[k]),R=selesai(M,PN,ks),ns=9,G=M.batang.map((_,i)=>ks.map((_,c)=>R.gaya(c,i,ns)));
 const kom=KOMBO.map(([n,f])=>({n,f:nama.map(k=>f[k]||0)})),gab=(i,k)=>{const f=kom[k].f,o=[];for(let q=0;q<ns;q++){const r={x:G[i][0][q].x};for(const j of['N','Vy','Vz','T','My','Mz'])r[j]=f.reduce((s,v,c)=>s+v*G[i][c][q][j],0);o.push(r)}return o};
 const reak=(i,f)=>{const r=new Float64Array(6);f.forEach((v,c)=>{if(v){const x=R.reaksi(c,i);for(let q=0;q<6;q++)r[q]+=v*x[q]}});return r};
 return{M,PN,B,R,P,gab,kom,reak,ns,lendut:(i,f)=>{const r=[0,0,0];f.forEach((v,c)=>{const u=R.u(c,i);for(let q=0;q<3;q++)r[q]+=v*u[q]});return r}}};
/* ---------- kapasitas beton, SNI 2847:2019 ---------- */
const kapBalok=(b,h,bh)=>{const d=h-(bh.selimut+bh.ds+bh.db/2)/1000,As=2*Math.PI*bh.db**2/4,a=As*bh.fy/(.85*bh.fc*b*1000),Mn=As*bh.fy*(d*1000-a/2)/1e6,Vc=.17*Math.sqrt(bh.fc)*b*1000*d*1000/1e3,Av=2*Math.PI*bh.ds**2/4,Vs=bh.s<=d*1000/2?Av*bh.fy*d*1000/bh.s/1e3:0;return{d,phiMn:.9*Mn,phiVn:.75*(Vc+Vs),Vc,Vs}};
/* interaksi kolom persegi 4 tulangan sudut: φMn untuk Pu (tekan +) */
const kapKolom=(b,h,bh,Pu)=>{const d1=(bh.selimut+bh.ds+bh.db/2),H=h*1000,B=b*1000,d2=H-d1,As=2*Math.PI*bh.db**2/4,b1=bh.fc<=28?.85:.65,pm=c=>{const a=Math.min(b1*c,H),Cc=.85*bh.fc*a*B,fs=d=>Math.max(-bh.fy,Math.min(bh.fy,600*(c-d)/c)),s1=fs(d1),s2=fs(d2),P=Cc+As*(s1+s2),Mm=Cc*(H/2-a/2)+As*s1*(H/2-d1)-As*s2*(d2-H/2),et=.003*(d2-c)/c,phi=et>=.005?.9:et<=bh.fy/2e5?.65:.65+.25*(et-bh.fy/2e5)/(.005-bh.fy/2e5);return[phi*P/1e3,phi*Mm/1e6]};
 const Po=.65*.8*(.85*bh.fc*(B*H-2*As)+2*As*bh.fy)/1e3;if(Pu>=Po)return{phiMn:0,Po};let lo=1,hi=3*H;for(let i=0;i<50;i++){const c=(lo+hi)/2;if(pm(c)[0]<Pu)lo=c;else hi=c}return{phiMn:Math.max(0,pm((lo+hi)/2)[1]),Po}};
const cek=(S,H)=>{const bh=S.bahan,out=[];H.M.batang.forEach((m,i)=>{const s=H.PN[m.s];if(!s.beton&&!s.baja)return;let best=null;for(let k=0;k<H.kom.length;k++)for(const g of H.gab(i,k)){let r,j;
   if(s.beton&&m.g==='kolom'){const x=kapKolom(s.b,s.h,bh,-g.N),y=x,mr=x.phiMn>0?Math.abs(g.My)/x.phiMn+Math.abs(g.Mz)/y.phiMn:9,v=kapBalok(s.b,s.h,bh),vr=Math.hypot(g.Vy,g.Vz)/v.phiVn;r=Math.max(mr,vr);j=mr>=vr?'P-M':'geser'}
   else if(s.beton){const v=kapBalok(s.b,s.h,bh),w=kapBalok(s.h,s.b,bh),mr=Math.abs(g.My)/v.phiMn+Math.abs(g.Mz)/w.phiMn,vr=Math.abs(g.Vz)/v.phiVn;r=Math.max(mr,vr);j=mr>=vr?'lentur':'geser'}
   else{const f=.9*.75*550e3;r=(Math.abs(g.N)/s.A+Math.abs(g.My)/s.S+Math.abs(g.Mz)/(s.Iz/.02))/f;j='tegangan'}
   if(!best||r>best.r)best={r,j,k,g}}
  out.push({i,...best})});return out};
/* tekanan tanah, beban layan D + Lr */
const tanah=(S,H)=>{const P=H.P,at=S.tumpuan,cari=(x,y)=>at.find(t=>Math.abs(t[3]-x)<1&&Math.abs(t[4]-y)<1),f=[1,1,0,0],out=[];for(const[n,pt,L,h,sl]of S.pondasi.menerus){const R=pt.reduce((s,[x,y])=>{const t=cari(x,y);return s+(t?H.reak(t[0],f)[2]:0)},0),dd=(P.hebel*.125+P.acian)*h,sf=24*.15*(sl==='S1'?.2:.15),pd=22*.1625;out.push({n,q:(R/L+dd+sf+pd)/S.pondasi.B,R,garis:dd+sf+pd,L,qa:P.qa})}
 for(const[n,[x,y]]of S.pondasi.setempat){const t=cari(x,y),R=t?H.reak(t[0],f)[2]:0;out.push({n,q:(R+22*.16*.4+24*.0225*.4)/.16,R,L:null,qa:P.qa})}return out};

/* ---------- gedung beton bertulang (data dari struktur.json jenis 'beton') ---------- */
const BAWAAN_G={L1:1.92,Ldak:1.92,Lkanopi:.96,Ltangga:1.92,sidl:1.2,sidlDak:1.2,dinding:.9,ss:.75,s1:.35,situs:'SD',Rs:3,Ie:1,rho:1,v:32,arah:'x',qTiang:0,Le:1};
const FV={SB:[.8,.8,.8,.8,.8,.8],SC:[1.5,1.5,1.5,1.5,1.5,1.4],SD:[2.4,2.2,2,1.9,1.8,1.7],SE:[4.2,3.3,2.8,2.4,2.2,2]},fv=(s1,k)=>{const x=[.1,.2,.3,.4,.5,.6],y=FV[k];if(s1<=x[0])return y[0];for(let i=1;i<6;i++)if(s1<=x[i])return y[i-1]+(y[i]-y[i-1])*(s1-x[i-1])/(x[i]-x[i-1]);return y[5]};
const CD={3:2.5,5:4.5,8:5.5},SISTEM={3:'rangka pemikul momen biasa',5:'rangka pemikul momen menengah',8:'rangka pemikul momen khusus'};
const kds=(sds,sd1)=>{const a=sds<.167?'A':sds<.33?'B':sds<.5?'C':'D',b=sd1<.067?'A':sd1<.133?'B':sd1<.2?'C':'D';return a>b?a:b};
const penampangG=(S)=>{const B=PNL(S.bahan.fc),o={};for(const[k,p]of Object.entries(S.penampang)){const r=p.g==='kolom'?.7:.35,b=p.b,h=p.h;if(p.g==='kaku'){o[k]={...B,A:b*h,Iy:b*h**3/12,Iz:h*b**3/12,J:.2*b*h*Math.min(b,h)**2,b,h,w:0,n:p.n,tipe:null,g:p.g,kaku:1};continue}o[k]={...B,A:b*h,Iy:r*b*h**3/12,Iz:r*h*b**3/12,J:.2*b*h*Math.min(b,h)**2,b,h,w:24*b*h,beton:1,n:p.n,tipe:p.tipe,g:p.g,r}}return o};
/* kasus 0 dan 1 (mati, hidup): lentur tegak balok diambil dari rangka tanpa pelat, supaya pelat tidak dianggap meringankan balok */
const tanpaBantuan=(M,B)=>{if(!(M.diafragma||[]).length)return B;const A=B.tanpaPelat;return{...B,gaya:(c,i,n)=>{const b=B.gaya(c,i,n);if(c>1||M.batang[i].g==='kolom'||M.batang[i].g==='kaku')return b;return A.gaya(c,i,n).map((q,j)=>({...q,Mz:b[j].Mz,Vy:b[j].Vy}))}}};
/* beban dasar satu proyek: bawaan, lalu lokasi gempa dan beban milik proyeknya sendiri (struktur.json: lokasi, beban). Yang ditulis pemanggil tetap menang */
const bebanG=S=>{const l=S.lokasi||{},o={...BAWAAN_G};for(const[k,v]of[['ss',l.Ss],['s1',l.S1],['situs',l.situs]])if(v!=null&&v!=='')o[k]=v;return{...o,...(S.beban||{})}};
const hitungGedung=(S,P)=>{P={...bebanG(S),...P};const M=keMeter(S),PN=penampangG(S),n=M.simpul.length;if(P.retakPelat!==0)M.diafragma=diafragma(S,M,P.retakPelat);const L0=0,c={D:{q:[],p:[]},L:{q:[],p:[]},W:{q:[],p:[]},E:{q:[],p:[]}},rin={},tb=(k,v)=>rin[k]=(rin[k]||0)+v,massa=new Float64Array(n),Lb=i=>{const m=M.batang[i],a=M.simpul[m.a],b=M.simpul[m.b];return Math.hypot(a[0]-b[0],a[1]-b[1],a[2]-b[2])},qD=new Float64Array(M.batang.length),qL=new Float64Array(M.batang.length);
 const tambahQ=(arr,kas,i,w,nama)=>{arr[i]+=w;const L=Lb(i),m=M.batang[i];tb(nama,w*L);if(kas==='D'){massa[m.a]+=w*L/2;massa[m.b]+=w*L/2}};
 M.batang.forEach((m,i)=>tambahQ(qD,'D',i,PN[m.s].w,m.g==='kolom'?'Berat kolom':m.g==='sloof'?'Berat sloof':'Berat balok'));
 const Lk={lantai:P.L1,dak:P.Ldak,kanopi:P.Lkanopi,tangga:P.Ltangga},Sk={lantai:P.sidl,dak:P.sidlDak,kanopi:.5,tangga:P.sidl},NM={lantai:'Pelat lantai 2',dak:'Pelat dak',kanopi:'Kanopi beton',tangga:'Tangga'};
 for(const p of S.pelat||[])for(const[i,A]of p.bagi){const L=Lb(i);tambahQ(qD,'D',i,A*p.t*24/L,NM[p.kat]+', berat sendiri');tambahQ(qD,'D',i,A*Sk[p.kat]/L,'Finishing, plafon, ME');tambahQ(qL,'L',i,A*Lk[p.kat]/L,'Hidup '+NM[p.kat].toLowerCase())}
 for(const[i,h,lt]of S.dinding||[]){const L=Lb(i);tambahQ(qD,'D',i,P.dinding*h*Math.min(1,lt/L),'Dinding bata ringan')}
 for(const[i,d]of S.titik||[]){c.D.p.push([i,[0,0,-d]]);massa[i]+=d;tb('Balok miring (tangga, bordes)',d)}
 qD.forEach((w,i)=>w&&c.D.q.push([i,[0,0,-w]]));qL.forEach((w,i)=>w&&c.L.q.push([i,[0,0,-w]]));
 /* gempa statik ekuivalen SNI 1726:2019 */
 const Fa=fa(P.ss,P.situs),Fv=fv(P.s1,P.situs),sds=2/3*Fa*P.ss,sd1=2/3*Fv*P.s1,zs=M.simpul.map(p=>p[2]),hn=Math.max(...zs),T=.0466*hn**.9,cs=Math.max(.044*sds*P.Ie,.01,Math.min(sds/(P.Rs/P.Ie),sd1/(T*P.Rs/P.Ie))),k=T<=.5?1:T>=2.5?2:1+(T-.5)/2,z0=1.0;
 let W=0,swh=0;massa.forEach((g,i)=>{if(zs[i]>z0){W+=g;swh+=g*zs[i]**k}});const V=cs*W,fx=[];massa.forEach((g,i)=>{if(zs[i]>z0&&g){const f=V*g*zs[i]**k/swh;fx.push([i,f]);c.E.p.push([i,P.arah==='x'?[f,.3*f,0]:[.3*f,f,0]])}});
 /* angin: tekanan dinding datang + belakang, dibagi rata ke simpul tiap lantai */
 const Kz=2.01*(Math.max(hn,4.6)/366)**(2/7),q=.613*Kz*.85*P.v**2/1000,p=q*.85*(.8+.5),X=M.simpul.map(p=>p[0]),Y=M.simpul.map(p=>p[1]),lebar=P.arah==='x'?Math.max(...Y)-Math.min(...Y):Math.max(...X)-Math.min(...X);
 const LV=[...new Set([...(S.lantai||[]).map(z=>(z-S.L0)/100),hn])].filter(z=>z>z0).sort((a,b)=>a-b);let Wv=0;LV.forEach((z,j)=>{const ht=((LV[j+1]??z)-z)/2+(z-(LV[j-1]??0))/2,F=p*lebar*ht,id=zs.map((v,i)=>Math.abs(v-z)<.4?i:-1).filter(i=>i>=0);Wv+=F;id.forEach(i=>c.W.p.push([i,P.arah==='x'?[F/id.length,0,0]:[0,F/id.length,0]]))});
 const nama=['D','L','W','E'],ks=nama.map(x=>c[x]),
  /* Pelat menahan gerak mendatar di semua kasus. Tapi untuk beban tegak, lentur dan geser sumbu kuat balok tetap diambil dari rangka tanpa pelat,
     supaya balok tidak diringankan aksi busur lewat pelat. Dari hitungan berpelat cuma dipakai lentur menyamping balok (dipikul pelat) dan gaya kolom */
  R=tanpaBantuan(M,selesai(M,PN,ks)),ns=9,G=M.batang.map((_,i)=>ks.map((_,cc)=>R.gaya(cc,i,ns))),d1=1.2+.2*sds,d2=.9-.2*sds,r=P.rho;
 /* Le: faktor beban hidup waktu gempa. Bawaannya 1. Boleh 0,5 kalau beban hidupnya paling besar 4,8 kN/m2 dan bukan garasi atau tempat orang berkumpul (SNI 2847 pasal 5.3.3) */
 const le=P.Le===1?'1,0':fx2(P.Le),kom=[['1,4D',[1.4,0,0,0]],['1,2D + 1,6L',[1.2,1.6,0,0]],['1,2D + 1,0L + 1,0W',[1.2,1,1,0]],['0,9D + 1,0W',[.9,0,1,0]],[`${fx2(d1)}D + ${le}L + ${fx2(r)}E`,[d1,P.Le,0,r]],[`${fx2(d1)}D + ${le}L − ${fx2(r)}E`,[d1,P.Le,0,-r]],[`${fx2(d2)}D + ${fx2(r)}E`,[d2,0,0,r]],[`${fx2(d2)}D − ${fx2(r)}E`,[d2,0,0,-r]]].map(([n,f])=>({n,f})),layan={n:'D + L (layan)',f:[1,1,0,0]};
 const gab=(i,kk)=>{const f=(typeof kk==='object'?kk:kom[kk]).f,o=[];for(let q2=0;q2<ns;q2++){const rr={x:G[i][0][q2].x};for(const j of['N','Vy','Vz','T','My','Mz'])rr[j]=f.reduce((s,v,cc)=>s+v*G[i][cc][q2][j],0);o.push(rr)}return o};
 const reak=(i,f)=>{const rr=new Float64Array(6);f.forEach((v,cc)=>{if(v){const x=R.reaksi(cc,i);for(let q2=0;q2<6;q2++)rr[q2]+=v*x[q2]}});return rr};
 return{gedung:1,M,PN,R,P,gab,kom,layan,reak,ns,LV,B:{kasus:c,rin,W,V,Wv,q,massa,fx,gm:{Fa,Fv,sds,sd1,cs,T,k,hn,kds:kds(sds,sd1),Cd:CD[P.Rs]||P.Rs,sistem:SISTEM[P.Rs]||''}},lendut:(i,f)=>{const rr=[0,0,0];f.forEach((v,cc)=>{const u=R.u(cc,i);for(let q2=0;q2<3;q2++)rr[q2]+=v*u[q2]});return rr}}};
const fx2=v=>(Math.round(v*100)/100).toString().replace('.',',');
/* kapasitas penampang beton dari tulangan DED, SNI 2847:2019 */
const luasD=d=>Math.PI*d*d/4;
/* interaksi P-M lapis tulangan: lebar B, tinggi H (mm), lapis [[jarak dari serat tekan, As]] */
const pmLapis=(B,H,lp,fc,fy)=>{const b1=fc<=28?.85:Math.max(.65,.85-.05*(fc-28)/7),dt=Math.max(...lp.map(l=>l[0])),ey=fy/2e5,pm=c=>{const a=Math.min(b1*c,H),Cc=.85*fc*a*B;let P=Cc,Mm=Cc*(H/2-a/2);for(const[d,As]of lp){let fs=Math.max(-fy,Math.min(fy,600*(c-d)/c));if(d<a)fs-=.85*fc;P+=As*fs;Mm+=As*fs*(H/2-d)}const et=.003*(dt-c)/c,phi=et>=ey+.003?.9:et<=ey?.65:.65+.25*(et-ey)/.003;return[phi*P/1e3,phi*Mm/1e6]};return pm};
const kapKolomG=(B,H,lp,bh,Pu)=>{const Ast=lp.reduce((s,l)=>s+l[1],0),Pmax=.65*.8*(.85*bh.fc*(B*H-Ast)+Ast*bh.fy)/1e3,Pt=-.9*Ast*bh.fy/1e3;if(Pu>=Pmax)return{phiMn:0,Pmax,Pt};if(Pu<=Pt)return{phiMn:0,Pmax,Pt};const pm=pmLapis(B,H,lp,bh.fc,bh.fy);let lo=1e-3,hi=5*H;for(let i=0;i<60;i++){const c=(lo+hi)/2;if(pm(c)[0]<Pu)lo=c;else hi=c}return{phiMn:Math.max(0,pm((lo+hi)/2)[1]),Pmax,Pt}};
const lapisKolom=(t,B,H,bh,sumbuPanjang)=>{const cv=bh.selimut.kolom+t.sk[0]+t.d/2,A=luasD(t.d);if(sumbuPanjang){const m=t.n/2,o=[];for(let i=0;i<m;i++)o.push([cv+(H-2*cv)*i/Math.max(1,m-1),2*A]);return o}return[[cv,t.n/2*A],[H-cv,t.n/2*A]]};
const geserBeton=(bw,d,ds,s,fys,fc,Nu,Ag)=>{const Vc=.17*(1+Math.max(0,Nu)*1e3/(14*Ag))*Math.sqrt(fc)*bw*d/1e3,Vs=s?2*luasD(ds)*fys*d/s/1e3:0;return .75*(Vc+Math.min(Vs,.66*Math.sqrt(fc)*bw*d/1e3))};
/* titik berat tulangan balok turun kalau batangnya tidak muat selapis dengan jarak bersih 25 mm (25.2.1). As = [jumlah, diameter, lapis?]; dalam = lebar di dalam sengkang */
const turunLapis=(As,dalam)=>{const[n,d,l]=As,muat=l?Math.ceil(n/l):Math.max(2,Math.floor((dalam+25)/(d+25)+1e-9));let s=0;for(let i=0;i<n;i++)s+=Math.floor(i/muat);return s/n*(d+25)};
const zona=(x,L)=>x<L/4?0:x>3*L/4?2:1;
/* ---------- kelangsingan kolom, SNI 2847:2019 6.2.5 dan 6.6.4 (pembesaran momen) ----------
   Panjang tekuk dihitung per arah: kolom dirangkai menembus lantai yang tidak punya balok searah lenturnya, karena pelat saja tidak dianggap menahan putaran.
   arah 0: melentur ke x (momen My, tinggi h), arah 1: melentur ke y (momen Mz, lebar b).
   Hitungan per kolom ini SARINGAN AWAL: balok melintang dianggap tidak menahan apa pun, dan tekan terbesar satu potongan dipakai untuk seluruh rangkaian,
   jadi bisa jauh terlalu berat. Kolom yang lewat batas 1,4 diperiksa ulang dengan tekuk rangka penuh (tekukRangka).
   gayaDi(i,k) -> {P tekan terbesar (kN), ujung:[[My,Mz] di a, [My,Mz] di b], tengah:[|My|,|Mz|] terbesar, lateral} */
/* k rangka bergoyang dari kekakuan ujung, persamaan nomogram R6.2.5(b) */
const kGoyang=(pa,pb)=>{const f=x=>(pa*pb*x*x-36)*Math.sin(x)-6*(pa+pb)*x*Math.cos(x);let lo=1e-6,hi=Math.PI-1e-9;for(let i=0;i<60;i++){const x=(lo+hi)/2;if(f(x)<0)lo=x;else hi=x}return Math.PI/((lo+hi)/2)};
/* faktor beban tekuk rangka penuh: (K - lamda Kg) u = 0, kolom dibelah sampai <= 1,1 m (minimal 3), Lanczos dengan matriks pita.
   EI kolom 0,4EcIg/(1+beta), balok 0,35EcIg/(1+beta). Puntir balok hanya 1% (beton retak kehilangan hampir semua kekakuan puntirnya, jadi tidak diandalkan).
   Pelat dan dinding tidak dihitung menahan, tarik dianggap nol. Balok yang tersambung menahan lewat lentur dua sumbunya. */
const PUNTIR=.01;
const tekukRangka=(M,PN,beta)=>{const X=M.simpul.map(p=>[...p]),el=[];M.batang.forEach((m,i)=>{const s=PN[m.s],kol=m.g==='kolom',a=X[m.a],b=X[m.b],L=Math.hypot(b[0]-a[0],b[1]-a[1],b[2]-a[2]),n=kol?Math.max(3,Math.ceil(L/1.1)):1,f=(kol?.4/.7:1)/(1+beta),q={...s,Iy:s.Iy*f,Iz:s.Iz*f,J:s.J*(kol?.4:.35*PUNTIR)/(1+beta)};let p=m.a;for(let j=1;j<=n;j++){let c=m.b;if(j<n){c=X.length;X.push(a.map((v,r)=>v+(b[r]-v)*j/n))}el.push({a:p,b:c,s:q,i,kol});p=c}});
 /* urutan Cuthill-McKee terbalik, matriks disimpan per profil baris supaya pemfaktoran cepat */
 const tet=X.map(()=>new Set());for(const e of el){tet[e.a].add(e.b);tet[e.b].add(e.a)}
 const urut=[],ada=new Uint8Array(X.length),jelajah=(m,f)=>{const o=[m],d=new Set(o);for(let i=0;i<o.length;i++)for(const n of[...tet[o[i]]].sort((a,b)=>tet[a].size-tet[b].size||a-b))if(!d.has(n)&&!f[n]){d.add(n);o.push(n)}return o};
 for(let m=0;m<X.length;m++)if(!ada[m]){let u=jelajah(m,ada);for(let g=0;g<2;g++)u=jelajah(u[u.length-1],ada);for(const n of u){ada[n]=1;urut.push(n)}}
 const pos=new Int32Array(X.length);urut.reverse().forEach((v,i)=>pos[v]=i);
 const N=X.length*6,mula=Int32Array.from({length:N},(_,i)=>i-i%6);for(const e of el){const a=Math.min(pos[e.a],pos[e.b])*6,b=Math.max(pos[e.a],pos[e.b])*6;for(let q=0;q<6;q++)mula[b+q]=Math.min(mula[b+q],a)}
 /* baris i memuat kolom mula[i]..i, elemen (i,j) ada di awal[i]+j */
 const awal=new Int32Array(N);let isi=0;for(let i=0;i<N;i++){awal[i]=isi-mula[i];isi+=i-mula[i]+1}
 const K=new Float64Array(isi),mati=new Uint8Array(N);
 for(const e of el){const{L,R}=sumbu(X[e.a],X[e.b]),k=kLokal(e.s,L),dof=[e.a,e.b].flatMap(n=>[0,1,2,3,4,5].map(q=>pos[n]*6+q));e.dof=dof;
  const putar=k=>{const o=Array.from({length:12},()=>new Float64Array(12));for(let i=0;i<12;i++)for(let j=0;j<12;j++){const bi=i-i%3,bj=j-j%3;let v=0;for(let p=0;p<3;p++)for(let q=0;q<3;q++)v+=R[p][i%3]*k[bi+p][bj+q]*R[q][j%3];o[i][j]=v}return o};
  const g=putar(k);for(let i=0;i<12;i++)for(let j=0;j<12;j++)if(dof[j]<=dof[i])K[awal[dof[i]]+dof[j]]+=g[i][j];
  if(e.kol){const h=Array.from({length:12},()=>new Float64Array(12)),c=1/(30*L),B=[[36,3*L,-36,3*L],[3*L,4*L*L,-3*L,-L*L],[-36,-3*L,36,-3*L],[3*L,-L*L,-3*L,4*L*L]];for(const[d,t]of[[[1,5,7,11],[1,1,1,1]],[[2,4,8,10],[1,-1,1,-1]]])for(let i=0;i<4;i++)for(let j=0;j<4;j++)h[d[i]][d[j]]+=c*B[i][j]*t[i]*t[j];e.kg=putar(h)}}
 for(const[i,t]of M.tumpuan)for(let q=0;q<(t==='sendi'?3:6);q++)mati[pos[i]*6+q]=1;
 for(let i=0;i<N;i++){const o=awal[i];K[o+i]+=1e-5;for(let j=mula[i];j<=i;j++)if(mati[i]||mati[j])K[o+j]=i===j?1:0}
 for(let i=0;i<N;i++){const oi=awal[i],mi=mula[i];for(let j=mi;j<=i;j++){const oj=awal[j];let s=K[oi+j];for(let p=Math.max(mi,mula[j]);p<j;p++)s-=K[oi+p]*K[oj+p];if(i===j){if(s<=0)throw Error('rangka tidak stabil');K[oi+i]=Math.sqrt(s)}else K[oi+j]=s/K[oj+j]}}
 const maju=x=>{for(let i=0;i<N;i++){const o=awal[i];let s=x[i];for(let p=mula[i];p<i;p++)s-=K[o+p]*x[p];x[i]=s/K[o+i]}return x},mundur=x=>{for(let i=N-1;i>=0;i--){const o=awal[i],v=x[i]/=K[o+i];for(let p=mula[i];p<i;p++)x[p]-=K[o+p]*v}return x},dot=(a,b)=>{let s=0;for(let i=0;i<N;i++)s+=a[i]*b[i];return s};
 /* tekan(i) = gaya tekan batang i. Hasil: faktor beban terkecil sampai tertekuk */
 return tekan=>{const P=new Map();for(const e of el)if(e.kol&&!P.has(e.i))P.set(e.i,Math.max(0,tekan(e.i)));if(![...P.values()].some(p=>p>0))return Infinity;
  const kali=v=>{const x=mundur(Float64Array.from(v)),y=new Float64Array(N);for(const e of el){const p=e.kol?P.get(e.i):0;if(p)for(let i=0;i<12;i++){let s=0;for(let j=0;j<12;j++)s+=e.kg[i][j]*x[e.dof[j]];y[e.dof[i]]+=p*s}}for(let i=0;i<N;i++)if(mati[i])y[i]=0;return maju(y)};
  /* nilai eigen terbesar matriks tridiagonal, bagi dua dengan deret Sturm */
  const terbesar=(a,b)=>{let lo=0,hi=Math.max(...a.map((v,i)=>Math.abs(v)+(b[i]||0)+(b[i-1]||0)))+1e-12;for(let t=0;t<60;t++){const x=(lo+hi)/2;let d=1,ada=false;for(let i=0;i<a.length;i++){d=a[i]-x-(i?b[i-1]**2/d:0);if(d===0)d=-1e-300;if(d>0){ada=true;break}}if(ada)lo=x;else hi=x}return(lo+hi)/2};
  let r=1;const Q=[Float64Array.from({length:N},(_,i)=>{r=r*16807%2147483647;return mati[i]?0:r/2147483647-.5})],a=[],b=[];{const n=Math.sqrt(dot(Q[0],Q[0]));Q[0].forEach((v,i)=>Q[0][i]=v/n)}
  let mu=0;for(let j=0;j<80;j++){const y=kali(Q[j]);a.push(dot(y,Q[j]));for(let u=0;u<2;u++)for(const q of Q){const c=dot(y,q);for(let i=0;i<N;i++)y[i]-=c*q[i]}const n=Math.sqrt(dot(y,y)),m=terbesar(a,b);if(n<1e-12*m||(j>9&&Math.abs(m-mu)<1e-5*m)){mu=m;break}mu=m;b.push(n);Q.push(y.map(v=>v/n))}
  return 1/mu}};
const langsing=(M,PN,Lb,fc,gayaDi)=>{const X=M.simpul,di=new Map(),tmp=new Map(M.tumpuan.map(t=>[t[0],t[1]])),Ec=4700*Math.sqrt(fc)*1e3,kol=[];M.batang.forEach((m,i)=>{if(m.g==='kolom')kol.push(i);for(const n of[m.a,m.b]){if(!di.has(n))di.set(n,[]);di.get(n).push(i)}});
 const arah=i=>{const m=M.batang[i],a=X[m.a],b=X[m.b];return Math.abs(b[0]-a[0])>=Math.abs(b[1]-a[1])?0:1},lain=(i,n)=>M.batang[i].a===n?M.batang[i].b:M.batang[i].a,adaK=n=>tmp.has(n)||di.get(n).some(i=>M.batang[i].g==='kolom'),balok=(n,d)=>di.get(n).filter(i=>M.batang[i].g!=='kolom'&&M.batang[i].g!=='kaku'&&arah(i)===d);for(const m of M.batang)if(m.g==='kaku')for(const[a,b]of[[m.a,m.b],[m.b,m.a]])if(tmp.has(a)&&!tmp.has(b))tmp.set(b,tmp.get(a));
 /* kekakuan putar balok di simpul n: sampai kolom berikutnya. Berujung di balok lain dihitung setengah, konsol bebas tidak menahan */
 const kaku=(i,n,d)=>{let L=0,c=i,p=n;for(let g=0;g<50;g++){L+=Lb(c);p=lain(c,p);if(adaK(p))return PN[M.batang[i].s].Iy/L;const t=balok(p,d).find(j=>j!==c);if(t===undefined)return di.get(p).length>1?.5*PN[M.batang[i].s].Iy/L:0;c=t}return 0};
 const kakuN=new Map(),kb=(n,d)=>{const k=n*2+d;if(!kakuN.has(k))kakuN.set(k,balok(n,d).reduce((s,i)=>s+kaku(i,n,d),0));return kakuN.get(k)},Ik=(i,d)=>d?PN[M.batang[i].s].Iz:PN[M.batang[i].s].Iy;
 const data=new Map();for(const i of kol)data.set(i,[0,1].map(d=>{const m=M.batang[i],rantai=[i],ujung=[m.a,m.b].map(n=>{let c=i;for(let g=0;g<50&&!tmp.has(n)&&!kb(n,d);g++){const t=di.get(n).find(j=>j!==c&&M.batang[j].g==='kolom');if(t===undefined)return{n,bebas:1};rantai.push(t);c=t;n=lain(t,n)}return{n}}),lc=rantai.reduce((s,j)=>s+Lb(j),0),atas=ujung.reduce((p,q)=>X[q.n][2]>X[p.n][2]?q:p),lu=Math.max(.3,lc-Math.max(0,...balok(atas.n,d).map(j=>PN[M.batang[j].s].h)));
  const psi=ujung.map(u=>u.bebas?1e3:tmp.has(u.n)?(tmp.get(u.n)==='jepit'?1:10):di.get(u.n).filter(j=>M.batang[j].g==='kolom').reduce((s,j)=>s+Ik(j,d)/(rantai.includes(j)?lc:Lb(j)),0)/kb(u.n,d)),s=PN[m.s],t=d?s.b:s.h,I=(d?s.h*s.b**3:s.b*s.h**3)/12,k=kGoyang(...psi),z=ujung.map(u=>X[u.n][2]);
  return{lu,k,psi,t,rantai,ujung:ujung.map(u=>u.n),z:[Math.min(...z),Math.max(...z)],bebas:ujung.some(u=>u.bebas),Pc:(kk,beta)=>Math.PI**2*.4*Ec*I/(1+beta)/(kk*lu)**2,lamda:k*lu/(.3*t),lamda1:lu/(.3*t)}}));
 const G=new Map(),g=(i,k)=>{const q=i+'|'+k;if(!G.has(q))G.set(q,gayaDi(i,k));return G.get(q)},setingkat=new Map(),ds=new Map();
 /* satu tingkat: semua kolom yang melewati tengah tinggi kolom ini. Tekuk goyang dicek bersama karena lantainya bergerak bersama (6.6.4.6.2b) */
 const tingkat=(i,d)=>{const k=i*2+d;if(!setingkat.has(k)){const z=data.get(i)[d].z,t=(z[0]+z[1])/2;setingkat.set(k,kol.filter(j=>{const a=X[M.batang[j].a][2],b=X[M.batang[j].b][2];return Math.min(a,b)<=t&&t<Math.max(a,b)}))}return setingkat.get(k)};
 const bagi=(P,Pc)=>P<=0?1:P>=.75*Pc*.99?99:1/(1-P/(.75*Pc));
 const mesin=new Map(),lamRangka=new Map(),rangka=k=>{if(!lamRangka.has(k)){const l=kol.some(i=>g(i,k).lateral)?0:.6;if(!mesin.has(l))mesin.set(l,tekukRangka(M,PN,l));lamRangka.set(k,mesin.get(l)(i=>g(i,k).P))}return lamRangka.get(k)};
 const faktor=(i,d,k)=>{const D=data.get(i)[d],f=g(i,k),P=f.P;if(D.lamda<=22||P<=0)return{d:1,min:0};const q=d+'|'+k+'|'+tingkat(i,d).join();if(!ds.has(q)){let p=0,c=0;for(const j of tingkat(i,d)){p+=Math.max(0,g(j,k).P);const E=data.get(j)[d];c+=E.Pc(E.k,f.lateral?0:.6)}ds.set(q,bagi(p,c))}
  let dn=1,min=0;if(D.lamda1>22){/* sepanjang batang, k = 1 (6.6.4.5) */const di1=n=>{const j=D.rantai.find(j=>M.batang[j].a===n||M.batang[j].b===n);return g(j,k).ujung[M.batang[j].a===n?0:1][d]},a=di1(D.ujung[0]),b=di1(D.ujung[1]),[m1,m2]=Math.abs(a)<Math.abs(b)?[a,b]:[b,a],tg=Math.max(...D.rantai.map(j=>g(j,k).tengah[d])),Cm=Math.abs(m2)<1e-6||tg>1.01*Math.abs(m2)?1:.6+.4*m1/m2;dn=P>=.75*D.Pc(1,.6)*.99?99:Math.max(1,Cm*bagi(P,D.Pc(1,.6)));min=P*(.015+.03*D.t)*dn}
  const dk=Math.min(99,ds.get(q)*dn);if(dk<=1.4)return{d:dk,min};
  /* lewat saringan: pembesaran diambil dari faktor tekuk rangka penuh, 0,75 sebagai cadangan kekakuan seperti 6.6.4 */
  const dr=bagi(1,rangka(k));return dr<dk?{d:dr,min:min/dn*Math.min(dn,dr),rangka:rangka(k)}:{d:dk,min,rangka:rangka(k)}};
 return{data,faktor,rangka}};
/* momen rencana dari momen analisis: dibesarkan, lalu momen minimum dicek per sumbu secara terpisah */
const momenLangsing=(L,i,k,My,Mz)=>{const a=L.faktor(i,0,k),b=L.faktor(i,1,k),y=Math.abs(My)*a.d,z=Math.abs(Mz)*b.d;return{d:Math.max(a.d,b.d),M:[[Math.max(y,a.min),z],[y,Math.max(z,b.min)]]}};
const cekGedung=(S,H)=>{const bh=S.bahan,out=[],Lg=langsing(H.M,H.PN,i=>H.R.L(i),bh.fc,(i,k)=>{const g=H.gab(i,k),n=g.length-1;return{P:Math.max(...g.map(q=>-q.N)),ujung:[[g[0].My,g[0].Mz],[g[n].My,g[n].Mz]],tengah:['My','Mz'].map(j=>Math.max(...g.map(q=>Math.abs(q[j])))),lateral:!!(H.kom[k].f[2]||H.kom[k].f[3])}});H.M.batang.forEach((m,i)=>{if(m.g==='kaku')return;const s=H.PN[m.s],t=s.tipe&&S.tipe[s.tipe];if(!t){out.push({i,r:null,j:'tanpa tulangan DED'});return}const B=s.b*1000,Hh=s.h*1000,L=H.R.L(i);let best=null;
  const fyS=t.sk[0]>=10?bh.fy:bh.fys;
  for(let k=0;k<H.kom.length;k++)for(const g of H.gab(i,k)){let r,j,dl,z=zona(g.x,L),sp=z===1?t.sk[2]:t.sk[1];
   if(m.g==='kolom'){const Pu=-g.N,pj=Hh>=B,ly=lapisKolom(t,B,Hh,bh,pj),lz=lapisKolom(t,Hh,B,bh,!pj),ky=kapKolomG(B,Hh,ly,bh,Pu),kz=kapKolomG(Hh,B,lz,bh,Pu);let mr;if(Pu>=ky.Pmax)mr=Pu/ky.Pmax;else if(Pu<=ky.Pt)mr=Pu/ky.Pt;else{const q=momenLangsing(Lg,i,k,g.My,g.Mz);dl=q.d;mr=Math.max(...q.M.map(([y,z])=>(ky.phiMn>0?y/ky.phiMn:9)+(kz.phiMn>0?z/kz.phiMn:9)))}
    const d=Hh-bh.selimut.kolom-t.sk[0]-t.d/2,d2=B-bh.selimut.kolom-t.sk[0]-t.d/2,vr=Math.max(Math.abs(g.Vz)/geserBeton(B,d,t.sk[0],sp,fyS,bh.fc,Pu,B*Hh),Math.abs(g.Vy)/geserBeton(Hh,d2,t.sk[0],sp,fyS,bh.fc,Pu,B*Hh));r=Math.max(mr,vr);j=mr>=vr?'P-M':'geser';/* pembesaran momen maksimum 1,4 (6.2.6) */if(dl/1.4>Math.max(1,r)){r=dl/1.4;j='langsing'}}
   else{const ats=t.atas[z],bwh=t.bawah[z],As=(g.My>=0?ats:bwh),dd=As[1],d=Hh-bh.selimut.balok-t.sk[0]-dd/2-turunLapis(As,B-2*bh.selimut.balok-2*t.sk[0]),Ast=As[0]*luasD(dd),a=Ast*bh.fy/(.85*bh.fc*B),phiMn=.9*Ast*bh.fy*(d-a/2)/1e6,Asz=2*luasD(Math.min(ats[1],bwh[1])),dz=B-bh.selimut.balok-t.sk[0]-dd/2,az=Asz*bh.fy/(.85*bh.fc*Hh),phiMz=.9*Asz*bh.fy*(dz-az/2)/1e6,mr=Math.abs(g.My)/phiMn+Math.abs(g.Mz)/phiMz,vr=Math.abs(g.Vz)/geserBeton(B,d,t.sk[0],sp,fyS,bh.fc,0,B*Hh);/* tarik sepanjang balok (pengumpul gaya pelat) memakai tulangan atas dan bawah bersama lentur; tekan kecil menambah kuat, jadi diabaikan */
    const Aa=ats[0]*luasD(ats[1])+bwh[0]*luasD(bwh[1]),tr=Math.max(0,g.N)/(.9*Aa*bh.fy/1e3);r=Math.max(mr+tr,vr);j=mr+tr>=vr?'lentur':'geser'}
   if(!best||r>best.r)best={r,j,k,g,dl}}
  out.push({i,...best})});return out};
/* lendutan tengah bentang balok, beban layan D + L, relatif terhadap garis kedua ujungnya */
const lendutBalok=(H,i)=>{const m=H.M.batang[i];if(m.g==='kolom'||m.g==='kaku')return null;const s=H.PN[m.s],EI=s.E*s.Iy,a=H.gab(i,H.layan),L=H.R.L(i),n=a.length,dx=L/(n-1);let th=0,y=[0];for(let k=1;k<n;k++){th+=-(a[k-1].My+a[k].My)/2/EI*dx;y.push(y[k-1]+th*dx)}const off=y[n-1]/L;let mx=0;y.forEach((v,k)=>mx=Math.max(mx,Math.abs(v-off*k*dx)));return{L,d:mx*1000,batas:L/240*1000}};
/* pelat dua arah: bagi beban Grashof, momen koefisien SNI 2847 6.5.2 (lapangan wl²/14, tumpuan wl²/10) */
const cekPelat=(S,H)=>{const P=H.P,pt=Object.values(S.pelat_tipe||{})[0];if(!pt||!pt.pendek)return[];const fc=S.bahan.fc,fy=S.bahan.fys,t=pt.t,kap=(d,s,dd)=>{const As=luasD(dd)*1000/s,a=As*fy/(.85*fc*1000);return .9*As*fy*(d-a/2)/1e6},dx=t-S.bahan.selimut.pelat-pt.pendek[0]/2,dy=dx-pt.pendek[0]/2-pt.panjang[0]/2,Mx=kap(dx,pt.pendek[1],pt.pendek[0]),My=kap(dy,pt.panjang[1],pt.panjang[0]);
 return(S.panel||[]).map(p=>{const dak=(S.lantai||[]).length&&p.z===Math.max(...S.lantai),qu=1.2*(t/1000*24+(dak?P.sidlDak:P.sidl))+1.6*(dak?P.Ldak:P.L1),lx=p.lx,ly=p.ly,kx=ly**4/(lx**4+ly**4),ky=1-kx,m=[kx*qu*lx*lx/14,kx*qu*lx*lx/10,ky*qu*ly*ly/14,ky*qu*ly*ly/10],r=Math.max(m[0]/Mx,m[1]/Mx,m[2]/My,m[3]/My);return{...p,qu,m,Mx,My,r}})};
/* reaksi ke pile cap: layan D + L dan ultimit 1,2D + 1,6L, dibagi jumlah tiang */
const pondasiGedung=(S,H)=>{const g=new Map();for(const t of H.M.tumpuan){const k=t[5]??t[4];if(!g.has(k))g.set(k,{k,tipe:t[4],simpul:[],x:t[2],y:t[3]});g.get(k).simpul.push(t[0])}
 return[...g.values()].map(o=>{const pe=(S.pondasi_el||{})[o.k]||{},pc=(S.pondasi||{})[o.tipe]||{},n=pe.tiang||pc.tiang||1,lay=o.simpul.reduce((s,i)=>s+H.reak(i,H.layan.f)[2],0),ult=o.simpul.reduce((s,i)=>s+H.reak(i,[1.2,1.6,0,0])[2],0),gem=Math.max(...H.kom.map(k=>o.simpul.reduce((s,i)=>s+H.reak(i,k.f)[2],0))),bc=pe.berat||0;return{...o,n,bc,lay,ult,gem,perTiang:(lay+bc)/n,perTiangU:(ult+1.2*bc)/n,kap:pe.kap||0,son:pe.sondir||null}})};
/* simpangan antar lantai akibat gempa, SNI 1726 7.8.6 dan 7.12.1 (batas 0,020 hsx) */
const simpangan=(S,H)=>{const zs=H.M.simpul.map(p=>p[2]),f=[0,0,0,1],ax=H.P.arah==='x'?0:1,o=[];let prev=0,zp=0;for(const z of H.LV){const id=zs.map((v,i)=>Math.abs(v-z)<.4?i:-1).filter(i=>i>=0);if(!id.length)continue;const u=Math.max(...id.map(i=>Math.abs(H.lendut(i,f)[ax])));const de=(u-prev)*H.B.gm.Cd/H.P.Ie,h=z-zp;o.push({z,h,u:u*1000,d:de*1000,batas:.02*h*1000});prev=u;zp=z}return o};
return{turunLapis,tanpaBantuan,selesai,penampang,hitung,cek,tanah,kapBalok,kapKolom,lrAtap,gempa,BAWAAN,KOMBO,BAWAAN_G,bebanG,hitungGedung,cekGedung,cekPelat,pondasiGedung,simpangan,lendutBalok,kapKolomG,pmLapis,diafragma,langsing,tekukRangka,momenLangsing,kGoyang}})();
if(typeof module!=='undefined')module.exports=Rangka;
