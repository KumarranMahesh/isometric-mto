"""Static render of the results screen for the README.

Runs the real pipeline on samples/sample_iso_1.png and lays the output out in
the app's Swiss style using PIL. It is a static render, not a browser capture,
so the numbers are genuine pipeline output but the layout is approximate.
Run:  python screenshots/render_screenshot.py
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.pipeline import get_processor          # noqa: E402
from app.pipeline.preprocess import normalize    # noqa: E402
from app.pipeline.reconciliation import reconcile # noqa: E402

INK = (17, 17, 17); RED = (225, 6, 0); MUT = (107, 107, 107)
FAINT = (230, 230, 230); DERIVED = (244, 244, 242)


def font(sz, bold=False, mono=False):
    base = "/usr/share/fonts/truetype/dejavu/"
    name = "DejaVuSansMono.ttf" if mono else ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
    try:
        return ImageFont.truetype(base + name, sz)
    except OSError:
        return ImageFont.load_default()


def run_pipeline():
    data = (ROOT / "samples" / "sample_iso_1.png").read_bytes()
    png, mime, warns = normalize(data, "image/png")
    res = reconcile(get_processor().extract(png, mime, "sample_iso_1.png"))
    res.warnings.extend(warns)
    return res


def main():
    res = run_pipeline()
    W, H = 1180, 900
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    M = 40

    # masthead
    d.text((M, 30), "ISOMETRIC → MTO", font=font(30, bold=True), fill=INK)
    d.text((W - 320, 40), "PIPING DRAWING · MATERIAL TAKE-OFF", font=font(11), fill=MUT)
    d.line([(M, 78), (W - M, 78)], fill=INK, width=3)

    # mock banner
    d.rectangle([M, 92, W - M, 128], fill=(255, 250, 240))
    d.rectangle([M, 92, M + 4, 128], fill=(181, 137, 0))
    d.text((M + 14, 101), "Mock pipeline (no GEMINI_API_KEY). Figures are a realistic sample, not read from the drawing.",
           font=font(12), fill=INK)

    # left column: drawing + meta
    lx = M
    d.text((lx, 150), "DRAWING", font=font(11), fill=MUT); d.line([(lx, 168), (lx + 380, 168)], fill=INK)
    thumb = Image.open(ROOT / "samples" / "sample_iso_1.png").convert("RGB")
    tw = 380; th = int(thumb.height * tw / thumb.width)
    thumb = thumb.resize((tw, th))
    img.paste(thumb, (lx, 180))
    d.rectangle([lx, 180, lx + tw, 180 + th], outline=INK)

    my = 180 + th + 28
    d.text((lx, my), "METADATA", font=font(11), fill=MUT); d.line([(lx, my + 18), (lx + 380, my + 18)], fill=INK)
    meta = res.drawing_meta
    rows = [("LINE NUMBER", meta.line_number), ("DRAWING NO.", meta.drawing_no),
            ("REV", meta.revision), ("SIZE (NPS)", meta.nps),
            ("MATERIAL CLASS", meta.material_class), ("SERVICE", meta.service)]
    gy = my + 28
    for i, (k, v) in enumerate(rows):
        col = i % 2; row = i // 2
        cx = lx + col * 190; cy = gy + row * 46
        d.rectangle([cx, cy, cx + 190, cy + 46], outline=FAINT)
        d.text((cx + 8, cy + 6), k, font=font(9), fill=MUT)
        d.text((cx + 8, cy + 20), v or "—", font=font(13, mono=True), fill=INK)

    # right column: summary chips + table
    rx = lx + 420
    d.text((rx, 150), "SUMMARY", font=font(11), fill=MUT); d.line([(rx, 168), (W - M, 168)], fill=INK)
    s = res.summary
    chips = [(f"{s.total_pipe_length_m}", "PIPE (M)"), (f"{s.fittings}", "FITTINGS"),
             (f"{s.flanges}", "FLANGES"), (f"{s.valves}", "VALVES"),
             (f"{s.gaskets}/{s.bolt_sets}", "GASKET/BOLT"), (f"{s.field_welds}", "FIELD WELDS")]
    cw = (W - M - rx) / 6
    for i, (n, l) in enumerate(chips):
        cx = rx + i * cw
        d.rectangle([cx, 180, cx + cw, 250], outline=FAINT)
        d.text((cx + 10, 190), n, font=font(24, mono=True), fill=INK)
        d.text((cx + 10, 228), l, font=font(9), fill=MUT)

    ty = 275
    d.text((rx, ty), f"MATERIAL TAKE-OFF — {len(res.items)} ITEMS", font=font(11), fill=MUT)
    d.line([(rx, ty + 18), (W - M, ty + 18)], fill=INK, width=2)
    cols = [rx, rx + 26, rx + 66, rx + 300, rx + 350, rx + 430]
    hdr = ["#", "CAT", "DESCRIPTION", "SIZE", "QTY", "UNIT"]
    yy = ty + 26
    for c, htext in zip(cols, hdr):
        d.text((c, yy), htext, font=font(9), fill=MUT)
    yy += 22
    for it in res.items:
        if it.derived:
            d.rectangle([rx, yy - 2, W - M, yy + 22], fill=DERIVED)
        d.text((cols[0], yy), str(it.item_no), font=font(11, mono=True), fill=INK)
        d.text((cols[1], yy), it.category.value[:4], font=font(10, mono=True, bold=True), fill=INK)
        desc = it.description if len(it.description) < 42 else it.description[:40] + "…"
        d.text((cols[2], yy), desc, font=font(11), fill=INK)
        d.text((cols[3], yy), it.size_nps, font=font(11), fill=INK)
        d.text((cols[4], yy), str(it.quantity), font=font(11, mono=True), fill=INK)
        d.text((cols[5], yy), it.unit.value, font=font(11), fill=INK)
        if it.derived:
            d.text((cols[1] + 42, yy + 2), "derived", font=font(8), fill=MUT)
        d.line([(rx, yy + 22), (W - M, yy + 22)], fill=FAINT)
        yy += 26

    # toolbar
    yy += 16
    d.rectangle([rx, yy, rx + 130, yy + 34], outline=INK)
    d.text((rx + 16, yy + 10), "NEW DRAWING", font=font(11), fill=INK)
    d.rectangle([W - M - 120, yy, W - M, yy + 34], fill=INK)
    d.text((W - M - 104, yy + 10), "EXPORT CSV", font=font(11), fill=(255, 255, 255))

    out = ROOT / "screenshots" / "app_results.png"
    img.save(out, optimize=True)
    print("wrote", out.name, "-", out.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
