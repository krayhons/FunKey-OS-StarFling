#!/usr/bin/env python3
"""Draw a StarFling boot logo for each theme, in that theme's own style.

Every logo shows the same thing, the star being flung and the name, drawn the
way the theme draws its pages: its colours, its fonts, its kind of artwork.
The shapes are drawn here; from the themes come only fonts, plain
backgrounds and colours. The output goes to board/funkey/logo/themes, from
which post-build.sh makes the images starfling-boot-logo picks from.
"""

import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

USAGE = "usage: gen-boot-logos.py <board/funkey directory> [theme...]\n"

SIZE = 240
SS = 4               # everything smooth is drawn this much larger
BIG = SIZE * SS
MAX_COLOURS = 216    # tools/starfling/png-to-logo.py takes 224
WHITE = (255, 255, 255)


# --- Shapes, in screen pixels -------------------------------------------------

def star(cx, cy, radius, turn=12, inner=0.47):
    """Points of a five-pointed star, turned clockwise by `turn` degrees."""
    points = []
    for i in range(10):
        r = radius if i % 2 == 0 else radius * inner
        a = math.radians(turn - 90 + i * 36)
        points.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return points


def curve(p0, p1, p2, steps=60):
    out = []
    for i in range(steps + 1):
        t = i / steps
        out.append(tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c
                         for a, b, c in zip(p0, p1, p2)))
    return out


def ribbon(path, w0, w1):
    """Outline of a path whose width grows from w0 to w1."""
    left, right = [], []
    for i, (x, y) in enumerate(path):
        xa, ya = path[max(i - 1, 0)]
        xb, yb = path[min(i + 1, len(path) - 1)]
        n = math.hypot(xb - xa, yb - ya) or 1
        w = (w0 + (w1 - w0) * i / (len(path) - 1)) / 2
        nx, ny = -(yb - ya) / n * w, (xb - xa) / n * w
        left.append((x + nx, y + ny))
        right.append((x - nx, y - ny))
    return left + right[::-1]


def up(points):
    return [(x * SS, y * SS) for x, y in points]


# --- Layers: masks at SS times the size ---------------------------------------

def mask():
    return Image.new("L", (BIG, BIG), 0)


def poly(points, soft=0):
    """Filled shape; `soft` rounds its corners by that many pixels."""
    m = mask()
    d = ImageDraw.Draw(m)
    points = up(points)
    d.polygon(points, fill=255)
    if soft:
        r = soft * SS
        d.line(points + points[:2], fill=255, width=int(2 * r), joint="curve")
        for x, y in points:
            d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    return m


def strokes(lines, width):
    m = mask()
    d = ImageDraw.Draw(m)
    for points in lines:
        d.line(up(points), fill=255, width=max(1, round(width * SS)), joint="curve")
    return m


def text(string, font, size, x, y, anchor="mm", spacing=0):
    m = mask()
    d = ImageDraw.Draw(m)
    f = ImageFont.truetype(font, round(size * SS))
    if not spacing:
        d.text((x * SS, y * SS), string, font=f, fill=255, anchor=anchor)
        return m
    total = sum(f.getlength(c) + spacing * SS for c in string) - spacing * SS
    left = x * SS - (total / 2 if anchor[0] == "m" else 0)
    for c in string:
        d.text((left, y * SS), c, font=f, fill=255, anchor="l" + anchor[1])
        left += f.getlength(c) + spacing * SS
    return m


def width_of(string, font, size):
    return ImageFont.truetype(font, round(size * SS)).getlength(string) / SS


def shear(m, amount, y):
    """Slant a mask to the right, keeping the row at y in place."""
    return m.transform(m.size, Image.AFFINE, (1, amount, -amount * y * SS, 0, 1, 0), Image.BICUBIC)


def shift(m, dx, dy):
    out = Image.new("L", m.size, 0)
    out.paste(m, (round(dx * SS), round(dy * SS)))
    return out


def blur(m, radius):
    return m.filter(ImageFilter.GaussianBlur(radius * SS))


def grow(m, by):
    """Thicken a mask by `by` pixels, with round corners."""
    return blur(m, by).point(lambda v: 255 if v > 12 else 0)


