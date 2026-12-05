"""models_common — shared Blender helpers for WANTED: CAIRO asset pipeline.
Run any generator with:  LD_LIBRARY_PATH=/home/user/stublibs <venv>/python tools/<script>.py
"""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atlas_layout as AL

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "Assets", "Game", "Resources", "Models")

# ---------------------------------------------------------------- scene utils
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def new_collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def purge_orphans():
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.actions,
                  bpy.data.armatures, bpy.data.objects, bpy.data.images,
                  bpy.data.cameras, bpy.data.lights):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


# ---------------------------------------------------------------- materials
def make_material(name):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    return mat


# ---------------------------------------------------------------- face tagging (bmesh int layers)
class T:
    SHELL = 1; GROUND = 2; ROOF = 3; PARAPET = 4; CORNICE = 5; DOOR = 6
    SIGN = 7; AWNING = 8; MASHRABIYA = 9; BRICK = 10; HEDGE = 11; TANK = 12
    DISH = 13; AC = 14; WOOD = 15; SLAB = 16; RAILING = 17; LEAF = 18
    METAL = 19; LAMP = 20; PLASTIC = 21; CRATE = 22; SACK = 23; BARK = 24
    TRASH = 25; STRIPE = 26; WHEEL = 27; NET = 28; DARK = 29; CANVAS = 30
    HULL = 31; DECK = 32; MAST = 33; SAIL = 34; PILLAR = 35; RAIL = 36
    PLANK = 37; HUT = 38


def face_layers(bm):
    """create (or fetch) the int layers used to tag faces"""
    def get(name):
        return bm.faces.layers.int.get(name) or bm.faces.layers.int.new(name)
    return {"tag": get("tag"), "side": get("side"), "floor": get("floor"), "shop": get("shop")}


def tag_face(f, L, tag, side=0, floor=0, shop=0):
    f[L["tag"]] = tag
    f[L["side"]] = side
    f[L["floor"]] = floor
    f[L["shop"]] = shop


def face_tag(f, L, key="tag"):
    return f[L[key]]


def set_face_uv_bm(bm, f, rect, flip_u=False, flip_v=False, bounds=None):
    """Map a bmesh face into an atlas rect (dominant-axis planar projection).
    bounds=(umin,umax,vmin,vmax) overrides the per-face bbox so a whole region
    can share one continuous projection (used for characters)."""
    uv = bm.loops.layers.uv.verify()
    verts = f.verts
    # manual face normal — bmesh can report (0,0,0) for freshly created ngons
    v0, v1, v2 = verts[0].co, verts[1].co, verts[2].co
    n = (v1 - v0).cross(v2 - v0)
    if n.length_squared < 1e-12:
        n = verts[-1].co - v0
        if n.length_squared < 1e-12:
            n = type(n)((0, 0, 1))
    ax = 0 if (abs(n.z) >= abs(n.x) and abs(n.z) >= abs(n.y)) else (1 if abs(n.y) >= abs(n.x) else 2)
    if ax == 0:
        us = [v.co.x for v in verts]; vs = [v.co.y for v in verts]
    elif ax == 1:
        us = [v.co.x for v in verts]; vs = [v.co.z for v in verts]
    else:
        us = [v.co.y for v in verts]; vs = [v.co.z for v in verts]
    if bounds is not None:
        umin, umax, vmin, vmax = bounds
    else:
        umin, umax = min(us), max(us)
        vmin, vmax = min(vs), max(vs)
    du = (umax - umin) or 1.0
    dv = (vmax - vmin) or 1.0
    u0, v0, u1, v1 = _rect_uv(rect)
    for loop in f.loops:
        co = loop.vert.co
        if ax == 0:
            fu, fv = co.x, co.y
        elif ax == 1:
            fu, fv = co.x, co.z
        else:
            fu, fv = co.y, co.z
        tu = (fu - umin) / du
        tv = (fv - vmin) / dv
        if flip_u: tu = 1.0 - tu
        if flip_v: tv = 1.0 - tv
        loop[uv].uv = (u0 + (u1 - u0) * tu, v0 + (v1 - v0) * tv)


def set_bm_materials(bm, slots):
    """assign per-face material indices: slots = list of material names (index order)"""
    pass  # material_index set directly on faces; mesh slots bound at object creation


