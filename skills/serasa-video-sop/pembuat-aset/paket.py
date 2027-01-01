# Rakit semua aset jadi berkas .js (base64) yang bisa dimuat langsung dari folder
import os, base64, gzip, io, json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS=None
A=os.path.join(os.environ.get('SVS_KERJA', os.path.expanduser('~/svs-kerja')),'aset'); PH=A+'/ph'; U=os.environ.get('SVS_MPFB',os.path.expanduser('~/.config/blender/5.2/extensions/.user/user_default/mpfb/data')); OUT=A+'/paket'; os.makedirs(OUT,exist_ok=True)
paket={}
def b64(b): return base64.b64encode(b).decode()
def masuk(p,k,b,gz=False): paket.setdefault(p,{})[k]=b64(gzip.compress(b,9) if gz else b)
def webp(im,q=86,sz=None,ll=False):
    if sz: im=im.resize((sz,sz) if isinstance(sz,int) else sz,Image.LANCZOS)
    f=io.BytesIO(); im.save(f,'WEBP',quality=q,method=5,lossless=ll); return f.getvalue()
def tex(p,nama,id,sz=2048,q=84):
    d=f'{PH}/tex/{id}'; g=lambda n:next((Image.open(f'{d}/{n}.{e}') for e in('jpg','png') if os.path.exists(f'{d}/{n}.{e}')),None)
    masuk(p,nama+'_w',webp(g('Diffuse').convert('RGB'),q,sz)); masuk(p,nama+'_n',webp(g('nor_gl').convert('RGB'),90,sz)); r=g('Rough').convert('L'); ao=g('AO'); ao=ao.convert('L') if ao else Image.new('L',r.size,255); m=g('Metal'); m=m.convert('L') if m else Image.new('L',r.size,0); masuk(p,nama+'_a',webp(Image.merge('RGB',(ao,r,m)),82,min(sz,1024)))
tex('bangunan','beton_sapu','brushed_concrete'); tex('bangunan','beton_cor','concrete_wall_008',1536); tex('bangunan','triplek','plywood',1536); tex('bangunan','kayu','raw_wooden_floor_01',1024); tex('bangunan','papan','wood_planks_dirt',1024)
tex('sekitar','tanah','red_laterite_soil_stones',1024); tex('sekitar','rumput','grass_ground',1024); tex('sekitar','genteng','clay_roof_tiles_03',1024); tex('sekitar','bata','brick_wall_006',1024); tex('sekitar','plester','painted_plaster_wall',1024)
k=Image.open(f'{PH}/tex/rust_coarse_01/Diffuse.jpg').convert('RGB'); masuk('bangunan','karat_w',webp(k,82,1024)); masuk('bangunan','karat_n',webp(Image.open(f'{PH}/tex/rust_coarse_01/nor_gl.jpg').convert('RGB'),88,1024))
# anyaman kain
n=Image.open(f'{PH}/tex/denim_fabric_05/nor_gl.jpg').convert('RGB'); masuk('orang','anyam_n',webp(n,88,1024))
masuk('langit','env',open(A+'/jadi/env.hdr','rb').read(),True); masuk('langit','langit',open(A+'/jadi/langit.json','rb').read(),True); masuk('langit','latar',open(A+'/jadi/latar.webp','rb').read())
masuk('sekitar','pohon',open(A+'/jadi/pohon.glb','rb').read(),True)
# orang
for i in ('asep','dadang','ujang'): masuk('orang_'+i,'tukang_'+i,open(os.path.join(os.environ.get('SVS_KERJA', os.path.expanduser('~/svs-kerja')),'orang/glb',i+'.glb'),'rb').read(),True)
S={'asep':('male_casualsuit01','middleage_asian_male','eyebrow006',None),'dadang':('male_casualsuit03','old_asian_male','eyebrow002',None),'ujang':('male_casualsuit01','young_asian_male','eyebrow008','ujang')}
import glob
def normal_kulit():
    # pori halus dibuat sendiri: bintik acak → normal
    r=np.random.default_rng(1); N=512; h=np.zeros((N,N))
    for s,w in ((1,0.5),(2,0.8),(4,0.6)):
        a=r.random((N//s,N//s)); a=np.array(Image.fromarray((a*255).astype('uint8')).resize((N,N),Image.BICUBIC))/255.; h+=a*w
    for _ in range(2): h=(h+np.roll(h,1,0)+np.roll(h,-1,0)+np.roll(h,1,1)+np.roll(h,-1,1))/5
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))*3; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*3; nz=1/np.sqrt(gx**2+gy**2+1); return Image.fromarray((np.stack([-gx*nz,-gy*nz,nz],-1)*127.5+127.5).clip(0,255).astype('uint8'))
masuk('orang','kulit_n',webp(normal_kulit(),92))
for i,(bj,kl,al,ub) in S.items():
    masuk('orang_'+i,f'kulit_{i}_w',webp(Image.open(glob.glob(f'{U}/skins/{kl}/*.png')[0]).convert('RGB'),88,2048)); masuk('orang_'+i,f'alis_{i}',webp(Image.open(f'{U}/eyebrows/{al}/{al}.png').convert('RGBA'),90))
    if ub is None:
        masuk('orang_'+i,f'baju_{i}_w',webp(Image.open(f'{U}/clothes/{bj}/{bj}_diffuse.png').convert('RGB'),86,2048)); masuk('orang_'+i,f'baju_{i}_n',webp(Image.open(f'{U}/clothes/{bj}/{bj}_normal.png').convert('RGB'),90,2048)); masuk('orang_'+i,f'baju_{i}_o',webp(Image.open(f'{U}/clothes/{bj}/{bj}_ao.png').convert('RGB'),80,1024))
