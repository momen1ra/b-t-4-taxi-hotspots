# -*- coding: utf-8 -*-
"""Draw docs/architecture.png: the 5-container cluster + data flow."""
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "architecture.png")

INK = (21, 19, 17)
BRICK = (200, 55, 30)
PANEL = (251, 250, 248)
SOFT = (87, 82, 76)
BLUE = (92, 96, 174)


def font(size, bold=False):
    name = "segoeuib.ttf" if bold else "segoeui.ttf"
    p = os.path.join(r"C:\Windows\Fonts", name)
    if os.path.exists(p):
        return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def box(d, xy, title, sub=None, outline=INK, wide=3):
    d.rounded_rectangle(xy, radius=14, fill=PANEL, outline=outline, width=wide)
    x0, y0, x1, y1 = xy
    tf, sf = font(25, True), font(17)
    tw = d.textlength(title, font=tf)
    d.text(((x0 + x1 - tw) / 2, y0 + 14), title, font=tf, fill=INK)
    if sub:
        ty = y0 + 50
        for ln in sub.split("\n"):
            lw = d.textlength(ln, font=sf)
            d.text(((x0 + x1 - lw) / 2, ty), ln, font=sf, fill=SOFT)
            ty += 23


def arrow(d, p0, p1, color=INK, width=4, label=None):
    d.line([p0, p1], fill=color, width=width)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    for s in (0.4, -0.4):
        a = ang + s + (math.pi if s > 0 else 0)
        d.line([p1, (p1[0] + 20 * math.cos(a), p1[1] + 20 * math.sin(a))],
               fill=color, width=width)
    if label:
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        f = font(16, True)
        w = d.textlength(label, font=f)
        d.rectangle([mx - w / 2 - 6, my - 27, mx + w / 2 + 6, my - 5],
                    fill=(255, 255, 255))
        d.text((mx - w / 2, my - 25), label, font=f, fill=BRICK)


def main():
    W, H = 1500, 950
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.text((60, 32), "Architecture — 1 master + 4 workers + job container",
           font=font(29, True), fill=INK)

    # job container (left top)
    box(d, (60, 100, 430, 310), "job (this repo)",
        "spark-submit / serial run\n"
        "reads data/ (sample or 3 months)\n"
        "collects 120 hotspot rows",
        outline=BLUE, wide=4)

    # master (center top)
    box(d, (560, 100, 940, 240), "spark-master :7077",
        "schedules tasks - tracks workers\nUI: localhost:8080")

    # workers (right column)
    wy = 100
    for i in range(1, 5):
        box(d, (1080, wy, 1440, wy + 115), f"spark-worker-{i}",
            "1 core - 2 GB - runs groupBy")
        arrow(d, (945, 170), (1075, wy + 57), color=SOFT, width=3)
        wy += 133

    # data source (left mid)
    box(d, (60, 395, 430, 525), "data/",
        "raw/ 3 months parquet (145 MB)\n"
        "sample/ 250k rows (committed)")
    arrow(d, (245, 390), (245, 315), color=SOFT, width=3, label="read")

    # job -> master
    arrow(d, (435, 190), (555, 175), label="submit")

    # the shuffle box (center, does NOT touch workers: x ends at 1040)
    d.rounded_rectangle((560, 320, 1040, 645), radius=14,
                        outline=BRICK, width=4)
    d.text((582, 340), "The distributed step:", font=font(23, True),
           fill=BRICK)
    d.text((582, 372), "groupBy shuffle", font=font(23, True), fill=BRICK)
    sf = font(17)
    ty = 412
    for ln in (
        "every trip record is sent over the",
        "network to the worker that owns its",
        "(hour, cell) key:",
        "",
        "  count for (-7379_4063, 18) -> owner",
        "  input split per parquet file, then",
        "  200 shuffle partitions",
        "",
        "120 rows (5 cells x 24 hours) come",
        "back to the driver with collect()",
    ):
        d.text((582, ty), ln, font=sf, fill=INK if not ln.startswith("  ")
               else SOFT)
        ty += 24
    arrow(d, (435, 285), (555, 360), color=BRICK, width=3, label="groupBy")

    # output (left bottom)
    box(d, (60, 610, 430, 745), "output",
        "benchmarks/out/*.csv\n"
        "benchmarks/results.csv + speedup.png")
    arrow(d, (555, 600), (435, 675), color=SOFT, width=3, label="write")

    # footer
    d.text((560, 700), "All containers live in docker-compose.yml — "
           "one command starts the cluster:", font=font(17), fill=SOFT)
    d.text((560, 730), "docker compose up -d --build", font=font(19, True),
           fill=INK)

    img.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
