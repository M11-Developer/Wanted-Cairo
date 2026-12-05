#!/usr/bin/env python3
"""WESH EL CAIRO — static world models: buildings (5 districts), props, bridge, boat.
Convention: placeable objects face -Y; 'Front' empty marks heading for runtime code.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from models_common import *  # noqa
import atlas_layout as AL

FACADE_RECTS = AL.FACADE
PROP_RECTS = AL.PROPS
SIGN_RECTS = AL.SIGNS

DISTRICT_SIGNS = {
    "downtown": ["restaurant", "clothes", "photo", "pharmacy", "cafe", "phones"],
    "hussen": ["koshary", "bokal", "greengrocer", "tailor", "cafe", "plumbing"],
    "shubra": ["bokal", "workshop", "greengrocer", "phones", "clothes", "koshary"],
    "nile": ["restaurant", "cafe", "pharmacy", "photo", "clothes", "billboard"],
    "zamalek": ["cafe", "restaurant", "pharmacy", "photo", "clothes", "billboard"],
}

WIN_REGIONS = ["wall_win_a", "wall_win_b", "wall_win_c", "wall_win_d"]
PLAIN_REGIONS = ["wall_plain", "wall_plain_2", "wall_cracked", "plaster_dirty", "paint_peel"]

FLOOR_H = 3.0
GROUND_H = 3.6


def add_shell(bm, cx, cy, z0, z1, w, d, tag=T.SHELL, floor=0, shop=0):
    """4 side quads (no caps) for one storey."""
    hw, hd = w / 2, d / 2
    corners = [(cx - hw, cy - hd), (cx + hw, cy - hd), (cx + hw, cy + hd), (cx - hw, cy + hd)]
    faces = []
    for i in range(4):
        a = corners[i]
        b = corners[(i + 1) % 4]
        v0 = bm.verts.new((a[0], a[1], z0))
        v1 = bm.verts.new((b[0], b[1], z0))
        v2 = bm.verts.new((b[0], b[1], z1))
        v3 = bm.verts.new((a[0], a[1], z1))
        f = bm.faces.new([v0, v1, v2, v3])
        tag_face(f, face_layers(bm), tag, side=i, floor=floor, shop=shop)
        faces.append(f)
    return faces


def apply_building_uvs(bm, rng, win_region, plain_region, shop_region, sign_rect):
    L = face_layers(bm)
    for f in bm.faces:
        tag = f[L["tag"]]
        side = f[L["side"]]
        floor = f[L["floor"]]
        shop = f[L["shop"]]
        if tag == T.SHELL:
            if side == 0:
                rect = win_region if floor > 0 else (shop_region if shop else plain_region)
            else:
                rect = win_region if (floor > 0 and rng.random() < 0.65) else plain_region
            if floor > 0 and rng.random() < 0.22:
                rect = plain_region
            set_face_uv_bm(bm, f, rect)
        elif tag == T.GROUND:
            set_face_uv_bm(bm, f, shop_region if (side == 0 and shop) else plain_region)
        elif tag == T.ROOF:
            set_face_uv_bm(bm, f, FACADE_RECTS["roof_top"])
        elif tag == T.PARAPET:
            set_face_uv_bm(bm, f, FACADE_RECTS["concrete"])
        elif tag == T.CORNICE:
            set_face_uv_bm(bm, f, FACADE_RECTS["cornice"])
        elif tag == T.SLAB:
            set_face_uv_bm(bm, f, FACADE_RECTS["step_stone"])
        elif tag == T.RAILING:
            set_face_uv_bm(bm, f, FACADE_RECTS["balcony_rail"])
        elif tag == T.DOOR:
            set_face_uv_bm(bm, f, FACADE_RECTS["door_main"] if rng.random() < 0.5 else FACADE_RECTS["door_wood"])
        elif tag == T.SIGN:
            set_face_uv_bm(bm, f, sign_rect)
        elif tag == T.AWNING:
            set_face_uv_bm(bm, f, FACADE_RECTS["awning_stripe"])
        elif tag == T.MASHRABIYA:
            set_face_uv_bm(bm, f, FACADE_RECTS["wall_mashrabiya"])
        elif tag == T.BRICK:
            set_face_uv_bm(bm, f, FACADE_RECTS["brick_exposed"])
        elif tag == T.HEDGE:
            set_face_uv_bm(bm, f, PROP_RECTS["foliage"])
            f.material_index = 1
        elif tag == T.TANK:
            set_face_uv_bm(bm, f, PROP_RECTS["tank_plastic"]); f.material_index = 1
        elif tag == T.DISH:
            set_face_uv_bm(bm, f, PROP_RECTS["dish_metal"]); f.material_index = 1
        elif tag == T.AC:
            set_face_uv_bm(bm, f, PROP_RECTS["ac_unit"]); f.material_index = 1
        elif tag == T.WOOD:
            set_face_uv_bm(bm, f, PROP_RECTS["wood_dark"]); f.material_index = 1
        else:
            set_face_uv_bm(bm, f, plain_region)
        # material slots: 0=FACADE 1=PROP 2=SIGNS (set default below if untouched)
        if f[L["tag"]] == T.SIGN:
            f.material_index = 2
        elif f[L["tag"]] in (T.HEDGE, T.TANK, T.DISH, T.AC, T.WOOD):
            f.material_index = 1
        else:
            if f.material_index not in (1, 2):
                f.material_index = 0


def build_building(district, seed, floors, w, d, opts):
    rng = random.Random(seed)
    bm = bmesh.new()
    L = face_layers(bm)
    cx = cy = 0.0
    shop = opts.get("shop", True)
    win_region = FACADE_RECTS[rng.choice(WIN_REGIONS)]
    plain_region = FACADE_RECTS[rng.choice(PLAIN_REGIONS)]
    shop_region = FACADE_RECTS[rng.choice(["shop_shutters", "shop_glass", "shop_open"])]
    sign_rect = SIGN_RECTS[rng.choice(DISTRICT_SIGNS[district])]

    z = 0.0
    add_shell(bm, cx, cy, z, z + GROUND_H, w, d, tag=T.GROUND, floor=0, shop=1 if shop else 0)
    z += GROUND_H
    for fl in range(1, floors + 1):
        add_shell(bm, cx, cy, z, z + FLOOR_H, w, d, tag=T.SHELL, floor=fl)
        z += FLOOR_H
    top = z
    # roof cap
    v = [bm.verts.new(p) for p in (
        (cx - w / 2, cy - d / 2, top), (cx + w / 2, cy - d / 2, top),
        (cx + w / 2, cy + d / 2, top), (cx - w / 2, cy + d / 2, top))]
    tag_face(bm.faces.new(v), L, T.ROOF)
    # parapet
    ph, pt = 0.7, 0.12
    for (px, py, pw, pd) in ((cx, cy - d / 2 + pt / 2, w, pt), (cx, cy + d / 2 - pt / 2, w, pt),
                             (cx - w / 2 + pt / 2, cy, pt, d), (cx + w / 2 - pt / 2, cy, pt, d)):
        add_box(bm, (px, py, top + ph / 2), (pw, pd, ph), tag=T.PARAPET)
    if opts.get("cornice"):
        add_box(bm, (cx, cy, top - 0.25), (w + 0.3, d + 0.3, 0.5), tag=T.CORNICE)
    if shop:
        dw, dh = 1.4, 2.5
        y = cy - d / 2 - 0.02
        x = cx + rng.uniform(-w / 4, w / 4)
        v = [bm.verts.new(p) for p in (
            (x - dw / 2, y, 0.05), (x + dw / 2, y, 0.05),
            (x + dw / 2, y, dh), (x - dw / 2, y, dh))]
        tag_face(bm.faces.new(v), L, T.DOOR, side=0)
        sy0, sy1 = GROUND_H - 0.95, GROUND_H - 0.25
        v = [bm.verts.new(p) for p in (
            (cx - w / 2 + 0.3, y - 0.02, sy0), (cx + w / 2 - 0.3, y - 0.02, sy0),
            (cx + w / 2 - 0.3, y - 0.02, sy1), (cx - w / 2 + 0.3, y - 0.02, sy1))]
        tag_face(bm.faces.new(v), L, T.SIGN, side=0)
        if opts.get("awning"):
            ax0, ax1 = cx - w / 2 + 0.2, cx + w / 2 - 0.2
            z0, z1 = sy0 - 0.15, sy0 - 0.75
            y0, y1 = y - 0.03, y - 1.1
            v = [bm.verts.new(p) for p in (
                (ax0, y0, z0), (ax1, y0, z0), (ax1, y1, z1), (ax0, y1, z1))]
            tag_face(bm.faces.new(v), L, T.AWNING, side=0)
    if opts.get("balconies"):
        bch = opts.get("balcony_chance", 0.7)
        for fl in range(1, floors + 1):
            if rng.random() < bch:
                bz = GROUND_H + (fl - 1) * FLOOR_H
                bw = min(w * 0.6, rng.uniform(3.0, 5.0))
                bx = cx + rng.uniform(-w * 0.15, w * 0.15)
                by = cy - d / 2 - 0.45
                add_box(bm, (bx, by, bz + 0.08), (bw, 0.9, 0.16), tag=T.SLAB)
                add_box(bm, (bx, by - 0.38, bz + 0.55), (bw, 0.08, 0.8), tag=T.RAILING)
                add_box(bm, (bx - bw / 2 + 0.04, by, bz + 0.55), (0.08, 0.85, 0.8), tag=T.RAILING)
                add_box(bm, (bx + bw / 2 - 0.04, by, bz + 0.55), (0.08, 0.85, 0.8), tag=T.RAILING)
    if opts.get("mashrabiya"):
        mz = GROUND_H + FLOOR_H * rng.choice([0, 1])
        mw = min(w * 0.5, 3.2)
        add_box(bm, (cx, cy - d / 2 - 0.35, mz + 1.3), (mw, 0.7, 2.4), tag=T.MASHRABIYA)
        add_box(bm, (cx, cy - d / 2 - 0.35, mz + 0.12), (mw + 0.1, 0.8, 0.2), tag=T.SLAB)
    if opts.get("brick"):
        py = cy - d / 2 - 0.015
        z0 = rng.uniform(0.5, GROUND_H + FLOOR_H)
        v = [bm.verts.new(p) for p in (
            (cx - 1.4, py, z0), (cx + 1.4, py, z0),
            (cx + 1.4, py, z0 + 2.2), (cx - 1.4, py, z0 + 2.2))]
        tag_face(bm.faces.new(v), L, T.BRICK, side=0)
    if opts.get("tank"):
        tx, ty = cx + w * 0.28, cy + d * 0.25
        add_cylinder(bm, (tx, ty, top + 0.75), 0.65, 1.3, segments=10, tag=T.TANK)
        for i in range(4):
            a = i * math.pi / 2 + 0.4
            add_box(bm, (tx + 0.5 * math.cos(a), ty + 0.5 * math.sin(a), top + 0.06),
                    (0.1, 0.1, 0.12), tag=T.WOOD)
    if opts.get("dish"):
        dx, dy = cx - w * 0.3, cy - d * 0.1
        add_cylinder(bm, (dx, dy, top + 1.05), 0.55, 0.1, segments=10, tag=T.DISH)
        add_box(bm, (dx, dy, top + 0.5), (0.08, 0.08, 1.0), tag=T.DISH)
    if opts.get("ac"):
        ax = cx + rng.choice([-1, 1]) * (w / 2 - 0.5)
        add_box(bm, (ax, cy - d / 2 - 0.25, GROUND_H + FLOOR_H * rng.randint(0, max(0, floors - 1)) + 0.9),
                (0.9, 0.5, 0.7), tag=T.AC)
    if opts.get("hut"):
        hw2, hd2 = w * 0.35, d * 0.35
        hx, hy = cx + w * 0.1, cy - d * 0.1
        add_shell(bm, hx, hy, top, top + 2.3, hw2, hd2, tag=T.SHELL, floor=0)
        v = [bm.verts.new(p) for p in (
            (hx - hw2 / 2, hy - hd2 / 2, top + 2.3), (hx + hw2 / 2, hy - hd2 / 2, top + 2.3),
            (hx + hw2 / 2, hy + hd2 / 2, top + 2.3), (hx - hw2 / 2, hy + hd2 / 2, top + 2.3))]
        tag_face(bm.faces.new(v), L, T.ROOF)
    if opts.get("hedge"):
        add_box(bm, (cx, cy - d / 2 - 0.35, 0.45), (w + 0.4, 0.7, 0.9), tag=T.HEDGE)
    apply_building_uvs(bm, rng, win_region, plain_region, shop_region, sign_rect)
    return bm, d


DISTRICT_PARAMS = {
    "downtown": dict(floors=(4, 6), w=(8, 13), d=(9, 12),
                     opts_pool=[dict(cornice=True, balconies=True, shop=True, tank=True, ac=True),
                                dict(cornice=True, balconies=True, shop=True, dish=True),
                                dict(cornice=False, balconies=True, shop=True, brick=True, tank=True),
                                dict(cornice=True, balconies=False, shop=True, ac=True, dish=True),
                                dict(cornice=True, balconies=True, shop=False, tank=True),
                                dict(cornice=False, balconies=True, shop=True, brick=True, ac=True)]),
    "hussen": dict(floors=(3, 5), w=(6, 10), d=(7, 10),
                   opts_pool=[dict(shop=True, awning=True, mashrabiya=True, tank=True),
                              dict(shop=True, awning=True, brick=True, dish=True),
                              dict(shop=True, awning=False, mashrabiya=True, ac=True),
                              dict(shop=True, awning=True, tank=True, brick=True),
                              dict(shop=False, mashrabiya=True, dish=True),
                              dict(shop=True, awning=True, ac=True, tank=True)]),
    "shubra": dict(floors=(4, 7), w=(7, 11), d=(8, 11),
                   opts_pool=[dict(shop=True, tank=True, ac=True),
                              dict(shop=True, brick=True, dish=True, tank=True),
                              dict(shop=True, hut=True, ac=True),
                              dict(shop=False, brick=True, tank=True),
                              dict(shop=True, ac=True, dish=True),
                              dict(shop=True, hut=True, tank=True, brick=True)]),
    "nile": dict(floors=(3, 5), w=(9, 13), d=(9, 12),
                 opts_pool=[dict(cornice=True, balconies=True, shop=True, balcony_chance=0.9, tank=True),
                            dict(cornice=True, balconies=True, shop=True, balcony_chance=0.8, dish=True),
                            dict(balconies=True, shop=True, balcony_chance=0.9, ac=True),
                            dict(cornice=True, balconies=True, shop=False, balcony_chance=0.7, tank=True),
                            dict(balconies=True, shop=True, balcony_chance=0.85, brick=True),
                            dict(cornice=True, balconies=True, shop=True, balcony_chance=0.9, dish=True)]),
    "zamalek": dict(floors=(2, 4), w=(10, 15), d=(9, 13),
                    opts_pool=[dict(cornice=True, balconies=True, shop=True, hedge=True, balcony_chance=0.8),
                               dict(balconies=True, shop=True, hedge=True, tank=True),
                               dict(cornice=True, balconies=False, shop=False, hedge=True, dish=True),
                               dict(balconies=True, shop=True, balcony_chance=0.9, ac=True, hedge=True),
                               dict(cornice=True, balconies=True, shop=True, balcony_chance=0.7),
                               dict(balconies=True, shop=True, hedge=True, tank=True, brick=True)]),
}


def gen_district(district):
    reset_scene()
    col = new_collection(district)
    params = DISTRICT_PARAMS[district]
    objs = []
    base_seed = sum(ord(c) for c in district)
    for i in range(6):
        rng = random.Random(base_seed * 10 + i)
        floors = rng.randint(*params["floors"])
        w = rng.uniform(*params["w"])
        d = rng.uniform(*params["d"])
        opts = dict(params["opts_pool"][i])
        bm, depth = build_building(district, base_seed * 10 + i, floors, w, d, opts)
        obj = bm_to_object(bm, f"B{i + 1}", col, ["FACADE", "PROP", "SIGNS"])
        objs.append(obj)
        e = bpy.data.objects.new(f"B{i + 1}_Front", None)
        e.empty_display_size = 0.5
        e.location = (0, -depth / 2 - 1.0, 0)
        e.parent = obj
        col.objects.link(e)
    path = ensure_out("Buildings", f"{district}.fbx")
    export_fbx(path, objs, with_anim=False)
    purge_orphans()
    return path


# ------------------------------------------------------------------ props
def finish_prop(bm, default_rect, rules=(), mats=("PROP",)):
    """rules: list of (tag_int, rect); sets UVs + material indices (all slot 0 unless mat_idx given)"""
    L = face_layers(bm)
    for f in bm.faces:
        tag = f[L["tag"]]
        rect = default_rect
        mat_idx = 0
        for rule in rules:
            if tag == rule[0]:
                rect = rule[1]
                if len(rule) > 2:
                    mat_idx = rule[2]
                break
        set_face_uv_bm(bm, f, rect)
        f.material_index = mat_idx
    return bm


def build_props():
    reset_scene()
    col = new_collection("props")
    objs = []
    P = PROP_RECTS

    def push(name, bm, mats):
        o = bm_to_object(bm, name, col, mats)
        objs.append(o)
        return o

    # street lamp
    bm = bmesh.new()
    add_cylinder(bm, (0, 0, 2.6), 0.09, 5.2, segments=8, tag=T.METAL)
    add_box(bm, (0, -0.7, 5.1), (0.16, 1.5, 0.14), tag=T.METAL)
    add_box(bm, (0, -1.35, 4.95), (0.5, 0.7, 0.22), tag=T.LAMP)
    finish_prop(bm, P["lamp_metal"], [(T.LAMP, P["ac_unit"])])
    push("lamp", bm, ["PROP"])

    # bench
    bm = bmesh.new()
    for i in range(4):
        add_box(bm, (0, -0.25 + i * 0.17, 0.45), (1.8, 0.13, 0.05), tag=T.PLANK)
    for i in range(3):
        add_box(bm, (0, 0.32, 0.75 + i * 0.17), (1.8, 0.05, 0.13), tag=T.PLANK)
    add_box(bm, (-0.8, 0, 0.22), (0.08, 0.7, 0.45), tag=T.METAL)
    add_box(bm, (0.8, 0, 0.22), (0.08, 0.7, 0.45), tag=T.METAL)
    finish_prop(bm, P["wood_plank"], [(T.METAL, P["metal_painted"])])
    push("bench", bm, ["PROP"])

    # plastic chair
    bm = bmesh.new()
    add_box(bm, (0, 0, 0.45), (0.5, 0.5, 0.06), tag=T.PLASTIC)
    add_box(bm, (0, 0.24, 0.78), (0.5, 0.06, 0.62), tag=T.PLASTIC)
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_box(bm, (sx * 0.2, sy * 0.2, 0.21), (0.06, 0.06, 0.42), tag=T.PLASTIC)
    finish_prop(bm, P["plastic_red"])
    push("chair", bm, ["PROP"])

    # cafe table
    bm = bmesh.new()
    add_cylinder(bm, (0, 0, 0.72), 0.45, 0.05, segments=14, tag=T.METAL)
    add_cylinder(bm, (0, 0, 0.36), 0.05, 0.72, segments=8, tag=T.METAL)
    add_cylinder(bm, (0, 0, 0.02), 0.3, 0.04, segments=12, tag=T.METAL)
    finish_prop(bm, P["metal_painted"])
    push("table", bm, ["PROP"])

    # market stall
    bm = bmesh.new()
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_box(bm, (sx * 1.4, sy * 0.9, 1.15), (0.09, 0.09, 2.3), tag=T.PLANK)
    v = [bm.verts.new(p) for p in ((-1.55, -1.05, 2.45), (1.55, -1.05, 2.45),
                                   (1.55, 1.05, 2.15), (-1.55, 1.05, 2.15))]
    tag_face(bm.faces.new(v), face_layers(bm), T.CANVAS)
    v = [bm.verts.new(p) for p in ((-1.55, 1.05, 2.15), (1.55, 1.05, 2.15),
                                   (1.55, 1.2, 1.9), (-1.55, 1.2, 1.9))]
    tag_face(bm.faces.new(v), face_layers(bm), T.CANVAS)
    add_box(bm, (0, 0, 0.85), (2.8, 1.6, 0.08), tag=T.PLANK)
    add_box(bm, (-1.3, 0, 0.42), (0.08, 1.4, 0.85), tag=T.PLANK)
    add_box(bm, (1.3, 0, 0.42), (0.08, 1.4, 0.85), tag=T.PLANK)
    add_box(bm, (-0.7, 0.2, 1.1), (0.7, 0.6, 0.45), tag=T.CRATE)
    add_box(bm, (0.4, -0.15, 1.05), (0.6, 0.55, 0.36), tag=T.CRATE)
    finish_prop(bm, P["wood_plank"], [(T.CANVAS, P["fabric_stripe"]), (T.CRATE, P["crate_cardboard"])])
    push("stall", bm, ["PROP"])

    # crate / sack
    bm = bmesh.new(); add_box(bm, (0, 0, 0.3), (0.7, 0.6, 0.6), tag=T.CRATE)
    finish_prop(bm, P["crate_cardboard"]); push("crate", bm, ["PROP"])
    bm = bmesh.new(); add_box(bm, (0, 0, 0.35), (0.55, 0.5, 0.7), tag=T.SACK)
    finish_prop(bm, P["sack_burlap"]); push("sack", bm, ["PROP"])

    # palm
    bm = bmesh.new()
    add_cylinder(bm, (0, 0, 2.2), 0.16, 4.4, segments=8, tag=T.BARK)
    add_cylinder(bm, (0, 0, 4.5), 0.2, 0.5, segments=8, tag=T.BARK)
    for i in range(9):
        a = i * 2 * math.pi / 9
        lx, ly = math.cos(a) * 1.15, math.sin(a) * 1.15
        v = [bm.verts.new(p) for p in (
            (0, 0, 4.6), (lx * 0.55 - math.sin(a) * 0.34, ly * 0.55 + math.cos(a) * 0.34, 4.75),
            (lx, ly, 4.35), (lx * 0.55 + math.sin(a) * 0.34, ly * 0.55 - math.cos(a) * 0.34, 4.75))]
        tag_face(bm.faces.new(v), face_layers(bm), T.LEAF)
        v = [bm.verts.new(p) for p in (
            (0, 0, 4.55), (lx * 1.35, ly * 1.35, 4.0), (lx * 1.3, ly * 1.3, 3.9))]
        try:
            tag_face(bm.faces.new(v), face_layers(bm), T.LEAF)
        except ValueError:
            pass
    finish_prop(bm, P["palm_bark"], [(T.LEAF, P["palm_leaf"])])
    push("palm", bm, ["PROP"])

    # trash / tank / dish / ac
    bm = bmesh.new()
    add_cylinder(bm, (0, 0, 0.45), 0.32, 0.9, segments=10, tag=T.TRASH)
    add_cylinder(bm, (0, 0, 0.93), 0.35, 0.07, segments=10, tag=T.TRASH)
    finish_prop(bm, P["trash_plastic"]); push("trash", bm, ["PROP"])

    bm = bmesh.new()
    add_cylinder(bm, (0, 0, 0.7), 0.7, 1.4, segments=12, tag=T.TANK)
    for i in range(4):
        a = i * math.pi / 2 + 0.4
        add_box(bm, (math.cos(a) * 0.55, math.sin(a) * 0.55, -0.55), (0.12, 0.12, 0.3), tag=T.METAL)
    finish_prop(bm, P["tank_plastic"], [(T.METAL, P["metal_painted"])])
    push("tank", bm, ["PROP"])

    bm = bmesh.new()
    add_cylinder(bm, (0, 0, 0.9), 0.6, 0.08, segments=12, tag=T.DISH)
    add_box(bm, (0, 0, 0.4), (0.1, 0.1, 0.8), tag=T.METAL)
    add_box(bm, (0, -0.3, 0.1), (0.5, 0.5, 0.1), tag=T.METAL)
    finish_prop(bm, P["dish_metal"], [(T.METAL, P["metal_painted"])])
    push("dish", bm, ["PROP"])

    bm = bmesh.new(); add_box(bm, (0, 0, 0), (1.0, 0.55, 0.75), tag=T.AC)
    finish_prop(bm, P["ac_unit"]); push("ac", bm, ["PROP"])

    # barrier
    bm = bmesh.new()
    add_box(bm, (0, 0, 0.5), (1.6, 0.12, 0.5), tag=T.STRIPE)
    for sx in (-1, 1):
        add_box(bm, (sx * 0.7, 0, 0.12), (0.1, 0.4, 0.25), tag=T.METAL)
    finish_prop(bm, P["fabric_stripe"], [(T.METAL, P["metal_painted"])])
    push("barrier", bm, ["PROP"])

    # pushcart
    bm = bmesh.new()
    add_box(bm, (0, 0, 0.75), (1.5, 0.9, 0.1), tag=T.PLANK)
    add_box(bm, (0, 0.42, 1.05), (1.5, 0.06, 0.6), tag=T.PLANK)
    add_box(bm, (0, -0.42, 1.05), (1.5, 0.06, 0.6), tag=T.PLANK)
    for sx in (-1, 1):
        add_cylinder(bm, (sx * 0.55, 0, 0.3), 0.3, 0.08, segments=12, axis="x", tag=T.WHEEL)
    add_box(bm, (0.8, 0, 0.9), (0.7, 0.07, 0.07), tag=T.METAL)
    finish_prop(bm, P["wood_plank"], [(T.WHEEL, P["rubber_tyre"]), (T.METAL, P["metal_painted"])])
    push("cart", bm, ["PROP"])

    # football goal
    bm = bmesh.new()
    for sx in (-1, 1):
        add_box(bm, (sx * 1.6, 0, 1.0), (0.1, 0.1, 2.0), tag=T.METAL)
    add_box(bm, (0, 0, 2.0), (3.3, 0.1, 0.1), tag=T.METAL)
    v = [bm.verts.new(p) for p in ((-1.6, 0.8, 0), (1.6, 0.8, 0), (1.6, 0.8, 2.0), (-1.6, 0.8, 2.0))]
    tag_face(bm.faces.new(v), face_layers(bm), T.NET)
    finish_prop(bm, P["metal_painted"], [(T.NET, P["paint_white"])])
    push("goal", bm, ["PROP"])

    # counter / shelf (interiors)
    bm = bmesh.new()
    add_box(bm, (0, 0, 0.55), (2.2, 0.8, 1.1), tag=T.PLANK)
    add_box(bm, (0, 0, 1.13), (2.3, 0.9, 0.06), tag=T.DARK)
    finish_prop(bm, P["wood_dark"], [(T.DARK, P["metal_painted"])])
    push("counter", bm, ["PROP"])

    bm = bmesh.new()
    for lvl in range(4):
        add_box(bm, (0, 0, 0.3 + lvl * 0.55), (1.8, 0.4, 0.05), tag=T.PLANK)
    for sx in (-1, 1):
        add_box(bm, (sx * 0.87, 0, 1.1), (0.06, 0.4, 2.2), tag=T.PLANK)
    finish_prop(bm, P["wood_plank"])
    push("shelf", bm, ["PROP"])

    # sign quads (16)
    for sname, rect in SIGN_RECTS.items():
        bm = bmesh.new()
        Lsign = face_layers(bm)  # create layers BEFORE any face exists
        v = [bm.verts.new(p) for p in ((-1.6, 0, -0.5), (1.6, 0, -0.5), (1.6, 0, 0.5), (-1.6, 0, 0.5))]
        fs = bm.faces.new(v)
        tag_face(fs, Lsign, T.SIGN)
        set_face_uv_bm(bm, fs, rect)
        fs.material_index = 0
        push(f"sign_{sname}", bm, ["SIGNS"])

    path = ensure_out("Props", "props.fbx")
    export_fbx(path, objs, with_anim=False)
    purge_orphans()
    return path


# ------------------------------------------------------------------ bridge + boat
def gen_bridge():
    reset_scene()
    col = new_collection("bridge")
    bm = bmesh.new()
    add_box(bm, (0, 0, -0.5), (15.2, 20, 1.0), tag=T.DECK)
    for sx in (-1, 1):
        add_box(bm, (sx * 7.5, 0, 0.5), (0.5, 20, 1.4), tag=T.PILLAR)
        add_box(bm, (sx * 7.5, 0, 1.6), (0.16, 20, 0.8), tag=T.RAIL)
    for sy in (-6.0, 0.0, 6.0):
        add_box(bm, (0, sy, -3.2), (13.5, 1.4, 4.5), tag=T.PILLAR)
        add_cylinder(bm, (0, sy, -5.5), 1.4, 6.0, segments=10, tag=T.PILLAR)
    L = face_layers(bm)
    P = PROP_RECTS
    for f in bm.faces:
        tag = f[L["tag"]]
        if tag == T.DECK:
            set_face_uv_bm(bm, f, FACADE_RECTS["concrete"]); f.material_index = 1
        elif tag in (T.PILLAR,):
            set_face_uv_bm(bm, f, P["metal_rust"]); f.material_index = 0
        elif tag == T.RAIL:
            set_face_uv_bm(bm, f, P["metal_painted"]); f.material_index = 0
        else:
            set_face_uv_bm(bm, f, P["paint_white"]); f.material_index = 0
    obj = bm_to_object(bm, "bridge_segment", col, ["PROP", "FACADE"])
    path = ensure_out("World", "bridge.fbx")
    export_fbx(path, [obj], with_anim=False)
    purge_orphans()
    return path


def gen_boat():
    reset_scene()
    col = new_collection("boat")
    bm = bmesh.new()
    L = face_layers(bm)
    Lw, W, H = 7.0, 2.2, 1.0
    ring = [bm.verts.new(p) for p in (
        (-Lw / 2, 0, 0.45), (-Lw / 2 + 1.2, -W / 2, 0), (Lw / 2 - 1.2, -W / 2, 0),
        (Lw / 2, 0, 0.45), (Lw / 2 - 1.2, W / 2, 0), (-Lw / 2 + 1.2, W / 2, 0))]
    keel = [bm.verts.new((-Lw / 2 + 1.4, 0, -0.45)), bm.verts.new((0, 0, -0.55)),
            bm.verts.new((Lw / 2 - 1.4, 0, -0.45))]
    for i in range(6):
        j = (i + 1) % 6
        try:
            if i < 3:
                f = bm.faces.new([ring[i], ring[j], keel[min(2, i)]])
            else:
                f = bm.faces.new([ring[i], ring[j], keel[min(2, 5 - i)]])
            tag_face(f, L, T.HULL)
        except ValueError:
            pass
    f = bm.faces.new([ring[1], ring[2], ring[3], ring[4], ring[5], ring[0]])
    tag_face(f, L, T.DECK)
    add_cylinder(bm, (0.4, 0, 2.6), 0.07, 4.6, segments=8, tag=T.MAST)
    v = [bm.verts.new(p) for p in ((0.4, 0, 4.7), (0.4, 0, 1.4), (-2.9, 0, 1.7))]
    tag_face(bm.faces.new(v), L, T.SAIL)
    P = PROP_RECTS
    for f in bm.faces:
        tag = f[L["tag"]]
        if tag == T.HULL:
            set_face_uv_bm(bm, f, P["wood_dark"])
        elif tag in (T.DECK, T.MAST):
            set_face_uv_bm(bm, f, P["wood_plank"])
        else:
            set_face_uv_bm(bm, f, P["canvas_plain"])
        f.material_index = 0
    obj = bm_to_object(bm, "boat", col, ["PROP"])
    e = bpy.data.objects.new("Front", None)
    e.location = (3.6, 0, 0.5)
    e.parent = obj
    col.objects.link(e)
    path = ensure_out("World", "boat.fbx")
    export_fbx(path, [obj], with_anim=False)
    purge_orphans()
    return path


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "districts"):
        for district in DISTRICT_PARAMS:
            gen_district(district)
    if which in ("all", "props"):
        build_props()
    if which in ("all", "world"):
        gen_bridge()
        gen_boat()
    print("STATIC MODELS DONE")


if __name__ == "__main__":
    main()
