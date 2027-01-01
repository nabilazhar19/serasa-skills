# Bangun satu tukang dasar lewat MPFB lalu simpan .blend untuk dicek.
import bpy, os, sys, importlib, math, json
import numpy as np
sys.argv = sys.argv
def svc(n, c): return getattr(importlib.import_module('bl_ext.user_default.mpfb.services.' + n), c)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.preferences.addon_enable(module='bl_ext.user_default.mpfb')
H = svc('humanservice', 'HumanService'); T = svc('targetservice', 'TargetService'); L = svc('locationservice', 'LocationService')
U = L.get_user_data()
def orang(nama, usia, otot, berat, tinggi, proporsi, ras, kulit, baju, sepatu=None, sarung='toigo_gloves_short', rambut='short02', alis='eyebrow006'):
    m = T.get_default_macro_info_dict()
    m.update(dict(gender=1.0, age=usia, muscle=otot, weight=berat, height=tinggi, proportions=proporsi)); m['race'] = dict(asian=ras[0], caucasian=ras[1], african=ras[2])
    b = H.create_human(macro_detail_dict=m, scale=0.1); b.name = nama
    rig = H.add_builtin_rig(b, 'mixamo')
    H.set_character_skin(f'{U}/skins/{kulit}/{kulit}.mhmat', b, skin_type='MAKESKIN', material_instances=False)
    def add(jenis, sub, n, tipe='Clothes', mat='MAKESKIN'):
        import glob
        f = glob.glob(f'{U}/{jenis}/{n}/*.mhclo')[0]
        return H.add_mhclo_asset(f, b, asset_type=tipe, subdiv_levels=0, material_type=mat)
    out = dict(badan=b, rig=rig)
    out['mata'] = add('eyes', None, 'high-poly', 'Eyes')
    out['alis'] = add('eyebrows', None, alis, 'Eyebrows'); out['bulu'] = add('eyelashes', None, 'eyelashes01', 'Eyelashes')
    if rambut: out['rambut'] = add('hair', None, rambut, 'Hair')
    out['baju'] = add('clothes', None, baju)
    if sepatu: out['sepatu'] = add('clothes', None, sepatu)
    if sarung: out['sarung'] = add('clothes', None, sarung)
    return out
if __name__ == '__main__':
    o = orang('Asep', 0.62, 0.62, 0.5, 0.42, 0.55, (0.75, 0.15, 0.10), 'middleage_asian_male', 'male_casualsuit01')
    for k, v in o.items(): print(k, v.name, len(v.data.vertices) if v.type == 'MESH' else [b.name for b in v.data.bones][:70])
    bpy.context.view_layer.update()
    b = o['badan']; print('tinggi', max((b.matrix_world @ v.co).z for v in b.data.vertices))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.environ.get('SVS_KERJA', os.path.expanduser('~/svs-kerja')), 'orang/dasar.blend'))
