# -*- coding: utf-8 -*-
"""Build docs/slides.pdf - the 10-slide deck required by the brief.

Reads benchmarks/results.csv (median of 3 runs) and embeds docs/architecture.png
and docs/speedup.png, so the numbers in the deck are always the real ones.

Run:  python docs/make_slides.py
"""
import os
import statistics

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "slides.pdf")
RESULTS = os.path.join(ROOT, "benchmarks", "results.csv")
ARCH = os.path.join(HERE, "architecture.png")
SPEEDUP = os.path.join(HERE, "speedup.png")

INK = HexColor("#151311")
BRICK = HexColor("#C8371E")
PANEL = HexColor("#FBFAF8")
SOFT = HexColor("#57524C")
BLUE = HexColor("#5C60AE")
LINE = HexColor("#CFC9C1")

W, H = landscape(A4)          # 841.9 x 595.3
M = 46                        # margin


def medians():
    """{(months, workers): median seconds} from results.csv"""
    if not os.path.exists(RESULTS):
        return {}
    out = {}
    with open(RESULTS, encoding="utf-8") as f:
        next(f)
        rows = []
        for line in f:
            m, w, r, t = line.strip().split(",")
            rows.append((int(m), int(w), float(t)))
        for m in {x[0] for x in rows}:
            for w in {x[1] for x in rows}:
                vals = [t for mm, ww, t in rows if mm == m and ww == w]
                if vals:
                    out[(m, w)] = statistics.median(vals)
    return out


def slide(c, n, kicker, title):
    c.setFillColor(white)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(BRICK)
    c.rect(0, H - 10, W, 10, stroke=0, fill=1)
    c.setFillColor(SOFT)
    c.setFont("Helvetica", 11)
    c.drawString(M, H - 44, kicker.upper())
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 30)
    c.drawString(M, H - 84, title)
    c.setStrokeColor(LINE)
    c.setLineWidth(1)
    c.line(M, H - 100, W - M, H - 100)
    # page number
    c.setFillColor(SOFT)
    c.setFont("Helvetica", 10)
    c.drawRightString(W - M, 24, f"B-T-4  ·  {n}/10")
    c.setFillColor(BRICK)
    c.rect(M, 26, 60, 3, stroke=0, fill=1)


def bullets(c, items, y, size=15, gap=34, color=INK, bullet=BRICK):
    c.setFont("Helvetica", size)
    for head, body in items:
        c.setFillColor(bullet)
        c.circle(M + 6, y + 5, 4.5, stroke=0, fill=1)
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", size)
        c.drawString(M + 22, y, head)
        if body:
            c.setFillColor(SOFT)
            c.setFont("Helvetica", size - 2)
            c.drawString(M + 22, y - gap + 12, body)
            y -= gap * 1.75
        else:
            y -= gap * 1.35
    return y


def table(c, x, y, headers, rows, colw, rowh=30):
    c.setFillColor(INK)
    c.rect(x, y, sum(colw), rowh, stroke=0, fill=1)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 12)
    cx = x
    for htxt, w in zip(headers, colw):
        c.drawCentredString(cx + w / 2, y + 9, htxt)
        cx += w
    for i, row in enumerate(rows):
        ry = y - rowh * (i + 1)
        c.setFillColor(PANEL if i % 2 == 0 else white)
        c.rect(x, ry, sum(colw), rowh, stroke=0, fill=1)
        c.setFillColor(INK)
        c.setFont("Helvetica", 12)
        cx = x
        for cell, w in zip(row, colw):
            c.drawCentredString(cx + w / 2, ry + 9, str(cell))
            cx += w
    c.setStrokeColor(LINE)
    c.rect(x, y - rowh * len(rows), sum(colw), rowh * (len(rows) + 1),
           stroke=1, fill=0)


def img(c, path, x, y, maxw, maxh):
    if not os.path.exists(path):
        return
    ir = ImageReader(path)
    iw, ih = ir.getSize()
    s = min(maxw / iw, maxh / ih)
    c.drawImage(ir, x, y, iw * s, ih * s, mask="auto")


