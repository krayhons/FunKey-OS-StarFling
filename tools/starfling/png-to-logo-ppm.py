#!/usr/bin/env python3
"""Turn a PNG into the plain PPM the kernel's boot logo is built from.

    tools/starfling/png-to-logo-ppm.py logo.png out.ppm

The kernel's pnmtologo takes plain (P3) PPM with at most 224 colours for a
clut224 logo, and the RG Nano's panel is 240x240. Both are checked here so
a wrong image fails the build instead of drawing garbage. Reads 8-bit RGB
or RGBA PNGs without interlacing, with no PIL. Run by the linux post-patch
hook in FunKey/external.mk.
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


def main(src, dst):
    width, height, pixels = read_png(src)
    if (width, height) != (WIDTH, HEIGHT):
        sys.exit(f"{src}: {width}x{height}, the panel is {WIDTH}x{HEIGHT}")
    colours = len(set(pixels))
    if colours > MAX_COLOURS:
        sys.exit(f"{src}: {colours} colours, a clut224 logo takes {MAX_COLOURS}")

    with open(dst, "w") as out:
        out.write(f"P3\n{width} {height}\n255\n")
        for y in range(height):
            row = pixels[y * width:(y + 1) * width]
            out.write(" ".join(f"{r} {g} {b}" for r, g, b in row) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
