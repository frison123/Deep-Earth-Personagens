"""Evaluate candidate structural integrity and clothing contact at combined DNA/poses.
Returns nonzero when intersections are found; never edits shipped assets.
blender -b -t 2 --python-exit-code 1 --python scripts/test_layered_avatars.py -- --dir /tmp/de103
"""
import argparse
import json
import re
import struct
import sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fit_character_garment import measure
from test_character_body_pipeline import evaluated_mesh
from build_character_bases import topology

def glb_check(path):
    with path.open('rb') as f:
        magic,version,_=struct.unpack('<4sII',f.read(12))
        assert magic==b'glTF' and version==2
        size,kind=struct.unpack('<II',f.read(8))
        assert kind==0x4e4f534a
        j=json.loads(f.read(size))
    assert len(j['skins'])==1 and len(j['skins'][0]['joints'])==21
    body=next(m for m in j['meshes'] if len(m.get('extras',{}).get('targetNames',[]))==52)
    assert all(len(p['targets'])==52 and 'JOINTS_0' in p['attributes'] and 'WEIGHTS_0' in p['attributes'] for p in body['primitives'])
    mask_names={re.sub(r'\.\d{3}$','',j['materials'][p['material']]['name']) for p in body['primitives']}
    assert {'DE_mask_tunic','DE_mask_trousers','DE_mask_boots'}<=mask_names
    assert all('COLOR_0' in p['attributes'] for p in body['primitives'])
    return {'joints':21,'body_keys':52,'body_primitives':len(body['primitives']),'skin_vertex_color':True,'mask_materials':sorted(mask_names)}

def set_dna(objects,values):
    for ob in objects:
        sk=ob.data.shape_keys
        if sk is None:continue
        for k in list(sk.key_blocks)[1:]:
            slider,sign=k.name.removeprefix('DE_').rsplit('_',1)
            k.value=max(0,values.get(slider,0)*(1 if sign=='pos' else -1))
    bpy.context.view_layer.update()

def contacts(body,garments):
    b,t=evaluated_mesh(body)
    return {g.name:measure(b,t,*evaluated_mesh(g)) for g in garments}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--dir',required=True)
    a=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);directory=Path(a.dir)
    report={}
    for gender in ('male','female'):
        bpy.ops.wm.open_mainfile(filepath=str(directory/f'de103-{gender}.blend'))
        body=next(o for o in bpy.context.scene.objects if o.get('de_asset_role')=='body_base')
        rig=body.parent;objects=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.parent==rig]
        assert topology(body)['nonmanifold_edges']==0
        assert all(abs(sum(g.weight for g in v.groups)-1)<1e-4 for v in body.data.vertices)
        garments=[o for o in objects if o.get('de_role') in ('tunic','trousers','boots','cuirass')]
        assert len(garments)==4
        values={'height':.5,'shoulders':.4,'breastVolume':.5,'waist':-.5,'hips':.4,'gluteVolume':.5,'thighVolume':.45,'calfVolume':.3,'muscle':.35}
        r={'glb':glb_check(directory/f'de103-{gender}.glb')}
        set_dna(objects,{});r['neutral']=contacts(body,garments)
        set_dna(objects,values);r['combined']=contacts(body,garments)
        for name,angles in {'upperarm_l':(.15,.25,.3),'upperarm_r':(-.15,-.25,-.3),'spine_02':(.05,.1,.1),'thigh_l':(.32,.05,0),'calf_l':(-.25,0,0)}.items():
            bone=rig.pose.bones.get(name);bone.rotation_mode='XYZ';bone.rotation_euler=angles
        bpy.context.view_layer.update();r['combined_pose']=contacts(body,garments)
        report[gender]=r
        print(gender,{case:{k:v['penetration_samples'] for k,v in r[case].items()} for case in ('neutral','combined','combined_pose')})
    (directory/'layered-combined-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    failed=sum(v['penetration_samples'] for r in report.values() for case in ('neutral','combined','combined_pose') for v in r[case].values())
    if failed:raise RuntimeError(f'Candidate NOT approved: {failed} penetration samples across scenarios')
if __name__=='__main__':main()
