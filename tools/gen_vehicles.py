#!/usr/bin/env python3
"""WANTED: CAIRO — vehicle models (taxi, microbus, sedan, pickup, van).
Vehicles are built along Y with FRONT at -Y. Wheels are separate objects
named Wheel_1..4; runtime determines front/left from the 'Front' empty.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from models_common import *  # noqa
import atlas_layout as AL

V = AL.VEHICLE


class VT:
    BODY = 0; GLASS = 1; TIRE = 2; CHROME = 3; LIGHT = 4; TAIL = 5; LIVERY = 6


def vuv(bm, f, rect, mat):
    set_face_uv_bm(bm, f, rect)
    f.material_index = mat


def build_car(kind, seed=0):
    """returns (body_bm, wheel_specs) where wheel_specs = list of (x, y, z, radius, width)"""
    rng = random.Random(seed)
    bm = bmesh.new()
    L = face_layers(bm)
    wheels = []

    def box(cx, cy, cz, sx, sy, sz, rect, mat, tag=0):
        faces = add_box(bm, (cx, cy, cz), (sx, sy, sz), tag=tag)
        for f in faces:
            vuv(bm, f, rect, mat)
        return faces

    if kind == "taxi":
        L_len, W, H = 4.5, 1.85, 0.62
        # lower body
        box(0, 0, 0.55, W, L_len, H, V["body_white"], VT.BODY)
        # hood/trunk slope hint: front & rear lower boxes
        box(0, -L_len / 2 + 0.5, 0.72, W - 0.1, 1.0, 0.3, V["body_white"], VT.BODY)
        box(0, L_len / 2 - 0.5, 0.72, W - 0.1, 1.0, 0.3, V["body_white"], VT.BODY)
        # cabin glass
        box(0, 0.25, 1.16, W - 0.18, 2.3, 0.55, V["glass_dark"], VT.GLASS)
        # roof
        box(0, 0.25, 1.48, W - 0.14, 2.36, 0.12, V["body_white"], VT.BODY)
        # front face details (grill/lights) — thin quad at front
        yf = -L_len / 2 - 0.01
        v = [bm.verts.new(p) for p in ((-W / 2 + 0.1, yf, 0.3), (W / 2 - 0.1, yf, 0.3),
                                       (W / 2 - 0.1, yf, 0.95), (-W / 2 + 0.1, yf, 0.95))]
        vuv(bm, bm.faces.new(v), V["body_detail"], VT.BODY)
        # rear face
        yr = L_len / 2 + 0.01
        v = [bm.verts.new(p) for p in ((-W / 2 + 0.15, yr, 0.35), (W / 2 - 0.15, yr, 0.35),
                                       (W / 2 - 0.15, yr, 0.95), (-W / 2 + 0.15, yr, 0.95))]
        vuv(bm, bm.faces.new(v), V["taillight"], VT.TAIL)
        # plate rear
        v = [bm.verts.new(p) for p in ((-0.35, yr + 0.01, 0.42), (0.35, yr + 0.01, 0.42),
                                       (0.35, yr + 0.01, 0.68), (-0.35, yr + 0.01, 0.68))]
        vuv(bm, bm.faces.new(v), V["plate"], VT.LIVERY)
        # side checker strips
        for sx in (-1, 1):
            xs = sx * (W / 2 + 0.01)
            v = [bm.verts.new(p) for p in ((xs, -L_len / 2 + 0.4, 0.45), (xs, L_len / 2 - 0.4, 0.45),
                                           (xs, L_len / 2 - 0.4, 0.72), (xs, -L_len / 2 + 0.4, 0.72))]
            try:
                f = bm.faces.new(v if sx > 0 else list(reversed(v)))
                vuv(bm, f, V["taxi_checker"], VT.LIVERY)
            except ValueError:
                pass
        # taxi roof sign
        box(0, -0.2, 1.68, 0.7, 0.5, 0.24, V["taxi_sign"], VT.LIVERY)
        # headlights
        for sx in (-1, 1):
            box(sx * (W / 2 - 0.3), -L_len / 2 - 0.03, 0.75, 0.4, 0.1, 0.18, V["headlight"], VT.LIGHT)
        # bumpers
        box(0, -L_len / 2 - 0.06, 0.38, W - 0.05, 0.14, 0.16, V["chrome"], VT.CHROME)
        box(0, L_len / 2 + 0.06, 0.38, W - 0.05, 0.14, 0.16, V["chrome"], VT.CHROME)
        # mirrors
        for sx in (-1, 1):
            box(sx * (W / 2 + 0.08), -0.9, 1.2, 0.16, 0.1, 0.14, V["mirror_black"], VT.LIVERY)
        wr = 0.33
        wheels = [(-W / 2 + 0.1, -L_len / 2 + 1.1, wr), (W / 2 - 0.1, -L_len / 2 + 1.1, wr),
                  (-W / 2 + 0.1, L_len / 2 - 1.1, wr), (W / 2 - 0.1, L_len / 2 - 1.1, wr)]
        track_w = 0.24
    elif kind == "microbus":
        L_len, W = 5.3, 2.05
        box(0, 0, 0.6, W, L_len, 0.7, V["body_white"], VT.BODY)
        box(0, 0, 1.55, W - 0.1, L_len - 0.3, 1.2, V["glass_dark"], VT.GLASS)
        box(0, 0, 2.2, W - 0.06, L_len - 0.2, 0.14, V["body_white"], VT.BODY)
        # window strip overlay on sides (livery atlas band)
        for sx in (-1, 1):
            xs = sx * (W / 2 - 0.04)
            v = [bm.verts.new(p) for p in ((xs, -L_len / 2 + 0.5, 1.15), (xs, L_len / 2 - 0.5, 1.15),
                                           (xs, L_len / 2 - 0.5, 1.95), (xs, -L_len / 2 + 0.5, 1.95))]
            try:
                f = bm.faces.new(v if sx > 0 else list(reversed(v)))
                vuv(bm, f, V["microbus_windows"], VT.LIVERY)
            except ValueError:
                pass
        # stripe band
        for sx in (-1, 1):
            xs = sx * (W / 2 + 0.01)
            v = [bm.verts.new(p) for p in ((xs, -L_len / 2 + 0.3, 0.55), (xs, L_len / 2 - 0.3, 0.55),
                                           (xs, L_len / 2 - 0.3, 1.05), (xs, -L_len / 2 + 0.3, 1.05))]
            try:
                f = bm.faces.new(v if sx > 0 else list(reversed(v)))
                vuv(bm, f, V["microbus_stripe"], VT.LIVERY)
            except ValueError:
                pass
        yf = -L_len / 2 - 0.01
        v = [bm.verts.new(p) for p in ((-W / 2 + 0.1, yf, 0.35), (W / 2 - 0.1, yf, 0.35),
                                       (W / 2 - 0.1, yf, 1.0), (-W / 2 + 0.1, yf, 1.0))]
        vuv(bm, bm.faces.new(v), V["body_detail"], VT.BODY)
        yr = L_len / 2 + 0.01
        v = [bm.verts.new(p) for p in ((-W / 2 + 0.15, yr, 0.4), (W / 2 - 0.15, yr, 0.4),
                                       (W / 2 - 0.15, yr, 1.0), (-W / 2 + 0.15, yr, 1.0))]
        vuv(bm, bm.faces.new(v), V["taillight"], VT.TAIL)
        v = [bm.verts.new(p) for p in ((-0.35, yr + 0.01, 0.45), (0.35, yr + 0.01, 0.45),
                                       (0.35, yr + 0.01, 0.7), (-0.35, yr + 0.01, 0.7))]
        vuv(bm, bm.faces.new(v), V["plate"], VT.LIVERY)
        for sx in (-1, 1):
            box(sx * (W / 2 - 0.35), -L_len / 2 - 0.03, 0.8, 0.4, 0.1, 0.2, V["headlight"], VT.LIGHT)
        box(0, -L_len / 2 - 0.06, 0.4, W - 0.05, 0.16, 0.18, V["chrome"], VT.CHROME)
        box(0, L_len / 2 + 0.06, 0.4, W - 0.05, 0.16, 0.18, V["chrome"], VT.CHROME)
        for sx in (-1, 1):
            box(sx * (W / 2 + 0.09), -1.3, 1.6, 0.16, 0.1, 0.16, V["mirror_black"], VT.LIVERY)
        wr = 0.36
        wheels = [(-W / 2 + 0.12, -L_len / 2 + 1.3, wr), (W / 2 - 0.12, -L_len / 2 + 1.3, wr),
                  (-W / 2 + 0.12, L_len / 2 - 1.4, wr), (W / 2 - 0.12, L_len / 2 - 1.4, wr)]
        track_w = 0.26
    elif kind == "pickup":
        L_len, W = 5.1, 1.95
        box(0, -0.6, 0.6, W, L_len - 2.2, 0.75, V["body_white"], VT.BODY)  # hood/cab base
        box(0, 1.1, 0.95, W, 2.4, 0.5, V["pickup_bed"], VT.LIVERY)          # bed walls-ish
        box(0, -0.7, 1.3, W - 0.2, 1.7, 0.6, V["glass_dark"], VT.GLASS)     # cabin glass
        box(0, -0.7, 1.66, W - 0.15, 1.76, 0.12, V["body_white"], VT.BODY)  # roof
        # bed interior floor
        box(0, 1.1, 0.78, W - 0.3, 2.2, 0.06, V["pickup_bed"], VT.LIVERY)
        yf = -L_len / 2 + 0.35 - 0.01
        v = [bm.verts.new(p) for p in ((-W / 2 + 0.1, yf, 0.35), (W / 2 - 0.1, yf, 0.35),
                                       (W / 2 - 0.1, yf, 1.0), (-W / 2 + 0.1, yf, 1.0))]
        vuv(bm, bm.faces.new(v), V["body_detail"], VT.BODY)
        yr = L_len / 2 + 0.01
        v = [bm.verts.new(p) for p in ((-W / 2 + 0.15, yr, 0.4), (W / 2 - 0.15, yr, 0.4),
                                       (W / 2 - 0.15, yr, 1.0), (-W / 2 + 0.15, yr, 1.0))]
        vuv(bm, bm.faces.new(v), V["taillight"], VT.TAIL)
        v = [bm.verts.new(p) for p in ((-0.35, yr + 0.01, 0.45), (0.35, yr + 0.01, 0.45),
                                       (0.35, yr + 0.01, 0.7), (-0.35, yr + 0.01, 0.7))]
        vuv(bm, bm.faces.new(v), V["plate"], VT.LIVERY)
        for sx in (-1, 1):
            box(sx * (W / 2 - 0.3), yf - 0.02, 0.78, 0.4, 0.1, 0.2, V["headlight"], VT.LIGHT)
        box(0, yf - 0.05, 0.4, W - 0.05, 0.16, 0.2, V["chrome"], VT.CHROME)
        wr = 0.37
        wheels = [(-W / 2 + 0.12, -L_len / 2 + 1.3, wr), (W / 2 - 0.12, -L_len / 2 + 1.3, wr),
                  (-W / 2 + 0.12, L_len / 2 - 1.3, wr), (W / 2 - 0.12, L_len / 2 - 1.3, wr)]
        track_w = 0.26
    elif kind == "van":
        L_len, W = 4.9, 2.0
        box(0, 0, 0.9, W, L_len, 1.5, V["van_panel"], VT.BODY)
        box(0, -L_len / 2 + 0.75, 1.35, W - 0.2, 1.1, 0.6, V["glass_dark"], VT.GLASS)  # windshield zone
        for sx in (-1, 1):
            xs = sx * (W / 2 - 0.04)
            v = [bm.verts.new(p) for p in ((xs, -L_len / 2 + 0.4, 1.4), (xs, -0.4, 1.4),
                                           (xs, -0.4, 1.85), (xs, -L_len / 2 + 0.4, 1.85))]
            try:
                f = bm.faces.new(v if sx > 0 else list(reversed(v)))
                vuv(bm, f, V["glass_dark"], VT.GLASS)
            except ValueError:
                pass
        box(0, 0, 1.72, W - 0.05, L_len - 0.2, 0.14, V["body_white"], VT.BODY)
        yf = -L_len / 2 - 0.01
        v = [bm.verts.new(p) for p in ((-W / 2 + 0.1, yf, 0.35), (W / 2 - 0.1, yf, 0.35),
                                       (W / 2 - 0.1, yf, 1.0), (-W / 2 + 0.1, yf, 1.0))]
        vuv(bm, bm.faces.new(v), V["body_detail"], VT.BODY)
        yr = L_len / 2 + 0.01
        v = [bm.verts.new(p) for p in ((-W / 2 + 0.15, yr, 0.4), (W / 2 - 0.15, yr, 0.4),
                                       (W / 2 - 0.15, yr, 1.0), (-W / 2 + 0.15, yr, 1.0))]
        vuv(bm, bm.faces.new(v), V["taillight"], VT.TAIL)
        for sx in (-1, 1):
            box(sx * (W / 2 - 0.3), yf - 0.02, 0.78, 0.4, 0.1, 0.2, V["headlight"], VT.LIGHT)
        wr = 0.34
        wheels = [(-W / 2 + 0.1, -L_len / 2 + 1.2, wr), (W / 2 - 0.1, -L_len / 2 + 1.2, wr),
                  (-W / 2 + 0.1, L_len / 2 - 1.2, wr), (W / 2 - 0.1, L_len / 2 - 1.2, wr)]
        track_w = 0.24
    else:  # sedan (private)
        L_len, W, H = 4.4, 1.8, 0.58
        box(0, 0, 0.52, W, L_len, H, V["body_white"], VT.BODY)
        box(0, -L_len / 2 + 0.55, 0.68, W - 0.1, 1.1, 0.28, V["body_white"], VT.BODY)
        box(0, L_len / 2 - 0.55, 0.68, W - 0.1, 1.1, 0.28, V["body_white"], VT.BODY)
        box(0, 0.15, 1.1, W - 0.2, 2.2, 0.5, V["glass_dark"], VT.GLASS)
        box(0, 0.15, 1.4, W - 0.15, 2.26, 0.1, V["body_white"], VT.BODY)
        yf = -L_len / 2 - 0.01
        v = [bm.verts.new(p) for p in ((-W / 2 + 0.1, yf, 0.28), (W / 2 - 0.1, yf, 0.28),
                                       (W / 2 - 0.1, yf, 0.9), (-W / 2 + 0.1, yf, 0.9))]
        vuv(bm, bm.faces.new(v), V["body_detail"], VT.BODY)
        yr = L_len / 2 + 0.01
        v = [bm.verts.new(p) for p in ((-W / 2 + 0.15, yr, 0.32), (W / 2 - 0.15, yr, 0.32),
                                       (W / 2 - 0.15, yr, 0.9), (-W / 2 + 0.15, yr, 0.9))]
        vuv(bm, bm.faces.new(v), V["taillight"], VT.TAIL)
        v = [bm.verts.new(p) for p in ((-0.35, yr + 0.01, 0.38), (0.35, yr + 0.01, 0.38),
                                       (0.35, yr + 0.01, 0.62), (-0.35, yr + 0.01, 0.62))]
        vuv(bm, bm.faces.new(v), V["plate"], VT.LIVERY)
        for sx in (-1, 1):
            box(sx * (W / 2 - 0.3), yf - 0.02, 0.68, 0.4, 0.1, 0.16, V["headlight"], VT.LIGHT)
        box(0, yf - 0.05, 0.35, W - 0.05, 0.14, 0.15, V["chrome"], VT.CHROME)
        box(0, yr + 0.05, 0.35, W - 0.05, 0.14, 0.15, V["chrome"], VT.CHROME)
        for sx in (-1, 1):
            box(sx * (W / 2 + 0.07), -0.85, 1.12, 0.15, 0.1, 0.13, V["mirror_black"], VT.LIVERY)
        wr = 0.32
        wheels = [(-W / 2 + 0.1, -L_len / 2 + 1.05, wr), (W / 2 - 0.1, -L_len / 2 + 1.05, wr),
                  (-W / 2 + 0.1, L_len / 2 - 1.05, wr), (W / 2 - 0.1, L_len / 2 - 1.05, wr)]
        track_w = 0.23
    return bm, wheels, track_w


def build_wheel(radius, width):
    bm = bmesh.new()
    L = face_layers(bm)
    add_cylinder(bm, (0, 0, 0), radius, width, segments=14, axis="x", tag=0)
    for f in bm.faces:
        set_face_uv_bm(bm, f, V["tire"])
        f.material_index = VT.TIRE
    # hubcap disc on outer side
    v = [bm.verts.new(p) for p in (
        (width / 2 + 0.01, -radius * 0.6, 0), (width / 2 + 0.01, 0, radius * 0.6),
        (width / 2 + 0.01, radius * 0.6, 0), (width / 2 + 0.01, 0, -radius * 0.6))]
    try:
        f = bm.faces.new(v)
        set_face_uv_bm(bm, f, V["hubcap"])
        f.material_index = VT.CHROME
    except ValueError:
        pass
    return bm


def gen_vehicle(kind):
    reset_scene()
    col = new_collection(kind)
    body_bm, wheels, track_w = build_car(kind, seed=abs(sum(map(ord, kind))))
    body = bm_to_object(body_bm, kind, col,
                        ["BODY", "GLASS", "TIRE", "CHROME", "LIGHT", "TAIL", "LIVERY"])
    objs = [body]
    for i, (wx, wy, wz) in enumerate(wheels):
        wbm = build_wheel(wz, track_w)
        wobj = bm_to_object(wbm, f"Wheel_{i + 1}", col,
                            ["BODY", "GLASS", "TIRE", "CHROME", "LIGHT", "TAIL", "LIVERY"])
        wobj.location = (wx, wy, wz)
        wobj.parent = body  # keep wheels attached to the chassis
        objs.append(wobj)
    # Front empty (front = -Y)
    fe = bpy.data.objects.new("Front", None)
    fe.location = (0, -2.2, 0.5)
    fe.parent = body
    col.objects.link(fe)
    path = ensure_out("Vehicles", f"{kind}.fbx")
    export_fbx(path, [body], with_anim=False)
    purge_orphans()
    return path


def main():
    for kind in ("taxi", "microbus", "sedan", "pickup", "van"):
        gen_vehicle(kind)
    print("VEHICLES DONE")


if __name__ == "__main__":
    main()