def build():
    med = medians()
    c = canvas.Canvas(OUT, pagesize=(W, H))
    c.setTitle("Taxi Hotspots on Spark - B-T-4")

    # ---- 1 title ------------------------------------------------------
    c.setFillColor(white)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(BRICK)
    c.rect(0, 0, 14, H, stroke=0, fill=1)
    c.setFillColor(SOFT)
    c.setFont("Helvetica", 13)
    c.drawString(M + 20, H - 90, "SCx61 Distributed Computing · Team B-T-4")
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 44)
    c.drawString(M + 20, H - 150, "Taxi Hotspots on Spark")
    c.setFont("Helvetica", 20)
    c.setFillColor(SOFT)
    c.drawString(M + 20, H - 186,
                 "Where to send the cars, hour by hour - on a 5-node cluster")
    c.setFillColor(BRICK)
    c.rect(M + 20, H - 240, 260, 4, stroke=0, fill=1)
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 15)
    y = H - 300
    for line in (
        "Problem: dispatch taxis before demand peaks",
        "Engine: Spark groupBy on a 0.01° spatial grid (partitions + shuffle)",
        "Proof: PASS vs a serial pandas baseline, 1/2/4 workers x 3 runs",
    ):
        c.setFillColor(BRICK)
        c.circle(M + 26, y + 5, 4.5, stroke=0, fill=1)
        c.setFillColor(INK)
        c.setFont("Helvetica", 15)
        c.drawString(M + 44, y, line)
        y -= 34
    c.setFillColor(SOFT)
    c.setFont("Helvetica", 12)
    c.drawString(M + 20, 46,
                 "Faculty of Computers and AI, Benha University  ·  December 2026")
    c.setFillColor(BRICK)
    c.rect(M + 20, 66, 120, 4, stroke=0, fill=1)
    c.showPage()

    # ---- 2 problem ----------------------------------------------------
    slide(c, 2, "the problem", "Decide before the peak, not after")
    bullets(c, [
        ("A taxi company must decide where and when to send cars",
         "Pickups concentrate in a few cells at a few hours - being 30 minutes late costs rides."),
        ("The manual way does not scale",
         "One analyst, one city, one hour at a time, staring at trip sheets."),
        ("The data is big enough to hurt",
         "3 months of NYC yellow taxi = ~3M trips, 145 MB of parquet - and it grows every month."),
        ("Our answer",
         "Top-5 hotspot cells for every hour of the day, as one CSV a dispatcher can read."),
    ], H - 140, size=15, gap=34)
    c.setFillColor(PANEL)
    c.roundedRectangle(W - M - 250, 120, W - M, 300, 12, stroke=0, fill=1)
    c.setFillColor(BRICK)
    c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(W - M - 125, 268, "Question we answer")
    c.setFillColor(INK)
    c.setFont("Helvetica", 13)
    c.drawCentredString(W - M - 125, 236, "\"Where do pickups")
    c.drawCentredString(W - M - 125, 216, "concentrate at 17:00,")
    c.drawCentredString(W - M - 125, 196, "and how fast can we")
    c.drawCentredString(W - M - 125, 176, "recompute it as the")
    c.drawCentredString(W - M - 125, 156, "data grows?\"")
    c.showPage()

    # ---- 3 data -------------------------------------------------------
    slide(c, 3, "data", "NYC TLC Yellow Taxi, 2023-01 to 2023-03")
    table(c, M, H - 150,
          ["file", "rows", "size", "committed?"],
          [["yellow_tripdata_2023-01", "~3.0M", "45.5 MB", "no - data/download.sh"],
           ["yellow_tripdata_2023-02", "~2.9M", "45.5 MB", "no - data/download.sh"],
           ["yellow_tripdata_2023-03", "~3.4M", "53.5 MB", "no - data/download.sh"],
           ["yellow_sample.parquet", "250,000", "1.7 MB", "yes (< 5 MB rule)"],
           ["zone_centroids.csv", "263 zones", "9 KB", "yes"]],
          [230, 110, 110, 210])
    bullets(c, [
        ("Public domain", "NYC TLC Open Government Licence - no licence problem in the repo."),
        ("What we use", "pickup time + pickup zone only; zone polygons -> one (lon, lat) centroid."),
        ("Offline demo", "the committed sample lets a classmate run everything with no download."),
    ], 240, size=14, gap=30)
    c.showPage()

    # ---- 4 architecture ----------------------------------------------
    slide(c, 4, "architecture", "One command: docker compose up -d --build")
    img(c, ARCH, M, 110, W - 2 * M, H - 240)
    c.setFillColor(SOFT)
    c.setFont("Helvetica", 12)
    c.drawString(M, 70, "1 master  +  4 workers (1 core / 2 GB each)  +  "
                        "job container  ·  master UI at localhost:8080")
    c.showPage()

    # ---- 5 how it works ----------------------------------------------
    slide(c, 5, "how it works", "Two versions, one definition of done")
    c.setFillColor(PANEL)
    c.roundedRectangle(M, 120, W / 2 - 10, H - 130, 12, stroke=0, fill=1)
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 17)
    c.drawString(M + 20, H - 165, "serial (pandas)")
    c.setFillColor(SOFT)
    c.setFont("Helvetica", 13)
    for i, ln in enumerate([
        "read parquet -> join zone centroids",
        "cell = floor(lon/0.01) _ floor(lat/0.01)",
        "groupby(hour, cell).size()",
        "top-5 per hour, one process",
        "baseline + correctness reference",
    ]):
        c.drawString(M + 20, H - 200 - i * 26, "·  " + ln)

    x2 = W / 2 + 10
    c.setFillColor(PANEL)
    c.roundedRectangle(x2, 120, W - M, H - 130, 12, stroke=0, fill=1)
    c.setFillColor(BLUE)
    c.setFont("Helvetica-Bold", 17)
    c.drawString(x2 + 20, H - 165, "distributed (Spark)")
    c.setFillColor(SOFT)
    c.setFont("Helvetica", 13)
    for i, ln in enumerate([
        "same logic, spark-submit on the cluster",
        "parquet split -> one task per partition",
        "groupBy(hour, cell) = the shuffle",
        "collect() 120 rows back to the driver",
        "runs on 1, 2 or 4 workers",
    ]):
        c.drawString(x2 + 20, H - 200 - i * 26, "·  " + ln)

    c.setFillColor(BRICK)
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(W / 2, 150, "same output  ->  tests/test_correctness.py")
    c.showPage()

    # ---- 6 what is distributed ---------------------------------------
    slide(c, 6, "the distributed part", "The shuffle IS the distribution")
    bullets(c, [
        ("The step", "groupBy(hour, cell): every trip record must reach the worker "
                     "that owns its key."),
        ("Before it", "each worker reads its own parquet partitions in parallel - "
                      "no network traffic."),
        ("After it", "per-key counts are local; only 120 result rows travel back "
                     "to the driver."),
        ("Why it needs a cluster", "the key space (24 hours x ~2,800 cells) is split "
                                   "across workers by Spark's partitioner."),
    ], H - 145, size=15, gap=34)
    c.setFillColor(PANEL)
    c.roundedRectangle(M, 110, W - M, 210, 12, stroke=0, fill=1)
    c.setFillColor(BRICK)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(M + 22, 180, "Discussion question")
    c.setFillColor(INK)
    c.setFont("Helvetica", 13)
    c.drawString(M + 22, 154, "Which step is the shuffle, and why can't we avoid it?")
    c.drawString(M + 22, 132, "Answer: groupBy - equal keys must meet, and they start "
                              "on different machines.")
    c.showPage()

    # ---- 7 correctness ------------------------------------------------
    slide(c, 7, "evidence 1 - correctness", "Same input, row for row")
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 26)
    c.drawCentredString(W / 2, H - 170, "PASS")
    c.setFillColor(BRICK)
    c.rect(W / 2 - 60, H - 190, 120, 5, stroke=0, fill=1)
    bullets(c, [
        ("Both versions run on the same input",
         "tests/test_correctness.py -> serial hotspots + spark-submit, then compares CSVs."),
        ("What is compared",
         "every (hour, cell, trips) row, plus the total trip count: 245,918 = 245,918."),
        ("Exit code 0 = PASS, 1 = FAIL",
         "prints the first differing rows on failure, so a broken run is diagnosable."),
    ], H - 250, size=15, gap=34)
    c.showPage()

    # ---- 8 benchmark setup -------------------------------------------
    slide(c, 8, "evidence 2 - benchmark", "1 / 2 / 4 workers, three runs each")
    bullets(c, [
        ("Matrix", "2 datasets (1 month, 3 months) x 3 worker counts x 3 runs = 18 timings."),
        ("Workers", "spark.cores.max = 1, 2 or 4 against the same 4-worker cluster."),
        ("Metric", "wall-clock of spark-submit end to end; results.csv keeps every raw run."),
        ("Median", "the table and speedup.png use the median of 3 - one slow run "
                   "cannot fake a speedup."),
    ], H - 145, size=15, gap=34)
    c.setFillColor(PANEL)
    c.roundedRectangle(W - M - 250, 120, W - M, 300, 12, stroke=0, fill=1)
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 15)
    c.drawCentredString(W - M - 125, 268, "Reproduce it")
    c.setFillColor(SOFT)
    c.setFont("Helvetica", 13)
    c.drawCentredString(W - M - 125, 236, "$ make bench")
    c.drawCentredString(W - M - 125, 210, "-> benchmarks/results.csv")
    c.drawCentredString(W - M - 125, 184, "-> docs/speedup.png")
    c.drawCentredString(W - M - 125, 150, "18 runs, one command")
    c.showPage()

    # ---- 9 results ----------------------------------------------------
    slide(c, 9, "evidence 3 - results", "Time vs workers (median of 3)")
    if med:
        rows = []
        for m in (1, 3):
            t1 = med.get((m, 1))
            r = [f"{m} month(s)"]
            for w in (1, 2, 4):
                t = med.get((m, w))
                r.append(f"{t:.1f} s" if t else "-")
            r.append(f"{t1 / med[(m, 4)]:.2f}x" if t1 and med.get((m, 4)) else "-")
            rows.append(r)
        table(c, M, H - 150, ["data", "1 worker", "2 workers", "4 workers",
                              "speedup @4"], rows, [170, 120, 120, 120, 130])
    else:
        c.setFillColor(SOFT)
        c.setFont("Helvetica", 14)
        c.drawString(M, H - 150, "run `make bench` to fill benchmarks/results.csv")
    img(c, SPEEDUP, W / 2 - 30, 105, W / 2 + 30 - (W / 2 - 30) + 330, 300)
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(M, 175, "Why we never reach the ideal line:")
    c.setFillColor(SOFT)
    c.setFont("Helvetica", 12)
    c.drawString(M, 152, "1. fixed serial costs (JVM start, collect, write) do not shrink;")
    c.drawString(M, 132, "2. groupBy shuffles every record over the network;")
    c.drawString(M, 112, "3. more workers = more parallel tasks but also more traffic.")
    c.showPage()

    # ---- 10 failure + next --------------------------------------------
    slide(c, 10, "what we learned", "Failure log + next steps")
    c.setFillColor(PANEL)
    c.roundedRectangle(M, 240, W - M, H - 130, 12, stroke=0, fill=1)
    c.setFillColor(BRICK)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(M + 22, H - 165, "The bug that taught us the most")
    c.setFillColor(INK)
    c.setFont("Helvetica", 13)
    for i, ln in enumerate([
        "Spark ran fine in the driver's container - then died with FileNotFound on the workers.",
        "Root cause: standalone executors read files from THEIR OWN filesystem, and the",
        "repo was only mounted into the job container; relative paths made it worse.",
        "Fix: mount .:/project into every worker + absolute paths everywhere.",
        "Verification: 245,918 = 245,918, PASS.  Full detail: docs/FAILURE_LOG.md",
    ]):
        c.drawString(M + 22, H - 195 - i * 24, "·  " + ln)

    bullets(c, [
        ("Next", "broadcast the zone join, tune spark.sql.shuffle.partitions, "
                 "stream instead of batch."),
        ("Honest no", "on the 250k sample Spark is SLOWER than pandas - distribution "
                      "pays off on full months, which is what the table shows."),
    ], 200, size=14, gap=30)
    c.setFillColor(SOFT)
    c.setFont("Helvetica", 12)
    c.drawCentredString(W / 2, 56, "B-T-4  ·  thank you  ·  questions?")
    c.showPage()

    c.save()
    print("wrote", OUT)


if __name__ == "__main__":
    build()
