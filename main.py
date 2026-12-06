#!/usr/bin/env python3
"""news-image-20261206-v1: copy the front-page image to the output dir.

The entry image (entry.png) sits beside this file. The program copies it
byte for byte to MAKEFUN_OUTPUT_DIR/entry.png (or /output when the
variable is unset), after checking the source really is a whole PNG of
the size the rules allow, and then checks the copy matches the source
exactly. No network, no drawing at run time: the image is already drawn
and stored in the repository. Standard library only.
"""
import hashlib
import os
import shutil
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "entry.png")
OUT = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1048576  # the rules allow at most 1 MiB
MAX_PIXELS = 1024    # and at most 1024 by 1024 pixels


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_png(data):
    """Fail loudly unless data is a whole PNG within the size caps.

    Walks the chunk chain from IHDR to IEND, verifying each chunk's
    length stays inside the file and its CRC matches, so a truncated or
    corrupt PNG is refused instead of copied.
    """
    if len(data) > MAX_BYTES:
        sys.exit(f"entry.png is {len(data)} bytes, over the 1 MiB cap")
    if data[:8] != PNG_MAGIC:
        sys.exit("entry.png is not a PNG (missing PNG magic)")
    if len(data) < 33 or data[12:16] != b"IHDR":
        sys.exit("entry.png has no IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if width > MAX_PIXELS or height > MAX_PIXELS:
        sys.exit(f"entry.png is {width}x{height}, over the 1024x1024 cap")
    pos = 8
    seen_iend = False
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        end = pos + 12 + length
        if end > len(data):
            sys.exit(f"entry.png is truncated inside its {ctype!r} chunk")
        crc_stored = struct.unpack(">I", data[end - 4:end])[0]
        crc_actual = zlib.crc32(data[pos + 4:end - 4]) & 0xFFFFFFFF
        if crc_stored != crc_actual:
            sys.exit(f"entry.png has a bad CRC in its {ctype!r} chunk")
        pos = end
        if ctype == b"IEND":
            seen_iend = True
            break
    if not seen_iend:
        sys.exit("entry.png is not a whole PNG (missing IEND chunk)")
    if pos != len(data):
        sys.exit("entry.png has trailing bytes after its IEND chunk")
    return width, height


def main():
    with open(SRC, "rb") as f:
        data = f.read()
    width, height = check_png(data)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    shutil.copyfile(SRC, OUT)
    if sha256(SRC) != sha256(OUT):
        sys.exit("copied entry.png does not match the source")
    print(f"wrote {OUT} ({width}x{height}, {len(data)} bytes)")


if __name__ == "__main__":
    main()
