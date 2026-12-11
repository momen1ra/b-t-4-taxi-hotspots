# -*- coding: utf-8 -*-
"""Render docs/screenshots/terminal.png - a real `make run` transcript."""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "screenshots", "terminal.png")

TRANSCRIPT = r"""$ make run
== 1/3 serial baseline ==
[serial] trips=245,918 hotspots=120
[serial] load=0.14s compute=0.23s total=0.36s
[serial] wrote /project/benchmarks/out/serial_sample.csv
== 2/3 distributed (cluster) ==
[spark] trips=245,918 hotspots=120 cells=2851
[spark] session=3.63s read+join=15.50s shuffle+group=6.48s total=25.62s
[spark] wrote /project/benchmarks/out/distributed_sample.csv
== 3/3 correctness ==
[1/2] running serial baseline ...
[2/2] running distributed version ...
       serial trips   = 245,918
       distributed trips = 245,918
       rows: serial=120 distributed=120
PASS
$ _"""


def main():
    mono = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 20)
    bold = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 20)
    lines = TRANSCRIPT.split("\n")

    pad, lh = 26, 30
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    tw = max(probe.textlength(ln, font=mono) for ln in lines)
    W = int(tw + pad * 2)
    H = lh * len(lines) + pad * 2 + 46

    img = Image.new("RGB", (W, H), (24, 26, 32))
    d = ImageDraw.Draw(img)
    # title bar
    d.rectangle([0, 0, W, 46], fill=(40, 44, 54))
    for i, col in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([16 + i * 26, 17, 30 + i * 26, 31], fill=col)
    d.text((W / 2, 23), "job — make run — 100×30", font=mono,
           fill=(170, 176, 190), anchor="mm")

    y = 46 + pad
    for ln in lines:
        if ln.startswith("$"):
            d.text((pad, y), ln[:2], font=bold, fill=(120, 220, 130))
            d.text((pad + 20, y), ln[2:], font=bold, fill=(235, 238, 245))
        elif ln.startswith("PASS"):
            d.text((pad, y), ln, font=bold, fill=(120, 220, 130))
        elif ln.startswith("[spark]"):
            d.text((pad, y), ln, font=mono, fill=(150, 160, 245))
        elif ln.startswith("[serial]"):
            d.text((pad, y), ln, font=mono, fill=(255, 170, 120))
        elif ln.startswith("=="):
            d.text((pad, y), ln, font=bold, fill=(255, 200, 90))
        else:
            d.text((pad, y), ln, font=mono, fill=(200, 204, 214))
        y += lh

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT)
    print("wrote", OUT, img.size)


if __name__ == "__main__":
    main()