masuk('orang','mata_w',webp(Image.open(f'{U}/eyes/materials/brown_eye.png').convert('RGB'),90)); masuk('orang','bulu_w',webp(Image.open(f'{U}/eyelashes/eyelashes01/eyelashes01.png').convert('RGBA'),90)); masuk('orang','rambut_w',webp(Image.open(f'{U}/hair/short04/short04_diffuse.png').convert('RGBA'),88,1024))
b=f'{PH}/model/rubber_boots/textures/rubber_boots_dirty_'; [masuk('orang','boots_'+a,webp(Image.open(b+f).convert('RGB'),86,s)) for a,f,s in (('w','diff_2k.jpg',2048),('n','nor_gl_2k.jpg',2048),('a','arm_2k.jpg',1024))]
# cetakan: punggung rompi & logo helm
def logo(d,x,y,s,c):
    p1=[(9,350.2),(9,296.5),(85.5,220),(328,220),(328,190),(8,190),(8,83.6),(86.5,6.1),(245.8,6.1),(405,6.6),(328.2,84),(86.5,84),(86.5,112.5),(405,113),(405,326.5),(327.5,404),(9,404)]; d.polygon([(x+a*s,y+b_*s) for a,b_ in p1],fill=c); return [(x+a*s,y+b_*s) for a,b_ in ((328,297),(86,297),(86,326),(328,326))]
F=A+'/huruf/Archivo-900.ttf'
im=Image.new('RGBA',(1024,650),(0,0,0,0)); d=ImageDraw.Draw(im); L=logo(d,412,20,0.48,(245,246,244,255)); d.polygon(L,fill=(0,0,0,0)); f=ImageFont.truetype(F,176); t='SERASA'; w=d.textlength(t,font=f); d.text(((1024-w)/2,268),t,font=f,fill=(245,246,244,255)); f2=ImageFont.truetype(F,64); t='ARCHITECT'; sp=22; w=sum(d.textlength(c,font=f2)+sp for c in t)-sp; x=(1024-w)/2
for c in t: d.text((x,488),c,font=f2,fill=(245,246,244,255)); x+=d.textlength(c,font=f2)+sp
masuk('orang','cetak_punggung',webp(im,90,None,True))
im=Image.new('RGBA',(512,512),(0,0,0,0)); d=ImageDraw.Draw(im); L=logo(d,96,96,0.78,(16,110,68,255)); d.polygon(L,fill=(0,0,0,0)); masuk('orang','cetak_helm',webp(im,90,None,True))
# perkakas
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import alat
for i in ('pliers','measuring_tape_01','cement_bag'): masuk('alat','alat_'+i,alat.glb(i),True); [masuk('alat',f'{i}_{a}',webp(Image.open(glob.glob(f'{PH}/model/{i}/textures/*_{f}_*.jpg')[-1]).convert('RGB'),86,s)) for a,f,s in (('w','diff',1024),('n','nor_gl',1024),('a','arm',1024))]
for p,d in paket.items():
    s='(globalThis.__ASET=globalThis.__ASET||{});Object.assign(__ASET,'+json.dumps(d,separators=(',',':'))+');\n'; open(f'{OUT}/{p}.js','w').write(s); print(p,round(len(s)/1e6,2),'MB',list(d)[:12])
