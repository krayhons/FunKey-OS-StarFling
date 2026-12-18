#!/usr/bin/env python3
"""Generate the GameBoy theme's Favorites and Recently Played artwork.

That theme draws every system as a two-tone pixel icon over a dark green
logo, on one shared Game Boy screen background. These two collections have no
logo to trace, so this draws them in the same style: the shared background, an
icon on the same 2 px grid and in the same two greens, and the name in the
theme's own font.
"""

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


SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))


def outlined(size, inside):
    """Pixel icon of a shape: FILL with a 1-pixel INK outline."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    for y in range(size):
        for x in range(size):
            if not inside(x, y):
                continue
            edge = any(not inside(x + dx, y + dy) for dx, dy in SIDES)
            img.putpixel((x, y), INK if edge else FILL)
    return img


def star_icon():
    # Drawn by hand: a star traced from its geometry gets ragged edges on a
    # grid this coarse. One (half width, half notch) pair per row, so the two
    # sides mirror each other; the notch is the gap between the legs.
    rows = (
        (1, 0), (1, 0), (2, 0), (2, 0), (3, 0), (3, 0), (4, 0), (4, 0), (5, 0),
        (14, 0), (15, 0), (14, 0), (13, 0), (11, 0), (10, 0), (9, 0),
        (8, 0), (8, 0), (8, 0), (9, 0), (9, 0), (9, 0),
        (10, 0), (10, 2), (10, 4), (11, 6), (11, 8), (10, 9),
    )
    size = 33
    center = size // 2

    def inside(x, y):
        return 0 <= y < len(rows) and rows[y][1] <= abs(x - center) <= rows[y][0]

    return outlined(size, inside)


def clock_icon():
    # Both edges of the rim are plotted by hand for even steps: the half width
    # of each row, from the top to the middle. Each sequence mirrors across
    # the diagonal, so all eight arcs of its circle are the same.
    rim = (4, 7, 9, 10, 11, 12, 13, 13, 14, 14, 14, 15, 15, 15, 15)
    face = (4, 6, 8, 9, 10, 11, 12, 12, 13, 13, 14, 14, 14, 14)
    center = len(rim)
    img = Image.new("RGBA", (center * 2, center * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    for quarter, color in ((rim, INK), (face, FILL)):
        radius = len(quarter)
        for i, half in enumerate(quarter):
            for y in (center - radius + i, center + radius - 1 - i):
                d.line((center - half, y, center + half - 1, y), fill=color)

    # Hands at three o'clock
    d.rectangle((14, 6, 15, 15), fill=INK)
    d.rectangle((14, 14, 21, 15), fill=INK)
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
