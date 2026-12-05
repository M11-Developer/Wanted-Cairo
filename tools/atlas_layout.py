"""Shared atlas layout for WESH EL CAIRO textures.
All regions are pixel rects (x0, y0, x1, y1) on a 1024x1024 atlas.
Models (Blender) and runtime (Unity) both rely on these exact coordinates.
"""

W = H = 1024

# ---------------------------------------------------------------- FACADE atlas
FACADE = {
    # walls (upper storeys)
    "wall_plain":      (0,    0,   256, 256),
    "wall_win_a":      (256,  0,   512, 256),   # 4x3 square windows
    "wall_win_b":      (512,  0,   768, 256),   # french balconies
    "wall_win_c":      (768,  0,  1024, 256),   # arched windows
    "wall_win_d":      (0,   256,  256, 512),   # small shuttered windows
    "wall_plain_2":    (256, 256,  512, 512),
    "wall_cracked":    (512, 256,  768, 512),
    "wall_mashrabiya": (768, 256, 1024, 512),   # wooden oriel screen
    # ground floor / shops
    "shop_shutters":   (0,   512,  256, 768),
    "shop_glass":      (256, 512,  512, 768),
    "shop_open":       (512, 512,  768, 768),
    "door_main":       (768, 512,  896, 768),
    "door_wood":       (896, 512, 1024, 768),
    # trims & details
    "cornice":         (0,   768,  512, 832),
    "balcony_rail":    (512, 768,  768, 832),
    "awning_stripe":   (768, 768, 1024, 832),
    "roof_top":        (0,   832,  256, 960),
    "step_stone":      (256, 832,  512, 960),
    "tile_floor":      (512, 832,  768, 960),
    "plaster_dirty":   (768, 832, 1024, 960),
    "brick_exposed":   (0,   960,  256, 1024),
    "concrete":        (256, 960,  512, 1024),
    "paint_peel":      (512, 960,  768, 1024),
    "marble_base":     (768, 960, 1024, 1024),
}

# ---------------------------------------------------------------- PROPS atlas
PROPS = {
    "wood_plank":      (0,    0,   256, 256),
    "wood_dark":       (256,  0,   512, 256),
    "metal_painted":   (512,  0,   768, 256),
    "metal_rust":      (768,  0,  1024, 256),
    "plastic_red":     (0,   256,  256, 512),
    "plastic_blue":    (256, 256,  512, 512),
    "fabric_stripe":   (512, 256,  768, 512),   # stall awning
    "canvas_plain":    (768, 256, 1024, 512),
    "crate_cardboard": (0,   512,  256, 768),
    "sack_burlap":     (256, 512,  512, 768),
    "palm_bark":       (512, 512,  640, 768),
    "palm_leaf":       (640, 512,  768, 768),
    "foliage":         (768, 512, 1024, 768),
    "trash_plastic":   (0,   768,  256, 896),
    "tank_plastic":    (256, 768,  512, 896),
    "dish_metal":      (512, 768,  640, 896),
    "ac_unit":         (640, 768,  768, 896),
    "lamp_metal":      (768, 768,  896, 896),
    "rubber_tyre":     (896, 768, 1024, 896),
    "grass":           (0,   896,  256, 1024),
    "soil":            (256, 896,  512, 1024),
    "paint_white":     (512, 896,  768, 1024),
    "glass_dirty":     (768, 896, 1024, 1024),
}

# ---------------------------------------------------------------- VEHICLE atlas
VEHICLE = {
    "body_white":      (0,    0,   256, 256),
    "body_detail":     (256,  0,   512, 256),   # grill + headlights zone
    "glass_dark":      (512,  0,   768, 256),
    "chrome":          (768,  0,  1024, 256),
    "tire":            (0,   256,  256, 512),
    "hubcap":          (256, 256,  512, 512),
    "taxi_sign":       (512, 256,  768, 384),   # "TAXI / تاكسي" roof sign
    "taxi_checker":    (768, 256, 1024, 384),
    "plate":           (512, 384,  768, 512),   # license plate
    "taillight":       (768, 384, 1024, 512),
    "microbus_stripe": (0,   512,  512, 640),
    "microbus_windows":(512, 512, 1024, 640),
    "pickup_bed":      (0,   640,  512, 768),
    "van_panel":       (512, 640, 1024, 768),
    "interior_seats":  (0,   768,  512, 896),
    "dashboard":       (512, 768, 1024, 896),
    "dirt_splash":     (0,   896,  512, 1024),
    "headlight":       (512, 896,  768, 1024),
    "mirror_black":    (768, 896, 1024, 1024),
}

# ---------------------------------------------------------------- SIGNS atlas (4x4 grid of 256px)
SIGN_NAMES = [
    "bokal", "koshary", "restaurant", "workshop",
    "pharmacy", "cafe", "phones", "greengrocer",
    "plumbing", "tailor", "photo", "clothes",
    "street_a", "street_b", "no_parking", "billboard",
]
SIGNS = {n: ((i % 4) * 256, (i // 4) * 256, (i % 4) * 256 + 256, (i // 4) * 256 + 256)
         for i, n in enumerate(SIGN_NAMES)}

# ---------------------------------------------------------------- CHARS
HERO = {
    "face":        (0,    0,   512, 512),
    "hair":        (512,  0,   768, 256),
    "skin_plain":  (768,  0,  1024, 256),
    "shirt_body":  (0,   512,  512, 768),
    "shirt_sleeve":(512, 512,  768, 768),
    "jeans":       (768, 512, 1024, 768),
    "shoes":       (0,   768,  256, 896),
    "jacket":      (256, 768,  512, 896),
    "belt_bag":    (512, 768,  768, 896),
    "socks":       (768, 768, 1024, 896),
    "hands_detail":(0,   896,  256, 1024),
    "tee_graphic": (256, 896,  512, 1024),   # chest print
    "cap":         (512, 896,  768, 1024),
    "spare":       (768, 896, 1024, 1024),
}

PED = {
    "skin_a":   (0,   0,   256, 256),
    "skin_b":   (256, 0,   512, 256),
    "skin_c":   (512, 0,   768, 256),
    "face_a":   (768, 0,  1024, 256),
    "face_b":   (0,   256, 256, 512),
    "face_c":   (256, 256, 512, 512),
    "shirt_1":  (512, 256, 768, 512),
    "shirt_2":  (768, 256, 1024, 512),
    "shirt_3":  (0,   512, 256, 768),
    "galabeya": (256, 512, 512, 768),
    "trousers": (512, 512, 768, 768),
    "shoes":    (768, 512, 1024, 768),
    "hair":     (0,   768, 256, 896),
    "headscarf":(256, 768, 512, 896),
    "apron":    (512, 768, 768, 896),
    "jeans":    (768, 768, 1024, 896),
    "spare":    (0,   896, 1024, 1024),
}

# ---------------------------------------------------------------- ROAD textures (standalone)
# ---------------------------------------------------------------- UI icons: 16x16 grid of 64px on 1024
ICON_SIZE = 64
ICON_COLS = 16
ICON_NAMES = [
    "map", "phone", "mission", "gear", "save", "play", "car", "shirt",
    "wrench", "camera", "ball", "star", "money", "sound", "gauge", "back",
    "close", "check", "lock", "home", "book", "fuel", "key", "clock",
    "pin", "refresh", "trash", "heart", "medal", "pause", "shop", "info",
]
ICON_INDEX = {n: i for i, n in enumerate(ICON_NAMES)}
