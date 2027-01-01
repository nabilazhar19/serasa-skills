import os
import trimesh, io, numpy as np
def glb(i):
    s=trimesh.load(os.path.join(os.environ.get('SVS_KERJA', os.path.expanduser('~/svs-kerja')), 'aset/ph/model', i, i + '.gltf'),process=False); o=trimesh.Scene()
    for n in s.graph.nodes_geometry:
        T,g=s.graph[n]; m=s.geometry[g].copy(); m.apply_transform(T); uv=m.visual.uv.copy(); q=trimesh.Trimesh(m.vertices,m.faces,vertex_normals=m.vertex_normals,process=False); q.visual=trimesh.visual.TextureVisuals(uv=uv); o.add_geometry(q,node_name=n.replace('_LOD0',''))
    return o.export(file_type='glb')
