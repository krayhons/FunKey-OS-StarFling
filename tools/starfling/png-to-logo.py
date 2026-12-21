#!/usr/bin/env python3
"""Turn the boot logo PNG into what the boot draws it from.

    tools/starfling/png-to-logo.py ppm logo.png out.ppm
    tools/starfling/png-to-logo.py fb logo.png out.raw

ppm: the plain (P3) PPM the kernel's logo is built from (linux post-patch
hook in FunKey/external.mk); pnmtologo takes at most 224 colours.
fb: the panel's framebuffer image, 240x240 RGB565 little-endian, which rcS
writes to /dev/fb0 (post-build.sh). The kernel draws its logo only while
its console is in front, which on the fast boot it no longer is by the
time the panel registers.

The size and the colour limit are checked so a wrong image fails the build
instead of drawing garbage. Reads 8-bit RGB or RGBA PNGs without
interlacing, with no PIL.
"""
import struct
import sys
import zlib

WIDTH = HEIGHT = 240
MAX_COLOURS = 224
CHANNELS = {2: 3, 6: 4}


def paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def read_png(path):
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        sys.exit(f"{path}: not a PNG")

    pos, idat, header = 8, b"", None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            idat += body

    width, height, depth, colour, _, _, interlace = header
    if depth != 8 or colour not in CHANNELS or interlace:
        sys.exit(f"{path}: need 8-bit RGB or RGBA without interlacing")

    bpp = CHANNELS[colour]
    stride = width * bpp
    raw = zlib.decompress(idat)
    prev = bytearray(stride)
    pixels = []
    for y in range(height):
        start = y * (stride + 1)
        kind = raw[start]
        line = bytearray(raw[start + 1:start + 1 + stride])
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if kind == 1:
                line[x] = (line[x] + a) & 255
            elif kind == 2:
                line[x] = (line[x] + b) & 255
            elif kind == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif kind == 4:
                line[x] = (line[x] + paeth(a, b, c)) & 255
        pixels += [tuple(line[x:x + 3]) for x in range(0, stride, bpp)]
        prev = line
    return width, height, pixels


def write_ppm(dst, width, height, pixels):
    with open(dst, "w") as out:
        out.write(f"P3\n{width} {height}\n255\n")
        for y in range(height):
            row = pixels[y * width:(y + 1) * width]
            out.write(" ".join(f"{r} {g} {b}" for r, g, b in row) + "\n")


def write_fb(dst, width, height, pixels):
    raw = bytearray()
    for r, g, b in pixels:
        raw += struct.pack("<H", (r >> 3) << 11 | (g >> 2) << 5 | (b >> 3))
    with open(dst, "wb") as out:
        out.write(raw)


WRITERS = {"ppm": write_ppm, "fb": write_fb}


def main(kind, src, dst):
    width, height, pixels = read_png(src)
    if (width, height) != (WIDTH, HEIGHT):
        sys.exit(f"{src}: {width}x{height}, the panel is {WIDTH}x{HEIGHT}")
    colours = len(set(pixels))
    if colours > MAX_COLOURS:
        sys.exit(f"{src}: {colours} colours, a clut224 logo takes {MAX_COLOURS}")

    WRITERS[kind](dst, width, height, pixels)


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in WRITERS:
        sys.exit(__doc__)
    main(*sys.argv[1:])