def fade(m, amount):
    return m.point(lambda v: int(v * amount))


def ramp(p0, p1):
    """0 at p0 to 255 at p1, along the line between them."""
    small = Image.new("L", (SIZE, SIZE))
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    n = dx * dx + dy * dy
    small.putdata([max(0, min(255, int(255 * ((x - p0[0]) * dx + (y - p0[1]) * dy) / n)))
                   for y in range(SIZE) for x in range(SIZE)])
    return small.resize((BIG, BIG), Image.BICUBIC)


def glow(cx, cy, radius):
    small = Image.new("L", (SIZE, SIZE))
    small.putdata([int(255 * max(0, 1 - math.hypot(x - cx, y - cy) / radius) ** 1.5)
                   for y in range(SIZE) for x in range(SIZE)])
    return small.resize((BIG, BIG), Image.BICUBIC)


def canvas(colour):
    return Image.new("RGB", (BIG, BIG), colour)


def blend(a, b, m):
    return Image.composite(b if isinstance(b, Image.Image) else canvas(b),
                           a if isinstance(a, Image.Image) else canvas(a), m)


def paint(img, colour, m):
    img.paste(colour, (0, 0), m)


def card(radius, bottom):
    m = mask()
    ImageDraw.Draw(m).rounded_rectangle((0, 0, BIG - 1, bottom * SS), radius * SS, fill=255)
    return m


def facets(img, cx, cy, radius, turn, light, dark, inner=0.47):
    """A star with ten facets, lit from the upper left."""
    points = star(cx, cy, radius, turn, inner)
    d = ImageDraw.Draw(img)
    for i in range(10):
        a, b = points[i], points[(i + 1) % 10]
        # Each arm is a ridge: which way this side of it faces
        tip = i // 2 * 72 if i % 2 == 0 else (i + 1) // 2 * 72
        side = -1 if i % 2 else 1
        facing = math.radians(turn - 90 + tip + side * 62)
        lit = (math.cos(facing) * -0.6 + math.sin(facing) * -0.8 + 1) / 2
        d.polygon(up([(cx, cy), a, b]),
                  fill=tuple(round(q + (p - q) * lit) for p, q in zip(light, dark)))


# --- Pixel art ----------------------------------------------------------------

def bitmap(points, w, h, scale):
    """Shape as hard pixels on a w x h grid of `scale` screen pixels."""
    k = 8
    m = Image.new("L", (w * k, h * k), 0)
    ImageDraw.Draw(m).polygon([(x / scale * k, y / scale * k) for x, y in points], fill=255)
    return m.resize((w, h), Image.BOX).point(lambda v: 255 if v > 127 else 0)


def outline(m):
    return ImageChops.subtract(m.filter(ImageFilter.MaxFilter(3)), m)


BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def dithered(m, level):
    """Keep the pixels of a mask that a 4x4 ordered dither keeps at level(x, y)."""
    out = Image.new("L", m.size, 0)
    for y in range(m.height):
        for x in range(m.width):
            if m.getpixel((x, y)) and level(x, y) * 16 > BAYER[y % 4][x % 4]:
                out.putpixel((x, y), 255)
    return out


class Theme:
    def __init__(self, board):
        self.layouts = os.path.join(board, "rootfs-overlay", "usr", "games", "layouts")
        self.original = Image.open(os.path.join(board, "logo", "starfling-logo.png")).convert("L")

    def path(self, *parts):
        return os.path.join(self.layouts, *parts)

    def background(self, *parts):
        return Image.open(self.path(*parts)).convert("RGB").resize((BIG, BIG), Image.BICUBIC)


# --- The logos ----------------------------------------------------------------

