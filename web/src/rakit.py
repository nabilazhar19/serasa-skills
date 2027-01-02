"""Rakit viewport: src/ -> site/index.html + site/app.js.  python3 web/src/rakit.py [folder keluar]"""
import os,sys
S=os.path.dirname(os.path.abspath(__file__))+'/'; O=(sys.argv[1] if len(sys.argv)>1 else os.path.join(S,'..','site'))+'/'; os.makedirs(O,exist_ok=True)
js=''.join(open(f).read()+'\n' for f in [S+'00-dasar.js',S+'rangka.js',S+'ruang.js',S+'10-tiga.js',S+'15-kolab.js',S+'16-bersama.js',S+'20-depan.js',S+'25-bersama.js',S+'26-lapisan.js',S+'30-proyek.js',S+'31-rab.js',S+'32-env.js',S+'33-struktur.js',S+'34-konstruksi.js',S+'35-tahap.js',S+'36-link.js',S+'40-utama.js',S+'90-mulai.js'])
for n in ('Rangka','Ruang'): js=js.replace(f"if(typeof module!=='undefined')module.exports={n};",'')
open(O+'app.js','w').write('{\n'+js+'}\n')
h=open(S+'kerangka.html').read().replace('/*GAYA*/',open(S+'gaya.css').read()); open(O+'index.html','w').write(h); print('app.js',len(js),'index.html',len(h))
