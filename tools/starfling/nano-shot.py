#!/usr/bin/env python3
"""The RG Nano's screen to a PNG, over adb.

    tools/starfling/nano-shot.py out.png

/dev/fb0 (fb_st7789v) reads back as the 240x240 RGB565 page the panel
shows. adbd here has no exec-out, so the frame is copied to /tmp on the
device and pulled through a Windows folder (adb.exe takes Windows paths).
Plain zlib, no PIL.

After plorpOS tools/nano-shot.py (MIT, (c) 2026 Eric Reinsmidt and
(c) 2026 Thwonp).
"""
import os
import struct
import subprocess
import sys
import zlib

ADB = os.environ.get("ADB", "/mnt/c/platform-tools/adb.exe")
STAGE_WIN = os.environ.get("NANO_SHOT_STAGE", r"C:\Windows\Temp\nano-shot.raw")
W = H = 240


def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data)))


def main(out):
    subprocess.run([ADB, "shell", "cp /dev/fb0 /tmp/nano-shot.raw"], check=True, timeout=15)
    subprocess.run([ADB, "pull", "/tmp/nano-shot.raw", STAGE_WIN], check=True, timeout=15,
                   stdout=subprocess.DEVNULL)
    stage = subprocess.run(["wslpath", "-u", STAGE_WIN], check=True, capture_output=True,
                           text=True).stdout.strip()
    with open(stage, "rb") as f:
        raw = f.read()[:W * H * 2]

    rows = bytearray()
    for y in range(H):
        rows.append(0)
        for x in range(W):
            v = raw[(y * W + x) * 2] | raw[(y * W + x) * 2 + 1] << 8
            rows += bytes(((v >> 11 & 31) * 255 // 31, (v >> 5 & 63) * 255 // 63,
                           (v & 31) * 255 // 31))

    with open(out, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(rows)))
                + chunk(b"IEND", b""))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
