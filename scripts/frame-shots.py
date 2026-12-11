#!/usr/bin/env python3
"""Frame the `--shots` renders into the README screenshots.

    .build/release/LLMActivity --shots /tmp/shots
    python3 scripts/frame-shots.py /tmp/shots docs/screenshots

Needs Pillow. Everything is 2x pixels.
"""
import random
import sys
from datetime import datetime
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAW, OUT = sys.argv[1], sys.argv[2]
PAGE = (235, 235, 238, 255)
FONT = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", 30)
try:
    FONT.set_variation_by_name("Semibold")
except Exception:
    pass
CLOCK = datetime.now().strftime("%a %-d %b  %H:%M")


def raw(name):
    return Image.open(f"{RAW}/{name}.png").convert("RGBA")


def wallpaper(w, h):
    """Soft blurred color blobs, like a macOS gradient wallpaper."""
    rnd = random.Random(7)
    img = Image.new("RGBA", (w, h), (205, 180, 215, 255))
    d = ImageDraw.Draw(img)
    blobs = [(60, 200, 130), (240, 90, 170), (120, 170, 240), (250, 200, 110), (170, 120, 230), (40, 40, 60)]
    for c in blobs * 2:
        x, y, r = rnd.randint(0, w), rnd.randint(0, h), rnd.randint(w // 6, w // 3)
        d.ellipse((x - r, y - r, x + r, y + r), fill=c + (255,))
    return img.filter(ImageFilter.GaussianBlur(w // 10))


def rounded(img, radius):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius, fill=255)
    out = img.copy()
    out.putalpha(Image.composite(img.getchannel("A"), mask, mask))
    return out


def shadow(canvas, layer, xy, blur=30, alpha=90, dy=16):
    s = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    s.putalpha(layer.getchannel("A").point(lambda a: a * alpha // 255))
    pad = blur * 3
    big = Image.new("RGBA", (layer.width + 2 * pad, layer.height + 2 * pad), (0, 0, 0, 0))
    big.alpha_composite(s, (pad, pad))
    canvas.alpha_composite(big.filter(ImageFilter.GaussianBlur(blur)), (xy[0] - pad, xy[1] - pad + dy))
    canvas.alpha_composite(layer, xy)


def page(w, h):
    """Light page with a dot grid, the backdrop every shot sits on."""
    img = Image.new("RGBA", (w, h), PAGE)
    d = ImageDraw.Draw(img)
    for y in range(22, h, 44):
        for x in range(22, w, 44):
            d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(200, 200, 205, 255))
    return img


def menubar(wp, y, mono):
    """Menu bar band across the top of the wallpaper layer `wp` (so its rounded corner clips
    the bar): our icons, then system glyphs and the clock. Returns our icons' x centers."""
    h = 68
    band = Image.new("RGBA", (wp.width, h), (40, 40, 50, 70))
    band.putalpha(Image.composite(band.getchannel("A"), Image.new("L", band.size, 0),
                                  wp.crop((0, y, wp.width, y + h)).getchannel("A")))
    wp.alpha_composite(band, (0, y))
    d = ImageDraw.Draw(wp)
    x = wp.width - 60 - d.textlength(CLOCK, font=FONT)
    d.text((x, y + h // 2), CLOCK, font=FONT, fill="white", anchor="lm")
    for s in ["battery.75percent", "wifi", "magnifyingglass"]:
        g = raw(f"sys-{s}")
        x -= 40 + g.width
        wp.alpha_composite(g, (int(x), y + (h - g.height) // 2))
    x -= 30
    centers = []
    for i in reversed(range(4)):
        try:
            icon = raw(f"menu-{i}{'-mono' if mono else ''}")
        except FileNotFoundError:
            continue
        x -= 44 + icon.width
        wp.alpha_composite(icon, (int(x), y + (h - icon.height) // 2))
        centers.insert(0, int(x + icon.width / 2))
    return centers


def bubble(content, arrow_x, radius=26, arrow=20):
    """Popover shape: rounded body with an arrow on top at arrow_x."""
    w, h = content.size
    out = Image.new("RGBA", (w, h + arrow), (0, 0, 0, 0))
    body = rounded(content, radius)
    out.alpha_composite(body, (0, arrow))
    fill = content.getpixel((w // 2, 4))
    ImageDraw.Draw(out).polygon([(arrow_x - arrow, arrow + 1), (arrow_x, 0), (arrow_x + arrow, arrow + 1)], fill=fill)
    return out


def popover_shot(name, out):
    content = raw(name)
    content = content.crop(content.getchannel("A").getbbox())  # settings renders with 6 pt clear margins
    W, H = 1520, content.height + 340
    c = page(W, H)
    box = (0, 120, 1400, H - 60)
    wp = rounded(wallpaper(box[2], box[3] - box[1]), 56)
    centers = menubar(wp, 0, mono=False)
    shadow(c, wp, (0, box[1]), blur=24, alpha=60, dy=10)
    ax = centers[0]
    px = min(max(ax - 120, 40), box[2] - content.width - 60)
    shadow(c, bubble(content, ax - px), (px, box[1] + 68 + 8), blur=28, alpha=120)
    c.save(f"{OUT}/{out}.png")


def menubar_shot(mono, out):
    W, H = 1410, 360  # bar sits mid-page
    c = page(W, H)
    box = (0, 146, 1320, 214)
    wp = rounded(wallpaper(box[2], box[3] - box[1]), 34)
    menubar(wp, 0, mono)
    shadow(c, wp, (0, box[1]), blur=20, alpha=50, dy=8)
    c.save(f"{OUT}/{out}.png")


def strip_shot():
    strip, card = raw("strip"), raw("card")
    W, H = 1520, max(1120, strip.height + 300)
    c = page(W, H)
    box = (0, 110, 1400, H - 110)
    wp = rounded(wallpaper(box[2], box[3] - box[1]), 56)
    shadow(c, wp, (0, box[1]), blur=24, alpha=60, dy=10)
    sx, sy = box[2] - strip.width, box[1] + 180
    # The strip's own rounded edge is on the left; clip its right side to the screen's corner.
    c.alpha_composite(strip, (sx, sy))
    shadow(c, card, (sx - card.width - 8, sy), blur=18, alpha=110, dy=8)
    c.save(f"{OUT}/edge-strip.png")


def widget_shot():
    w = raw("widget")
    W, H = 1520, w.height + 560
    c = page(W, H)
    box = (0, 110, 1400, H - 110)
    wall = wallpaper(box[2], box[3] - box[1])
    wp = rounded(wall, 56)
    shadow(c, wp, (0, box[1]), blur=24, alpha=60, dy=10)
    # Frosted card: blurred wallpaper under a dark tint, the rings on top.
    x, y = (box[2] - w.width) // 2, box[1] + (box[3] - box[1] - w.height) // 2
    frost = c.crop((x, y, x + w.width, y + w.height)).filter(ImageFilter.GaussianBlur(30))
    frost.alpha_composite(Image.new("RGBA", w.size, (25, 25, 30, 150)))
    frost.alpha_composite(w)
    shadow(c, rounded(frost, 48), (x, y), blur=26, alpha=100)
    c.save(f"{OUT}/widget.png")


popover_shot("popover", "popover")
popover_shot("settings", "settings")
menubar_shot(False, "menubar")
menubar_shot(True, "menubar-mono")
strip_shot()
widget_shot()
print("framed into", OUT)
