"""textkit — real Arabic text shaping (HarfBuzz) + rasterization (FreeType)
for baking sign textures. Unity performs equivalent shaping at runtime.
"""
import os
import uharfbuzz as hb
import freetype
from PIL import Image

_CACHE = {}


def _load(font_path, size_px):
    key = (font_path, size_px)
    if key in _CACHE:
        return _CACHE[key]
    blob = hb.Blob.from_file_path(font_path)
    face = hb.Face(blob)
    font = hb.Font(face)
    upem = face.upem
    font.scale = (upem, upem)
    ft = freetype.Face(font_path)
    ft.set_pixel_sizes(0, size_px)
    entry = (font, ft, upem, size_px)
    _CACHE[key] = entry
    return entry


def shape(font_path, size_px, text):
    font, ft, upem, px = _load(font_path, size_px)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.direction = "rtl"
    hb.shape(font, buf)
    infos = buf.glyph_infos
    positions = buf.glyph_positions
    return font, ft, upem, px, infos, positions


def text_width(font_path, size_px, text):
    font, ft, upem, px, infos, positions = shape(font_path, size_px, text)
    return sum(p.x_advance for p in positions) / upem * px


def _bitmap_image(bitmap):
    w, h = bitmap.width, bitmap.rows
    if w == 0 or h == 0:
        return None
    pitch = bitmap.pitch
    buf = bitmap.buffer
    if pitch == w:
        data = bytes(buf)
    else:
        rows = []
        for y in range(h):
            start = y * abs(pitch)
            rows.append(bytes(buf[start:start + w]))
        data = b"".join(rows)
    if pitch < 0:
        img = Image.frombytes("L", (w, h), data)
        img = img.transpose(Image.FLIP_TOP_BOTTOM)
        return img
    return Image.frombytes("L", (w, h), data)


def draw_shaped(img, xy, text, font_path, size_px, fill, align="center", valign="middle"):
    """Draw Arabic (or any) text with proper shaping onto PIL image.
    xy: anchor point. align: left|center|right relative to xy.
    valign: top|middle|bottom relative to xy.
    fill: RGB/RGBA tuple.
    Returns (x0, y0, x1, y1) bounding box.
    """
    font, ft, upem, px, infos, positions = shape(font_path, size_px, text)
    advances = [p.x_advance / upem * px for p in positions]
    total_w = sum(advances)
    line_h = px * 1.25
    x0, y0 = xy
    if align == "center":
        start_x = x0 - total_w / 2
    elif align == "right":
        start_x = x0 - total_w
    else:
        start_x = x0
    if valign == "middle":
        baseline = y0 + line_h * 0.36
    elif valign == "bottom":
        baseline = y0
    else:
        baseline = y0 + line_h * 0.85

    fill_rgb = fill[:3]
    alpha = fill[3] if len(fill) > 3 else 255

    pen_x = start_x
    min_x, min_y = 1e9, 1e9
    max_x, max_y = -1e9, -1e9
    for info, pos, adv in zip(infos, positions, advances):
        if info.codepoint == 0:
            pen_x += adv
            continue
        ft.load_glyph(info.codepoint, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_TARGET_NORMAL)
        g = ft.glyph
        bmp_img = _bitmap_image(g.bitmap)
        if bmp_img is not None:
            w, h = bmp_img.size
            gx = int(round(pen_x + g.bitmap_left))
            gy = int(round(baseline - g.bitmap_top))
            # colorize mask
            if alpha < 255:
                a = bmp_img.point(lambda v: v * alpha // 255)
            else:
                a = bmp_img
            color = Image.new("RGBA", (w, h), fill_rgb + (255,))
            color.putalpha(a)
            img.paste(color, (gx, gy), color)
            min_x = min(min_x, gx); min_y = min(min_y, gy)
            max_x = max(max_x, gx + w); max_y = max(max_y, gy + h)
        pen_x += adv
    if min_x > max_x:
        return (start_x, baseline - px, start_x + total_w, baseline)
    return (min_x, min_y, max_x, max_y)
