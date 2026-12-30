"""Mesh functions used inside Blender by scene_base.py, scenes.py and assembly_mesh.py."""
import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load(path, name=None):
    bpy.ops.wm.stl_import(filepath=path)
    o = bpy.context.selected_objects[0]
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(o.data)
    bm.free()
    if name:
        o.name = name
    return o


def load_bodies(path):
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=path, forward_axis="Y", up_axis="Z")
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if "custom_normal" in o.data.attributes:              # the OBJ normals are no longer valid after merging the vertices
            o.data.attributes.remove(o.data.attributes["custom_normal"])
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.to_mesh(o.data)
        bm.free()
    return new


def volume(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    v = bm.calc_volume(signed=True)
    bm.free()
    return v


def borders(o):
    """(non-closed edges, number of separate shells)."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    open_edges = sum(1 for e in bm.edges if not e.is_manifold)
    bm.verts.ensure_lookup_table()
    seen, shells = set(), 0
    for v in bm.verts:
        if v.index in seen:
            continue
        shells += 1
        stack = [v]
        seen.add(v.index)
        while stack:
            for e in stack.pop().link_edges:
                for w in e.verts:
                    if w.index not in seen:
                        seen.add(w.index)
                        stack.append(w)
    bm.free()
    return open_edges, shells


def boolean(a, b, op="INTERSECT", name="B"):
    """New object a op b (Manifold solver)."""
    n = bpy.data.objects.new(name, a.data.copy())
    n.matrix_world = a.matrix_world.copy()
    bpy.context.collection.objects.link(n)
    m = n.modifiers.new("b", "BOOLEAN")
    m.operation, m.object, m.solver = op, b, "MANIFOLD"
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(n.evaluated_get(dg))
    n.modifiers.clear()
    n.data = me
    return n


def common_volume(a, b):
    A, B = bbox(a), bbox(b)
    if any(A[0][i] >= B[1][i] or B[0][i] >= A[1][i] for i in range(3)):
        return 0.0, None
    c = boolean(a, b)
    v = abs(volume(c)) if len(c.data.polygons) else 0.0
    center = np.mean([c.matrix_world @ x.co for x in c.data.vertices], axis=0).round(1).tolist() if v > 0 else None
    bpy.data.objects.remove(c)
    return v, center


def points(o):
    n = len(o.data.vertices)
    a = np.empty(n * 3)
    o.data.vertices.foreach_get("co", a)
    a = a.reshape(-1, 3)
    M = np.array(o.matrix_world)
    return a @ M[:3, :3].T + M[:3, 3]


def bbox(o):
    p = points(o)
    return p.min(0), p.max(0)


def triangles(o):
    o.data.calc_loop_triangles()
    n = len(o.data.loop_triangles)
    i = np.empty(n * 3, dtype=int)
    o.data.loop_triangles.foreach_get("vertices", i)
    t = points(o)[i].reshape(-1, 3, 3)
    c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    a = np.linalg.norm(c, axis=1)
    ok = a > 1e-9
    return t[ok], c[ok] / a[ok][:, None], a[ok] / 2


def tree(o):
    p = [Vector(v) for v in points(o)]
    return BVHTree.FromPolygons(p, [tuple(f.vertices) for f in o.data.polygons])


def cylinder(p, d, r, h, name="cyl"):
    """Solid cylinder with its base at p and axis d."""
    d = Vector(d).normalized()
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=48, location=Vector(p) + d * h / 2)
    o = bpy.context.object
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    bpy.context.view_layer.update()
    o.name = name
    return o


def join(objs, name):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = name
    return objs[0]
