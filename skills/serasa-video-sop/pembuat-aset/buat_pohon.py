import os
import bpy, numpy as np, random
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(os.environ.get('SVS_KERJA', os.path.expanduser('~/svs-kerja')), 'aset/ph/model/island_tree_02/island_tree_02.gltf'))
o=[x for x in bpy.data.objects if x.type=='MESH'][0]; bpy.context.view_layer.objects.active=o; o.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT')
P=[x for x in bpy.data.objects if x.type=='MESH']
for x in P:
    n=x.data.materials[0].name; me=x.data; print(n,len(me.vertices),len(me.polygons))
    if 'leaves' in n:
        V=np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); E=np.zeros(len(me.edges)*2,int); me.edges.foreach_get('vertices',E); E=E.reshape(-1,2)
        k,l=connected_components(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(len(V),)*2),directed=False); print('pulau daun',k)
        me.calc_loop_triangles(); T=np.zeros(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('vertices',T); T=T.reshape(-1,3); L=np.zeros(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('loops',L); uv=np.zeros(len(me.loops)*2); me.uv_layers.active.data.foreach_get('uv',uv); uv=uv.reshape(-1,2)
        rng=np.random.default_rng(3); tri_pulau=np.bincount(l[T[:,0]],minlength=k); target=26000; frac=target/len(T); keep=rng.random(k)<frac; c=np.zeros((k,3)); np.add.at(c,l,V); c/=np.bincount(l,minlength=k)[:,None]; s=min(2.6,(1/frac)**0.5*0.72); print('skala daun',s,'frac',frac)
        V2=c[l]+(V-c[l])*s; m=keep[l[T[:,0]]]; T2=T[m]; L2=L.reshape(-1,3)[m]; u,inv=np.unique(T2,return_inverse=True); nm=bpy.data.meshes.new('daun'); nm.from_pydata(V2[u].tolist(),[],inv.reshape(-1,3).tolist()); ul=nm.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv',uv[L2.reshape(-1)].reshape(-1)); nm.materials.append(me.materials[0]); x.data=nm; x.name='daun'; 
        for p in nm.polygons: p.use_smooth=True
    else:
        d=x.modifiers.new('d','DECIMATE'); d.ratio=min(1,(9000 if 'branches' in n else 7000)/len(me.polygons)); bpy.context.view_layer.objects.active=x; bpy.ops.object.modifier_apply(modifier='d'); x.name='ranting' if 'branches' in n else 'batang'
    print('  ->',len(x.data.polygons))
for i in bpy.data.images:
    if i.size[0]>1024: i.scale(1024,1024)
    if i.size[0] and not 'leaves_diff' in i.name: i.scale(512,512)
bpy.ops.export_scene.gltf(filepath=os.path.join(os.environ.get('SVS_KERJA', os.path.expanduser('~/svs-kerja')), 'aset/jadi/pohon.glb'),export_format='GLB',export_image_format='WEBP',export_image_quality=80,export_yup=True)
