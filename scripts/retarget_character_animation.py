"""Retarget authorized armature actions to DE103 without modifying source bones.
Rotation-only, no root motion/IK/finger retarget: gameplay controls world position.
Call retarget_action(source_armature, target_armature, action) inside Blender.
"""
import math
import bpy

ALIASES={
 'root':('root','Bip01'),
 'pelvis':('pelvis','Bip01 Pelvis'),
 'spine_01':('spine_01','Bip01 Spine'),
 'spine_02':('spine_02','Bip01 Spine1'),
 'spine_03':('spine_03','Bip01 Spine2'),
 'neck_01':('neck_01','Bip01 Neck'),
 'Head':('Head','Bip01 Head'),
}
for side in ('l','r'):
    for part,old in (('clavicle','Clavicle'),('upperarm','UpperArm'),('lowerarm','ForeArm'),('hand','Hand'),('thigh','Thigh'),('calf','Calf'),('foot','Foot')):
        key=part+'_'+side
        ALIASES[key]=(key,'Bip01 '+side.upper()+' '+old)

def retarget_action(source,target,action,frame_step=1):
    if source==target or source.type!='ARMATURE' or target.type!='ARMATURE':
        raise ValueError('Two distinct armatures required')
    if not action or not isinstance(frame_step,int) or frame_step<1:
        raise ValueError('Action and a positive integer frame step required')
    mapping={}
    for name,aliases in ALIASES.items():
        dst=target.pose.bones.get(name)
        src=next((source.pose.bones.get(a) for a in aliases if source.pose.bones.get(a)),None)
        if dst and src:
            source_rest=(source.matrix_world@src.bone.matrix_local).to_quaternion()
            target_rest=(target.matrix_world@dst.bone.matrix_local).to_quaternion()
            mapping[name]=(src,dst,target_rest.inverted()@source_rest)
    if not all(k in mapping for k in ('pelvis','spine_01','Head','thigh_l','thigh_r','upperarm_l','upperarm_r')):
        raise ValueError('Rig mapping incomplete; no partial animation is installed')
    scene=bpy.context.scene;old_frame=scene.frame_current
    source.animation_data_create();target.animation_data_create()
    old_src=source.animation_data.action;old_dst=target.animation_data.action
    old_bases={b.name:(b.rotation_mode,b.matrix_basis.copy()) for b in target.pose.bones}
    old_source_bases={b.name:b.matrix_basis.copy() for b in source.pose.bones}
    result=bpy.data.actions.new('DE103_'+action.name)
    result.use_fake_user=True
    start,end=map(int,(math.floor(action.frame_range[0]),math.ceil(action.frame_range[1])))
    frames=sorted(set(range(start,end+1,frame_step))|{end})
    try:
        source.animation_data.action=action
        target.animation_data.action=result
        for b in target.pose.bones:
            b.matrix_basis.identity();b.rotation_mode='QUATERNION'
        previous={}
        for frame in frames:
            scene.frame_set(frame)
            for name,(src,dst,axis) in mapping.items():
                q=(axis@src.matrix_basis.to_quaternion()@axis.inverted()).normalized()
                if name in previous and q.dot(previous[name])<0:q.negate()
                previous[name]=q.copy()
                dst.rotation_quaternion=q
                dst.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=name)
        return result,{'mapped':sorted(mapping),'unmapped':sorted(set(ALIASES)-set(mapping)),'frames':len(frames),'root_translation':False}
    except Exception:
        target.animation_data.action=old_dst
        bpy.data.actions.remove(result)
        raise
    finally:
        source.animation_data.action=old_src;target.animation_data.action=old_dst
        scene.frame_set(old_frame)
        for b in source.pose.bones:b.matrix_basis=old_source_bases[b.name]
        for b in target.pose.bones:
            mode,basis=old_bases[b.name];b.rotation_mode=mode;b.matrix_basis=basis
        bpy.context.view_layer.update()