# ---------------------------------------------------------------- UV utils
def _rect_uv(rect, W=AL.W, H=AL.H):
    """PIL top-left rect -> (u0, v0, u1, v1) with OpenGL-style v (bottom-left origin)"""
    x0, y0, x1, y1 = rect
    return (x0 / W, 1.0 - y1 / H, x1 / W, 1.0 - y0 / H)


def set_face_uv(me, poly, rect, flip_u=False, flip_v=False):
    """Map one polygon into an atlas rect using its dominant-axis planar projection."""
    n = poly.normal
    verts = [me.vertices[i] for i in poly.vertices]
    if abs(n.z) >= abs(n.x) and abs(n.z) >= abs(n.y):
        us = [v.co.x for v in verts]; vs = [v.co.y for v in verts]
    elif abs(n.y) >= abs(n.x):
        us = [v.co.x for v in verts]; vs = [v.co.z for v in verts]
    else:
        us = [v.co.y for v in verts]; vs = [v.co.z for v in verts]
    umin, umax = min(us), max(us)
    vmin, vmax = min(vs), max(vs)
    du = (umax - umin) or 1.0
    dv = (vmax - vmin) or 1.0
    u0, v0, u1, v1 = _rect_uv(rect)
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for li in poly.loop_indices:
        vi = me.loops[li].vertex_index
        u = (me.vertices[vi].co.x if abs(n.z) >= abs(n.x) and abs(n.z) >= abs(n.y)
             else me.vertices[vi].co.y if abs(n.y) >= abs(n.x) else me.vertices[vi].co.y)
        # recompute per-vertex consistently with axis choice above
        co = me.vertices[vi].co
        if abs(n.z) >= abs(n.x) and abs(n.z) >= abs(n.y):
            fu, fv = co.x, co.y
        elif abs(n.y) >= abs(n.x):
            fu, fv = co.x, co.z
        else:
            fu, fv = co.y, co.z
        tu = (fu - umin) / du
        tv = (fv - vmin) / dv
        if flip_u: tu = 1.0 - tu
        if flip_v: tv = 1.0 - tv
        uu = u0 + (u1 - u0) * tu
        vv = v0 + (v1 - v0) * tv
        uv[li].uv = (uu, vv)


def remap_face_uv(me, poly, rect, u_values, v_values):
    """Map polygon loops using precomputed per-loop param coords in [0,1]."""
    u0, v0, u1, v1 = _rect_uv(rect)
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.active.data
    for k, li in enumerate(poly.loop_indices):
        tu = u_values[k]; tv = v_values[k]
        uv[li].uv = (u0 + (u1 - u0) * tu, v0 + (v1 - v0) * tv)


def assign_regions(me, default_rect, rules=None, mat_slots=None):
    """Assign UV regions per polygon. rules: list of (predicate(poly)->bool, rect)."""
    rules = rules or []
    for poly in me.polygons:
        rect = default_rect
        for pred, r in rules:
            if pred(poly):
                rect = r
                break
        set_face_uv(me, poly, rect)


# ---------------------------------------------------------------- mesh builders
def add_box(bm, center, size, tag=T.SHELL, side=0, floor=0, shop=0):
    """Create a box; returns the new faces (tagged via int layers)."""
    L = face_layers(bm)
    cx, cy, cz = center
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    coords = [
        (cx - sx, cy - sy, cz - sz), (cx + sx, cy - sy, cz - sz),
        (cx + sx, cy + sy, cz - sz), (cx - sx, cy + sy, cz - sz),
        (cx - sx, cy - sy, cz + sz), (cx + sx, cy - sy, cz + sz),
        (cx + sx, cy + sy, cz + sz), (cx - sx, cy + sy, cz + sz),
    ]
    faces_idx = [
        (0, 1, 5, 4),  # front  -Y
        (2, 3, 7, 6),  # back   +Y
        (1, 2, 6, 5),  # right  +X
        (3, 0, 4, 7),  # left   -X
        (4, 5, 6, 7),  # top    +Z
        (0, 3, 2, 1),  # bottom -Z
    ]
    vs = [bm.verts.new(c) for c in coords]
    bm.verts.ensure_lookup_table()
    new_faces = []
    for fi, fidx in enumerate(faces_idx):
        f = bm.faces.new([vs[i] for i in fidx])
        tag_face(f, L, tag, side=fi, floor=floor, shop=shop)
        new_faces.append(f)
    return new_faces


