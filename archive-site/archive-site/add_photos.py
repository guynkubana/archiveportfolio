#!/usr/bin/env python3
"""
Add or remove photos on the site.

  python add_photos.py <folder> <photo> [<photo> ...]     add photos
  python add_photos.py remove <folder> <file> [<file>]    remove photos, e.g. 01.jpg

  folders: due, grohtesk, duebydrew

The FIRST photo in a folder sets the shape (ratio) for that whole folder:
every other photo is shown fitted to it. If you remove the first photo, the
next one becomes the new reference automatically.

Photos are saved to images/<folder>/ and the list in index.html is updated.
Big photos are scaled down (longest side 2000px) and saved as JPEG.

Needs Pillow once:  pip install pillow
"""
import re, sys, pathlib
from PIL import Image, ImageOps

MAX = 2000
ROOT = pathlib.Path(__file__).resolve().parent
HTML = ROOT / "index.html"


def find(html, fid):
    m = re.search(r'(\{id:"%s".*?items:\[)(.*?)(\]\})' % re.escape(fid), html, re.S)
    if not m:
        ids = re.findall(r'\{id:"([^"]+)"', html)
        print('No folder called "%s". Folders: %s' % (fid, ", ".join(ids)))
        sys.exit(1)
    return m


def lines(body):
    return [l.strip().rstrip(",") for l in body.split("\n") if l.strip().rstrip(",")]


def put(html, m, items):
    body = ",\n".join(items)
    return html[:m.start()] + m.group(1) + ("\n" + body + "\n" if body else "") + m.group(3) + html[m.end():]


def add(fid, files):
    html = HTML.read_text(encoding="utf-8")
    m = find(html, fid)
    out = ROOT / "images" / fid
    out.mkdir(parents=True, exist_ok=True)
    n = max([int(p.stem) for p in out.glob("*.jpg") if p.stem.isdigit()] or [0])
    items, added = lines(m.group(2)), 0
    for f in files:
        try:
            im = Image.open(f)
        except Exception as e:
            print("skipped %s (%s)" % (f, e))
            continue
        im = ImageOps.exif_transpose(im).convert("RGB")
        if max(im.size) > MAX:
            im.thumbnail((MAX, MAX), Image.LANCZOS)
        n += 1
        name = "%02d.jpg" % n
        im.save(out / name, "JPEG", quality=85, optimize=True, progressive=True)
        items.append('{type:"img",src:"images/%s/%s"}' % (fid, name))
        added += 1
        print("added images/%s/%s" % (fid, name))
    if not added:
        sys.exit(1)
    HTML.write_text(put(html, m, items), encoding="utf-8")
    print("done: %d photo(s) added to %s" % (added, fid))


def remove(fid, names):
    html = HTML.read_text(encoding="utf-8")
    m = find(html, fid)
    items = lines(m.group(2))
    for name in names:
        src = "images/%s/%s" % (fid, pathlib.Path(name).name)
        keep = [i for i in items if src not in i]
        if len(keep) == len(items):
            print("not in the list: %s" % src)
            continue
        items = keep
        f = ROOT / src
        if f.exists():
            f.unlink()
        print("removed %s" % src)
    HTML.write_text(put(html, m, items), encoding="utf-8")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "remove":
        remove(a[1], a[2:])
    elif len(a) >= 2 and a[0] != "remove":
        add(a[0], a[1:])
    else:
        print(__doc__)
        sys.exit(1)
