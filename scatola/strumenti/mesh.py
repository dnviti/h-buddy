"""Funzioni di mesh usate dentro Blender da scena_base.py, scene.py e montaggio_mesh.py."""
import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def pulisci():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def carica(percorso, nome=None):
    bpy.ops.wm.stl_import(filepath=percorso)
    o = bpy.context.selected_objects[0]
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(o.data)
    bm.free()
    if nome:
        o.name = nome
    return o


def carica_corpi(percorso):
    prima = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=percorso, forward_axis="Y", up_axis="Z")
    nuovi = [o for o in bpy.data.objects if o not in prima]
    for o in nuovi:
        if "custom_normal" in o.data.attributes:              # le normali dell'OBJ non valgono piu' dopo aver unito i vertici
            o.data.attributes.remove(o.data.attributes["custom_normal"])
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bm.to_mesh(o.data)
        bm.free()
    return nuovi


def volume(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    v = bm.calc_volume(signed=True)
    bm.free()
    return v


def bordi(o):
    """(spigoli non chiusi, numero di gusci separati)."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    aperti = sum(1 for e in bm.edges if not e.is_manifold)
    bm.verts.ensure_lookup_table()
    visti, gusci = set(), 0
    for v in bm.verts:
        if v.index in visti:
            continue
        gusci += 1
        pila = [v]
        visti.add(v.index)
        while pila:
            for e in pila.pop().link_edges:
                for w in e.verts:
                    if w.index not in visti:
                        visti.add(w.index)
                        pila.append(w)
    bm.free()
    return aperti, gusci


def booleana(a, b, op="INTERSECT", nome="B"):
    """Nuovo oggetto a op b (solutore Manifold)."""
    n = bpy.data.objects.new(nome, a.data.copy())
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


def vol_comune(a, b):
    A, B = scatola(a), scatola(b)
    if any(A[0][i] >= B[1][i] or B[0][i] >= A[1][i] for i in range(3)):
        return 0.0, None
    c = booleana(a, b)
    v = abs(volume(c)) if len(c.data.polygons) else 0.0
    centro = np.mean([c.matrix_world @ x.co for x in c.data.vertices], axis=0).round(1).tolist() if v > 0 else None
    bpy.data.objects.remove(c)
    return v, centro


def punti(o):
    n = len(o.data.vertices)
    a = np.empty(n * 3)
    o.data.vertices.foreach_get("co", a)
    a = a.reshape(-1, 3)
    M = np.array(o.matrix_world)
    return a @ M[:3, :3].T + M[:3, 3]


def scatola(o):
    p = punti(o)
    return p.min(0), p.max(0)


def triangoli(o):
    o.data.calc_loop_triangles()
    n = len(o.data.loop_triangles)
    i = np.empty(n * 3, dtype=int)
    o.data.loop_triangles.foreach_get("vertices", i)
    t = punti(o)[i].reshape(-1, 3, 3)
    c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    a = np.linalg.norm(c, axis=1)
    ok = a > 1e-9
    return t[ok], c[ok] / a[ok][:, None], a[ok] / 2


def albero(o):
    p = [Vector(v) for v in punti(o)]
    return BVHTree.FromPolygons(p, [tuple(f.vertices) for f in o.data.polygons])


def cilindro(p, d, r, h, nome="cil"):
    """Cilindro pieno con base in p e asse d."""
    d = Vector(d).normalized()
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=48, location=Vector(p) + d * h / 2)
    o = bpy.context.object
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    bpy.context.view_layer.update()
    o.name = nome
    return o


def unisci(oggetti, nome):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in oggetti:
        o.select_set(True)
    bpy.context.view_layer.objects.active = oggetti[0]
    bpy.ops.object.join()
    oggetti[0].name = nome
    return oggetti[0]