def artbook(t):
    """Slanted strips of pixel art, one of them lit; the star crosses them all."""
    w = 120
    skies = (((24, 20, 60), (92, 42, 110)), ((255, 126, 84), (255, 214, 112)),
             ((16, 60, 84), (52, 142, 140)))
    grounds = ((14, 12, 36), (150, 46, 72), (10, 34, 48))
    img = Image.new("RGB", (w, w))
    rnd = random.Random(4)
    stars = [(rnd.randrange(w), rnd.randrange(50)) for _ in range(46)]
    for y in range(w):
        for x in range(w):
            strip = 0 if x < 44 - y * 0.24 else 1 if x < 98 - y * 0.24 else 2
            top, low = skies[strip]
            # Sky in eight dithered bands, as a 16-bit game would
            v = y / 84 * 8
            v = min(8, int(v) + (1 if (v % 1) * 16 > BAYER[y % 4][x % 4] else 0)) / 8
            c = tuple(round(a + (b - a) * v) for a, b in zip(top, low))
            if strip == 0:
                if (x, y) in stars:
                    c = (220, 210, 255)
                height = 92 - abs((x % 26) - 13) * 1.3
            elif strip == 1:
                if math.hypot(x - 54, y - 80) < 15 and not (y > 78 and y % 4 == 0):
                    c = (255, 246, 190)
                height = 92 + 3 * math.sin(x / 5)
            else:
                height = 88 + (4 if (x // 7) % 2 else 0) - (12 if (x // 7) % 3 == 0 else 0)
            if y > height:
                c = grounds[strip]
                if y > height + 3 and (x + y) % 4 == 0 and y % 2 == 0:
                    c = tuple(min(255, v + 18) for v in c)
            if strip != 1:
                c = tuple(round(v * 0.62) for v in c)
            if abs(x - (44 - y * 0.24)) < 0.9 or abs(x - (98 - y * 0.24)) < 0.9:
                c = (0, 0, 0)
            img.putpixel((x, y), c)
    body = bitmap(star(156, 56, 34, 14), w, w, 2)
    tail = bitmap(ribbon(curve((-10, 128), (80, 120), (148, 62)), 6, 40), w, w, 2)
    tail = ImageChops.subtract(tail, body.filter(ImageFilter.MaxFilter(3)))
    img.paste((255, 255, 255), (0, 0), dithered(tail, lambda x, y: x / 88))
    img.paste((40, 16, 40), (0, 0), outline(body))
    img.paste((255, 255, 255), (0, 0), body)
    img.paste((255, 214, 74), (0, 0), ImageChops.multiply(body, ImageChops.offset(body, 1, 1)))
    img = img.resize((BIG, BIG), Image.NEAREST)
    font = t.path("Artbook-sml", "Gilroy-Bold.ttf")
    name = shear(text("STARFLING", font, 37, 120, 172), 0.2, 172)
    paint(img, (0, 0, 0), fade(blur(grow(name, 1.5), 1.5), 0.85))
    paint(img, WHITE, name)
    return img


def classic(t):
    """White cut-out on light grey, over the theme's dark title bar."""
    img = canvas((209, 211, 212))
    path = curve((-14, 150), (70, 146), (140, 84))
    for i, (w0, w1, off) in enumerate(((3, 9, -26), (3, 13, 0), (3, 9, 26))):
        line = [(x + off * 0.62 * (n / 60), y + off * 0.78 * (n / 60) + (off * 0.25))
                for n, (x, y) in enumerate(path)]
        paint(img, (240, 241, 242), poly(ribbon(line[:52], w0, w1)))
    body = poly(star(154, 72, 52, 14), 4)
    paint(img, (150, 152, 154), fade(blur(shift(body, 0, 2), 2.5), 0.55))
    paint(img, WHITE, body)
    bar = mask()
    ImageDraw.Draw(bar).rectangle((0, 164 * SS, BIG, 212 * SS), fill=255)
    paint(img, (0, 0, 0), fade(bar, 0.8))
    font = t.path("Classic", "Roboto-Bold.ttf")
    left = 120 - width_of("StarFling", font, 34) / 2
    paint(img, WHITE, text("Star", font, 34, left, 188, "lm"))
    paint(img, (168, 170, 172), text("Fling", font, 34, left + width_of("Star", font, 34), 188, "lm"))
    return img


def daijismol(t):
    """A product shot on a coloured card, with the theme's page dots."""
    img = canvas((0, 0, 0))
    shot = blend((36, 44, 116), (112, 128, 214), glow(140, 80, 190))
    floor = mask()
    ImageDraw.Draw(floor).ellipse((86 * SS, 146 * SS, 214 * SS, 164 * SS), fill=255)
    paint(shot, (18, 22, 70), fade(blur(floor, 5), 0.8))
    tail = poly(ribbon(curve((6, 132), (70, 134), (140, 88)), 2, 56))
    paint(shot, (255, 236, 170), ImageChops.multiply(blur(tail, 3), fade(ramp((6, 130), (150, 84)), 0.75)))
    paint(shot, (196, 116, 8), poly(star(152, 84, 60, 12), 4))
    body = poly(star(150, 80, 58, 12), 4)
    paint(shot, blend((255, 170, 20), (255, 232, 120), ramp((170, 130), (120, 30))), body)
    shine = poly(star(148, 77, 44, 12), 3)
    shine = ImageChops.multiply(shine, ramp((165, 108), (125, 38)))
    paint(shot, (255, 252, 226), fade(shine, 0.8))
    font = t.path("PixxelPlus", "markpro-bold.ttf")
    name = shear(text("STARFLING", font, 28, 14, 186, "lm"), 0.18, 196)
    paint(shot, WHITE, name)
    paint(img, shot, card(12, 219))
    for i in range(15):
        m = mask()
        x, y, r = 17 + i * 14.7, 230, 3 if i == 7 else 2.6
        ImageDraw.Draw(m).ellipse([v * SS for v in (x - r, y - r, x + r, y + r)], fill=255)
        paint(img, WHITE if i == 7 else (120, 120, 120), m)
    return img


def darkui(t):
    """One object on black: a brushed silver star, a thin line below."""
    img = canvas((0, 0, 0))
    paint(img, (54, 58, 70), fade(glow(120, 88, 110), 0.55))
    for off, w, a in ((-20, 1.2, 0.5), (0, 1.6, 0.8), (20, 1.2, 0.5)):
        line = strokes([curve((14, 142 + off * 0.5), (64, 138 + off * 0.7), (122, 92 + off))], w)
        paint(img, (200, 204, 214), fade(ImageChops.multiply(line, ramp((14, 140), (120, 95))), a))
    rim = poly(star(138, 82, 57, 12), 2.5)
    paint(img, (92, 94, 102), rim)
    face = canvas((92, 94, 102))
    facets(face, 138, 82, 57, 12, (250, 250, 252), (112, 114, 124))
    paint(img, face, poly(star(138, 82, 55, 12), 1))
    font = t.path("Artbook-sml", "Gilroy-Bold.ttf")
    paint(img, (222, 222, 226), text("STARFLING", font, 21, 120, 184, spacing=3))
    paint(img, (72, 72, 74), strokes([[(52, 219), (189, 219)]], 1))
    paint(img, WHITE, strokes([[(52, 219), (76, 219)]], 1.4))
    return img


def flat(t):
    """One flat colour, a huge cropped shape in its darker shade."""
    img = canvas((243, 156, 18))
    dark = (216, 124, 10)
    paint(img, dark, poly(ribbon([(-60, 222), (140, 82)], 78, 78)))
    paint(img, (243, 156, 18), poly(star(142, 78, 86, 14), 13))
    paint(img, dark, poly(star(142, 78, 74, 14), 11))
    font = t.path("Flat", "Cabin-Bold-TTF.ttf")
    paint(img, WHITE, text("StarFling", font, 49, 120, 184))
    return img


def funkey_name(t, theme):
    font = t.path(theme, "OpenSans-Bold.ttf")
    return text("STARFLING", font, 25, 120, 207, spacing=1.5)


def funkey(t):
    """The star runs round the big circle in the theme's background."""
    img = t.background("FunKey", "images", "background_purple.png")
    # That circle: centre and radius measured from the background
    arc = [(-3 + 146 * math.cos(math.radians(a)), -1 + 146 * math.sin(math.radians(a)))
           for a in range(92, 34, -1)]
    paint(img, WHITE, poly(ribbon(arc, 0, 44)))
    x, y = arc[-1]
    paint(img, (130, 0, 157), poly(star(x, y, 59, 32), 5))
    paint(img, WHITE, poly(star(x, y, 51, 32), 4))
    paint(img, WHITE, funkey_name(t, "FunKey"))
    return img


def funkey_red(t):
    """Straight up, like a rocket."""
    img = t.background("FunKeyRed", "images", "background_purple.png")
    for x, top, bottom in ((84, 112, 158), (102, 126, 184), (120, 120, 172), (138, 126, 184), (156, 112, 158)):
        bar = poly([(x, top), (x, bottom)], 4)
        paint(img, WHITE, ImageChops.multiply(bar, ramp((x, bottom + 6), (x, top + 14))))
    paint(img, (126, 30, 37), poly(star(120, 78, 66, 0), 5))
    paint(img, WHITE, poly(star(120, 78, 59, 0), 4))
    paint(img, WHITE, funkey_name(t, "FunKeyRed"))
    return img


def funkey_yellow(t):
    """A sun: the star with rays all round it."""
    img = t.background("FunKeyYellow", "images", "background_purple.png")
    for i in range(20):
        a = math.radians(i * 18 - 90)
        r0, r1 = (68, 77) if i % 2 else (71, 86)
        if i % 4 == 0:      # beyond the tips
            r0, r1 = 70, 82
        ends = [(120 + r * math.cos(a), 94 + r * math.sin(a)) for r in (r0, r1)]
        paint(img, WHITE, poly(ends, 2))
    paint(img, WHITE, poly(star(120, 94, 55, 0), 4))
    m = poly(star(120, 94, 29, 0), 2)
    paint(img, (192, 171, 42), m)
    paint(img, WHITE, funkey_name(t, "FunKeyYellow"))
    return img


def gameboy(t):
    """The original logo in the theme's two greens."""
    img = Image.new("RGB", (SIZE, SIZE), (118, 134, 2))
    img.paste((56, 91, 35), (0, 0), t.original)
    return img


def pixxelplus(t):
    """A sprite and a title on a card, over a dim pixel scene."""
    w = 120
    scene = Image.new("RGB", (w, w), (38, 30, 84))
    rnd = random.Random(11)
    for y in range(w):
        for x in range(w):
            v = max(0, (y - 26) / 84) * 4
            v = int(v) + (1 if (v % 1) * 16 > BAYER[y % 4][x % 4] else 0)
            scene.putpixel((x, y), (36 + v * 7, 28 + v * 3, 82 + v * 9))
    for _ in range(60):
        x, y = rnd.randrange(w), rnd.randrange(84)
        scene.putpixel((x, y), rnd.choice(((92, 80, 168), (70, 60, 140), (126, 112, 204))))
    # A big star in the scene, shaded like the theme's dimmed screenshots
    ghost = bitmap(star(176, 82, 58, 14), w, w, 2)
    tail = bitmap(ribbon(curve((-20, 190), (90, 176), (166, 92)), 10, 70), w, w, 2)
    scene.paste((72, 60, 146), (0, 0), dithered(ImageChops.subtract(tail, ghost), lambda x, y: x / 110))
    scene.paste((84, 72, 162), (0, 0), ghost)
    scene.paste((62, 52, 132), (0, 0), ImageChops.subtract(ghost, ImageChops.offset(ghost, -2, -3)))
    img = canvas((0, 0, 0))
    big = scene.resize((BIG, BIG), Image.NEAREST)
    paint(big, (16, 12, 44), fade(ramp((0, 110), (0, 230)), 0.75))
    # The sprite
    sprite = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    body = bitmap(star(54, 50, 27, 0), w, w, 2)
    edge = outline(body)
    sprite.paste((0, 0, 0, 255), (0, 0), outline(ImageChops.lighter(body, edge)))
    sprite.paste((255, 255, 255, 255), (0, 0), edge)
    sprite.paste((255, 176, 40, 255), (0, 0), body)
    sprite.paste((255, 222, 92, 255), (0, 0), ImageChops.multiply(body, ImageChops.offset(body, -2, -2)))
    sprite = sprite.resize((BIG, BIG), Image.NEAREST)
    big.paste(sprite, (0, 0), sprite)
    font = t.path("PixxelPlus", "markpro-bold.ttf")
    lilac = (168, 146, 255)
    m = mask()
    ImageDraw.Draw(m).rounded_rectangle([v * SS for v in (23, 150, 113, 172)], 11 * SS, outline=255, width=2 * SS)
    paint(big, lilac, m)
    paint(big, lilac, text("FunKey-OS", font, 14, 68, 161))
    paint(big, WHITE, text("StarFling", font, 36, 22, 196, "lm"))
    paint(img, big, card(14, 221))
    return img


def retroroom(t):
    """The original logo on a TV, on the theme's shelf."""
    img = t.background("RetroRoomCovers", "images", "games_background.png")
    paint(img, (60, 96, 150), fade(glow(120, 88, 150), 0.5))
    d = ImageDraw.Draw(img)

    def box(x0, y0, x1, y1, r, colour):
        d.rounded_rectangle([v * SS for v in (x0, y0, x1, y1)], r * SS, fill=colour)

    shadow = mask()
    ImageDraw.Draw(shadow).rectangle([v * SS for v in (34, 178, 206, 190)], fill=255)
    paint(img, (20, 10, 4), fade(blur(shadow, 4), 0.9))
    box(36, 14, 204, 184, 9, (24, 25, 29))
    box(38, 15, 202, 181, 8, (62, 64, 72))
    box(41, 19, 199, 180, 7, (46, 48, 55))
    box(48, 25, 192, 163, 10, (18, 18, 22))
    # Front panel: speaker slots, a knob, the power light
    for x in range(54, 96, 4):
        box(x, 168, x + 2, 175, 1, (22, 23, 27))
    for x in (160, 172):
        box(x, 168, x + 8, 175, 3, (84, 86, 95))
    box(184, 169, 189, 174, 2.5, (255, 60, 40))
    # The picture: the logo as a phosphor tube shows it
    tube = mask()
    ImageDraw.Draw(tube).rounded_rectangle([v * SS for v in (54, 31, 186, 157)], 14 * SS, fill=255)
    logo = t.original.resize((126 * SS, 126 * SS), Image.BOX)
    pic = mask()
    pic.paste(logo, (57 * SS, 31 * SS))
    screen = blend((10, 16, 34), (34, 52, 92), glow(120, 90, 90))
    paint(screen, (110, 170, 255), fade(blur(pic, 2.5), 0.9))
    paint(screen, (240, 248, 255), pic.point(lambda v: min(255, int(v * 1.35))))
    lines = mask()
    ld = ImageDraw.Draw(lines)
    for y in range(31, 158, 3):
        ld.rectangle((0, y * SS, BIG, (y + 1) * SS - 1), fill=255)
    paint(screen, (0, 0, 10), fade(lines, 0.3))
    gleam = poly([(54, 31), (118, 31), (74, 157), (54, 157)])
    paint(screen, WHITE, fade(gleam, 0.05))
    paint(img, screen, tube)
    font = t.path("Artbook-sml", "Gilroy-Bold.ttf")
    name = shear(text("STARFLING", font, 21, 120, 222), 0.18, 222)
    paint(img, (255, 206, 84), name)
    return img


def superlopez(t):
    """A close-up too big for the screen: gold on purple, a gloss across it."""
    img = blend((14, 6, 34), (110, 62, 170), glow(110, 70, 190))
    paint(img, (6, 2, 18), fade(blur(poly(star(142, 104, 128, 20), 8), 8), 0.85))
    paint(img, (150, 84, 0), poly(star(134, 92, 128, 20), 7))
    paint(img, blend((226, 146, 0), (255, 216, 50), ramp((200, 200), (70, 0))), poly(star(131, 87, 126, 20), 6))
    inner = canvas((214, 140, 4))
    facets(inner, 131, 87, 100, 20, (255, 226, 84), (206, 128, 0))
    paint(img, inner, poly(star(131, 87, 96, 20), 1))
    gloss = ImageChops.multiply(poly(star(131, 87, 126, 20), 6), poly([(96, -10), (166, -10), (92, 240), (22, 240)]))
    paint(img, WHITE, fade(gloss, 0.24))
    bar = mask()
    ImageDraw.Draw(bar).rectangle((0, 172 * SS, BIG, 218 * SS), fill=255)
    paint(img, (0, 0, 0), fade(bar, 0.8))
    font = t.path("Superlopez", "Roboto-Bold.ttf")
    paint(img, WHITE, shear(text("STARFLING", font, 34, 120, 195), 0.2, 195))
    return img


def tft(t):
    """A technical drawing on the theme's grid."""
    img = t.background("TFT", "images", "background_tft.png")
    ink, faint = (240, 240, 240), (112, 122, 118)
    cx, cy, r, turn = 146, 82, 56, 14
    outer = star(cx, cy, r, turn)
    circle = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 361, 4)]
    # Construction lines: the circles the points lie on, and the axes
    dashes = []
    for q in (r, r * 0.47):
        ring = [(cx + q * x, cy + q * y) for x, y in circle]
        dashes += [ring[i:i + 2] for i in range(0, len(ring) - 1, 2)]
    dashes += [[(x, cy), (x + 6, cy)] for x in range(78, 214, 10)]
    dashes += [[(cx, y), (cx, y + 6)] for y in range(14, 150, 10)]
    paint(img, faint, strokes(dashes, 0.8))
    paths = [curve((14, 132 + o * 0.35), (70, 128 + o * 0.7), (cx - 36 + abs(o) * 0.3, cy + 14 + o))
             for o in (-26, -9, 9, 26)]
    paint(img, ink, strokes(paths, 1.1))
    # Hide what the star covers, then draw its two outlines
    paint(img, (19, 23, 22), poly(outer))
    paint(img, faint, strokes([[(cx, cy), p] for p in outer[::2]], 0.8))
    paint(img, ink, strokes([outer + outer[:2]], 1.5))
    small = star(cx, cy, r - 9, turn)
    paint(img, ink, strokes([small + small[:2]], 0.9))
    for x, y in outer[::2]:
        m = mask()
        ImageDraw.Draw(m).ellipse([v * SS for v in (x - 2.4, y - 2.4, x + 2.4, y + 2.4)], fill=255)
        paint(img, ink, m)
    font = t.path("TFT", "Cabin-Bold-TTF.ttf")
    name = text("StarFling", font, 48, 120, 180)
    edge = ImageChops.subtract(grow(name, 0.6), name)
    paint(img, ink, edge)
    # A dimension line under it
    paint(img, faint, strokes([[(20, 218), (220, 218)], [(20, 213), (20, 223)], [(220, 213), (220, 223)]], 1))
    return img


