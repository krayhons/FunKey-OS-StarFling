#!/usr/bin/env python3
"""Generate the GameBoy theme's Favorites and Recently Played artwork.

That theme draws every system as a two-tone pixel icon over a dark green
logo, on one shared Game Boy screen background. These two collections have no
logo to trace, so this draws them in the same style: the shared background, an
icon on the same 2 px grid and in the same two greens, and the name in the
theme's own font.
"""

import math
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

USAGE = "usage: gen-gameboy-artwork.py <layouts-dir>\n\n" \
        "  e.g. FunKey/board/funkey/rootfs-overlay/usr/games/layouts\n"

INK = (56, 91, 35, 255)    # outlines and logos of the theme's own artwork
FILL = (98, 111, 2, 255)   # body of its icons

TILE = 240           # device_W240.png is square
PIXEL = 2            # one icon pixel, in screen pixels
ICON_BOTTOM = 88     # where the icons of the theme's handhelds end
WORDMARK_TOP = 106
WORDMARK_WIDTH = 216
WORDMARK_HEIGHT = 26  # FAVORITES is this tall at full width, so both match
SS = 4               # supersampling factor for the wordmark's edges

BACKGROUND_SOURCE = "Game Boy"
WORDMARK_FONT = "gbb__.ttf"


def outlined(size, inside):
    """Pixel icon of a shape: FILL inside, INK on its 2-pixel-wide edge."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    for y in range(size):
        for x in range(size):
            if not inside(x, y):
                continue
            near = [(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
            edge = any(not inside(nx, ny) for nx, ny in near)
            img.putpixel((x, y), INK if edge else FILL)
    return img


def star_icon():
    size = 34
    cx, cy, outer, inner = (size - 1) / 2, 18.0, 17.6, 8.2
    points = []
    for i in range(10):
        r = outer if i % 2 == 0 else inner
        a = -math.pi / 2 + i * math.pi / 5
        points.append((cx + r * math.cos(a), cy + r * math.sin(a)))

    def inside(x, y):
        hit = False
        for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                hit = not hit
        return hit

    return outlined(size, inside)


def clock_icon():
    size = 32
    c, r = (size - 1) / 2, 15.6
    img = outlined(size, lambda x, y: (x - c) ** 2 + (y - c) ** 2 <= r * r)
    d = ImageDraw.Draw(img)

    # Hour marks at 12, 3, 6 and 9, then the hands at four o'clock
    for box in ((15, 3, 16, 4), (27, 15, 28, 16), (15, 27, 16, 28), (3, 15, 4, 16)):
        d.rectangle(box, fill=INK)
    d.rectangle((15, 7, 16, 16), fill=INK)
    for i in range(4):
        d.rectangle((16 + i * 2, 16 + i, 18 + i * 2, 17 + i), fill=INK)
    return img


def wordmark(text, fontpath):
    """Largest size at which the text fits the logo area, as one INK image."""
    best = None
    for pt in range(8, WORDMARK_HEIGHT * SS * 3):
        font = ImageFont.truetype(fontpath, pt)
        box = font.getbbox(text)
        if box[2] - box[0] > WORDMARK_WIDTH * SS or box[3] - box[1] > WORDMARK_HEIGHT * SS:
            break
        best = (font, box)
    if best is None:
        raise ValueError("%s does not fit the logo area" % text)

    font, box = best
    w, h = box[2] - box[0], box[3] - box[1]
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((-box[0], -box[1]), text, font=font, fill=255)
    mask = mask.resize((round(w / SS), round(h / SS)), Image.LANCZOS)
    img = Image.new("RGBA", mask.size, INK)
    img.putalpha(mask)
    return img


def tile(icon, text, fontpath):
    img = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    icon = icon.crop(icon.getbbox())
    icon = icon.resize((icon.width * PIXEL, icon.height * PIXEL), Image.NEAREST)
    img.alpha_composite(icon, ((TILE - icon.width) // 2, ICON_BOTTOM - icon.height))
    mark = wordmark(text, fontpath)
    top = WORDMARK_TOP + (WORDMARK_HEIGHT - mark.height) // 2
    img.alpha_composite(mark, ((TILE - mark.width) // 2, top))
    return img


COLLECTIONS = (
    ("Favorites", "FAVORITES", star_icon),
    ("Recently Played", "RECENT", clock_icon),
)


def main():
    if len(sys.argv) != 2:
        sys.stderr.write(USAGE)
        return 2

    theme = os.path.join(sys.argv[1], "GameBoy")
    background = os.path.join(theme, "collections", BACKGROUND_SOURCE, "system_artwork", "bg.png")
    if not os.path.isfile(background):
        sys.stderr.write("not a layouts directory with the GameBoy theme: %s\n" % sys.argv[1])
        return 2

    for name, text, icon in COLLECTIONS:
        out = os.path.join(theme, "collections", name, "system_artwork")
        shutil.copyfile(background, os.path.join(out, "bg.png"))
        tile(icon(), text, os.path.join(theme, WORDMARK_FONT)).save(
            os.path.join(out, "device_W240.png"), optimize=True)
        print("  %s" % name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
