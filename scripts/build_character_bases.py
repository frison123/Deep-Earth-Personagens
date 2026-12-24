"""Original Deep Earth body authoring, Blender 4.3+ (no imported game assets).

blender -b -t 2 --python scripts/build_character_bases.py -- --out /tmp/de-bases
"""
import argparse
import json
import math
import sys
from pathlib import Path
from collections import Counter
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TAU = 2 * math.pi
# Units: metres; Z up, -Y front. Neutral technical mannequin, not a copy
# of any existing character. One continuous garment-fitting surface.
VOXEL = .009
SHAPES = ("breastVolume", "gluteVolume", "waist", "hips", "thighVolume",
          "calfVolume", "abdomen", "muscle", "chest", "shoulders", "arms",
          "legs", "head")


def smooth(v):
    v = max(0., min(1., v))
    return v * v * (3 - 2 * v)


def bell(v, center, radius):
    return smooth(1 - abs(v - center) / radius)


def clear():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)


def select(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def mesh_object(name, verts, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def ring_mesh(name, sections, segments=32, contour=None):
    """sections: center XYZ, cross-section radius (X or tangent, Y).
    Axis along centers; end caps; normals corrected after union."""
    # Smooth centerline and cross-sections before remesh, reducing visible
    # banding and hard changes in silhouette.
    def cubic(a,b,c,d,t):
        return .5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)
    source=[(Vector(c),rx,ry) for c,rx,ry in sections]
    refined=[]
    for i in range(len(source)-1):
        a,b,c,d=(source[k] for k in (max(0,i-1),i,i+1,min(i+2,len(source)-1)))
        for n in range(4):
            t=n/4
            refined.append((cubic(a[0],b[0],c[0],d[0],t),max(.004,cubic(a[1],b[1],c[1],d[1],t)),max(.004,cubic(a[2],b[2],c[2],d[2],t))))
    sections=refined+[source[-1]]
    vs, fs = [], []
    for i, (center, rx, ry) in enumerate(sections):
        c = Vector(center)
        tangent = Vector(sections[min(i + 1, len(sections)-1)][0]) - Vector(sections[max(i-1, 0)][0])
        tangent.normalize()
        # Body and all limb paths are primarily on XZ plane.
        a = Vector((0, 1, 0)).cross(tangent).normalized()
        b = tangent.cross(a).normalized()
        for j in range(segments):
            t = TAU*j/segments
            p=c + a*rx*math.cos(t) + b*ry*math.sin(t)
            if contour:
                p=contour(p)
            vs.append(p)
    for i in range(len(sections)-1):
        for j in range(segments):
            k = i*segments+j
            n = i*segments+(j+1)%segments
            fs.append((k,n,n+segments,k+segments))
    fs += [tuple(reversed(range(segments))), tuple(range((len(sections)-1)*segments,len(sections)*segments))]
    return mesh_object(name, vs, fs)


def ellipsoid(name, center, radius):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.scale = radius
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def section(z, x, y, rx, ry):
    return ((x,y,z),rx,ry)


def body_base(feminine, target_triangles=None, detailed=False):
    # Anatomical proportions are authored from scratch, not traced from game art.
    hip = .177 if feminine else .158
    waist = .122 if feminine else .141
    shoulder = .206 if feminine else .237
    chest = .178 if feminine else .206
    def torso_contour(p):
        x,y,z=p
        # Shape the chest/pelvis as a continuous trunk surface (not attached
        # spheres). Compact fields fade smoothly around the side and ribcage.
        if feminine:
            p.y-=.050*(math.exp(-((x-.074)/.083)**2)+math.exp(-((x+.074)/.083)**2))*bell(z,1.265,.18)*smooth(-y/.105)
        p.y+=.038*bell(abs(x),.084,.13)*bell(z,.930,.17)*smooth(y/.10)
        return p
    components = [ring_mesh('Trunk', [
        section(.84,0,.015,.104,.092), section(.89,0,.015,hip*.92,.121),
        section(.96,0,.013,hip,.130), section(1.025,0,.005,hip*.94,.114),
        section(1.085,0,.005,waist,.092), section(1.14,0,0,waist*1.04,.095),
        section(1.21,0,0,chest*.91,.112), section(1.29,0,.006,chest,.121),
        section(1.35,0,.012,shoulder*.94,.107), section(1.39,0,.009,shoulder*.72,.079),
        section(1.43,0,.008,.062,.060), section(1.49,0,.006,.057,.057),
        section(1.53,0,.003,.065,.063)
    ],contour=torso_contour)]
    for s in (-1,1):
        components.append(ring_mesh('Leg',[
            section(1.015,s*.076,.005,.075,.083), section(.95,s*.086,.005,.086,.096), section(.89,s*.093,.004,.091,.098),
            section(.81,s*.100,-.001,.088,.091), section(.70,s*.103,-.008,.075,.078),
            section(.58,s*.107,-.012,.061,.064), section(.49,s*.111,-.015,.053,.055),
            section(.43,s*.115,.008,.060,.069), section(.33,s*.118,.019,.062,.069),
            section(.22,s*.119,.012,.047,.054), section(.12,s*.120,.004,.037,.043),
            section(.085,s*.120,-.005,.038,.043)
        ]))
        if detailed:
            components.append(ellipsoid('FootHeel',(s*.120,.005,.063),(.044,.061,.055)))
            components.append(ellipsoid('FootArch',(s*.120,-.061,.055),(.046,.091,.038)))
            components.append(ellipsoid('FootBall',(s*.120,-.113,.044),(.055,.055,.031)))
            for toe in range(5):
                x=s*(.083+toe*.020)
                components.append(ellipsoid('Toe',(x,-.154+toe*.007,.037),(.012 if toe==0 else .0105,.027-toe*.002,.018)))
        else:
            components.append(ellipsoid('Foot',(s*.120,-.055,.065),(.051,.122,.047)))
        # A-pose: forearm/wrist blend into palm, four fingers and thumb.
        arm_x=shoulder*.92
        components.append(ring_mesh('Arm',[
            ((s*arm_x*.54,.009,1.355),.054,.052),
            ((s*arm_x*.86,.009,1.34),.078,.074),
            ((s*(arm_x+.043),.008,1.31),.071,.065),
            ((s*(arm_x+.120),.003,1.24),.062,.056),
            ((s*(arm_x+.197),-.012,1.15),.051,.048),
            ((s*(arm_x+.247),-.020,1.095),.049,.049),
            ((s*(arm_x+.302),-.035,1.035),.043,.039),
            ((s*(arm_x+.344),-.045,.979),.030,.030),
            ((s*(arm_x+.369),-.051,.954),.034,.025)
        ]))
        components.append(ellipsoid('Palm',(s*(arm_x+.387),-.053,.925),(.045,.028,.057)))
        for f,l in enumerate((.054,.072,.075,.062)):
            if detailed:
                x=s*(arm_x+.352+f*.023)
                components.append(ring_mesh('Finger',[
                    ((x,-.055,.908),.014,.013),((x+s*.012,-.061,.882),.010,.010),
                    ((x+s*.022,-.067,.908-l),.008,.008)
                ],16))
            else:
                x=s*(arm_x+.365+f*.020)
                components.append(ring_mesh('Finger',[
                    ((x,-.055,.902),.013,.014),((x+s*.018,-.059,.878),.011,.012),
                    ((x+s*.027,-.061,.902-l),.009,.010)
                ],16))
        components.append(ring_mesh('Thumb',[
            ((s*(arm_x+.355),-.057,.944),.020,.019),
            ((s*(arm_x+.332),-.079,.915),.015,.014),
            ((s*(arm_x+.326),-.083,.884),.012,.012)
        ],16))
    components.append(ring_mesh('Cranium',[
        section(1.470,0,-.014,.049,.051),section(1.515,0,-.025,.070,.071),
        section(1.56,0,-.010,.084,.088),section(1.63,0,.003,.094,.097),
        section(1.70,0,.006,.091,.091),section(1.75,0,.006,.066,.065),
        section(1.777,0,.006,.010,.010)
    ]))
    components.append(ellipsoid('NoseContour',(0,-.088,1.601),(.020,.032,.033)))
    for s in (-1,1):
        components.append(ellipsoid('EarContour',(s*.090,.004,1.609),(.019,.027,.038)))
    # Fuse organic volumes into a watertight, independent body surface.
    bpy.ops.object.select_all(action='DESELECT')
    for obj in components:
        obj.select_set(True)
    bpy.context.view_layer.objects.active=components[0]
    bpy.ops.object.join()
    obj=bpy.context.object
    obj.name = 'DE_Body_F' if feminine else 'DE_Body_M'
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    obj.data.remesh_voxel_size=.006 if detailed else VOXEL
    bpy.ops.object.voxel_remesh()
    mod=obj.modifiers.new('Surface relaxation','SMOOTH')
    mod.factor=.62
    mod.iterations=12
    bpy.ops.object.modifier_apply(modifier=mod.name)
    # Triangles intentionally kept for stable barycentric attachment. A production
    # artist can retopologize this source before face/hand animation certification.
    tri=obj.modifiers.new('Stable body attachment triangles','TRIANGULATE')
    bpy.ops.object.modifier_apply(modifier=tri.name)
    if target_triangles and len(obj.data.polygons)>target_triangles:
        dec=obj.modifiers.new('Mobile triangle budget','DECIMATE')
        dec.ratio=target_triangles/len(obj.data.polygons)
        bpy.ops.object.modifier_apply(modifier=dec.name)
    select(obj)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    # Neutral UVs suitable for a clay preview; not a production skin atlas.
    bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.012)
    bpy.ops.object.mode_set(mode='OBJECT')
    for poly in obj.data.polygons:
        poly.use_smooth=True
    material=bpy.data.materials.new('DE Neutral anatomy clay')
    material.diffuse_color=(.48,.38,.30,1)
    material.use_nodes=True
    material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.48,.38,.30,1)
    material.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value=.70
    obj.data.materials.append(material)
    return obj


