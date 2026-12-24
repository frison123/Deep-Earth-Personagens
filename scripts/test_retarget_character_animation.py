"""Synthetic smoke test: run with a generated DE103 .blend open in Blender."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from mathutils import Quaternion
from retarget_character_animation import retarget_action,ALIASES
target=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
source=target.copy();source.data=target.data.copy();bpy.context.collection.objects.link(source)
source.animation_data_clear()
for name,aliases in ALIASES.items():
    bone=source.data.bones.get(name)
    if bone:bone.name=aliases[-1]
upper=source.pose.bones['Bip01 L UpperArm'];upper.rotation_mode='QUATERNION'
upper.rotation_quaternion=Quaternion((0,0,1),0);upper.keyframe_insert(data_path='rotation_quaternion',frame=1)
upper.rotation_quaternion=Quaternion((0,0,1),.5);upper.keyframe_insert(data_path='rotation_quaternion',frame=12)
action=source.animation_data.action
result,report=retarget_action(source,target,action)
assert len(report['mapped'])==21 and report['frames']==12 and not report['root_translation']
assert target.animation_data.action is None and source.animation_data.action==action
target.animation_data.action=result;bpy.context.scene.frame_set(12)
assert abs(target.pose.bones['upperarm_l'].rotation_quaternion.angle-.5)<1e-4
print('DE103 retarget synthetic 21 mapped, 12 frames, pose restored, rotation .5 rad')
