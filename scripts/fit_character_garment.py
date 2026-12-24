"""Bind an independently authored garment to an original DE body.

Run from Blender with --python-expr, or:
  blender -b rigged_scene.blend --python scripts/fit_character_garment.py -- \
    --body DE_Body_F --garment MyCoat --coverage torso --out fitted.blend

This is an authoring operation, not a runtime cloth simulation. It creates
garment shape keys and skin groups from a stable barycentric correspondence.
Never use it on a garment baked into the body: separate the meshes first.
"""
import argparse
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REGIONS={'torso','pelvis','upper_arms','forearms','thighs','calves','feet','head'}
GAP=.004
MAX_DISTANCE=.12


def barycentric(p,a,b,c):
    u,v,w=b-a,c-a,p-a
    uu,uv,vv=u.dot(u),u.dot(v),v.dot(v)
    det=uu*vv-uv*uv
    if abs(det)<1e-14:
        raise ValueError('Degenerate body triangle')
    q=(vv*w.dot(u)-uv*w.dot(v))/det
    r=(uu*w.dot(v)-uv*w.dot(u))/det
    weights=[max(0.,min(1.,x)) for x in (1-q-r,q,r)]
    return [x/sum(weights) for x in weights]


def frame(a,b,c):
    tx=(b-a).normalized()
    normal=(b-a).cross(c-a).normalized()
    ty=normal.cross(tx).normalized()
    return tx,ty,normal


def make_tree(verts,tris):
    return BVHTree.FromPolygons(verts,tris,all_triangles=True)


def weight_point(points,weights):
    return sum((p*w for p,w in zip(points,weights)),Vector((0,0,0)))


def bind(body,garment,gap=GAP,maxdist=MAX_DISTANCE):
    if body==garment or body.type!='MESH' or garment.type!='MESH':
        raise ValueError('Body and garment must be two independent mesh objects')
    if body.get('de_asset_role')!='body_base':
        raise ValueError('Body must be an explicitly registered independent base')
    if garment.data.shape_keys:
        raise ValueError('Garment already has shape keys; use a separate source copy')
    bpy.context.view_layer.update()
    # mesh loop triangles preserve original vertex indices
    body.data.calc_loop_triangles()
    tri=[tuple(t.vertices) for t in body.data.loop_triangles]
    if len(tri)!=len(body.data.polygons):
        raise ValueError('Body must use the stable triangulated topology')
    verts=[v.co.copy() for v in body.data.vertices]
    tree=make_tree(verts,tri)
    to_body=body.matrix_world.inverted() @ garment.matrix_world
    records=[]
    for v in garment.data.vertices:
        p=to_body @ v.co
        hit,n,i,d=tree.find_nearest(p)
        if hit is None or d>maxdist:
            raise ValueError(f'Unbound garment vertex {v.index}: distance {d}')
        indices=tri[i]
        a,b,c=(verts[j] for j in indices)
        weights=barycentric(hit,a,b,c)
        u,vv,normal=frame(a,b,c)
        offset=p-hit
        records.append((indices,weights,offset.dot(u),offset.dot(vv),max(gap,offset.dot(normal))))
    return tri,records


def reconstruct(verts,tris,records,gap=GAP,garment_triangles=()):
    tree=make_tree(verts,tris)
    result=[]
    for indices,weights,du,dv,dn in records:
        a,b,c=(verts[j] for j in indices)
        u,v,n=frame(a,b,c)
        p=weight_point([a,b,c],weights)+du*u+dv*v+dn*n
        # Correct contact locally after changing shape; cap corrections so a
        # near-degenerate triangle can't launch a garment across the body.
        for _ in range(5):
            q,normal,idx,d=tree.find_nearest(p)
            if q is None:
                raise ValueError('Invalid shrunk or deformed surface')
            signed=(p-q).dot(normal)
            if signed>=gap-1e-5:
                break
            push=min(.025,gap-signed)
            p+=normal*push
        result.append(p)
    # Vertex-only projection misses a surface triangle cutting through a
    # curved body. Inspect centroids and edge midpoints and distribute small
    # normal corrections to the garment's own vertices.
    for _ in range(6):
        corrections=[Vector((0,0,0)) for _ in result]
        for tri in garment_triangles:
            a,b,c=tri
            for ids in ((a,b),(b,c),(c,a),(a,b,c)):
                p=sum((result[i] for i in ids),Vector())/len(ids)
                q,n,_,_=tree.find_nearest(p)
                signed=(p-q).dot(n)
                if signed<gap:
                    delta=n*min(.02,gap-signed)
                    for i in ids:
                        if delta.length>corrections[i].length:
                            corrections[i]=delta.copy()
        if max((p.length for p in corrections),default=0)<1e-5:
            break
        for i,p in enumerate(corrections):
            result[i]+=p
    return result