def rig_def(f):
    shoulder=.206 if f else .237
    a=shoulder*.92
    B=[
        ('root',(0,0,.02),(0,0,.20),None),
        ('pelvis',(0,.01,.89),(0,.01,1.055),'root'),
        ('spine_01',(0,.01,1.055),(0,0,1.18),'pelvis'),
        ('spine_02',(0,0,1.18),(0,0,1.30),'spine_01'),
        ('spine_03',(0,0,1.30),(0,.006,1.405),'spine_02'),
        ('neck_01',(0,.006,1.405),(0,-.008,1.53),'spine_03'),
        ('Head',(0,-.008,1.53),(0,.004,1.75),'neck_01')]
    for s,side in ((1,'l'),(-1,'r')):
        B.extend([
          ('clavicle_'+side,(0,0,1.35),(s*a,.008,1.347),'spine_03'),
          ('upperarm_'+side,(s*a,.008,1.347),(s*(a+.197),-.012,1.15),'clavicle_'+side),
          ('lowerarm_'+side,(s*(a+.197),-.012,1.15),(s*(a+.344),-.045,.979),'upperarm_'+side),
          ('hand_'+side,(s*(a+.344),-.045,.979),(s*(a+.407),-.055,.897),'lowerarm_'+side),
          ('thigh_'+side,(s*.088,.008,.943),(s*.11,-.015,.49),'pelvis'),
          ('calf_'+side,(s*.11,-.015,.49),(s*.12,.004,.12),'thigh_'+side),
          ('foot_'+side,(s*.12,.004,.12),(s*.12,-.12,.055),'calf_'+side)])
    return B


