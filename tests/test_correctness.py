# -*- coding: utf-8 -*-
"""E2: correctness check - serial result must equal the distributed result.

Runs both versions on the SAME input, compares every (hour, cell, trips) row,
prints PASS or FAIL. Exit code 0 = PASS.
"""
import os
import subprocess
import sys
import tempfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERIAL = os.path.join(ROOT, "src", "serial", "hotspots.py")
DIST = os.path.join(ROOT, "src", "distributed", "hotspots.py")
SAMPLE = os.path.join(ROOT, "data", "sample", "yellow_sample.parquet")
CENTROIDS = os.path.join(ROOT, "data", "sample", "zone_centroids.csv")


def run(cmd, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.run(cmd, capture_output=True, text=True, env=e,
                       cwd=ROOT)
    out = (p.stdout or "") + (p.stderr or "")
    if p.returncode != 0:
        print(out)
        raise SystemExit(f"FAIL: command failed: {' '.join(cmd)}")
    return out


def trips_total(log, tag):
    for line in log.splitlines():
        if line.startswith(tag) and "trips=" in line:
            return int(line.split("trips=")[1].split()[0].replace(",", ""))
    return None


def main():
    tmp = tempfile.mkdtemp(prefix="correctness_")
    serial_csv = os.path.join(tmp, "serial.csv")
    dist_csv = os.path.join(tmp, "distributed.csv")

    print("[1/2] running serial baseline ...")
    s_log = run([sys.executable, SERIAL, "--data", SAMPLE,
                 "--centroids", CENTROIDS, "--out", serial_csv])

    print("[2/2] running distributed version ...")
    master = os.environ.get("SPARK_MASTER")
    if master and master.startswith("spark://"):
        cmd = ["spark-submit", "--master", master,
               "--conf", f"spark.driver.host={os.environ.get('SPARK_DRIVER_HOST', 'job')}",
               "--conf", "spark.driver.bindAddress=0.0.0.0",
               DIST, "--data", SAMPLE, "--centroids", CENTROIDS,
               "--out", dist_csv]
    else:
        cmd = [sys.executable, DIST, "--master", "local[2]",
               "--data", SAMPLE, "--centroids", CENTROIDS, "--out", dist_csv]
    d_log = run(cmd)

    s_trips = trips_total(s_log, "[serial]")
    d_trips = trips_total(d_log, "[spark]")
    print(f"       serial trips   = {s_trips:,}")
    print(f"       distributed trips = {d_trips:,}")

    s = pd.read_csv(serial_csv).sort_values(["hour", "cell"]).reset_index(drop=True)
    d = pd.read_csv(dist_csv).sort_values(["hour", "cell"]).reset_index(drop=True)

    same_shape = s.shape == d.shape
    same_values = same_shape and s.equals(d)
    same_total = s_trips == d_trips

    print(f"       rows: serial={len(s)} distributed={len(d)}")
    if not (same_values and same_total):
        print("       --- first differences ---")
        merged = s.merge(d, on=["hour", "cell"], how="outer",
                         suffixes=("_serial", "_dist"), indicator=True)
        bad = merged[(merged["_merge"] != "both") |
                     (merged["trips_serial"] != merged["trips_dist"])]
        print(bad.head(10).to_string(index=False))
        print("FAIL")
        return 1

    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
