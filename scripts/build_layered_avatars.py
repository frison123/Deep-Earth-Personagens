"""DE103: original layered character candidate; all geometry authored here or DE102.
blender -b -t 2 --python-exit-code 1 --python scripts/build_layered_avatars.py -- --out /tmp/de103
"""
import argparse,json,math,sys
from pathlib import Path
import bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_character_bases as base
from fit_character_garment import fit,measure,make_tree

FACE=('faceWidth','noseWidth','noseDepth','eyes','eyeSize','eyeSpacing','browHeight','browWidth','mouth','mouthHeight','jaw','chin','cheeks')
BODY=base.SHAPES

def mat(name,color,rough,metal=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    return m

def color_mesh(obj,material):
    obj.data.materials.clear();obj.data.materials.append(material)
    for p in obj.data.polygons:p.use_smooth=True

def ga(v,c,r):return math.exp(-((v-c)/r)**2)

def facial_detail(v,f):
    x,y,z=v
    if z<1.49:return
    front=base.smooth((-y-.012)/.065)
    pair=lambda c,r:ga(x,c,r)+ga(x,-c,r)
    # Eye sockets, brow ridge, cheek and mouth planes in original geometry.
    v.y+=front*(.021*pair(.039,.024)*ga(z,1.629,.025))
    v.y-=front*(.009*pair(.040,.031)*ga(z,1.653,.014)+.009*pair(.052,.026)*ga(z,1.596,.025))
    v.y-=front*.010*ga(x,0,.035)*ga(z,1.560,.014)
    v.y+=front*.005*ga(x,0,.039)*ga(z,1.546,.006)
    v.x*=1-(.065 if f else .025)*ga(z,1.55,.052)
    # nose and jaw transitions; separate geometry for eyes/lips is not carved
    # out of the clothes or loaded from another game.

def face_delta(v,key):
    x,y,z=v;ax=abs(x);s=1 if x>=0 else -1
    front=base.smooth((-y-.018)/.061)
    dx=dy=dz=0.
    if key=='faceWidth':dx=x*.13*ga(z,1.63,.106)
    elif key=='noseWidth':dx=x*.33*ga(x,0,.030)*ga(z,1.604,.037)*front
    elif key=='noseDepth':dy=-.015*ga(x,0,.030)*ga(z,1.604,.037)*front
    elif key in ('eyes','eyeSize','eyeSpacing'):
        w=ga(ax,.039,.027)*ga(z,1.629,.030)*front
        if key=='eyeSpacing':dx=s*.008*w
        if key=='eyes':dz=(z-1.629)*.35*w
        if key=='eyeSize':dx=(x-s*.039)*.27*w;dz=(z-1.629)*.27*w
    elif key=='browHeight':dz=.009*ga(ax,.040,.034)*ga(z,1.653,.016)*front
    elif key=='browWidth':dx=(x-s*.040)*.30*ga(ax,.040,.034)*ga(z,1.653,.016)*front
    elif key=='mouth':dx=x*.28*ga(x,0,.044)*ga(z,1.559,.021)*front
    elif key=='mouthHeight':dz=(z-1.559)*.45*ga(x,0,.045)*ga(z,1.559,.022)*front
    elif key=='jaw':dx=x*.20*ga(z,1.545,.050)
    elif key=='chin':dz=-.010*ga(x,0,.045)*ga(z,1.519,.026)*front
    elif key=='cheeks':dy=-.012*ga(ax,.052,.032)*ga(z,1.596,.032)*front
    return Vector((dx,dy,dz))

def face_keys(obj,part='skin'):
    if obj.data.shape_keys is None:obj.shape_key_add(name='Basis')
    for name in FACE:
        if part=='hair' and name!='faceWidth':continue
        if part=='eyes' and name not in ('faceWidth','eyes','eyeSize','eyeSpacing'):continue
        if part=='brows' and name not in ('faceWidth','eyeSpacing','browHeight','browWidth'):continue
        if part=='lips' and name not in ('faceWidth','mouth','mouthHeight','jaw','chin'):continue
        for sign,tag in ((1,'pos'),(-1,'neg')):
            k=obj.shape_key_add(name='DE_'+name+'_'+tag)
            for i,v in enumerate(obj.data.vertices):
                delta=face_delta(v.co,name)
                if part=='eyes' and name in ('eyeSpacing','eyeSize','eyes'):
                    x,y,z=v.co;s=1 if x>=0 else -1
                    delta=Vector((s*.007,0,0)) if name=='eyeSpacing' else Vector(((x-s*.039)*(.22 if name=='eyeSize' else 0),0,(z-1.629)*.20))
                k.data[i].co=v.co+sign*delta

def skin_head(obj,rig,role,material):
    base.select(obj);bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    color_mesh(obj,material)
    g=obj.vertex_groups.new(name='Head');g.add(list(range(len(obj.data.vertices))),1,'REPLACE')
    obj.parent=rig;mod=obj.modifiers.new('Head skin','ARMATURE');mod.object=rig
    obj['de_role']=role
    obj.shape_key_add(name='Basis')
    for sign,tag in ((1,'pos'),(-1,'neg')):
        k=obj.shape_key_add(name='DE_head_'+tag)
        for i,v in enumerate(obj.data.vertices):k.data[i].co=v.co+sign*base.displacement(v.co,'head',False)
    return obj

def hair_cap(f):
    # Textured-style anisotropic ridges modeled into a single short coiffure.
    vs=[];faces=[];rings=18;segs=64
    for i in range(rings+1):
        t=i/rings
        for j in range(segs):
            a=2*math.pi*j/segs
            front=max(0,-math.sin(a))
            low=1.61+.071*front
            z=low+(1.795-low)*t
            r=math.sqrt(max(.001,1-((z-1.663)/.145)**2))
            ridge=(.0024*math.sin(22*a+12*t)+.0011*math.sin(39*a-8*t))*(1-t)
            vs.append((math.cos(a)*(.100*r+ridge),.009+math.sin(a)*(.103*r+ridge),z))
    for i in range(rings):
        for j in range(segs):
            a=i*segs+j;b=i*segs+(j+1)%segs
            faces.append((a,b,b+segs,a+segs))
    faces.append(tuple(range(rings*segs,(rings+1)*segs)))
    obj=base.mesh_object('DE_Hair',vs,faces)
    return obj

def face_parts(rig,f,materials):
    parts=[]
    for s in (-1,1):
        # Small original eye surface and iris, fitted to the recessed socket.
        for name,center,radius,m in [
          ('Eye', (s*.039,-.077,1.629),(.021,.018,.013),materials['eye']),
          ('Iris',(s*.039,-.0935,1.629),(.009,.003,.009),materials['iris']),
          ('Pupil',(s*.039,-.096,1.629),(.004,.0017,.004),materials['pupil']),
          ('Brow',(s*.040,-.085,1.653),(.023,.003,.004),materials['hair'])]:
            o=base.ellipsoid(name+str(s),center,radius);skin_head(o,rig,'brows' if name=='Brow' else 'eyes',m);face_keys(o,'brows' if name=='Brow' else 'eyes');parts.append(o)
    # Lips are deliberately subtle, not a texture painted on clothing.
    for name,z,rz in [('Upper_lip',1.562,.003),('Lower_lip',1.555,.004)]:
        o=base.ellipsoid(name,(0,-.091,z),(.025,.006,rz));skin_head(o,rig,'lips',materials['lip']);face_keys(o,'lips');parts.append(o)
    o=hair_cap(f);skin_head(o,rig,'hair',materials['hair']);face_keys(o,'hair');parts.append(o)
    return parts

def region(p):
    x,y,z=p
    if z<.245:return 'boots'
    if z<1.04 and abs(x)<.255:return 'trousers'
    if 1.015<=z<=1.395 and abs(x)<.242:return 'tunic'
    return None

def shell(body,name,choose,offset,material,rig):
    verts=[];faces=[];mapping={};source_faces=[]
    for poly in body.data.polygons:
        if not all(choose(body.data.vertices[i].co) for i in poly.vertices):continue
        f=[]
        for i in poly.vertices:
            if i not in mapping:
                v=body.data.vertices[i];mapping[i]=len(verts);verts.append(v.co+v.normal*offset)
            f.append(mapping[i])
        faces.append(f);source_faces.append(poly.index)
    if len(faces)<50:raise RuntimeError('empty garment '+name)
    obj=base.mesh_object('DE_'+name,verts,faces);color_mesh(obj,material)
    obj['de_role']=name;obj['de_slot']=name
    # Copy topology-independent UVs from source loop mapping for real cloth
    # materials; this is an original QA-fit garment, later artist tailored.
    uv=obj.data.uv_layers.new(name='UVMap')
    source_uv=body.data.uv_layers.active
    for p,source_index in zip(obj.data.polygons,source_faces):
        for target,src in zip(p.loop_indices,body.data.polygons[source_index].loop_indices):
            uv.data[target].uv=source_uv.data[src].uv
    # This shell has a stronger correspondence than an arbitrary imported
    # garment: every vertex was authored from one specific body vertex.
    # Keep that identity (including skin weights) across all deformations.
    # Nearest-surface fitting is still provided for independent artist assets.
    src=[i for i,_ in sorted(mapping.items(),key=lambda p:p[1])]
    tri=[tuple(p.vertices) for p in body.data.polygons]
    for g in body.vertex_groups:obj.vertex_groups.new(name=g.name)
    for i,j in enumerate(src):
        for w in body.data.vertices[j].groups:obj.vertex_groups[w.group].add([i],w.weight,'REPLACE')
    def positions(verts):
        normals=[Vector((0,0,0)) for _ in verts]
        for a,b,c in tri:
            n=(verts[b]-verts[a]).cross(verts[c]-verts[a])
            for i in (a,b,c):normals[i]+=n
        tree=make_tree(verts,tri)
        clothing=[]
        for j in src:
            p=verts[j];n=normals[j].normalized();d=offset
            # Avoid the opposite limb at narrow skin folds.
            if p.z<.99 and abs(p.x)<.065:d=min(d,.010)
            if 1.12<p.z<1.36 and abs(p.x)>.145:d=min(d,.014)
            v=p+n*d
            for _ in range(5):
                q,normal,_,_=tree.find_nearest(v);signed=(v-q).dot(normal)
                if signed>.006:break
                v+=normal*min(.018,.007-signed)
            clothing.append(v)
        for _ in range(8):
            corrections=[Vector((0,0,0)) for _ in clothing]
            for a,b,c in faces:
                for inds in ((a,b),(b,c),(c,a),(a,b,c)):
                    sample=sum((clothing[i] for i in inds),Vector((0,0,0)))/len(inds)
                    q,n,_,_=tree.find_nearest(sample);signed=(sample-q).dot(n)
                    if signed<.004:
                        delta=n*min(.012,.005-signed)
                        for i in inds:
                            if delta.length>corrections[i].length:corrections[i]=delta.copy()
            if max((v.length for v in corrections),default=0)<1e-5:break
            for i,v in enumerate(corrections):clothing[i]+=v
        return clothing
    rest=[v.co.copy() for v in body.data.vertices]
    neutral=positions(rest)
    for v,p in zip(obj.data.vertices,neutral):v.co=p
    obj.data.update();obj.shape_key_add(name='Basis')
    report={'Basis':measure(rest,tri,neutral,faces)}
    for key in list(body.data.shape_keys.key_blocks)[1:]:
        if not any((key.data[j].co-rest[j]).length>1e-5 for j in src):continue
        verts=[v.co.copy() for v in key.data]
        p=positions(verts)
        target=obj.shape_key_add(name=key.name)
        for i,v in enumerate(p):target.data[i].co=v
        report[key.name]=measure(verts,tri,p,faces)
    obj['de_fit_has_penetration']=any(x['penetration_samples'] for x in report.values())
    obj['de_minimum_clearance_m']=.004
    mod=obj.modifiers.new('DE shared rig','ARMATURE');mod.object=rig
    obj.parent=rig
    return obj,report,set(source_faces)

def base_color(body):
    # Vertex color micro-variation survives GLB, independent of UV islands.
    col=body.data.color_attributes.new(name='SkinTint',type='FLOAT_COLOR',domain='POINT')
    for i,v in enumerate(body.data.vertices):
        x,y,z=v.co
        n=.017*math.sin(x*174+z*131)*math.sin(y*96+z*117)
        cheek=.055*(ga(x,.053,.035)+ga(x,-.053,.035))*ga(z,1.59,.045)*base.smooth((-y-.01)/.07)
        col.data[i].color=(.83+n+cheek,.69+n-cheek*.4,.60+n-cheek*.5,1)
    body.data.color_attributes.active_color=col

def build(f,out):
    # Fresh isolated scene per output; avoid .001 names on mask materials.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body=base.body_base(f,20000,True)
    for v in body.data.vertices:facial_detail(v.co,f)
    body.data.update()
    rig=base.skin(body,f)
    base.shape_keys(body,f);face_keys(body)
    body['de_asset_role']='body_base';body['de_role']='body';body['de_authoring_version']='DE103'
    materials={'skin':mat('DE_skin',(.58,.42,.34),.52),'eye':mat('DE_eye',(.78,.80,.75),.28),'iris':mat('DE_iris',(.13,.27,.18),.28),'pupil':mat('DE_pupil',(.015,.012,.009),.25),'lip':mat('DE_lip',(.38,.16,.14),.60),'hair':mat('DE_hair',(.040,.025,.019),.48),'cloth':mat('DE_cloth',(.12,.20,.24),.86),'trousers':mat('DE_trousers',(.12,.087,.065),.86),'leather':mat('DE_leather',(.11,.065,.035),.63),'metal':mat('DE_steel',(.24,.28,.31),.36,.78)}
    color_mesh(body,materials['skin']);base_color(body)
    parts=face_parts(rig,f,materials)
    specs=[
      ('tunic',lambda p:1.005<=p.z<=1.395 and abs(p.x)<.25,.027,materials['cloth']),
      ('trousers',lambda p:.215<=p.z<=1.045 and abs(p.x)<.255,.024,materials['trousers']),
      ('boots',lambda p:p.z<.255,.031,materials['leather']),
      ('cuirass',lambda p:1.10<p.z<1.365 and abs(p.x)<.19 and p.y<.035,.055,materials['metal'])
    ]
    # Assign coverage with an explicit safe interior, not the whole body slot.
    reports={};covered={}
    for name,predicate,offset,material in specs:
        garment,report,source_faces=shell(body,name,predicate,offset,material,rig)
        parts.append(garment);reports[name]=report
        if name=='cuirass':continue # optional external plate over tunic
        edges={}
        for i in source_faces:
            for e in body.data.polygons[i].edge_keys:
                e=tuple(sorted(e));edges[e]=edges.get(e,0)+1
        interior={i for i in source_faces if all(edges[tuple(sorted(e))]==2 for e in body.data.polygons[i].edge_keys)}
        covered[name]=interior
    for name,faces in covered.items():
        m=materials['skin'].copy();m.name='DE_mask_'+name
        body.data.materials.append(m);idx=len(body.data.materials)-1
        for i in faces:body.data.polygons[i].material_index=idx
    # Structural topology, keys, actual fit metrics. Preserve failed cases in
    # report for the next iteration; don't certify if any penetration.
    info=base.topology(body);assert info['components']==1 and info['nonmanifold_edges']==0
    gender='female' if f else 'male';report={'body':info,'bones':len(rig.data.bones),'body_keys':len(body.data.shape_keys.key_blocks)-1,
          'covered_triangles':{k:len(v) for k,v in covered.items()},'pieces':reports}
    # Export this complete original rigged appearance with clothing mandatory.
    bpy.ops.wm.save_as_mainfile(filepath=str(out/f'de103-{gender}.blend'))
    bpy.ops.export_scene.gltf(filepath=str(out/f'de103-{gender}.glb'),export_format='GLB',
        export_extras=True,export_animations=False,export_morph=True,export_morph_normal=False,export_skins=True,export_try_sparse_sk=True)
    return report

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    reports={('female' if f else 'male'):build(f,out) for f in (False,True)}
    (out/'layered-validation.json').write_text(json.dumps(reports,indent=2)+'\n')
    for k,r in reports.items():
        print('DE103',k,r['body'],r['body_keys'],r['covered_triangles'],{p:sum(x['penetration_samples'] for x in v.values()) for p,v in r['pieces'].items()})
if __name__=='__main__':main()