def segment_distance(p,a,b):
    a,b=Vector(a),Vector(b)
    d=b-a
    t=max(0.,min(1.,(p-a).dot(d)/max(d.length_squared,1e-9)))
    return (p-a-t*d).length


def skin(obj, feminine):
    bones=rig_def(feminine)
    arm=bpy.data.armatures.new('DE Shared humanoid rig')
    rig=bpy.data.objects.new('DE_Rig',arm)
    bpy.context.collection.objects.link(rig)
    select(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    for name,a,b,parent in bones:
        bone=arm.edit_bones.new(name)
        bone.head=a
        bone.tail=b
        if parent:
            bone.parent=arm.edit_bones[parent]
            bone.use_connect=False
        bone.use_deform=name!='root'
    bpy.ops.object.mode_set(mode='OBJECT')
    groups={n:obj.vertex_groups.new(name=n) for n,*_ in bones if n!='root'}
    for v in obj.data.vertices:
        p=v.co
        x,y,z=p
        lateral=abs(x)
        side='l' if x>=0 else 'r'
        # Continuous anatomical gates, avoiding abrupt weight seams at the
        # shoulder, inner hip and neck. Every limb stays on its own side.
        arm_gate=smooth((lateral-.105)/.16)*smooth((z-.79)/.19)
        leg_gate=smooth((1.04-z)/.23)*(1-smooth((lateral-.20)/.12))
        head_gate=smooth((z-1.43)/.13)
        torso_gate=max(.025,(1-arm_gate)*(1-leg_gate)*(1-head_gate))
        candidates=[]
        for n,a,b,_ in bones:
            if n=='root':
                continue
            if n.startswith(('clavicle_','upperarm_','lowerarm_','hand_')):
                gate=arm_gate if n.endswith('_'+side) else 0
            elif n.startswith(('thigh_','calf_','foot_')):
                gate=leg_gate if n.endswith('_'+side) else 0
            elif n=='Head':
                gate=head_gate
            elif n=='neck_01':
                gate=max(head_gate,torso_gate)*bell(z,1.48,.16)
            elif n=='pelvis':
                gate=max(torso_gate,leg_gate*.35)
            elif n=='spine_03':
                gate=max(torso_gate,arm_gate*.25)*(1-head_gate)
            else:
                gate=torso_gate
            if gate>1e-5:
                candidates.append((n,segment_distance(p,a,b),gate))
        dmin=min(d for n,d,g in candidates)
        values=sorted(((n,g*math.exp(-((d-dmin)/.062)**2)) for n,d,g in candidates),key=lambda nw:-nw[1])[:4]
        values=[(n,w) for n,w in values if w>.001 or (n,w)==values[0]]
        total=sum(w for n,w in values)
        for n,w in values:
            groups[n].add([v.index],w/total,'REPLACE')
    obj.parent=rig
    mod=obj.modifiers.new('DE skin','ARMATURE')
    mod.object=rig
    rig.show_in_front=True
    return rig


def displacement(co,key,f):
    x,y,z=co
    a=abs(x)
    s=1 if x>=0 else -1
    # Smooth compact fields with separate left/right limb centers. No change
    # to topology, UVs or skeletal bind; front is -Y.
    def front(): return smooth((-y+.015)/.12)
    def back(): return smooth((y+.015)/.12)
    dx=dy=dz=0.
    if key=='breastVolume':
        w=bell(z,1.265,.18)*(math.exp(-((x-.074)/.087)**2)+math.exp(-((x+.074)/.087)**2))*front()
        dy=-.040*w*(1 if f else .75)
        dx=.010*s*w
    elif key=='gluteVolume':
        w=bell(z,.925,.16)*bell(a,.09,.17)*back()
        dy=.049*w
        dx=.014*s*w
    elif key=='waist':
        w=bell(z,1.10,.15)*bell(a,.10,.19)
        dx=x*.23*w
        dy=y*.16*w
    elif key=='hips':
        w=bell(z,.98,.18)*bell(a,.12,.17)
        dx=x*.18*w
        dy=y*.12*w
    elif key=='abdomen':
        dy=-.031*bell(z,1.09,.14)*bell(x,0,.19)*front()
    elif key in ('thighVolume','calfVolume'):
        w=bell(z,.755 if key=='thighVolume' else .33,.22 if key=='thighVolume' else .17)*bell(a,.105,.14)
        dx=(x-s*.108)*.30*w
        dy=y*.26*w
    elif key=='muscle':
        w=bell(z,1.24,.2)*bell(a,.12,.19)+bell(z,.74,.22)*bell(a,.10,.14)
        dx=x*.10*w
        dy=y*.10*w
    elif key=='chest':
        w=bell(z,1.29,.15)*bell(a,.12,.19)
        dx=x*.13*w
        dy=y*.13*w
    elif key=='shoulders':
        dx=x*.10*bell(z,1.34,.14)*bell(a,.22,.16)
    elif key=='arms':
        w=bell(z,1.20,.30)*smooth((a-.23)/.14)
        dy=y*.25*w
    elif key=='legs':
        w=bell(z,.59,.54)*bell(a,.11,.15)
        dx=(x-s*.11)*.12*w
        dy=y*.12*w
    elif key=='head':
        w=bell(z,1.65,.18)
        dx=x*.07*w
        dy=y*.07*w
        dz=(z-1.65)*.07*w
    return Vector((dx,dy,dz))


def shape_keys(obj,f):
    obj.shape_key_add(name='Basis')
    for name in SHAPES:
        for sign,side in ((1,'pos'),(-1,'neg')):
            key=obj.shape_key_add(name='DE_'+name+'_'+side)
            key.slider_min=0
            key.slider_max=1
            for i,v in enumerate(obj.data.vertices):
                key.data[i].co=v.co+sign*(.66 if sign<0 and name=='breastVolume' else 1)*displacement(v.co,name,f)


def topology(obj):
    edges=Counter()
    for p in obj.data.polygons:
        for e in p.edge_keys:
            edges[tuple(sorted(e))]+=1
    neighbors=[[] for _ in obj.data.vertices]
    for a,b in edges:
        neighbors[a].append(b); neighbors[b].append(a)
    remaining=set(range(len(neighbors)))
    components=0
    while remaining:
        components+=1
        stack=[remaining.pop()]
        while stack:
            for n in neighbors[stack.pop()]:
                if n in remaining:
                    remaining.remove(n);stack.append(n)
    return dict(vertices=len(obj.data.vertices),triangles=len(obj.data.polygons),
                boundary_edges=sum(v==1 for v in edges.values()),nonmanifold_edges=sum(v!=2 for v in edges.values()),components=components)


def verify(obj,rig):
    report=topology(obj)
    assert report['nonmanifold_edges']==0 and report['components']==1,report
    err=max(abs(sum(g.weight for g in v.groups)-1) for v in obj.data.vertices)
    assert err<1e-5
    report.update(bones=len(rig.data.bones),weight_max_error=err,shape_keys={})
    neutral=obj.data.shape_keys.key_blocks['Basis']
    for k in obj.data.shape_keys.key_blocks:
        if k.name=='Basis':
            continue
        d=[(v.co-neutral.data[i].co).length for i,v in enumerate(k.data)]
        assert max(d)>.0005 and max(d)<.09, (k.name,max(d))
        report['shape_keys'][k.name]={'changed_vertices':sum(x>1e-6 for x in d),'max_delta_m':round(max(d),6)}
    return report


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',required=True)
    parser.add_argument('--triangles',type=int,default=14000,help='Game-ready triangle budget; 0 keeps high resolution authoring surface.')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    out=Path(args.out).resolve()
    out.mkdir(parents=True,exist_ok=True)
    reports={}
    for f in (False,True):
        clear()
        body=body_base(f,args.triangles)
        rig=skin(body,f)
        shape_keys(body,f)
        key='female' if f else 'male'
        reports[key]=verify(body,rig)
        body['de_asset_role']='body_base'
        body['de_authoring_version']='DE102'
        body['de_body_variant']=key
        body['de_original_geometry']=True
        bpy.ops.wm.save_as_mainfile(filepath=str(out/('deep-earth-base-'+key+'.blend')))
        bpy.ops.export_scene.gltf(filepath=str(out/('deep-earth-base-'+key+'.glb')),export_format='GLB',
                                  export_extras=True,export_animations=False,export_morph=True,export_morph_normal=False,export_skins=True)
    (out/'body-validation.json').write_text(json.dumps(reports,indent=2)+'\n')
    print('DE102 validation:',json.dumps({k:{a:b for a,b in v.items() if a!='shape_keys'} for k,v in reports.items()}))


if __name__=='__main__':
    main()
