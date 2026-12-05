#!/usr/bin/env python3
"""WESH EL CAIRO — preview renders of exported game assets (Cycles CPU).
Imports the actual FBX files that Unity will consume, so these renders verify
UVs, materials, proportions and orientation of the real deliverables.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from models_common import *  # noqa
import atlas_layout as AL

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEX = os.path.join(ROOT, "Assets", "Game", "Resources", "Textures")
PREV = os.path.join(ROOT, "Docs", "previews")

MATERIAL_TEX = {
    "FACADE": None,       # per-scene district atlas
    "PROP": "Props/props_atlas.png",
    "SIGNS": "Signs/signs_atlas.png",
    "CHAR_HERO": "Chars/hero_diffuse.png",
    "CHAR_PED": "Chars/ped_diffuse.png",
    "BODY": "Vehicles/vehicle_atlas.png",
    "GLASS": "Vehicles/vehicle_atlas.png",
    "TIRE": "Vehicles/vehicle_atlas.png",
    "CHROME": "Vehicles/vehicle_atlas.png",
    "LIGHT": "Vehicles/vehicle_atlas.png",
    "TAIL": "Vehicles/vehicle_atlas.png",
    "LIVERY": "Vehicles/vehicle_atlas.png",
}


def image(name):
    path = os.path.join(TEX, name)
    img = bpy.data.images.load(path, check_existing=True)
    return img


def build_cycles_mat(name, tex_rel, tint=(1, 1, 1, 1)):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if tex_rel:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = image(tex_rel)
        tex.interpolation = 'Closest' if "SIGNS" in name else 'Linear'
        if tint != (1, 1, 1, 1):
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = 'RGBA'
            mix.blend_type = 'MULTIPLY'
            mix.inputs[0].default_value = 1.0
            a = next(s for s in mix.inputs if s.name == "A" and s.type == "RGBA")
            b = next(s for s in mix.inputs if s.name == "B" and s.type == "RGBA")
            res = next(s for s in mix.outputs if s.name == "Result" and s.type == "RGBA")
            nt.links.new(tex.outputs["Color"], a)
            b.default_value = tint
            nt.links.new(res, bsdf.inputs["Base Color"])
        else:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = tint
    bsdf.inputs["Roughness"].default_value = 0.75
    if "GLASS" in name:
        bsdf.inputs["Roughness"].default_value = 0.15
        bsdf.inputs["Metallic"].default_value = 0.4
    if name.endswith(("LIGHT", "TAIL")) or "LIGHT" in name or "TAIL" in name:
        bsdf.inputs["Emission Color"].default_value = (1, 0.95, 0.8, 1) if "TAIL" not in name else (1, 0.1, 0.05, 1)
        bsdf.inputs["Emission Strength"].default_value = 1.5
    return mat


def assign_materials(root, district_atlas=None, tints=None):
    """walk imported hierarchy, rebuild every material slot with proper texture"""
    tints = tints or {}
    for obj in iterate(root):
        if obj.type != 'MESH':
            continue
        me = obj.data
        for i, slot_mat in enumerate(me.materials):
            mname = slot_mat.name if slot_mat else "FACADE"
            if mname.startswith("R_"):
                continue  # already a preview material (ground etc.)
            # strip FBX prefixes like "FACADE.001"
            base = mname.split(".")[0]
            tex = MATERIAL_TEX.get(base, "Props/props_atlas.png")
            if base == "FACADE" and district_atlas:
                tex = district_atlas
            tint = tints.get(base, (1, 1, 1, 1))
            # unique per (slot, texture, tint) so scenes don't clobber each other
            tex_key = os.path.basename(tex or "none").replace(".png", "")
            tint_key = f"{int(tint[0] * 99)}_{int(tint[1] * 99)}_{int(tint[2] * 99)}"
            new_mat = build_cycles_mat(f"R_{base}_{i}_{tex_key}_{tint_key}", tex, tint)
            me.materials[i] = new_mat


def iterate(root):
    yield root
    for c in root.children:
        yield from iterate(c)


def import_fbx(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    # root = top-level imported object(s)
    tops = [o for o in new if o.parent is None]
    return tops


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def add_sun(energy=4.0, angle=0.05):
    ld = bpy.data.lights.new("Sun", 'SUN')
    ld.energy = energy
    ld.angle = angle
    lo = bpy.data.objects.new("Sun", ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))
    return lo


def add_cam(loc, look_at, lens=32):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    cam = bpy.data.objects.new("Cam", cd)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    d = (look_at[0] - loc[0], look_at[1] - loc[1], look_at[2] - loc[2])
    dist = math.sqrt(sum(x * x for x in d)) or 1
    # aim with track quaternion
    from mathutils import Vector
    direction = Vector(d)
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return cam


def setup_world(color=(0.55, 0.7, 0.9), strength=1.0):
    w = bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*color, 1)
    bg.inputs[1].default_value = strength


def render(name, res=(1280, 720), samples=24):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.device = 'CPU'
    scn.cycles.samples = samples
    scn.cycles.use_denoising = True
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.film_transparent = False
    os.makedirs(PREV, exist_ok=True)
    scn.render.filepath = os.path.join(PREV, name)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scn.render.filepath, os.path.getsize(scn.render.filepath))


def ground(size=60, tex="Roads/road_asphalt.png", color=(1, 1, 1, 1)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    p = bpy.context.active_object
    p.name = "Ground"
    mat = build_cycles_mat("R_ground", tex, color)
    p.data.materials.append(mat)
    return p


# ---------------------------------------------------------------- scenes
def scene_character():
    clear_scene()
    setup_world((0.5, 0.55, 0.6), 0.8)
    add_sun(4.5)
    tops = import_fbx(os.path.join(ROOT, "Assets/Game/Resources/Models/Characters/hero_base.fbx"))
    root = tops[0]
    # parent chain root
    assign_materials(root, tints={"CHAR_HERO": (1, 1, 1, 1)})
    ground(20, "Roads/road_sidewalk.png")
    cam = add_cam((1.4, -2.4, 1.35), (0, 0, 1.0), lens=55)
    bpy.context.scene.camera = cam
    render("char_hero.png", (900, 900), 32)
    # back view too
    cam.location = (-1.5, 2.3, 1.4)
    from mathutils import Vector
    cam.rotation_euler = Vector((0 - cam.location.x, 0 - cam.location.y, 1.0 - cam.location.z)).to_track_quat('-Z', 'Y').to_euler()
    render("char_hero_back.png", (900, 900), 24)


def scene_street():
    clear_scene()
    setup_world((0.62, 0.72, 0.85), 1.0)
    add_sun(5.0)
    # road
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0.01))
    road = bpy.context.active_object
    road.scale = (9, 60, 1)
    road.data.materials.append(build_cycles_mat("R_road", "Roads/road_asphalt.png"))
    # sidewalks
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(sx * 11.5, 0, 0.06))
        sw = bpy.context.active_object
        sw.scale = (4, 60, 1)
        sw.data.materials.append(build_cycles_mat(f"R_sw{sx}", "Roads/road_sidewalk.png"))
    # buildings both sides (ONE import of the real district FBX)
    atlas = "Facades/downtown_atlas.png"
    tops = import_fbx(os.path.join(ROOT, "Assets/Game/Resources/Models/Buildings/downtown.fbx"))
    buildings = [o for o in tops if o.type == 'MESH']
    positions = [(-17.5, -18, 90), (-17.5, -4, 90), (-17.5, 10, 90),
                 (17.5, -11, -90), (17.5, 3, -90), (17.5, 17, -90)]
    for b, (px, py, rr) in zip(buildings, positions):
        b.location = (px, py, 0)
        b.rotation_euler = (0, 0, math.radians(rr))
        assign_materials(b, district_atlas=atlas)
    # props: place the imported originals (no duplicates)
    tops = import_fbx(os.path.join(ROOT, "Assets/Game/Resources/Models/Props/props.fbx"))
    for p in tops:
        assign_materials(p)
        p.location = (0, 150, 0)  # park everything off-stage; placed below
    def place_prop(name, loc, rot=0, nth=0):
        found = [o for o in bpy.data.objects
                 if o.name.split(".")[0] == name and o.type == 'MESH']
        if nth >= len(found):
            print("missing prop", name, nth)
            return None
        inst = found[nth]
        inst.location = loc
        inst.rotation_euler = (0, 0, math.radians(rot))
        return inst
    place_prop("lamp", (-8.5, -8, 0), 0, 0)
    place_prop("lamp", (-8.5, 8, 0), 0, 1)
    place_prop("lamp", (8.5, 0, 0), 180, 2)
    place_prop("stall", (-10.5, 2, 0), 90, 0)
    place_prop("palm", (10.6, -4, 0), 0, 0)
    place_prop("palm", (10.6, 6, 0), 40, 1)
    place_prop("bench", (-9.8, -6, 0), 90, 0)
    place_prop("cart", (-10.8, 7, 0), 120, 0)
    place_prop("trash", (8.6, -9, 0), 0, 0)
    # vehicles: taxi + microbus (import fresh)
    for kind, loc_, rot in (("taxi", (2.5, -6, 0), 180), ("microbus", (-2.6, 8, 0), 0)):
        tops = import_fbx(os.path.join(ROOT, f"Assets/Game/Resources/Models/Vehicles/{kind}.fbx"))
        for t in tops:
            assign_materials(t, tints={"BODY": (0.95, 0.75, 0.05, 1) if kind == "taxi" else (0.9, 0.9, 0.88, 1)})
        tops[0].location = loc_
        tops[0].rotation_euler = (0, 0, math.radians(rot))
    # hero on sidewalk
    tops = import_fbx(os.path.join(ROOT, "Assets/Game/Resources/Models/Characters/hero_base.fbx"))
    hero = tops[0]
    hero.location = (-7.6, -2, 0)
    hero.rotation_euler = (0, 0, math.radians(70))
    assign_materials(hero)
    # a few shop signs along the street
    signs = import_fbx(os.path.join(ROOT, "Assets/Game/Resources/Models/Props/props.fbx"))
    for s in signs:
        assign_materials(s)
        if not s.name.split(".")[0].startswith("sign_"):
            s.location = (0, 160, 0)
    sign_objs = [o for o in signs if o.name.split(".")[0].startswith("sign_")]
    for k, s in enumerate(sign_objs[:6]):
        side = -1 if k < 3 else 1
        s.location = (side * 15.9, -16 + (k % 3) * 14, 3.2)
        s.rotation_euler = (0, 0, math.radians(90 if side < 0 else -90))
    for s in sign_objs[6:]:
        s.location = (0, 170, 0)
    cam = add_cam((6.5, -26, 4.2), (-2, 2, 2.2), lens=30)
    bpy.context.scene.camera = cam
    render("street_downtown.png", (1280, 720), 28)
    # second angle: market close-up
    from mathutils import Vector
    cam.location = (-4, -18, 2.4)
    cam.rotation_euler = Vector((4 - cam.location.x, 6 - cam.location.y, 2.0 - cam.location.z)).to_track_quat('-Z', 'Y').to_euler()
    render("street_market.png", (1280, 720), 24)


def scene_vehicles():
    clear_scene()
    setup_world((0.55, 0.6, 0.66), 0.9)
    add_sun(4.5)
    ground(40, "Roads/road_sidewalk.png")
    tints = {"taxi": (0.95, 0.72, 0.04, 1), "microbus": (0.92, 0.92, 0.9, 1),
             "sedan": (0.75, 0.12, 0.1, 1), "pickup": (0.2, 0.35, 0.55, 1),
             "van": (0.85, 0.85, 0.82, 1)}
    x = -8
    for kind in ("taxi", "microbus", "sedan", "pickup", "van"):
        tops = import_fbx(os.path.join(ROOT, f"Assets/Game/Resources/Models/Vehicles/{kind}.fbx"))
        assign_materials(tops[0], tints={"BODY": tints[kind]})
        tops[0].location = (x, 0, 0.02)
        tops[0].rotation_euler = (0, 0, math.radians(90))
        x += 4.2
    cam = add_cam((12, -14, 6.5), (0, 1, 0.8), lens=35)
    bpy.context.scene.camera = cam
    render("vehicles_lineup.png", (1280, 640), 28)


def scene_menu_art():
    """key art: skyline over the river at dusk"""
    clear_scene()
    setup_world((0.85, 0.55, 0.35), 1.2)
    add_sun(3.0)
    # water
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -0.2))
    w = bpy.context.active_object
    w.data.materials.append(build_cycles_mat("R_water", "Nature/water_ripple.png", (0.1, 0.3, 0.4, 1)))
    # distant buildings silhouettes (import district FBX far away)
    for i, district in enumerate(("downtown", "nile", "shubra", "zamalek", "hussen")):
        tops = import_fbx(os.path.join(ROOT, f"Assets/Game/Resources/Models/Buildings/{district}.fbx"))
        atlas = f"Facades/{district}_atlas.png"
        meshes = [o for o in tops if o.type == 'MESH']
        for j, m in enumerate(meshes):
            m.location = (-34 + i * 16 + j * 6, 34 + (j % 2) * 7, 0)
            m.rotation_euler = (0, 0, math.radians(180))
            assign_materials(m, district_atlas=atlas)
    # felucca
    tops = import_fbx(os.path.join(ROOT, "Assets/Game/Resources/Models/World/boat.fbx"))
    assign_materials(tops[0])
    tops[0].location = (-4, 12, 0)
    tops[0].rotation_euler = (0, 0, math.radians(-30))
    # hero silhouette in foreground on a dock
    tops = import_fbx(os.path.join(ROOT, "Assets/Game/Resources/Models/Characters/hero_base.fbx"))
    hero = tops[0]
    hero.location = (3.5, -6, 0)
    hero.rotation_euler = (0, 0, math.radians(200))
    assign_materials(hero)
    bpy.ops.mesh.primitive_plane_add(size=8, location=(3.5, -6, 0.05))
    d = bpy.context.active_object
    d.data.materials.append(build_cycles_mat("R_dock", "Props/props_atlas.png"))
    # map plane UVs onto the wood_plank region of the props atlas
    uvl = d.data.uv_layers.active
    if uvl:
        for dp in uvl.data:
            u, v = dp.uv
            dp.uv = (0.03125 + 0.125 * u, 0.6875 + 0.125 * v)
    cam = add_cam((7.5, -13, 2.0), (-2, 10, 3.5), lens=28)
    bpy.context.scene.camera = cam
    render("keyart_dusk.png", (1280, 720), 40)


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "char"):
        scene_character()
    if which in ("all", "street"):
        scene_street()
    if which in ("all", "vehicles"):
        scene_vehicles()
    if which in ("all", "menu"):
        scene_menu_art()
    print("PREVIEWS DONE")


if __name__ == "__main__":
    main()
