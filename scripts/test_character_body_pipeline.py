"""QA original body and independent garment fitting, with real Blender geometry."""
import argparse
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit_character_garment import fit,measure,GAP
from build_character_bases import mesh_object,verify,SHAPES


def make_torso_shell(body):
    # QA-only garment surface made from the body envelope. Distinct geometry,
    # no imported/third-party clothing. An artist's coat is a separate later test.
    verts,faces,mapping=[],[],{}
    for p in body.data.polygons:
        if all(1.02<=body.data.vertices[i].co.z<=1.39 and abs(body.data.vertices[i].co.x)<.225 for i in p.vertices):
            f=[]
            for i in p.vertices:
                if i not in mapping:
                    v=body.data.vertices[i]
                    mapping[i]=len(verts)
                    verts.append(v.co+v.normal*.016)
                f.append(mapping[i])
            faces.append(tuple(f))
    assert len(faces)>200
    return mesh_object('Independent QA torso shell',verts,faces)


def evaluated_mesh(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    try:
        mesh.calc_loop_triangles()
        return [ev.matrix_world@v.co for v in mesh.vertices],[tuple(t.vertices) for t in mesh.loop_triangles]
    finally:
        ev.to_mesh_clear()


def check_export_glb(path):
    import struct
    with open(path,'rb') as f:
        magic,version,length=struct.unpack('<4sII',f.read(12))
        assert magic==b'glTF' and version==2
        size,kind=struct.unpack('<II',f.read(8))
        assert kind==0x4e4f534a
        j=json.loads(f.read(size))
    assert len(j['skins'])==1
    assert len(j['skins'][0]['joints'])>=20
    m=next(m for m in j['meshes'] if m.get('extras',{}).get('targetNames'))
    assert len(m['extras']['targetNames'])==26
    assert all(len(p.get('targets',[]))==26 for p in m['primitives'])
    assert all('JOINTS_0' in p['attributes'] and 'WEIGHTS_0' in p['attributes'] for p in m['primitives'])
    return {'bytes':path.stat().st_size,'skin_joints':len(j['skins'][0]['joints']),'morph_targets':len(m['extras']['targetNames'])}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--dir',required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    directory=Path(a.dir).resolve()
    profiles=json.loads((Path(__file__).resolve().parent.parent/'art-source/character-bases/class-profiles.json').read_text())['profiles']
    assert set(profiles)=={cls+'_'+body for cls in ('assasin','shaman','sura','warrior','knight','necromancer') for body in ('male','female')}
    for Pr in profiles.values():
        assert Pr['base']=='deep-earth-base-'+Pr['body']+'.glb'
        assert all(k in SHAPES and -1<=v<=1 for k,v in Pr['dna'].items())
    reports={}
    for gender in ('male','female'):
        bpy.ops.wm.open_mainfile(filepath=str(directory/('deep-earth-base-'+gender+'.blend')))
        body=next(o for o in bpy.context.scene.objects if o.get('de_asset_role')=='body_base')
        rig=body.parent
        report=verify(body,rig)
        garment=make_torso_shell(body)
        fit_report=fit(body,garment,['torso'])
        assert all(v['penetration_samples']==0 for v in fit_report.values()), {k:v for k,v in fit_report.items() if v['penetration_samples']}
        # Combined volumes and animated pose are separate gates; the tool
        # does not hide errors by removing collision samples.
        for shape,amount in (('breastVolume_pos',.8),('waist_neg',.75),('abdomen_pos',.6),('chest_pos',.5)):
            for obj in (body,garment):
                obj.data.shape_keys.key_blocks['DE_'+shape].value=amount
        bpy.context.view_layer.update()
        b,t=evaluated_mesh(body);g,gt=evaluated_mesh(garment)
        combo=measure(b,t,g,gt)
        for bone,axis,angle in (('upperarm_l',1,.35),('upperarm_r',1,-.25),('spine_02',1,.15)):
            pb=rig.pose.bones[bone];pb.rotation_mode='XYZ';pb.rotation_euler[axis]=angle
        bpy.context.view_layer.update()
        b,t=evaluated_mesh(body);g,gt=evaluated_mesh(garment)
        pose=measure(b,t,g,gt)
        report={'base':report,'export':check_export_glb(directory/('deep-earth-base-'+gender+'.glb')),
                'individual_keys':fit_report,'combined':combo,'pose':pose}
        reports[gender]=report
        print('DE102 QA',gender,'individual',len(fit_report),'combined',combo,'pose',pose)
        bpy.ops.wm.save_as_mainfile(filepath=str(directory/('qa-fitted-'+gender+'.blend')))
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete(use_global=False)
        bpy.ops.import_scene.gltf(filepath=str(directory/('deep-earth-base-'+gender+'.glb')),merge_vertices=True)
        imported=next(o for o in bpy.context.scene.objects if o.type=='MESH')
        sk=next(m for m in imported.modifiers if m.type=='ARMATURE')
        assert len(sk.object.data.bones)>=20
        assert len(imported.data.shape_keys.key_blocks)==27
        assert all(abs(sum(g.weight for g in v.groups)-1)<1e-4 for v in imported.data.vertices)
        report['roundtrip_blender']={'bones':len(sk.object.data.bones),'shape_keys':len(imported.data.shape_keys.key_blocks)-1,
                                    'vertices':len(imported.data.vertices)}
    (directory/'garment-validation.json').write_text(json.dumps(reports,indent=2)+'\n')
    assert all(r['combined']['penetration_samples']==0 and r['pose']['penetration_samples']==0 for r in reports.values()),'Combined or pose intersections require corrective authoring'


if __name__=='__main__':
    main()