def add_cylinder(bm, center, radius, depth, segments=12, axis="z", tag=T.METAL):
    L = face_layers(bm)
    cx, cy, cz = center
    ring0, ring1 = [], []
    for i in range(segments):
        a = 2 * math.pi * i / segments
        if axis == "z":
            p0 = (cx + radius * math.cos(a), cy + radius * math.sin(a), cz - depth / 2)
            p1 = (cx + radius * math.cos(a), cy + radius * math.sin(a), cz + depth / 2)
        elif axis == "y":
            p0 = (cx + radius * math.cos(a), cy - depth / 2, cz + radius * math.sin(a))
            p1 = (cx + radius * math.cos(a), cy + depth / 2, cz + radius * math.sin(a))
        else:
            p0 = (cx - depth / 2, cy + radius * math.cos(a), cz + radius * math.sin(a))
            p1 = (cx + depth / 2, cy + radius * math.cos(a), cz + radius * math.sin(a))
        ring0.append(bm.verts.new(p0))
        ring1.append(bm.verts.new(p1))
    bm.verts.ensure_lookup_table()
    faces = []
    for i in range(segments):
        j = (i + 1) % segments
        f = bm.faces.new([ring0[i], ring0[j], ring1[j], ring1[i]])
        tag_face(f, L, tag)
        faces.append(f)
    # caps
    c0 = bm.verts.new((cx, cy, cz - depth / 2) if axis == "z" else
                      ((cx, cy - depth / 2, cz) if axis == "y" else (cx - depth / 2, cy, cz)))
    c1 = bm.verts.new((cx, cy, cz + depth / 2) if axis == "z" else
                      ((cx, cy + depth / 2, cz) if axis == "y" else (cx + depth / 2, cy, cz)))
    for i in range(segments):
        j = (i + 1) % segments
        if axis == "z":
            f0 = bm.faces.new([c0, ring0[j], ring0[i]]); f1 = bm.faces.new([c1, ring1[i], ring1[j]])
        elif axis == "y":
            f0 = bm.faces.new([c0, ring0[i], ring0[j]]); f1 = bm.faces.new([c1, ring1[j], ring1[i]])
        else:
            f0 = bm.faces.new([c0, ring0[j], ring0[i]]); f1 = bm.faces.new([c1, ring1[i], ring1[j]])
        tag_face(f0, L, tag); tag_face(f1, L, tag)
        faces += [f0, f1]
    return faces


def bm_to_object(bm, name, collection, materials):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for mat_name in materials:
        me.materials.append(make_material(mat_name))
    obj = bpy.data.objects.new(name, me)
    collection.objects.link(obj)
    return obj


def select_only(objs, active=None):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or (objs[0] if objs else None)


def apply_transforms(obj):
    select_only([obj], obj)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)


def join_objects(objs, name, collection):
    select_only(objs, objs[0])
    bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = name
    if collection not in joined.users_collection:
        for c in list(joined.users_collection):
            c.objects.unlink(joined)
        collection.objects.link(joined)
    return joined


# ---------------------------------------------------------------- export
def _with_children(objects):
    out = []
    seen = set()
    def rec(o):
        if o.name in seen:
            return
        seen.add(o.name)
        out.append(o)
        for c in o.children:
            rec(c)
    for o in objects:
        rec(o)
    return out


def export_fbx(filepath, objects, with_anim=True):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    objects = _with_children(objects)
    select_only(objects, objects[0] if objects else None)
    bpy.ops.export_scene.fbx(
        filepath=filepath,
        use_selection=True,
        object_types={'MESH', 'ARMATURE', 'EMPTY'},
        use_mesh_modifiers=True,
        mesh_smooth_type='OFF',
        use_tspace=True,
        add_leaf_bones=False,
        use_armature_deform_only=True,
        bake_anim=with_anim,
        bake_anim_use_all_actions=True,
        bake_anim_force_startend_keying=True,
        path_mode='COPY',
        embed_textures=False,
    )
    size = os.path.getsize(filepath)
    print(f"EXPORTED {filepath} ({size//1024} KB)")


def ensure_out(*parts):
    p = os.path.join(OUT, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p
