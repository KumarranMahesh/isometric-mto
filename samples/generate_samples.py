"""Draw small synthetic piping isometrics for testing the app.

These are not CAD-accurate; they carry the features the pipeline cares about:
an isometric route (30 deg / vertical), a few symbols (elbow, tee, reducer,
flange pair, gate valve), a line number, a title block and a small BOM table.
Rendered with PIL so there is no SVG/CAD dependency. Run:  python generate_samples.py
"""

from __future__ import annotations

import math
from PIL import Image, ImageDraw, ImageFont

W, H = 1000, 720
INK = (17, 17, 17)
GREY = (90, 90, 90)
LW = 3

COS30 = math.cos(math.radians(30))
SIN30 = math.sin(math.radians(30))


def _font(size: int):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    ):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def right(p, L):   return (p[0] + L * COS30, p[1] - L * SIN30)
def left(p, L):    return (p[0] - L * COS30, p[1] - L * SIN30)
def down_r(p, L):  return (p[0] + L * COS30, p[1] + L * SIN30)
def up(p, L):      return (p[0], p[1] - L)


def seg(d, a, b):
    d.line([a, b], fill=INK, width=LW)


def midpoint(a, b):
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def flange(d, center, a, b):
    """Two ticks perpendicular to segment a->b at center."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1
    px, py = -dy / n, dx / n
    for off in (-6, 6):
        cx, cy = center[0] + px * 0 + (dx / n) * off, center[1] + py * 0 + (dy / n) * off
        d.line([(cx - px * 14, cy - py * 14), (cx + px * 14, cy + py * 14)], fill=INK, width=LW)


def gate_valve(d, center, a, b):
    """Bowtie: two triangles meeting at the run centre."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n           # along pipe
    px, py = -uy, ux                  # perpendicular
    s, t = 20, 13
    left_pt = (center[0] - ux * s, center[1] - uy * s)
    right_pt = (center[0] + ux * s, center[1] + uy * s)
    d.polygon([left_pt,
               (center[0] - px * t, center[1] - py * t),
               (center[0] + px * t, center[1] + py * t)], outline=INK, width=LW)
    d.polygon([right_pt,
               (center[0] - px * t, center[1] - py * t),
               (center[0] + px * t, center[1] + py * t)], outline=INK, width=LW)


def dim(d, a, b, text, f):
    m = midpoint(a, b)
    d.text((m[0] + 6, m[1] - 18), text, fill=GREY, font=f)


def north_arrow(d, x, y, f):
    d.line([(x, y + 26), (x, y - 4)], fill=INK, width=2)
    d.polygon([(x, y - 12), (x - 6, y - 2), (x + 6, y - 2)], fill=INK)
    d.text((x - 4, y + 28), "N", fill=INK, font=f)


def title_block(d, rows, f, fb):
    x0, y0, x1, y1 = 660, 560, 985, 705
    d.rectangle([x0, y0, x1, y1], outline=INK, width=2)
    y = y0
    for i, (k, v) in enumerate(rows):
        yy = y0 + 24 * (i + 1)
        d.line([(x0, y0 + 24 * i), (x1, y0 + 24 * i)], fill=INK, width=1)
        d.text((x0 + 8, y0 + 24 * i + 5), k, fill=GREY, font=f)
        d.text((x0 + 150, y0 + 24 * i + 5), v, fill=INK, font=fb)


def bom_table(d, rows, f, fb):
    x0, y0 = 660, 40
    d.text((x0, y0 - 22), "BILL OF MATERIAL", fill=INK, font=fb)
    col = [x0, x0 + 40, x0 + 210, x0 + 265, x0 + 325]
    d.rectangle([x0, y0, col[-1], y0 + 20 * (len(rows) + 1)], outline=INK, width=1)
    header = ["#", "DESCRIPTION", "SIZE", "QTY"]
    for c, htext in zip(col, header):
        d.text((c + 4, y0 + 4), htext, fill=GREY, font=f)
    for i, r in enumerate(rows, start=1):
        yy = y0 + 20 * i
        d.line([(x0, yy), (col[-1], yy)], fill=(200, 200, 200), width=1)
        for c, val in zip(col, r):
            d.text((c + 4, yy + 4), val, fill=INK, font=f)


