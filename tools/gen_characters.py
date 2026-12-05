#!/usr/bin/env python3
"""WESH EL CAIRO — characters: hero (Ziad) + pedestrian.
Mesh + armature + manual skinning + baked animation takes.
Export strategy: <name>_base.fbx (mesh+rig, no anim) + <name>_<clip>.fbx
(armature-only with a single action) so Unity imports clean clip names.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from models_common import *  # noqa
import atlas_layout as AL

HERO_R = AL.HERO
PED_R = AL.PED

# ---------------------------------------------------------------- body build
def sphere(bm, center, radius, seg=14, rings=10):
    res = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    for v in res["verts"]:
        v.co.x = v.co.x * radius[0] + center[0]
        v.co.y = v.co.y * radius[1] + center[1]
        v.co.z = v.co.z * radius[2] + center[2]
    return res["verts"]


def build_body(kind):
    """kind: 'hero' | 'ped'. Returns bm with unassigned regions (classified later)."""
    bm = bmesh.new()
    face_layers(bm)
    hero = kind == "hero"
    shoulder_w = 0.245 if hero else 0.225
    # feet
    for sx in (-1, 1):
        add_box(bm, (sx * 0.105, -0.05, 0.07), (0.11, 0.27, 0.13), tag=0)
    # shins
    for sx in (-1, 1):
        add_cylinder(bm, (sx * 0.105, 0, 0.30), 0.062, 0.44, segments=10, tag=0)
    # thighs
    for sx in (-1, 1):
        add_cylinder(bm, (sx * 0.10, 0, 0.74), 0.082, 0.42, segments=10, tag=0)
    # pelvis
    add_box(bm, (0, 0, 0.99), (0.36, 0.23, 0.20), tag=0)
    # torso (slightly tapered via two boxes)
    add_box(bm, (0, 0, 1.18), (0.37, 0.235, 0.24), tag=0)
    add_box(bm, (0, 0, 1.40), (0.40, 0.24, 0.24), tag=0)
    # neck
    add_cylinder(bm, (0, 0, 1.565), 0.058, 0.13, segments=10, tag=0)
    # head
    sphere(bm, (0, 0.005, 1.705), (0.105, 0.115, 0.135))
    # nose
    add_box(bm, (0, -0.115, 1.695), (0.048, 0.05, 0.075), tag=0)
    # ears
    for sx in (-1, 1):
        add_box(bm, (sx * 0.104, 0.01, 1.70), (0.03, 0.055, 0.065), tag=0)
    # shoulders
    for sx in (-1, 1):
        sphere(bm, (sx * shoulder_w, 0, 1.465), (0.085, 0.085, 0.085), seg=10, rings=8)
    # upper arms
    for sx in (-1, 1):
        add_cylinder(bm, (sx * (shoulder_w + 0.015), 0, 1.30), 0.058, 0.34, segments=10, tag=0)
    # forearms
    for sx in (-1, 1):
        add_cylinder(bm, (sx * (shoulder_w + 0.03), 0, 1.03), 0.048, 0.26, segments=10, tag=0)
    # hands
    for sx in (-1, 1):
        add_box(bm, (sx * (shoulder_w + 0.035), 0, 0.86), (0.075, 0.05, 0.15), tag=0)
    if hero:
        # chest bag (street style)
        add_box(bm, (0, -0.155, 1.16), (0.30, 0.09, 0.16), tag=0)
    return bm


def _axis_of(f):
    v0, v1, v2 = f.verts[0].co, f.verts[1].co, f.verts[2].co
    n = (v1 - v0).cross(v2 - v0)
    if n.length_squared < 1e-12:
        return 0
    if abs(n.z) >= abs(n.x) and abs(n.z) >= abs(n.y):
        return 0
    if abs(n.y) >= abs(n.x):
        return 1
    return 2


def _proj(f, ax):
    if ax == 0:
        return [(v.co.x, v.co.y) for v in f.verts]
    if ax == 1:
        return [(v.co.x, v.co.z) for v in f.verts]
    return [(v.co.y, v.co.z) for v in f.verts]


def classify_and_uv(bm, regions):
    """Assign atlas regions by geometry position with per-region global planar
    projection (continuous textures across boxes & limbs)."""
    def classify(f):
        c = f.calc_center_median()
        x, y, z = abs(c.x), c.y, c.z
        if x >= 0.155 and 0.78 < z < 1.56:
            # arms & hands (shoulders, upper arm, forearm, hands)
            return "SLEEVE" if z >= 1.14 else "SKIN"
        if z >= 1.60:
            if z >= 1.80 or y > 0.035:
                return "HAIR"
            if y < -0.02 or (x < 0.085 and y < 0.04):
                return "FACE"
            return "SKIN"
        if z >= 1.50:
            return "SKIN"
        if z >= 0.96:
            if y < -0.14 and z < 1.30 and x > 0.05:
                return "BELT"
            return "SHIRT"
        if z >= 0.16:
            return "JEANS"
        return "SHOES"

    groups = {}
    for f in bm.faces:
        key = classify(f)
        groups.setdefault(key, []).append(f)

    # global bounds per (region, projection axis)
    bounds = {}
    for key, flist in groups.items():
        for f in flist:
            ax = _axis_of(f)
            us = [p[0] for p in _proj(f, ax)]
            vs = [p[1] for p in _proj(f, ax)]
            b = bounds.get((key, ax))
            if b is None:
                bounds[(key, ax)] = [min(us), max(us), min(vs), max(vs)]
            else:
                b[0] = min(b[0], min(us)); b[1] = max(b[1], max(us))
                b[2] = min(b[2], min(vs)); b[3] = max(b[3], max(vs))

    for key, flist in groups.items():
        rect = regions[key]
        for f in flist:
            ax = _axis_of(f)
            set_face_uv_bm(bm, f, rect, bounds=tuple(bounds[(key, ax)]))
            f.material_index = 0


# ---------------------------------------------------------------- armature
BONES = [
    # name, head, tail, parent
    ("Hips",      (0, 0, 0.95), (0, 0, 1.08), None),
    ("Spine",     (0, 0, 1.08), (0, 0, 1.30), "Hips"),
    ("Chest",     (0, 0, 1.30), (0, 0, 1.50), "Spine"),
    ("Neck",      (0, 0, 1.50), (0, 0, 1.61), "Chest"),
    ("Head",      (0, 0, 1.61), (0, 0, 1.86), "Neck"),
    ("Shoulder.L", (0.04, 0, 1.47), (shoulder_w_l := 0.235, 0, 1.47), "Chest"),
    ("UpperArm.L", (shoulder_w_l, 0, 1.47), (shoulder_w_l + 0.02, 0, 1.16), "Shoulder.L"),
    ("ForeArm.L",  (shoulder_w_l + 0.02, 0, 1.16), (shoulder_w_l + 0.03, 0, 0.92), "UpperArm.L"),
    ("Hand.L",     (shoulder_w_l + 0.03, 0, 0.92), (shoulder_w_l + 0.035, 0, 0.80), "ForeArm.L"),
    ("Shoulder.R", (-0.04, 0, 1.47), (-shoulder_w_l, 0, 1.47), "Chest"),
    ("UpperArm.R", (-shoulder_w_l, 0, 1.47), (-(shoulder_w_l + 0.02), 0, 1.16), "Shoulder.R"),
    ("ForeArm.R",  (-(shoulder_w_l + 0.02), 0, 1.16), (-(shoulder_w_l + 0.03), 0, 0.92), "UpperArm.R"),
    ("Hand.R",     (-(shoulder_w_l + 0.03), 0, 0.92), (-(shoulder_w_l + 0.035), 0, 0.80), "ForeArm.R"),
    ("Thigh.L",    (0.10, 0, 0.97), (0.105, 0, 0.52), "Hips"),
    ("Shin.L",     (0.105, 0, 0.52), (0.105, 0, 0.10), "Thigh.L"),
    ("Foot.L",     (0.105, 0, 0.10), (0.105, -0.17, 0.03), "Shin.L"),
    ("Thigh.R",    (-0.10, 0, 0.97), (-0.105, 0, 0.52), "Hips"),
    ("Shin.R",     (-0.105, 0, 0.52), (-0.105, 0, 0.10), "Thigh.R"),
    ("Foot.R",     (-0.105, 0, 0.10), (-0.105, -0.17, 0.03), "Shin.R"),
]


def build_armature():
    arm_data = bpy.data.armatures.new("Armature")
    arm_obj = bpy.data.objects.new("Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones
    created = {}
    # first pass create
    for name, head, tail, parent in BONES:
        b = eb.new(name)
        b.head = head
        b.tail = tail
        created[name] = b
    # second pass parents
    for name, head, tail, parent in BONES:
        if parent:
            created[name].parent = created[parent]
            created[name].use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    return arm_obj


def segment_dist(p, a, b):
    ab = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    ap = (p[0] - a[0], p[1] - a[1], p[2] - a[2])
    ab2 = ab[0] ** 2 + ab[1] ** 2 + ab[2] ** 2
    t = 0.0 if ab2 == 0 else max(0.0, min(1.0, (ap[0] * ab[0] + ap[1] * ab[1] + ap[2] * ab[2]) / ab2))
    cx = a[0] + ab[0] * t
    cy = a[1] + ab[1] * t
    cz = a[2] + ab[2] * t
    return math.sqrt((p[0] - cx) ** 2 + (p[1] - cy) ** 2 + (p[2] - cz) ** 2)


def skin_mesh(mesh_obj, arm_obj):
    bone_segs = []
    for b in arm_obj.data.bones:
        bone_segs.append((b.name, tuple(b.head_local), tuple(b.tail_local)))
    vgs = {}
    for bone_rec in BONES:
        vgs[bone_rec[0]] = mesh_obj.vertex_groups.new(name=bone_rec[0])
    me = mesh_obj.data
    for v in me.vertices:
        p = tuple(v.co)
        dists = sorted(((segment_dist(p, h, t), name) for name, h, t in bone_segs))
        d1, n1 = dists[0]
        d2, n2 = dists[1]
        if d2 > d1 * 4.0 + 0.05:
            w1, w2 = 1.0, 0.0
        else:
            inv1 = 1.0 / (d1 * d1 + 1e-5)
            inv2 = 1.0 / (d2 * d2 + 1e-5)
            s = inv1 + inv2
            w1, w2 = inv1 / s, inv2 / s
        vgs[n1].add([v.index], w1, 'REPLACE')
        if w2 > 0.01:
            vgs[n2].add([v.index], w2, 'REPLACE')
    mod = mesh_obj.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm_obj
    mesh_obj.parent = arm_obj


# ---------------------------------------------------------------- animation
def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)


def animate(arm, name, nframes, sampler, step=2):
    action = bpy.data.actions.new(name)
    arm.animation_data_create()
    arm.animation_data.action = action
    reset_pose(arm)
    frames = list(range(0, nframes + 1, step))
    if frames[-1] != nframes:
        frames.append(nframes)
    for f in frames:
        t = f / float(nframes)
        reset_pose(arm)
        sampler(arm, t)
        for pb in arm.pose.bones:
            pb.keyframe_insert('rotation_euler', frame=f)
            pb.keyframe_insert('location', frame=f)
    return action


def rot(arm, bone, x=0.0, y=0.0, z=0.0):
    pb = arm.pose.bones.get(bone)
    if pb is None:
        return
    pb.rotation_euler = (math.radians(x), math.radians(y), math.radians(z))


def loc(arm, bone, x=0.0, y=0.0, z=0.0):
    pb = arm.pose.bones.get(bone)
    if pb is None:
        return
    pb.location = (x, y, z)


def s_idle(arm, t):
    br = math.sin(t * 2 * math.pi)
    rot(arm, "Chest", x=1.5 * br)
    rot(arm, "Head", y=4 * math.sin(t * 2 * math.pi + 0.7))
    rot(arm, "UpperArm.L", z=-3, x=2 * br)
    rot(arm, "UpperArm.R", z=3, x=-2 * br)
    loc(arm, "Hips", z=0.006 * br)


def s_walk(arm, t):
    ph = t * 2 * math.pi
    # legs (negative X = swing forward for down-pointing bones)
    rot(arm, "Thigh.L", x=-24 * math.sin(ph))
    rot(arm, "Thigh.R", x=-24 * math.sin(ph + math.pi))
    kneeL = max(0.0, math.sin(ph + 1.9)) ** 1.5 * 52
    kneeR = max(0.0, math.sin(ph + math.pi + 1.9)) ** 1.5 * 52
    rot(arm, "Shin.L", x=kneeL)
    rot(arm, "Shin.R", x=kneeR)
    rot(arm, "Foot.L", x=-10 + 18 * math.sin(ph + 0.9))
    rot(arm, "Foot.R", x=-10 + 18 * math.sin(ph + math.pi + 0.9))
    # arms opposite legs
    rot(arm, "UpperArm.L", x=20 * math.sin(ph), z=-4)
    rot(arm, "UpperArm.R", x=20 * math.sin(ph + math.pi), z=4)
    rot(arm, "ForeArm.L", x=-14 - 10 * max(0, math.sin(ph)))
    rot(arm, "ForeArm.R", x=-14 - 10 * max(0, math.sin(ph + math.pi)))
    # torso
    rot(arm, "Hips", z=5 * math.sin(ph))
    rot(arm, "Chest", z=-4 * math.sin(ph), x=2)
    rot(arm, "Head", z=-2 * math.sin(ph))
    loc(arm, "Hips", z=-0.015 + 0.018 * abs(math.sin(ph)))


def s_run(arm, t):
    ph = t * 2 * math.pi
    rot(arm, "Thigh.L", x=-42 * math.sin(ph))
    rot(arm, "Thigh.R", x=-42 * math.sin(ph + math.pi))
    kneeL = max(0.0, math.sin(ph + 2.1)) ** 1.3 * 95
    kneeR = max(0.0, math.sin(ph + math.pi + 2.1)) ** 1.3 * 95
    rot(arm, "Shin.L", x=kneeL)
    rot(arm, "Shin.R", x=kneeR)
    rot(arm, "Foot.L", x=-16 + 26 * math.sin(ph + 0.9))
    rot(arm, "Foot.R", x=-16 + 26 * math.sin(ph + math.pi + 0.9))
    rot(arm, "UpperArm.L", x=38 * math.sin(ph), z=-6)
    rot(arm, "UpperArm.R", x=38 * math.sin(ph + math.pi), z=6)
    rot(arm, "ForeArm.L", x=-70)
    rot(arm, "ForeArm.R", x=-70)
    rot(arm, "Chest", x=14, z=-6 * math.sin(ph))
    rot(arm, "Hips", z=7 * math.sin(ph), x=-4)
    rot(arm, "Head", x=-8)
    loc(arm, "Hips", z=-0.02 + 0.05 * abs(math.sin(ph)))


def s_jump(arm, t):
    # t: 0..1  (crouch -> extend -> tuck -> land)
    if t < 0.22:
        k = t / 0.22
        rot(arm, "Thigh.L", x=-55 * k); rot(arm, "Thigh.R", x=-55 * k)
        rot(arm, "Shin.L", x=75 * k); rot(arm, "Shin.R", x=75 * k)
        rot(arm, "Chest", x=18 * k)
        loc(arm, "Hips", z=-0.16 * k)
    elif t < 0.45:
        k = (t - 0.22) / 0.23
        rot(arm, "Thigh.L", x=-55 + 45 * k); rot(arm, "Thigh.R", x=-55 + 45 * k)
        rot(arm, "Shin.L", x=75 - 75 * k); rot(arm, "Shin.R", x=75 - 75 * k)
        rot(arm, "UpperArm.L", x=-140 * k); rot(arm, "UpperArm.R", x=-140 * k)
        rot(arm, "Chest", x=18 - 10 * k)
        loc(arm, "Hips", z=-0.16 + 0.20 * k)
    elif t < 0.75:
        k = (t - 0.45) / 0.30
        rot(arm, "Thigh.L", x=-10 - 40 * k); rot(arm, "Thigh.R", x=-10 - 30 * k)
        rot(arm, "Shin.L", x=30 + 50 * k); rot(arm, "Shin.R", x=20 + 45 * k)
        rot(arm, "UpperArm.L", x=-140 + 80 * k); rot(arm, "UpperArm.R", x=-140 + 90 * k)
        rot(arm, "ForeArm.L", x=-40); rot(arm, "ForeArm.R", x=-40)
        loc(arm, "Hips", z=0.04 - 0.10 * k)
    else:
        k = (t - 0.75) / 0.25
        rot(arm, "Thigh.L", x=-50 + 50 * k); rot(arm, "Thigh.R", x=-40 + 40 * k)
        rot(arm, "Shin.L", x=80 - 80 * k); rot(arm, "Shin.R", x=65 - 65 * k)
        rot(arm, "UpperArm.L", x=-60 + 60 * k); rot(arm, "UpperArm.R", x=-50 + 50 * k)
        rot(arm, "Chest", x=8 - 8 * k)
        loc(arm, "Hips", z=-0.06 + 0.06 * k)


def s_talk(arm, t):
    ph = t * 2 * math.pi
    # expressive Egyptian hand gestures + head emphasis
    rot(arm, "UpperArm.L", x=-20 - 18 * math.sin(ph), z=-8)
    rot(arm, "ForeArm.L", x=-55 - 25 * math.sin(ph + 0.6))
    rot(arm, "UpperArm.R", x=-14 - 22 * math.sin(ph + 2.2), z=6)
    rot(arm, "ForeArm.R", x=-45 - 30 * math.sin(ph + 2.8))
    rot(arm, "Head", x=6 * math.sin(ph * 2), y=8 * math.sin(ph))
    rot(arm, "Chest", x=2 + 3 * math.sin(ph))
    rot(arm, "Spine", y=3 * math.sin(ph * 0.5))


def s_enter(arm, t):
    # walk two steps then sit into car seat
    if t < 0.5:
        ph = (t / 0.5) * 2 * math.pi
        s_walk(arm, (t / 0.5) % 1.0)
        rot(arm, "UpperArm.R", x=-40 - 25 * math.sin(ph))
    else:
        k = (t - 0.5) / 0.5
        rot(arm, "Thigh.L", x=-80 * k)
        rot(arm, "Thigh.R", x=-75 * k)
        rot(arm, "Shin.L", x=85 * k)
        rot(arm, "Shin.R", x=80 * k)
        rot(arm, "Chest", x=-10 * k)
        rot(arm, "UpperArm.L", x=-50 * k, z=-6)
        rot(arm, "ForeArm.L", x=-35 * k)
        loc(arm, "Hips", z=-0.30 * k, y=0.05 * k)


def s_sit(arm, t):
    br = math.sin(t * 2 * math.pi)
    rot(arm, "Thigh.L", x=-78)
    rot(arm, "Thigh.R", x=-74)
    rot(arm, "Shin.L", x=84)
    rot(arm, "Shin.R", x=80)
    rot(arm, "UpperArm.L", x=-58, z=-8)
    rot(arm, "UpperArm.R", x=-55, z=8)
    rot(arm, "ForeArm.L", x=-38)
    rot(arm, "ForeArm.R", x=-35)
    rot(arm, "Chest", x=-6 + 1.5 * br)
    rot(arm, "Head", y=3 * math.sin(t * 2 * math.pi + 1.0))
    loc(arm, "Hips", z=-0.30, y=0.05)


CLIPS = [
    ("idle", 48, s_idle, True),
    ("walk", 32, s_walk, True),
    ("run", 20, s_run, True),
    ("jump", 30, s_jump, False),
    ("talk", 48, s_talk, True),
    ("enter", 36, s_enter, False),
    ("sit", 48, s_sit, True),
]


# ---------------------------------------------------------------- assembly
def assemble(kind):
    reset_scene()
    col = new_collection(kind)
    bm = build_body(kind)
    regions = HERO_R if kind == "hero" else PED_R
    reg_map = {
        "FACE": regions["face"] if kind == "hero" else regions["face_a"],
        "SKIN": regions["skin_plain"] if kind == "hero" else regions["skin_a"],
        "HAIR": regions["hair"],
        "SHIRT": regions["shirt_body"] if kind == "hero" else regions["shirt_1"],
        "SLEEVE": regions["shirt_sleeve"] if kind == "hero" else regions["shirt_1"],
        "JEANS": regions["jeans"] if kind == "hero" else regions["trousers"],
        "SHOES": regions["shoes"],
        "BELT": regions.get("belt_bag", regions["shirt_body"]) if kind == "hero" else regions["shirt_1"],
    }
    classify_and_uv(bm, reg_map)
    mat_name = "CHAR_HERO" if kind == "hero" else "CHAR_PED"
    mesh_obj = bm_to_object(bm, kind, col, [mat_name])
    arm = build_armature()
    # move armature into collection
    for c in list(arm.users_collection):
        c.objects.unlink(arm)
    col.objects.link(arm)
    skin_mesh(mesh_obj, arm)
    # Front empty
    fe = bpy.data.objects.new("Front", None)
    fe.location = (0, -0.4, 1.2)
    fe.parent = arm
    col.objects.link(fe)
    return mesh_obj, arm, col


def export_all(kind):
    mesh_obj, arm, col = assemble(kind)
    clips = CLIPS if kind == "hero" else [c for c in CLIPS if c[0] in ("idle", "walk")]
    # base: mesh + rig, no action
    if arm.animation_data:
        arm.animation_data.action = None
    reset_pose(arm)
    base_path = ensure_out("Characters", f"{kind}_base.fbx")
    export_fbx(base_path, [mesh_obj, arm], with_anim=False)
    # per-clip armature-only exports
    for name, nframes, sampler, loop in clips:
        animate(arm, name, nframes, sampler)
        # export only the armature (mesh keeps weights in base file)
        clip_path = ensure_out("Characters", f"{kind}_{name}.fbx")
        export_fbx(clip_path, [arm], with_anim=True)
        print(f"CLIP {kind}/{name} frames={nframes}")
    purge_orphans()


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "hero"):
        export_all("hero")
    if which in ("all", "ped"):
        export_all("ped")
    print("CHARACTERS DONE")


if __name__ == "__main__":
    main()
