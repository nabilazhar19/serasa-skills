# Ambil aset CC0 Poly Haven: python3 ambil_ph.py <jenis> <resolusi> <id...>
import json,sys,os,urllib.request,concurrent.futures as cf
UA={'User-Agent':'asset-fetch/1.0'}
def get(u): return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60))
def dl(u,p):
    if os.path.exists(p) and os.path.getsize(p)>0: return p
    os.makedirs(os.path.dirname(p),exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=300) as r, open(p,'wb') as f: f.write(r.read())
    return p
jenis,res,ids=sys.argv[1],sys.argv[2],sys.argv[3:]
jobs=[]
for i in ids:
    f=get(f'https://api.polyhaven.com/files/{i}')
    if jenis=='tex':
        for m in ('Diffuse','nor_gl','Rough','AO','Displacement','Metal'):
            if m in f and res in f[m]:
                e='jpg' if 'jpg' in f[m][res] else 'png'
                jobs.append((f[m][res][e]['url'],f'tex/{i}/{m}.{e}'))
    elif jenis=='model':
        g=f['gltf'][res]['gltf']; jobs.append((g['url'],f'model/{i}/{i}.gltf'))
        for k,v in g['include'].items(): jobs.append((v['url'],f'model/{i}/{k}'))
    elif jenis=='hdri': jobs.append((f['hdri'][res]['hdr']['url'],f'hdri/{i}_{res}.hdr'))
with cf.ThreadPoolExecutor(8) as ex:
    for r in ex.map(lambda j:dl(*j),jobs): pass
print('selesai',len(jobs))