def measure(verts,tris,garment_points,garment_triangles=()):
    tree=make_tree(verts,tris)
    pts=list(garment_points)
    for a,b,c in garment_triangles:
        pts.extend([(garment_points[a]+garment_points[b]+garment_points[c])/3,
                    (garment_points[a]+garment_points[b])/2,(garment_points[b]+garment_points[c])/2,
                    (garment_points[c]+garment_points[a])/2])
    d=[]
    for p in pts:
        q,n,_,_=tree.find_nearest(p)
        d.append((p-q).dot(n))
    return dict(samples=len(d),minimum_signed_clearance_m=round(min(d),6),
                penetration_samples=sum(v<-.0005 for v in d),
                near_contact_samples=sum(v<GAP*.5 for v in d))


def fit(body,garment,coverage, gap=GAP):
    if not coverage or not set(coverage)<=REGIONS:
        raise ValueError('Explicit valid coverage regions required')
    rig=next((m.object for m in body.modifiers if m.type=='ARMATURE'),None)
    if rig is None:
        raise ValueError('Missing body armature')
    if any(m.type=='ARMATURE' for m in garment.modifiers) or len(garment.vertex_groups):
        raise ValueError('Garment is already rigged; authoring source must be independent')
    tris,records=bind(body,garment,gap)
    to_local=garment.matrix_world.inverted() @ body.matrix_world
    rest=[v.co.copy() for v in body.data.vertices]
    garment.data.calc_loop_triangles()
    clothing_tris=[tuple(t.vertices) for t in garment.data.loop_triangles]
    rest_fitted=reconstruct(rest,tris,records,gap,clothing_tris)
    for v,p in zip(garment.data.vertices,rest_fitted):
        v.co=to_local @ p
    garment.data.update()
    garment.shape_key_add(name='Basis')
    # Transfer actual skin influence by barycentric interpolation, then keep
    # at most four influences and normalize for the mobile renderer.
    for name in [g.name for g in body.vertex_groups]:
        garment.vertex_groups.new(name=name)
    for i,(inds,weights,*_) in enumerate(records):
        influence={}
        for vi,w in zip(inds,weights):
            for g in body.data.vertices[vi].groups:
                influence[g.group]=influence.get(g.group,0)+w*g.weight
        vals=sorted(influence.items(),key=lambda ab:-ab[1])[:4]
        total=sum(w for _,w in vals)
        if total<=0:
            raise ValueError(f'No skin weights at garment vertex {i}')
        for group,w in vals:
            garment.vertex_groups[group].add([i],w/total,'REPLACE')
    garment.data.calc_loop_triangles()
    clothing_tris=[tuple(t.vertices) for t in garment.data.loop_triangles]
    results={'Basis':measure(rest,tris,rest_fitted,clothing_tris)}
    for key in body.data.shape_keys.key_blocks:
        if key.name=='Basis':
            continue
        verts=[v.co.copy() for v in key.data]
        pos=reconstruct(verts,tris,records,gap,clothing_tris)
        dest=garment.shape_key_add(name=key.name)
        for i,p in enumerate(pos):
            dest.data[i].co=to_local @ p
        results[key.name]=measure(verts,tris,pos,clothing_tris)
    # Do not silently call a failed fit wearable. Caller must inspect report.
    garment['de_asset_role']='garment'
    garment['de_coverage_regions']=json.dumps(sorted(set(coverage)))
    garment['de_minimum_clearance_m']=gap
    garment['de_fit_has_penetration']=any(v['penetration_samples'] for v in results.values())
    mod=garment.modifiers.new('DE shared skin','ARMATURE')
    mod.object=rig
    return results


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--body',required=True)
    p.add_argument('--garment',required=True)
    p.add_argument('--coverage',nargs='+',required=True)
    p.add_argument('--out',required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    report=fit(bpy.data.objects[a.body],bpy.data.objects[a.garment],a.coverage)
    out=Path(a.out).resolve()
    out.with_suffix('.validation.json').write_text(json.dumps(report,indent=2)+'\n')
    if any(v['penetration_samples'] for v in report.values()):
        raise RuntimeError('Garment fit not certified; inspect validation report; no file saved')
    bpy.ops.wm.save_as_mainfile(filepath=str(out))


if __name__=='__main__':
    main()