def build_sheet_1() -> Image.Image:
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    f = _font(13); fb = _font(14); big = _font(16)

    # Route: start low-left, run right-up, elbow, vertical up, elbow, run left-up
    p0 = (90, 430)
    p1 = right(p0, 240)          # run 1 (with flanged gate valve)
    p2 = up(p1, 150)             # vertical riser
    p3 = left(p2, 200)           # run 2 (with reducer + tee branch)
    seg(d, p0, p1); seg(d, p1, p2); seg(d, p2, p3)

    # flanged gate valve on run 1
    vc = midpoint(p0, p1)
    flange(d, right(p0, 70), p0, p1)
    gate_valve(d, vc, p0, p1)
    flange(d, right(p0, 170), p0, p1)

    # reducer on run 2 (draw a short trapezoid)
    rc = midpoint(p2, p3)
    d.line([(rc[0] - 16, rc[1] - 10), (rc[0] + 16, rc[1] - 5)], fill=INK, width=LW)
    d.line([(rc[0] - 16, rc[1] + 10), (rc[0] + 16, rc[1] + 5)], fill=INK, width=LW)

    # tee branch off run 2 going down-right
    tp = left(p2, 60)
    tb = down_r(tp, 70)
    seg(d, tp, tb)
    flange(d, midpoint(tp, tb), tp, tb)

    # dimensions
    dim(d, p0, p1, "2500", f)
    dim(d, p1, p2, "1800", f)
    dim(d, p2, p3, "2100", f)
    d.text((p2[0] - 40, p2[1] - 40), "EL +104500", fill=GREY, font=f)

    # field weld marker
    fw = right(p2, 0)
    d.text((p1[0] + 6, p1[1] - 4), "FW", fill=INK, font=fb)

    north_arrow(d, 120, 90, big)
    d.text((40, 30), '6"-P-1501-A1A-IH', fill=INK, font=big)

    bom_table(d, [
        ("1", 'Pipe SMLS SCH40 A106-B', '6"', "-"),
        ("2", 'Elbow 90 LR BW B16.9', '6"', "2"),
        ("3", 'Tee Equal BW B16.9', '6"', "1"),
        ("4", 'Reducer Conc BW', '6x4"', "1"),
        ("5", 'Flange WN RF CL150', '6"', "4"),
        ("6", 'Gate Valve FLGD CL150', '6"', "1"),
    ], f, fb)

    title_block(d, [
        ("DRAWING", "ISO-1501-01"),
        ("REV", "2"),
        ("LINE", '6"-P-1501-A1A-IH'),
        ("SERVICE", "PROCESS"),
        ("SHEET", "1 OF 1"),
    ], f, fb)
    return img


def build_sheet_2() -> Image.Image:
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    f = _font(13); fb = _font(14); big = _font(16)

    p0 = (120, 500)
    p1 = right(p0, 300)
    p2 = up(p1, 120)
    p3 = right(p2, 180)
    seg(d, p0, p1); seg(d, p1, p2); seg(d, p2, p3)

    flange(d, right(p0, 60), p0, p1)
    flange(d, right(p2, 90), p2, p3)
    gate_valve(d, midpoint(p2, p3), p2, p3)

    dim(d, p0, p1, "3200", f)
    dim(d, p1, p2, "1400", f)
    dim(d, p2, p3, "1900", f)

    north_arrow(d, 130, 110, big)
    d.text((40, 40), '4"-P-2203-A1A-NI', fill=INK, font=big)

    bom_table(d, [
        ("1", 'Pipe SMLS SCH40 A106-B', '4"', "-"),
        ("2", 'Elbow 90 LR BW B16.9', '4"', "2"),
        ("3", 'Flange WN RF CL150', '4"', "2"),
        ("4", 'Gate Valve FLGD CL150', '4"', "1"),
    ], f, fb)

    title_block(d, [
        ("DRAWING", "ISO-2203-01"),
        ("REV", "1"),
        ("LINE", '4"-P-2203-A1A-NI'),
        ("SERVICE", "PROCESS"),
        ("SHEET", "1 OF 1"),
    ], f, fb)
    return img


if __name__ == "__main__":
    build_sheet_1().save("sample_iso_1.png", optimize=True)
    build_sheet_2().save("sample_iso_2.png", optimize=True)
    print("wrote sample_iso_1.png, sample_iso_2.png")