LOGOS = {
    "Artbook-sml": artbook,
    "Classic": classic,
    "Daijismol": daijismol,
    "DarkUI": darkui,
    "Flat": flat,
    "FunKey": funkey,
    "FunKeyRed": funkey_red,
    "FunKeyYellow": funkey_yellow,
    "GameBoy": gameboy,
    "PixxelPlus": pixxelplus,
    "RetroRoomCovers": retroroom,
    "Superlopez": superlopez,
    "TFT": tft,
}


# Logos with wide soft gradients: dithered, or they show as bands
SOFT = ("Daijismol", "DarkUI")


def panel_palette(img):
    """The image's best colours, moved to ones the RGB565 panel can show."""
    palette = img.quantize(MAX_COLOURS, Image.MEDIANCUT)
    values = palette.getpalette()[:MAX_COLOURS * 3]
    values = [v >> 2 << 2 | v >> 6 if i % 3 == 1 else v >> 3 << 3 | v >> 5
              for i, v in enumerate(values)]
    out = Image.new("P", (1, 1))
    out.putpalette(values)
    return out


def finish(img, soft):
    if img.width != SIZE:
        img = img.resize((SIZE, SIZE), Image.BOX)
    if img.getcolors(MAX_COLOURS) is None:
        if soft:
            img = img.quantize(palette=panel_palette(img), dither=Image.FLOYDSTEINBERG)
        else:
            img = img.quantize(MAX_COLOURS, Image.MEDIANCUT, dither=Image.NONE)
        img = img.convert("RGB")
    return img


def main():
    if len(sys.argv) < 2:
        sys.stderr.write(USAGE)
        return 2
    board = sys.argv[1]
    if not os.path.isdir(os.path.join(board, "logo")):
        sys.stderr.write("not the board/funkey directory: %s\n" % board)
        return 2

    theme = Theme(board)
    out = os.path.join(board, "logo", "themes")
    os.makedirs(out, exist_ok=True)
    for name in sys.argv[2:] or LOGOS:
        finish(LOGOS[name](theme), name in SOFT).save(os.path.join(out, name + ".png"), optimize=True)
        print("  %s" % name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
