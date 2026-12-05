#!/usr/bin/env python3
"""WANTED: CAIRO — texture atlas generator (Pillow).
Outputs runtime PNGs into Assets/Game/Resources/Textures/.
All coordinates follow tools/atlas_layout.py.
"""
import math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
import atlas_layout as AL
import textkit
from textkit import draw_shaped, text_width

random.seed(1107)  # M-Eleven

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "Assets", "Game", "Resources", "Textures")
FONT_BOLD = "/home/user/game-name/Assets/Game/Resources/Fonts/Cairo-Bold.ttf"
FONT_BLACK = "/home/user/game-name/Assets/Game/Resources/Fonts/Cairo-Black.ttf"
FONT_REG = "/home/user/game-name/Assets/Game/Resources/Fonts/Cairo-Regular.ttf"

def ensure(p):
    os.makedirs(p, exist_ok=True)

def ar(text):
    return text  # shaping handled by textkit (HarfBuzz)

def draw_ar_fit(img, rect, text, fill, font_path=None, max_size=48, min_size=12):
    """draw Arabic text centered inside rect, auto-shrinking to fit width"""
    font_path = font_path or FONT_BOLD
    x0, y0, x1, y1 = rect
    w = max(8, x1 - x0)
    size = max_size
    while size > min_size and text_width(font_path, size, text) > w - 14:
        size -= 2
    cx = (x0 + x1) / 2
    cy = (y0 + y1) / 2
    draw_shaped(img, (cx, cy), text, font_path, size, fill, align="center", valign="middle")
    return size

def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()

