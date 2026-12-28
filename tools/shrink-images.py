#!/usr/bin/env python3
"""Shrinks big pictures so your pages load fast.

    python3 tools/shrink-images.py                 (shrinks everything in assets/images)
    python3 tools/shrink-images.py path/to/folder  (or a folder / file you name)

Needs Pillow once:  pip install pillow

What it does to a picture that is wider than 1600 pixels or bigger than 300 KB:
  - scales it down to at most 1600 pixels wide
  - re-saves it at a good quality (JPEG 82)
  - fixes sideways phone photos and removes hidden metadata such as GPS location
Small pictures are left alone, so running it again is safe.

**I did not build this. I had Claude do this.** -Scoin0
"""
import sys
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:
    sys.exit("This needs Pillow. Install it with:  pip install pillow")

MAX_WIDTH = 1600
JPEG_QUALITY = 82
BIG_FILE = 300 * 1024        # files bigger than this get re-saved even if narrow
MIN_SAVING = 0.15            # ...but only kept if at least 15% smaller
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
LEAVE_ALONE = {"social-default.png"}   # the link-preview picture is already the right size


def kb(n):
    return "%d KB" % round(n / 1024)


def shrink(path):
    before = path.stat().st_size
    with Image.open(path) as im:
        fmt = (im.format or "").upper()
        width = im.size[0]
        too_wide = width > MAX_WIDTH
        if not too_wide and before <= BIG_FILE:
            return None
        im = ImageOps.exif_transpose(im)
        if im.size[0] > MAX_WIDTH:
            height = round(im.size[1] * MAX_WIDTH / im.size[0])
            im = im.resize((MAX_WIDTH, height), Image.LANCZOS)
        tmp = path.with_name(path.name + ".tmp")
        if fmt == "JPEG":
            im.convert("RGB").save(tmp, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
        elif fmt == "PNG":
            im.save(tmp, "PNG", optimize=True)
        elif fmt == "WEBP":
            im.save(tmp, "WEBP", quality=JPEG_QUALITY)
        else:
            return None
    after = tmp.stat().st_size
    if not too_wide and after > before * (1 - MIN_SAVING):
        tmp.unlink()
        return None
    if after >= before and not too_wide:
        tmp.unlink()
        return None
    tmp.replace(path)
    return before, after


def main():
    targets = [Path(a) for a in sys.argv[1:]] or [Path("assets/images")]
    files = []
    for t in targets:
        if t.is_dir():
            files += sorted(p for p in t.rglob("*") if p.suffix.lower() in EXTENSIONS)
        elif t.is_file():
            files.append(t)
        else:
            sys.exit("Can't find: %s" % t)
    saved = changed = 0
    for f in files:
        if f.name in LEAVE_ALONE:
            continue
        try:
            result = shrink(f)
        except Exception as e:
            print("  skipped %s (%s)" % (f, e))
            continue
        if result:
            changed += 1
            saved += result[0] - result[1]
            print("  %s: %s -> %s" % (f, kb(result[0]), kb(result[1])))
    if changed:
        print("Shrunk %d picture(s), saving %s." % (changed, kb(saved)))
    else:
        print("Nothing to shrink: all %d picture(s) are already small." % len(files))


if __name__ == "__main__":
    main()