def vnoise(w, h, scale=8, octaves=4, seed=0):
    """cheap fractal value noise as a grayscale image"""
    rnd = random.Random(seed)
    img = Image.new("L", (w, h), 128)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        s = max(1, int(scale / (2 ** o)))
        small = Image.new("L", (max(2, w // s + 2), max(2, h // s + 2)))
        px = small.load()
        for y in range(small.height):
            for x in range(small.width):
                px[x, y] = rnd.randint(0, 255)
        up = small.resize((w, h), Image.BILINEAR)
        img = ImageChops.add(img, up, scale=256 / max(0.001, amp))
        tot += amp
        amp *= 0.55
    return img.point(lambda v: int(v / max(0.001, 1.0) ))

def grain(img, amount=10, seed=1):
    rnd = random.Random(seed)
    w, h = img.size
    n = Image.new("L", (w, h))
    n.putdata([rnd.randint(128 - amount, 128 + amount) for _ in range(w * h)])
    n = n.filter(ImageFilter.GaussianBlur(0.4))
    base = img.convert("RGB")
    return Image.blend(base, Image.merge("RGB", (n, n, n)), 0.12)

def vertical_grime(img, strength=0.25, seed=2):
    """dark streaks running down (dust wash under windows/sills)"""
    w, h = img.size
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    rnd = random.Random(seed)
    for _ in range(int(w / 6)):
        x = rnd.randint(0, w - 1)
        y0 = rnd.randint(0, int(h * 0.7))
        ln = rnd.randint(int(h * 0.1), int(h * 0.5))
        a = int(60 * strength * rnd.random())
        d.line([(x, y0), (x + rnd.randint(-2, 2), y0 + ln)], fill=(30, 24, 18, a), width=rnd.randint(2, 5))
    ov = ov.filter(ImageFilter.GaussianBlur(2))
    out = img.convert("RGBA")
    out.alpha_composite(ov)
    return out.convert("RGB")

def rect(d, r, fill, outline=None, width=1):
    d.rectangle([r[0], r[1], r[2] - 1, r[3] - 1], fill=fill, outline=outline, width=width)

# ------------------------------------------------------------------ windows
def draw_window(d, r, style, rnd):
    x0, y0, x1, y1 = r
    w, h = x1 - x0, y1 - y0
    frame = (240, 238, 230)
    frame_dark = (200, 196, 186)
    glass = [(70, 96, 116), (58, 82, 100), (86, 110, 128)][rnd.randint(0, 2)]
    if style == "arch":
        d.rectangle([x0, y0 + h // 3, x1, y1], fill=frame, outline=frame_dark, width=2)
        d.pieslice([x0, y0, x1, y0 + 2 * h // 3], 180, 360, fill=frame, outline=frame_dark, width=2)
        d.rectangle([x0 + 4, y0 + h // 3, x1 - 4, y1 - 4], fill=glass)
        d.pieslice([x0 + 4, y0 + 3, x1 - 4, y0 + 2 * h // 3 - 1], 180, 360, fill=glass)
        # mullion
        d.line([( (x0 + x1) // 2, y0 + 6), ((x0 + x1) // 2, y1 - 4)], fill=frame, width=3)
        d.line([(x0 + 4, y0 + h // 2), (x1 - 4, y0 + h // 2)], fill=frame, width=2)
    elif style == "french":
        # with small balcony rail
        d.rectangle([x0, y0, x1, y1], fill=frame, outline=frame_dark, width=2)
        d.rectangle([x0 + 4, y0 + 4, x1 - 4, y1 - 6], fill=glass)
        for i in range(1, 4):
            xx = x0 + 4 + (w - 8) * i // 4
            d.line([(xx, y0 + 4), (xx, y1 - 6)], fill=frame, width=2)
        ry1 = y1
        d.rectangle([x0 - 3, ry1, x1 + 3, ry1 + 10], fill=(70, 66, 60))
        for i in range(7):
            xx = x0 - 3 + (w + 6) * i // 6
            d.line([(xx, ry1), (xx, ry1 + 10)], fill=(40, 38, 34), width=2)
        d.rectangle([x0 - 3, ry1 + 8, x1 + 3, ry1 + 11], fill=(50, 47, 43))
    elif style == "shutter":
        col = rnd.choice([(96, 118, 96), (120, 100, 84), (84, 100, 120)])
        d.rectangle([x0, y0, x1, y1], fill=frame, outline=frame_dark, width=2)
        d.rectangle([x0 + 3, y0 + 3, x1 - 3, y1 - 3], fill=col)
        for yy in range(y0 + 5, y1 - 3, 4):
            d.line([(x0 + 4, yy), (x1 - 4, yy)], fill=tuple(max(0, c - 30) for c in col), width=1)
        d.line([((x0 + x1) // 2, y0 + 3), ((x0 + x1) // 2, y1 - 3)], fill=tuple(max(0, c - 45) for c in col), width=2)
    else:  # square / grid
        d.rectangle([x0, y0, x1, y1], fill=frame, outline=frame_dark, width=2)
        d.rectangle([x0 + 3, y0 + 3, x1 - 3, y1 - 3], fill=glass)
        d.line([((x0 + x1) // 2, y0 + 3), ((x0 + x1) // 2, y1 - 3)], fill=frame, width=2)
        d.line([(x0 + 3, y0 + h // 2), (x1 - 3, y0 + h // 2)], fill=frame, width=2)
        # reflection glint
        d.line([(x0 + 6, y1 - 8), (x0 + w // 3, y0 + 6)], fill=(150, 175, 190), width=3)
    # sill
    d.rectangle([x0 - 2, y1, x1 + 2, y1 + 4], fill=(214, 208, 196))

def draw_balcony_band(img, r, seed=0):
    d = ImageDraw.Draw(img) if not hasattr(img, "rectangle") else img
    x0, y0, x1, y1 = r
    d.rectangle([x0, y0, x1, y1], fill=(60, 56, 50))
    for i in range((x1 - x0) // 8 + 1):
        xx = x0 + i * 8
        d.line([(xx, y0 + 2), (xx, y1 - 2)], fill=(35, 33, 30), width=2)
    d.rectangle([x0, y0, x1, y0 + 3], fill=(80, 76, 70))
    d.rectangle([x0, y1 - 3, x1, y1], fill=(40, 38, 35))

# ------------------------------------------------------------------ facade walls
def make_wall_region(size, base, style_cfg, rnd, with_windows=True, win_style="square", rows=3, cols=4):
    img = Image.new("RGB", size, base)
    d = ImageDraw.Draw(img)
    w, h = size
    # subtle panel lines
    for i in range(1, 4):
        y = h * i // 4
        d.line([(0, y), (w, y)], fill=tuple(max(0, c - 14) for c in base), width=1)
    if with_windows:
        mx, my = int(w * 0.08), int(h * 0.10)
        gw = (w - 2 * mx) // cols
        gh = (h - 2 * my) // rows
        for r in range(rows):
            for c in range(cols):
                x0 = mx + c * gw + gw // 6
                y0 = my + r * gh + gh // 8
                x1 = x0 + gw - gw // 3
                y1 = y0 + gh - gh // 3
                if x1 < x0 + 12 or y1 < y0 + 16:
                    continue
                draw_window(d, (x0, y0, x1, y1), win_style, rnd)
    img = vertical_grime(img, strength=style_cfg.get("grime", 0.5), seed=rnd.randint(0, 9999))
    img = grain(img, amount=style_cfg.get("grain", 9), seed=rnd.randint(0, 9999))
    return img

DISTRICT_STYLES = {
    "downtown": dict(base=(198, 186, 164), grime=0.5, grain=9,  win="french", accent=(146, 122, 84)),
    "hussen":   dict(base=(214, 196, 160), grime=0.7, grain=11, win="arch",   accent=(160, 120, 70)),
    "shubra":   dict(base=(206, 190, 170), grime=0.85, grain=12, win="square", accent=(150, 130, 110)),
    "nile":     dict(base=(222, 214, 196), grime=0.35, grain=8, win="french", accent=(120, 140, 150)),
    "zamalek":  dict(base=(212, 202, 186), grime=0.3,  grain=8, win="square", accent=(110, 130, 110)),
}

def shop_sign_band(img, text, font_obj, fg, bg, seed=0):
    """paint a shop sign strip at top of a 256px shop region"""
    d = ImageDraw.Draw(img)
    w, h = img.size
    d.rectangle([0, 0, w, 34], fill=bg)
    draw_ar_fit(img, (4, 2, w - 4, 32), text, fg, font_path=FONT_BOLD, max_size=22, min_size=12)

def make_facade_atlas(district):
    st = DISTRICT_STYLES[district]
    rnd = random.Random(hash(district) & 0xffff)
    atlas = Image.new("RGB", (1024, 1024), st["base"])
    regions = AL.FACADE
    # plain walls
    for name in ("wall_plain", "wall_plain_2", "wall_cracked", "plaster_dirty", "paint_peel"):
        r = regions[name]
        size = (r[2] - r[0], r[3] - r[1])
        tone = tuple(min(255, max(0, c + rnd.randint(-16, 10))) for c in st["base"])
        img = Image.new("RGB", size, tone)
        img = vertical_grime(img, strength=0.6 if name in ("wall_cracked", "paint_peel") else 0.3, seed=rnd.randint(0, 999))
        img = grain(img, 11, seed=rnd.randint(0, 999))
        if name == "wall_cracked":
            d2 = ImageDraw.Draw(img)
            for _ in range(6):
                x, y = rnd.randint(0, size[0]), rnd.randint(0, size[1])
                pts = [(x, y)]
                for _ in range(7):
                    x += rnd.randint(-14, 14); y += rnd.randint(4, 18)
                    pts.append((x, y))
                d2.line(pts, fill=(120, 108, 92), width=1)
        if name == "paint_peel":
            d2 = ImageDraw.Draw(img)
            for _ in range(10):
                x, y = rnd.randint(0, size[0] - 20), rnd.randint(0, size[1] - 20)
                d2.ellipse([x, y, x + rnd.randint(8, 30), y + rnd.randint(6, 20)],
                           fill=(168, 154, 134))
        atlas.paste(img, (r[0], r[1]))
    # window walls
    win_map = {"wall_win_a": "square", "wall_win_b": "french", "wall_win_c": "arch", "wall_win_d": "shutter"}
    for name, ws in win_map.items():
        r = regions[name]
        size = (r[2] - r[0], r[3] - r[1])
        tone = tuple(min(255, max(0, c + rnd.randint(-10, 8))) for c in st["base"])
        rows, cols = (3, 4) if ws != "shutter" else (3, 5)
        img = make_wall_region(size, tone, st, rnd, win_style=ws, rows=rows, cols=cols)
        atlas.paste(img, (r[0], r[1]))
    # mashrabiya
    r = regions["wall_mashrabiya"]
    img = Image.new("RGB", (r[2] - r[0], r[3] - r[1]), (92, 66, 44))
    d2 = ImageDraw.Draw(img)
    for yy in range(0, img.size[1], 12):
        for xx in range(0, img.size[0], 12):
            d2.rectangle([xx + 2, yy + 2, xx + 9, yy + 9], outline=(60, 42, 28), width=2)
            d2.rectangle([xx + 4, yy + 4, xx + 7, yy + 7], fill=(40, 28, 18))
    atlas.paste(grain(img, 8, seed=5), (r[0], r[1]))
    # shopfronts
    shops = {
        "shop_shutters": ("بقالة", (178, 60, 48), (245, 240, 225), "shutters"),
        "shop_glass":    ("صيدلية النور", (24, 120, 90), (255, 255, 255), "glass"),
        "shop_open":     ("خضار وفواكه", (46, 100, 52), (255, 230, 120), "open"),
    }
    for name, (txt, bgc, fgc, kind) in shops.items():
        r = regions[name]
        size = (r[2] - r[0], r[3] - r[1])
        img = Image.new("RGB", size, tuple(max(0, c - 30) for c in st["base"]))
        img = grain(img, 10, seed=rnd.randint(0, 999))
        shop_sign_band(img, txt, font(FONT_BOLD, 20), fgc, bgc)
        d2 = ImageDraw.Draw(img)
        if kind == "shutters":
            for yy in range(44, size[1], 7):
                d2.line([(6, yy), (size[0] - 6, yy)], fill=(120, 116, 108), width=3)
                d2.line([(6, yy + 3), (size[0] - 6, yy + 3)], fill=(88, 84, 78), width=1)
            d2.rectangle([0, 40, size[0] - 1, size[1] - 1], outline=(70, 66, 60), width=3)
        elif kind == "glass":
            d2.rectangle([6, 44, size[0] - 6, size[1] - 6], fill=(66, 92, 104))
            d2.rectangle([6, 44, size[0] // 2 - 4, size[1] - 6], outline=(235, 235, 235), width=4)
            d2.rectangle([size[0] // 2 + 4, 44, size[0] - 6, size[1] - 6], outline=(235, 235, 235), width=4)
            d2.line([(14, size[1] - 40), (size[0] // 2 - 20, 60)], fill=(150, 175, 185), width=6)
            # green cross
            cx, cy = size[0] - 40, 80
            d2.rectangle([cx - 6, cy - 16, cx + 6, cy + 16], fill=(40, 220, 120))
            d2.rectangle([cx - 16, cy - 6, cx + 16, cy + 6], fill=(40, 220, 120))
        else:  # open market shop: shelves with produce
            d2.rectangle([4, 44, size[0] - 4, size[1] - 4], fill=(74, 56, 40))
            for row, yy in enumerate(range(56, size[1] - 20, 44)):
                d2.rectangle([8, yy + 26, size[0] - 8, yy + 32], fill=(96, 72, 50))
                for xx in range(14, size[0] - 16, 22):
                    col = rnd.choice([(200, 60, 40), (230, 160, 40), (90, 160, 60), (170, 90, 160), (240, 240, 210)])
                    d2.ellipse([xx, yy + 6, xx + 16, yy + 26], fill=col)
        atlas.paste(img, (r[0], r[1]))
    # doors
    r = regions["door_main"]
    img = Image.new("RGB", (r[2] - r[0], r[3] - r[1]), (52, 44, 36))
    d2 = ImageDraw.Draw(img)
    d2.rectangle([4, 4, img.size[0] - 5, img.size[1] - 5], fill=(70, 48, 34), outline=(30, 24, 18), width=4)
    d2.rectangle([10, 10, img.size[0] - 11, img.size[1] // 2 - 4], outline=(48, 32, 22), width=3)
    d2.rectangle([10, img.size[1] // 2 + 4, img.size[0] - 11, img.size[1] - 11], outline=(48, 32, 22), width=3)
    d2.ellipse([img.size[0] - 34, img.size[1] // 2 - 5, img.size[0] - 24, img.size[1] // 2 + 5], fill=(200, 170, 80))
    atlas.paste(img, (r[0], r[1]))
    r = regions["door_wood"]
    img = Image.new("RGB", (r[2] - r[0], r[3] - r[1]), (96, 66, 42))
    d2 = ImageDraw.Draw(img)
    for xx in range(0, img.size[0], 16):
        d2.line([(xx, 0), (xx, img.size[1])], fill=(70, 48, 30), width=2)
    d2.rectangle([2, 2, img.size[0] - 3, img.size[1] - 3], outline=(52, 36, 22), width=4)
    d2.ellipse([img.size[0] - 32, img.size[1] // 2 - 6, img.size[0] - 22, img.size[1] // 2 + 6], fill=(180, 150, 70))
    atlas.paste(grain(img, 8, seed=9), (r[0], r[1]))
    # trims
    r = regions["cornice"]
    img = Image.new("RGB", (r[2] - r[0], r[3] - r[1]), st["accent"])
    d2 = ImageDraw.Draw(img)
    d2.rectangle([0, 0, img.size[0], 8], fill=tuple(min(255, c + 20) for c in st["accent"]))
    d2.rectangle([0, img.size[1] - 8, img.size[0], img.size[1]], fill=tuple(max(0, c - 30) for c in st["accent"]))
    for xx in range(0, img.size[0], 32):
        d2.rectangle([xx + 4, 12, xx + 24, img.size[1] - 12], outline=tuple(max(0, c - 25) for c in st["accent"]), width=3)
    atlas.paste(img, (r[0], r[1]))
    r = regions["balcony_rail"]
    img = Image.new("RGB", (r[2] - r[0], r[3] - r[1]), (48, 46, 42))
    draw_balcony_band(img, (0, 0, img.size[0], img.size[1]))
    atlas.paste(img, (r[0], r[1]))
    r = regions["awning_stripe"]
    img = Image.new("RGB", (r[2] - r[0], r[3] - r[1]), (200, 200, 200))
    d2 = ImageDraw.Draw(img)
    cols = [(180, 60, 50), (235, 235, 230)]
    for i, xx in enumerate(range(0, img.size[0], 32)):
        d2.rectangle([xx, 0, xx + 31, img.size[1]], fill=cols[i % 2])
    atlas.paste(img, (r[0], r[1]))
    # misc fills
    fills = {
        "roof_top": (150, 142, 128), "step_stone": (176, 170, 158),
        "tile_floor": (186, 176, 158), "brick_exposed": (156, 96, 74),
        "concrete": (168, 164, 156), "marble_base": (210, 206, 198),
    }
    for name, col in fills.items():
        r = regions[name]
        size = (r[2] - r[0], r[3] - r[1])
        img = Image.new("RGB", size, col)
        d2 = ImageDraw.Draw(img)
        if name == "brick_exposed":
            for yy in range(0, size[1], 14):
                off = (yy // 14) % 2 * 16
                for xx in range(-16, size[0], 32):
                    d2.rectangle([xx + off + 1, yy + 1, xx + off + 30, yy + 12],
                                 fill=(col[0] + rnd.randint(-12, 12), col[1] + rnd.randint(-10, 8), col[2] + rnd.randint(-8, 8)),
                                 outline=(196, 188, 176))
        elif name == "tile_floor":
            for yy in range(0, size[1], 32):
                for xx in range(0, size[0], 32):
                    d2.rectangle([xx, yy, xx + 30, yy + 30], outline=(150, 142, 128), width=2)
        atlas.paste(grain(img, 8, seed=rnd.randint(0, 999)), (r[0], r[1]))
    return atlas

# ------------------------------------------------------------------ props atlas
def make_props_atlas():
    atlas = Image.new("RGB", (1024, 1024), (128, 128, 128))
    R = AL.PROPS
    rnd = random.Random(44)
    def paste(name, img):
        r = R[name]
        atlas.paste(img.resize((r[2] - r[0], r[3] - r[1])), (r[0], r[1]))
    # wood
    img = Image.new("RGB", (256, 256), (150, 116, 78)); d = ImageDraw.Draw(img)
    for yy in range(0, 256, 34):
        d.rectangle([0, yy, 255, yy + 30], fill=(150 + rnd.randint(-15, 15), 116 + rnd.randint(-12, 12), 78))
        d.line([(0, yy + 31), (255, yy + 31)], fill=(96, 72, 46), width=2)
        for _ in range(4):
            x = rnd.randint(0, 250); y = yy + rnd.randint(4, 26)
            d.ellipse([x, y, x + 14, y + 4], fill=(130, 98, 62))
    paste("wood_plank", grain(img, 8, 1))
    img = Image.new("RGB", (256, 256), (92, 66, 44)); d = ImageDraw.Draw(img)
    for yy in range(0, 256, 34):
        d.rectangle([0, yy, 255, yy + 30], fill=(92 + rnd.randint(-10, 10), 66, 44))
        d.line([(0, yy + 31), (255, yy + 31)], fill=(58, 40, 26), width=2)
    paste("wood_dark", grain(img, 7, 2))
    # metals
    for name, base, rust in (("metal_painted", (110, 116, 120), False), ("metal_rust", (130, 96, 70), True)):
        img = Image.new("RGB", (256, 256), base); d = ImageDraw.Draw(img)
        for _ in range(60):
            x, y = rnd.randint(0, 250), rnd.randint(0, 250)
            rr = rnd.randint(3, 18)
            col = (150, 92, 54) if rust else (90, 96, 100)
            d.ellipse([x, y, x + rr, y + rr], fill=col)
        paste(name, grain(img, 10, 3))
    # plastics
    paste("plastic_red", grain(Image.new("RGB", (256, 256), (186, 52, 44)), 6, 4))
    paste("plastic_blue", grain(Image.new("RGB", (256, 256), (52, 92, 166)), 6, 5))
    # fabric stripes
    img = Image.new("RGB", (256, 256), (240, 240, 235)); d = ImageDraw.Draw(img)
    for i, xx in enumerate(range(0, 256, 40)):
        d.rectangle([xx, 0, xx + 39, 255], fill=(190, 64, 54) if i % 2 == 0 else (240, 240, 235))
    paste("fabric_stripe", grain(img, 6, 6))
    paste("canvas_plain", grain(Image.new("RGB", (256, 256), (222, 214, 196)), 8, 7))
    # cardboard crate
    img = Image.new("RGB", (256, 256), (178, 140, 96)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 255, 255], outline=(140, 106, 70), width=6)
    d.line([(0, 0), (255, 255)], fill=(150, 116, 78), width=3)
    d.line([(255, 0), (0, 255)], fill=(150, 116, 78), width=3)
    paste("crate_cardboard", grain(img, 9, 8))
    paste("sack_burlap", grain(Image.new("RGB", (256, 256), (196, 176, 138)), 16, 9))
    # palm bark
    img = Image.new("RGB", (128, 256), (134, 108, 74)); d = ImageDraw.Draw(img)
    for yy in range(0, 256, 18):
        d.ellipse([-8, yy, 136, yy + 22], outline=(104, 82, 54), width=4)
    paste("palm_bark", grain(img, 10, 10))
    # palm leaf (frond shape on green)
    img = Image.new("RGB", (128, 128), (58, 110, 52)); d = ImageDraw.Draw(img)
    d.line([(8, 64), (120, 64)], fill=(140, 170, 90), width=4)
    for xx in range(10, 118, 8):
        ln = 44 - abs(xx - 64) // 2
        d.line([(xx, 64), (xx - 12, 64 - ln)], fill=(44, 96, 44), width=3)
        d.line([(xx, 64), (xx - 12, 64 + ln)], fill=(52, 108, 48), width=3)
    paste("palm_leaf", img)
    # foliage blobs
    img = Image.new("RGB", (256, 256), (70, 120, 58)); d = ImageDraw.Draw(img)
    for _ in range(80):
        x, y = rnd.randint(0, 250), rnd.randint(0, 250)
        d.ellipse([x, y, x + rnd.randint(8, 26), y + rnd.randint(8, 26)],
                  fill=(rnd.randint(48, 96), rnd.randint(96, 150), rnd.randint(40, 74)))
    paste("foliage", img)
    paste("trash_plastic", grain(Image.new("RGB", (256, 256), (70, 78, 70)), 9, 11))
    paste("tank_plastic", grain(Image.new("RGB", (256, 256), (66, 96, 150)), 7, 12))
    img = Image.new("RGB", (128, 128), (196, 200, 204)); d = ImageDraw.Draw(img)
    for rr in range(64, 0, -8):
        d.ellipse([64 - rr, 64 - rr, 64 + rr, 64 + rr], outline=(170, 174, 178), width=3)
    paste("dish_metal", img)
    img = Image.new("RGB", (128, 128), (208, 208, 202)); d = ImageDraw.Draw(img)
    for yy in range(6, 128, 10):
        d.line([(4, yy), (124, yy)], fill=(176, 176, 170), width=4)
    d.rectangle([0, 0, 127, 127], outline=(150, 150, 146), width=5)
    paste("ac_unit", grain(img, 6, 13))
    paste("lamp_metal", grain(Image.new("RGB", (128, 128), (52, 56, 58)), 6, 14))
    img = Image.new("RGB", (256, 256), (38, 38, 40)); d = ImageDraw.Draw(img)
    d.ellipse([4, 4, 252, 252], outline=(60, 60, 62), width=10)
    paste("rubber_tyre", img)
    img = Image.new("RGB", (256, 256), (96, 138, 66)); d = ImageDraw.Draw(img)
    for _ in range(400):
        x, y = rnd.randint(0, 255), rnd.randint(0, 255)
        d.point((x, y), fill=(rnd.randint(70, 130), rnd.randint(120, 170), rnd.randint(50, 90)))
    paste("grass", img)
    paste("soil", grain(Image.new("RGB", (256, 256), (140, 116, 88)), 16, 15))
    paste("paint_white", grain(Image.new("RGB", (256, 256), (232, 230, 224)), 5, 16))
    img = Image.new("RGB", (256, 256), (150, 170, 176)); d = ImageDraw.Draw(img)
    d.line([(10, 30), (240, 90)], fill=(190, 205, 210), width=8)
    d.line([(20, 200), (230, 160)], fill=(180, 196, 202), width=6)
    paste("glass_dirty", img)
    return atlas

# ------------------------------------------------------------------ vehicle atlas
def make_vehicle_atlas():
    atlas = Image.new("RGB", (1024, 1024), (230, 230, 230))
    R = AL.VEHICLE
    rnd = random.Random(77)
    def put(name, img):
        r = R[name]
        atlas.paste(img.resize((r[2] - r[0], r[3] - r[1])), (r[0], r[1]))
    put("body_white", grain(Image.new("RGB", (256, 256), (238, 238, 236)), 4, 1))
    # grill + headlights
    img = Image.new("RGB", (256, 256), (238, 238, 236)); d = ImageDraw.Draw(img)
    d.rectangle([20, 90, 236, 166], fill=(48, 48, 50))
    for xx in range(28, 236, 16):
        d.line([(xx, 96), (xx, 160)], fill=(120, 120, 124), width=6)
    d.ellipse([4, 96, 44, 148], fill=(250, 246, 220), outline=(160, 160, 150), width=3)
    d.ellipse([212, 96, 252, 148], fill=(250, 246, 220), outline=(160, 160, 150), width=3)
    put("body_detail", img)
    put("glass_dark", grain(Image.new("RGB", (256, 256), (58, 72, 84)), 5, 2))
    put("chrome", grain(Image.new("RGB", (256, 256), (200, 204, 208)), 6, 3))
    put("tire", Image.new("RGB", (256, 256), (36, 36, 38)))
    img = Image.new("RGB", (256, 256), (170, 172, 176)); d = ImageDraw.Draw(img)
    d.ellipse([16, 16, 240, 240], outline=(120, 122, 126), width=8)
    for a in range(0, 360, 45):
        x = 128 + 90 * math.cos(math.radians(a)); y = 128 + 90 * math.sin(math.radians(a))
        d.line([(128, 128), (x, y)], fill=(140, 142, 146), width=10)
    put("hubcap", img)
    # taxi roof sign
    img = Image.new("RGB", (256, 128), (244, 244, 240)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 255, 127], fill=(248, 244, 232), outline=(40, 40, 40), width=4)
    draw_ar_fit(img, (8, 8, 248, 120), "تاكسي", (20, 20, 20), font_path=FONT_BLACK, max_size=64, min_size=30)
    put("taxi_sign", img)
    # checker strip
    img = Image.new("RGB", (256, 128), (30, 30, 30)); d = ImageDraw.Draw(img)
    for yy in range(0, 128, 32):
        for xx in range(0, 256, 32):
            if ((xx // 32) + (yy // 32)) % 2 == 0:
                d.rectangle([xx, yy, xx + 31, yy + 31], fill=(240, 200, 40))
    put("taxi_checker", img)
    # plate
    img = Image.new("RGB", (256, 128), (244, 244, 240)); d = ImageDraw.Draw(img)
    d.rectangle([4, 4, 251, 123], outline=(30, 60, 140), width=6)
    draw_ar_fit(img, (10, 14, 246, 118), "ط ن ب ٤٧٢", (20, 30, 60), font_path=FONT_BOLD, max_size=54, min_size=24)
    put("plate", img)
    img = Image.new("RGB", (256, 128), (180, 30, 30)); d = ImageDraw.Draw(img)
    d.rectangle([6, 20, 250, 108], fill=(220, 40, 40), outline=(140, 20, 20), width=4)
    d.rectangle([30, 40, 110, 88], fill=(250, 160, 140))
    d.rectangle([146, 40, 226, 88], fill=(250, 160, 140))
    put("taillight", img)
    # microbus stripe
    img = Image.new("RGB", (512, 128), (238, 238, 236)); d = ImageDraw.Draw(img)
    d.rectangle([0, 44, 511, 84], fill=(40, 90, 170))
    d.rectangle([0, 88, 511, 104], fill=(220, 170, 40))
    draw_ar_fit(img, (10, 2, 502, 42), "ميكروباص", (40, 40, 40), font_path=FONT_BOLD, max_size=40, min_size=18)
    put("microbus_stripe", img)
    img = Image.new("RGB", (512, 128), (58, 72, 84)); d = ImageDraw.Draw(img)
    for xx in range(0, 512, 86):
        d.rectangle([xx + 4, 6, xx + 78, 122], fill=(74, 92, 106), outline=(30, 36, 42), width=4)
        d.line([(xx + 10, 20), (xx + 40, 110)], fill=(120, 140, 152), width=5)
    put("microbus_windows", img)
    img = Image.new("RGB", (512, 128), (150, 150, 152)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 511, 127], fill=(160, 162, 164))
    for xx in range(0, 512, 64):
        d.line([(xx, 0), (xx, 127)], fill=(130, 132, 134), width=3)
    put("pickup_bed", img)
    put("van_panel", grain(Image.new("RGB", (512, 128), (232, 232, 228)), 5, 4))
    img = Image.new("RGB", (512, 128), (60, 60, 64)); d = ImageDraw.Draw(img)
    for xx in range(0, 512, 128):
        d.rounded_rectangle([xx + 8, 14, xx + 116, 112], radius=14, fill=(180, 120, 90), outline=(40, 40, 44), width=4)
    put("interior_seats", img)
    img = Image.new("RGB", (512, 128), (44, 44, 48)); d = ImageDraw.Draw(img)
    d.rectangle([0, 40, 511, 127], fill=(52, 52, 56))
    d.ellipse([200, 46, 312, 122], outline=(30, 30, 32), width=10)
    put("dashboard", img)
    img = Image.new("RGB", (512, 128), (196, 176, 140)); d = ImageDraw.Draw(img)
    for _ in range(300):
        x, y = rnd.randint(0, 511), rnd.randint(0, 127)
        d.ellipse([x, y, x + rnd.randint(3, 14), y + rnd.randint(2, 8)], fill=(166, 146, 112))
    put("dirt_splash", img)
    img = Image.new("RGB", (256, 128), (250, 248, 230)); d = ImageDraw.Draw(img)
    d.ellipse([4, 4, 252, 124], fill=(252, 250, 236), outline=(200, 200, 190), width=4)
    d.ellipse([30, 20, 150, 100], fill=(255, 255, 250))
    put("headlight", img)
    put("mirror_black", grain(Image.new("RGB", (256, 128), (46, 46, 48)), 5, 5))
    return atlas

# ------------------------------------------------------------------ signs atlas
def make_signs_atlas():
    atlas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    R = AL.SIGNS
    f_big = font(FONT_BLACK, 44)
    f_mid = font(FONT_BOLD, 34)
    entries = {
        "bokal":      ("بقالة أبو الحسن", (36, 96, 60), (255, 240, 200), "grocery"),
        "koshary":    ("كشري الست أمينة", (170, 50, 40), (255, 230, 120), "food"),
        "restaurant": ("مطعم الشرق", (40, 60, 130), (250, 240, 220), "food"),
        "workshop":   ("ورشة سيد الميكانيكي", (60, 60, 64), (255, 210, 60), "garage"),
        "pharmacy":   ("صيدلية النور", (20, 120, 90), (255, 255, 255), "cross"),
        "cafe":       ("مقهى الفردوس", (110, 70, 40), (255, 235, 190), "cup"),
        "phones":     ("موبايلات المعز", (30, 30, 90), (120, 255, 200), "tech"),
        "greengrocer":("خضار وفواكه", (50, 120, 50), (255, 235, 90), "veg"),
        "plumbing":   ("مؤسسة الإنشاءات والسباكة", (90, 90, 40), (240, 240, 220), "tool"),
        "tailor":     ("خياط الأمل", (120, 50, 100), (255, 240, 220), "needle"),
        "photo":      ("استوديو النور للتصوير", (40, 40, 46), (255, 220, 90), "cam"),
        "clothes":    ("ملابس الجملة", (180, 120, 30), (40, 30, 20), "shirt"),
        "street_a":   ("شارع الترعة", (20, 70, 130), (255, 255, 255), "street"),
        "street_b":   ("شارع الشيخ ريحان", (20, 70, 130), (255, 255, 255), "street"),
        "no_parking": ("ممنوع الوقوف", (180, 40, 40), (255, 255, 255), "noparking"),
        "billboard":  ("اشترى دلوقتى — عرض الصيف", (240, 240, 235), (190, 40, 40), "ad"),
    }
    for name, (text, bg, fg, kind) in entries.items():
        r = R[name]
        w, h = r[2] - r[0], r[3] - r[1]
        cell = Image.new("RGBA", (w, h), bg + (255,))
        d = ImageDraw.Draw(cell)
        # frame
        d.rectangle([0, 0, w - 1, h - 1], outline=(250, 250, 250, 255), width=6)
        d.rectangle([8, 8, w - 9, h - 9], outline=(0, 0, 0, 60), width=2)
        # shaped Arabic text, auto-fit (HarfBuzz via textkit)
        fp = FONT_BLACK if len(text) < 16 else FONT_BOLD
        draw_ar_fit(cell, (14, 24, w - 14, h - 40), text, fg + (255,),
                    font_path=fp, max_size=44, min_size=18)
        # small icon row by kind
        if kind == "cross":
            cx, cy = w // 2, h - 34
            d.rectangle([cx - 5, cy - 14, cx + 5, cy + 14], fill=(40, 220, 120, 255))
            d.rectangle([cx - 14, cy - 5, cx + 14, cy + 5], fill=(40, 220, 120, 255))
        elif kind == "noparking":
            cx, cy = w // 2, h - 36
            d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], outline=(255, 255, 255, 255), width=6)
            d.line([(cx - 14, cy - 14), (cx + 14, cy + 14)], fill=(255, 255, 255, 255), width=6)
        atlas.paste(cell, (r[0], r[1]), cell)
    # neutral backing so atlas is fully opaque in unused cells
    bg = Image.new("RGBA", (1024, 1024), (60, 60, 60, 255))
    bg.alpha_composite(atlas)
    return bg

# ------------------------------------------------------------------ hero texture
def make_hero_texture():
    """Face + clothes regions for the hero (Ziad). Painted style, 1024x1024."""
    img = Image.new("RGB", (1024, 1024), (60, 60, 64))
    d = ImageDraw.Draw(img)
    R = AL.HERO
    rnd = random.Random(2026)
    skin = (206, 162, 120)
    skin_dark = (176, 130, 92)
    # ---- FACE (512x512): front + profile unwrapped as flat zone
    fx0, fy0, fx1, fy1 = R["face"]
    d.rectangle([fx0, fy0, fx1, fy1], fill=skin)
    cx = (fx0 + fx1) // 2
    cy = fy0 + 250
    # jaw shading
    for i in range(60):
        a = i / 60
        y = cy + 60 + i * 2
        d.line([(fx0 + 60 + i, y), (fx1 - 60 - i, y)], fill=tuple(int(skin[k] + (skin_dark[k] - skin[k]) * a) for k in range(3)), width=2)
    # forehead light
    for r in range(70, 0, -1):
        t = r / 70
        col = tuple(min(255, int(skin[k] + (240 - skin[k]) * 0.35 * (1 - t))) for k in range(3))
        d.ellipse([cx - r * 2, cy - 150 - r, cx + r * 2, cy - 150 + r], fill=col)
    # cheekbones
    d.ellipse([cx - 150, cy - 30, cx - 60, cy + 60], fill=tuple(min(255, c + 14) for c in skin))
    d.ellipse([cx + 60, cy - 30, cx + 150, cy + 60], fill=tuple(min(255, c + 14) for c in skin))
    # nose
    d.polygon([(cx, cy - 40), (cx - 26, cy + 60), (cx + 26, cy + 60)], fill=tuple(min(255, c + 10) for c in skin))
    d.ellipse([cx - 30, cy + 40, cx + 30, cy + 78], fill=tuple(min(255, c + 6) for c in skin))
    d.ellipse([cx - 22, cy + 62, cx - 8, cy + 74], fill=skin_dark)
    d.ellipse([cx + 8, cy + 62, cx + 22, cy + 74], fill=skin_dark)
    d.line([(cx - 4, cy - 30), (cx - 14, cy + 44)], fill=tuple(max(0, c - 22) for c in skin), width=4)
    d.line([(cx + 4, cy - 30), (cx + 14, cy + 44)], fill=tuple(max(0, c - 18) for c in skin), width=3)
    # eyes
    for sgn in (-1, 1):
        ex = cx + sgn * 74
        ey = cy - 40
        d.ellipse([ex - 46, ey - 24, ex + 46, ey + 24], fill=(244, 242, 238))  # sclera
        d.ellipse([ex - 17, ey - 17, ex + 17, ey + 17], fill=(86, 58, 36))     # iris brown
        d.ellipse([ex - 8, ey - 8, ex + 8, ey + 8], fill=(24, 18, 14))         # pupil
        d.ellipse([ex - 13, ey - 14, ex - 5, ey - 6], fill=(240, 240, 240))    # glint
        # lids
        d.arc([ex - 48, ey - 30, ex + 48, ey + 30], 190, 350, fill=(120, 84, 58), width=7)
        d.arc([ex - 48, ey - 26, ex + 48, ey + 34], 20, 160, fill=skin_dark, width=5)
        # brow (strong, slightly angled — determined look)
        by = ey - 44
        if sgn < 0:
            d.line([(ex - 44, by + 8), (ex + 40, by - 4)], fill=(52, 36, 26), width=12)
        else:
            d.line([(ex - 40, by - 4), (ex + 44, by + 8)], fill=(52, 36, 26), width=12)
    # mouth (slight confident smirk)
    my = cy + 130
    d.arc([cx - 66, my - 34, cx + 66, my + 30], 15, 165, fill=(120, 66, 58), width=9)
    d.arc([cx - 60, my - 30, cx + 60, my + 26], 20, 160, fill=(158, 96, 84), width=5)
    # slight beard shadow (short stubble)
    for _ in range(2600):
        x = rnd.randint(cx - 120, cx + 120)
        y = rnd.randint(my - 10, cy + 230)
        # keep within oval
        if ((x - cx) / 130.0) ** 2 + ((y - (cy + 120)) / 130.0) ** 2 < 1:
            if y > my - 30 and not (abs(x - cx) < 70 and my - 40 < y < my + 30):
                d.point((x, y), fill=(84, 62, 46))
    # ears
    d.ellipse([fx0 + 6, cy - 60, fx0 + 44, cy + 40], fill=tuple(max(0, c - 8) for c in skin))
    d.ellipse([fx1 - 44, cy - 60, fx1 - 6, cy + 40], fill=tuple(max(0, c - 8) for c in skin))
    # neck shade at bottom
    d.rectangle([fx0, fy1 - 60, fx1, fy1], fill=skin_dark)
    # ---- HAIR region: short textured crop, dark brown-black
    hx0, hy0, hx1, hy1 = R["hair"]
    d.rectangle([hx0, hy0, hx1, hy1], fill=(38, 28, 22))
    for _ in range(6000):
        x = rnd.randint(hx0, hx1 - 1); y = rnd.randint(hy0, hy1 - 1)
        c = rnd.choice([(28, 20, 16), (48, 36, 28), (60, 46, 34), (24, 18, 14)])
        d.point((x, y), fill=c)
    # fade sides hint
    for i in range(40):
        d.line([(hx0, hy0 + i), (hx1, hy0 + i)], fill=(34 + i // 4, 25 + i // 5, 20 + i // 6))
    # ---- skin plain (hands/arms)
    sx0, sy0, sx1, sy1 = R["skin_plain"]
    d.rectangle([sx0, sy0, sx1, sy1], fill=skin)
    for _ in range(3000):
        x = rnd.randint(sx0, sx1 - 1); y = rnd.randint(sy0, sy1 - 1)
        d.point((x, y), fill=tuple(max(0, min(255, c + rnd.randint(-10, 10))) for c in skin))
    # ---- SHIRT: street-style tee (deep red) with folds
    bx0, by0, bx1, by1 = R["shirt_body"]
    d.rectangle([bx0, by0, bx1, by1], fill=(168, 44, 40))
    for _ in range(200):
        x = rnd.randint(bx0, bx1 - 1); y0 = rnd.randint(by0, by1 - 60)
        ln = rnd.randint(20, 70)
        col = (148, 36, 34) if rnd.random() < 0.6 else (186, 60, 54)
        d.line([(x, y0), (x + rnd.randint(-8, 8), y0 + ln)], fill=col, width=rnd.randint(2, 5))
    # collar
    d.rectangle([bx0, by0, bx1, by0 + 34], fill=(140, 34, 32))
    d.ellipse([bx0 + 180, by0 + 10, bx0 + 330, by0 + 60], fill=skin)
    # sleeves band
    sx0, sy0, sx1, sy1 = R["shirt_sleeve"]
    d.rectangle([sx0, sy0, sx1, sy1], fill=(168, 44, 40))
    for _ in range(80):
        x = rnd.randint(sx0, sx1 - 1); y0 = rnd.randint(sy0, sy1 - 30)
        d.line([(x, y0), (x + rnd.randint(-6, 6), y0 + rnd.randint(10, 40))],
               fill=(148, 36, 34), width=rnd.randint(2, 4))
    # ---- JEANS
    jx0, jy0, jx1, jy1 = R["jeans"]
    d.rectangle([jx0, jy0, jx1, jy1], fill=(66, 86, 120))
    for _ in range(140):
        x = rnd.randint(jx0, jx1 - 1); y0 = rnd.randint(jy0, jy1 - 40)
        d.line([(x, y0), (x + rnd.randint(-4, 4), y0 + rnd.randint(15, 55))],
               fill=(58, 76, 108), width=rnd.randint(2, 4))
    d.line([(jx0 + 40, jy0), (jx0 + 40, jy1)], fill=(84, 104, 138), width=3)
    d.line([(jx1 - 40, jy0), (jx1 - 40, jy1)], fill=(84, 104, 138), width=3)
    # ---- SHOES (white sneakers w/ red accent)
    sx0, sy0, sx1, sy1 = R["shoes"]
    d.rectangle([sx0, sy0, sx1, sy1], fill=(238, 238, 234))
    d.rectangle([sx0, sy1 - 26, sx1, sy1], fill=(200, 200, 196))
    d.line([(sx0, sy0 + 40), (sx1, sy0 + 40)], fill=(168, 44, 40), width=8)
    for i in range(5):
        y = sy0 + 56 + i * 14
        d.line([(sx0 + 30, y), (sx0 + 90, y - 6)], fill=(180, 180, 176), width=4)
    # ---- JACKET (open navy over-shirt for wardrobe option)
    kx0, ky0, kx1, ky1 = R["jacket"]
    d.rectangle([kx0, ky0, kx1, ky1], fill=(38, 52, 78))
    d.rectangle([kx0, ky0, kx1, ky0 + 30], fill=(30, 42, 64))
    d.rectangle([kx0 + 100, ky0, kx0 + 130, ky1], fill=(30, 42, 64))
    d.rectangle([kx1 - 130, ky0, kx1 - 100, ky1], fill=(30, 42, 64))
    for _ in range(60):
        x = rnd.randint(kx0, kx1 - 1); y0 = rnd.randint(ky0, ky1 - 40)
        d.line([(x, y0), (x + rnd.randint(-6, 6), y0 + rnd.randint(10, 40))],
               fill=(44, 60, 88), width=rnd.randint(2, 4))
    # ---- belt bag (chest bag — trendy Egyptian street)
    gx0, gy0, gx1, gy1 = R["belt_bag"]
    d.rectangle([gx0, gy0, gx1, gy1], fill=(30, 30, 34))
    d.rectangle([gx0 + 8, gy0 + 8, gx1 - 8, gy1 - 20], fill=(44, 44, 50))
    d.rectangle([gx0 + 8, gy0 + 30, gx1 - 8, gy0 + 44], fill=(24, 24, 28))
    d.rectangle([gx0 + 100, gy0 + 26, gx0 + 140, gy0 + 48], fill=(200, 170, 60))
    # socks
    d.rectangle(R["socks"], fill=(235, 235, 232))
    # hands detail
    d.rectangle(R["hands_detail"], fill=skin)
    # tee graphic: small Egyptian-flavored print (sun + wave lines)
    gx0, gy0, gx1, gy1 = R["tee_graphic"]
    d.rectangle([gx0, gy0, gx1, gy1], fill=(168, 44, 40))
    ccx, ccy = (gx0 + gx1) // 2, (gy0 + gy1) // 2
    d.ellipse([ccx - 46, ccy - 46, ccx + 46, ccy + 46], fill=(240, 200, 90))
    for a in range(0, 360, 30):
        x0 = ccx + 56 * math.cos(math.radians(a)); y0 = ccy + 56 * math.sin(math.radians(a))
        x1 = ccx + 74 * math.cos(math.radians(a)); y1 = ccy + 74 * math.sin(math.radians(a))
        d.line([(x0, y0), (x1, y1)], fill=(240, 200, 90), width=6)
    d.line([(gx0 + 30, gy1 - 40), (gx1 - 30, gy1 - 40)], fill=(240, 200, 90), width=5)
    d.line([(gx0 + 40, gy1 - 26), (gx1 - 40, gy1 - 26)], fill=(240, 200, 90), width=5)
    # cap (wardrobe)
    d.rectangle(R["cap"], fill=(30, 30, 34))
    d.rectangle([R["cap"][0], R["cap"][1], R["cap"][2], R["cap"][1] + 20], fill=(168, 44, 40))
    return img

# ------------------------------------------------------------------ pedestrian texture
def make_ped_texture():
    img = Image.new("RGB", (1024, 1024), (70, 70, 74))
    d = ImageDraw.Draw(img)
    R = AL.PED
    rnd = random.Random(99)
    skins = [(198, 154, 114), (176, 132, 96), (150, 110, 80)]
    faces = [(206, 162, 120), (186, 142, 104), (160, 120, 88)]
    for i, name in enumerate(("skin_a", "skin_b", "skin_c")):
        d.rectangle(R[name], fill=skins[i])
        for _ in range(2000):
            x = rnd.randint(R[name][0], R[name][2] - 1); y = rnd.randint(R[name][1], R[name][3] - 1)
            d.point((x, y), fill=tuple(max(0, min(255, c + rnd.randint(-8, 8))) for c in skins[i]))
    for i, name in enumerate(("face_a", "face_b", "face_c")):
        x0, y0, x1, y1 = R[name]
        d.rectangle([x0, y0, x1, y1], fill=faces[i])
        cx, cy = (x0 + x1) // 2, y0 + (y1 - y0) // 2 + 10
        for sgn in (-1, 1):
            ex = cx + sgn * 40
            d.ellipse([ex - 20, ey_ := cy - 16, ex + 20, cy + 12], fill=(244, 242, 238))
            d.ellipse([ex - 9, ey_ + 1, ex + 9, cy + 9], fill=(50, 36, 26))
            d.ellipse([ex - 4, ey_ + 4, ex + 4, cy + 6], fill=(20, 16, 12))
            d.line([(ex - 22, cy - 30 + (4 if sgn < 0 else 0)), (ex + 20, cy - 34 + (0 if sgn < 0 else 4))],
                   fill=(46, 34, 24), width=7)
        d.arc([cx - 34, cy + 34, cx + 34, cy + 84], 10, 170, fill=(120, 70, 62), width=6)
        # simple hair block top
        d.rectangle([x0 + 30, y0 + 8, x1 - 30, y0 + 54], fill=(36, 28, 22))
    shirts = [(210, 210, 205), (60, 90, 150), (140, 60, 60)]
    for i, name in enumerate(("shirt_1", "shirt_2", "shirt_3")):
        x0, y0, x1, y1 = R[name]
        d.rectangle([x0, y0, x1, y1], fill=shirts[i])
        for _ in range(120):
            x = rnd.randint(x0, x1 - 1); yy = rnd.randint(y0, y1 - 40)
            d.line([(x, yy), (x + rnd.randint(-6, 6), yy + rnd.randint(10, 40))],
                   fill=tuple(max(0, c - 24) for c in shirts[i]), width=rnd.randint(2, 4))
        d.rectangle([x0, y0, x1, y0 + 24], fill=tuple(max(0, c - 30) for c in shirts[i]))
    # galabeya (traditional)
    x0, y0, x1, y1 = R["galabeya"]
    d.rectangle([x0, y0, x1, y1], fill=(226, 222, 210))
    for _ in range(60):
        x = rnd.randint(x0, x1 - 1); yy = rnd.randint(y0, y1 - 40)
        d.line([(x, yy), (x, yy + rnd.randint(20, 60))], fill=(204, 200, 190), width=3)
    d.rectangle([x0 + 60, y0, x0 + 90, y1], fill=(200, 196, 186))
    d.rectangle(R["trousers"], fill=(56, 60, 70))
    d.rectangle(R["jeans"], fill=(66, 86, 120))
    d.rectangle(R["shoes"], fill=(50, 46, 44))
    d.rectangle(R["hair"], fill=(36, 28, 22))
    x0, y0, x1, y1 = R["headscarf"]
    d.rectangle([x0, y0, x1, y1], fill=(150, 60, 90))
    for _ in range(40):
        x = rnd.randint(x0, x1 - 1); yy = rnd.randint(y0, y1 - 30)
        d.line([(x, yy), (x, yy + rnd.randint(15, 45))], fill=(132, 52, 80), width=3)
    x0, y0, x1, y1 = R["apron"]
    d.rectangle([x0, y0, x1, y1], fill=(60, 74, 60))
    d.rectangle([x0 + 40, y0 + 40, x1 - 40, y0 + 90], fill=(48, 60, 48))
    # spare strip: mixed small patches
    d.rectangle(R["spare"], fill=(90, 90, 94))
    return img

# ------------------------------------------------------------------ roads
def make_road_textures():
    out = {}
    # asphalt with lane markings (tileable horizontally)
    W, H = 512, 512
    img = Image.new("RGB", (W, H), (66, 66, 68))
    d = ImageDraw.Draw(img)
    rnd = random.Random(1234)
    for _ in range(24000):
        x, y = rnd.randint(0, W - 1), rnd.randint(0, H - 1)
        v = rnd.randint(52, 84)
        d.point((x, y), fill=(v, v, v + 2))
    # patches / repairs
    for _ in range(6):
        x, y = rnd.randint(0, W - 80), rnd.randint(0, H - 80)
        d.rectangle([x, y, x + rnd.randint(50, 130), y + rnd.randint(30, 90)],
                    fill=(58 + rnd.randint(-4, 4),) * 3)
    # center dashed line (yellow) along V axis? draw horizontal dashes (road runs along U)
    for x in range(0, W, 96):
        d.rectangle([x, H // 2 - 5, x + 56, H // 2 + 5], fill=(226, 196, 70))
    # side solid lines
    d.rectangle([0, 24, W, 32], fill=(230, 230, 226))
    d.rectangle([0, H - 32, W, H - 24], fill=(230, 230, 226))
    # wear over lines
    for _ in range(3000):
        x, y = rnd.randint(0, W - 1), rnd.randint(0, H - 1)
        if abs(y - H // 2) < 12 or y < 36 or y > H - 36:
            if rnd.random() < 0.4:
                d.point((x, y), fill=(70, 70, 72))
    out["road_asphalt"] = img
    # sidewalk tiles
    img = Image.new("RGB", (512, 512), (168, 164, 156))
    d = ImageDraw.Draw(img)
    for yy in range(0, 512, 64):
        for xx in range(0, 512, 64):
            tone = 160 + rnd.randint(-10, 12)
            d.rectangle([xx + 2, yy + 2, xx + 61, yy + 61], fill=(tone, tone - 4, tone - 12))
    for _ in range(6000):
        x, y = rnd.randint(0, 511), rnd.randint(0, 511)
        v = rnd.randint(140, 190)
        d.point((x, y), fill=(v, v - 4, v - 10))
    # curb edge (top row darker band drawn separately in mesh? keep tiles)
    out["road_sidewalk"] = img
    # crosswalk
    img = Image.new("RGB", (512, 512), (64, 64, 66))
    d = ImageDraw.Draw(img)
    for _ in range(8000):
        x, y = rnd.randint(0, 511), rnd.randint(0, 511)
        v = rnd.randint(52, 80)
        d.point((x, y), fill=(v, v, v))
    for i in range(6):
        x = 20 + i * 82
        d.rectangle([x, 10, x + 52, 502], fill=(232, 232, 228))
        for _ in range(400):
            xx = rnd.randint(x, x + 52); yy = rnd.randint(10, 502)
            if rnd.random() < 0.35:
                d.point((xx, yy), fill=(120, 120, 118))
    out["road_crosswalk"] = img
    # dirt / desert ground beyond city
    img = Image.new("RGB", (512, 512), (188, 166, 128))
    d = ImageDraw.Draw(img)
    for _ in range(30000):
        x, y = rnd.randint(0, 511), rnd.randint(0, 511)
        v = rnd.randint(-16, 16)
        d.point((x, y), fill=(188 + v, 166 + v, 128 + v // 2))
    out["ground_sand"] = img
    # grass patch (Nile bank / Zamalek)
    img = Image.new("RGB", (512, 512), (96, 132, 70))
    d = ImageDraw.Draw(img)
    for _ in range(30000):
        x, y = rnd.randint(0, 511), rnd.randint(0, 511)
        d.point((x, y), fill=(rnd.randint(74, 120), rnd.randint(112, 158), rnd.randint(52, 86)))
    out["ground_grass"] = img
    return out

# ------------------------------------------------------------------ UI icons
def make_icons():
    """1024 atlas, 16 cols x 16 rows of 64px cells (32 used)."""
    atlas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    col_main = (240, 214, 150, 255)   # papyrus gold
    col_fill = (36, 44, 52, 255)
    col_accent = (214, 160, 74, 255)
    def cell(name, fn):
        i = AL.ICON_INDEX[name]
        cx, cy = (i % 16) * 64, (i // 16) * 64
        c = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        fn(d)
        atlas.paste(c, (cx, cy), c)
    def pin(d):
        d.ellipse([16, 8, 48, 40], fill=col_accent)
        d.polygon([(24, 32), (40, 32), (32, 56)], fill=col_accent)
        d.ellipse([24, 16, 40, 32], fill=(36, 44, 52, 255))
    cell("map", lambda d: (d.rectangle([8, 12, 56, 52], outline=col_main, width=4),
                           d.line([(8, 28), (56, 28)], fill=col_main, width=2),
                           d.line([(24, 12), (24, 52)], fill=col_main, width=2),
                           d.line([(42, 12), (42, 52)], fill=col_main, width=2),
                           d.ellipse([34, 30, 46, 42], fill=col_accent)))
    cell("phone", lambda d: (d.rounded_rectangle([18, 6, 46, 58], radius=6, outline=col_main, width=4),
                             d.line([(26, 12), (38, 12)], fill=col_main, width=3),
                             d.ellipse([29, 48, 35, 54], fill=col_main)))
    cell("mission", lambda d: (d.rectangle([12, 10, 52, 56], outline=col_main, width=4),
                               d.line([(20, 24), (44, 24)], fill=col_main, width=3),
                               d.line([(20, 34), (44, 34)], fill=col_main, width=3),
                               d.line([(20, 44), (36, 44)], fill=col_main, width=3),
                               d.ellipse([40, 40, 50, 50], fill=col_accent)))
    cell("gear", lambda d: [d.ellipse([18 + 8 * math.cos(math.radians(a)), 18 + 8 * math.sin(math.radians(a)),
                                       46 + 8 * math.cos(math.radians(a)), 46 + 8 * math.sin(math.radians(a))],
                                      fill=col_main) for a in range(0, 360, 45)] or None)
    cell("save", lambda d: (d.rectangle([12, 12, 52, 52], outline=col_main, width=4),
                            d.rectangle([22, 10, 42, 24], fill=col_main),
                            d.rectangle([20, 34, 44, 50], outline=col_main, width=3)))
    cell("play", lambda d: d.polygon([(22, 14), (50, 32), (22, 50)], fill=col_main))
    cell("car", lambda d: (d.rounded_rectangle([8, 26, 56, 46], radius=6, fill=col_main),
                           d.polygon([(18, 26), (26, 14), (42, 14), (48, 26)], fill=col_main),
                           d.ellipse([14, 40, 26, 52], fill=col_fill),
                           d.ellipse([40, 40, 52, 52], fill=col_fill),
                           d.ellipse([17, 43, 23, 49], fill=col_main),
                           d.ellipse([43, 43, 49, 49], fill=col_main)))
    cell("shirt", lambda d: (d.polygon([(16, 14), (28, 8), (36, 8), (48, 14), (42, 24), (42, 54), (22, 54), (22, 24)],
                                       fill=col_main)))
    cell("wrench", lambda d: (d.line([(18, 46), (42, 22)], fill=col_main, width=8),
                              d.ellipse([36, 8, 56, 28], outline=col_main, width=6),
                              d.ellipse([41, 13, 51, 23], fill=(0, 0, 0, 0))))
    cell("camera", lambda d: (d.rectangle([8, 18, 56, 50], outline=col_main, width=4),
                              d.rectangle([22, 10, 40, 18], fill=col_main),
                              d.ellipse([22, 24, 42, 44], outline=col_main, width=4),
                              d.ellipse([27, 29, 37, 39], fill=col_accent)))
    cell("ball", lambda d: (d.ellipse([10, 10, 54, 54], outline=col_main, width=4),
                            d.polygon([(32, 22), (42, 30), (38, 42), (26, 42), (22, 30)], fill=col_main)))
    cell("star", lambda d: d.polygon([(32, 6), (39, 24), (58, 24), (43, 36), (49, 54),
                                      (32, 43), (15, 54), (21, 36), (6, 24), (25, 24)], fill=col_main))
    cell("money", lambda d: (d.ellipse([8, 12, 56, 52], outline=col_main, width=4),
                             d.text((22, 18), "ج", font=font(FONT_BOLD, 30), fill=col_main)))
    cell("sound", lambda d: (d.polygon([(10, 26), (22, 26), (36, 14), (36, 50), (22, 38), (10, 38)], fill=col_main),
                             d.arc([34, 20, 52, 44], -70, 70, fill=col_main, width=4),
                             d.arc([38, 14, 58, 50], -70, 70, fill=col_main, width=4)))
    cell("gauge", lambda d: (d.arc([10, 14, 54, 58], 180, 360, fill=col_main, width=5),
                             d.line([(32, 36), (46, 22)], fill=col_accent, width=4),
                             d.ellipse([28, 32, 36, 40], fill=col_main)))
    cell("back", lambda d: (d.line([(40, 14), (20, 32), (40, 50)], fill=col_main, width=6)))
    cell("close", lambda d: (d.line([(16, 16), (48, 48)], fill=col_main, width=6),
                             d.line([(48, 16), (16, 48)], fill=col_main, width=6)))
    cell("check", lambda d: d.line([(12, 34), (26, 48), (52, 14)], fill=col_main, width=7))
    cell("lock", lambda d: (d.rectangle([14, 28, 50, 56], outline=col_main, width=4),
                            d.arc([20, 10, 44, 40], 180, 360, fill=col_main, width=5),
                            d.ellipse([28, 36, 36, 44], fill=col_main)))
    cell("home", lambda d: (d.polygon([(8, 32), (32, 10), (56, 32)], outline=col_main, width=4),
                            d.rectangle([16, 32, 48, 56], outline=col_main, width=4),
                            d.rectangle([27, 40, 37, 56], fill=col_main)))
    cell("book", lambda d: (d.rectangle([10, 12, 52, 54], outline=col_main, width=4),
                            d.line([(31, 12), (31, 54)], fill=col_main, width=3),
                            d.line([(16, 24), (26, 24)], fill=col_main, width=2),
                            d.line([(36, 24), (46, 24)], fill=col_main, width=2)))
    cell("fuel", lambda d: (d.rectangle([12, 12, 40, 56], outline=col_main, width=4),
                            d.line([(40, 24), (52, 24), (52, 46), (44, 46)], fill=col_main, width=4),
                            d.rectangle([18, 18, 34, 30], fill=col_main)))
    cell("key", lambda d: (d.ellipse([8, 20, 32, 44], outline=col_main, width=5),
                           d.line([(30, 32), (56, 32)], fill=col_main, width=5),
                           d.line([(48, 32), (48, 42)], fill=col_main, width=5),
                           d.line([(54, 32), (54, 40)], fill=col_main, width=5)))
    cell("clock", lambda d: (d.ellipse([10, 10, 54, 54], outline=col_main, width=4),
                             d.line([(32, 32), (32, 16)], fill=col_main, width=4),
                             d.line([(32, 32), (44, 38)], fill=col_accent, width=4)))
    cell("pin", pin)
    cell("refresh", lambda d: (d.arc([12, 12, 52, 52], 40, 320, fill=col_main, width=5),
                               d.polygon([(46, 6), (58, 18), (42, 22)], fill=col_main)))
    cell("trash", lambda d: (d.rectangle([16, 22, 48, 56], outline=col_main, width=4),
                             d.rectangle([12, 14, 52, 22], fill=col_main),
                             d.line([(26, 30), (26, 48)], fill=col_main, width=3),
                             d.line([(38, 30), (38, 48)], fill=col_main, width=3)))
    cell("heart", lambda d: d.polygon([(32, 52), (10, 30), (12, 16), (24, 12), (32, 22),
                                       (40, 12), (52, 16), (54, 30)], fill=col_accent))
    cell("medal", lambda d: (d.ellipse([18, 26, 46, 54], outline=col_main, width=4),
                             d.polygon([(20, 8), (30, 30), (22, 34), (14, 16)], fill=col_accent),
                             d.polygon([(44, 8), (34, 30), (42, 34), (50, 16)], fill=col_accent),
                             d.text((27, 32), "1", font=font(FONT_BOLD, 20), fill=col_main)))
    cell("pause", lambda d: (d.rectangle([16, 14, 28, 50], fill=col_main),
                             d.rectangle([36, 14, 48, 50], fill=col_main)))
    cell("shop", lambda d: (d.polygon([(8, 24), (14, 12), (50, 12), (56, 24)], fill=col_main),
                            d.rectangle([12, 24, 52, 56], outline=col_main, width=4),
                            d.rectangle([26, 36, 40, 56], outline=col_main, width=3)))
    cell("info", lambda d: (d.ellipse([10, 10, 54, 54], outline=col_main, width=4),
                            d.text((27, 14), "i", font=font(FONT_BOLD, 34), fill=col_main)))
    return atlas

# ------------------------------------------------------------------ misc
def make_water_normal():
    """simple normal-ish map baked as RGB (scrolls in engine)"""
    img = Image.new("RGB", (256, 256), (128, 128, 255))
    d = ImageDraw.Draw(img)
    rnd = random.Random(31)
    for y in range(256):
        for x in range(0, 256, 8):
            v = int(128 + 40 * math.sin((x + y * 0.6) / 18.0) + rnd.randint(-6, 6))
            d.point((x, y), fill=(v, 255 - v // 3, 245))
    return img.filter(ImageFilter.GaussianBlur(1.2))

def main():
    ensure(OUT)
    for sub in ("Facades", "Roads", "Props", "Vehicles", "Signs", "Chars", "UI", "Nature"):
        ensure(os.path.join(OUT, sub))
    print("facade atlases...")
    for district in DISTRICT_STYLES:
        img = make_facade_atlas(district)
        img = img.convert("RGB")
        img.save(os.path.join(OUT, "Facades", f"{district}_atlas.png"), optimize=True)
        print("  ", district)
    print("props atlas...")
    make_props_atlas().save(os.path.join(OUT, "Props", "props_atlas.png"), optimize=True)
    print("vehicle atlas...")
    make_vehicle_atlas().save(os.path.join(OUT, "Vehicles", "vehicle_atlas.png"), optimize=True)
    print("signs atlas...")
    make_signs_atlas().save(os.path.join(OUT, "Signs", "signs_atlas.png"), optimize=True)
    print("hero texture...")
    make_hero_texture().save(os.path.join(OUT, "Chars", "hero_diffuse.png"), optimize=True)
    print("ped texture...")
    make_ped_texture().save(os.path.join(OUT, "Chars", "ped_diffuse.png"), optimize=True)
    print("roads...")
    for name, img in make_road_textures().items():
        sub = "Nature" if name.startswith(("ground",)) else "Roads"
        img.save(os.path.join(OUT, sub, f"{name}.png"), optimize=True)
    print("icons...")
    make_icons().save(os.path.join(OUT, "UI", "icons.png"), optimize=True)
    print("water...")
    make_water_normal().save(os.path.join(OUT, "Nature", "water_ripple.png"), optimize=True)
    print("DONE ->", OUT)

if __name__ == "__main__":
    main()
