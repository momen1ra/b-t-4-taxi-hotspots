# -*- coding: utf-8 -*-
"""Serial baseline: NYC TLC pickups -> spatial-grid hotspots per hour (pandas).

One process, no cluster. This is the baseline the distributed version must match.
"""
import argparse
import os
import sys
import time

import pandas as pd

DEFAULT_CENTROIDS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "data", "sample", "zone_centroids.csv",
)


def load_centroids(path):
    """zone_centroids.csv: PULocationID,lon,lat (derived from TLC taxi_zones.geojson)."""
    c = pd.read_csv(path)
    return c.set_index("PULocationID")


def load_trips(paths, centroids):
    frames = []
    for p in paths:
        df = pd.read_parquet(
            p, columns=["PULocationID", "tpep_pickup_datetime"])
        frames.append(df)
    trips = pd.concat(frames, ignore_index=True)
    trips = trips.join(centroids, on="PULocationID")
    trips = trips.dropna(subset=["lon", "lat"])
    return trips


def grid_cells(trips, cell_deg=0.01):
    """Map every pickup to a grid cell id like '12_-40' (0.01 deg ~= 1 km)."""
    cx = (trips["lon"] // cell_deg).astype(int)
    cy = (trips["lat"] // cell_deg).astype(int)
    return cx.astype(str) + "_" + cy.astype(str)


def hotspots(trips, cell_deg=0.01, top=5):
    """Top `top` grid cells by pickup count for every hour of the day."""
    df = pd.DataFrame({
        "hour": trips["tpep_pickup_datetime"].dt.hour,
        "cell": grid_cells(trips, cell_deg),
    })
    counts = (df.groupby(["hour", "cell"], sort=True)
                .size()
                .reset_index(name="trips"))
    counts = counts.sort_values(
        ["hour", "trips", "cell"], ascending=[True, False, True])
    return counts.groupby("hour", sort=True).head(top).reset_index(drop=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Serial taxi-hotspot baseline")
    ap.add_argument("--data", nargs="+", required=True,
                    help="one or more yellow-taxi parquet files")
    ap.add_argument("--centroids", default=DEFAULT_CENTROIDS)
    ap.add_argument("--out", default=None, help="write hotspots CSV here")
    ap.add_argument("--cell", type=float, default=0.01)
    ap.add_argument("--top", type=int, default=5)
    args = ap.parse_args(argv)

    t0 = time.perf_counter()
    centroids = load_centroids(args.centroids)
    trips = load_trips(args.data, centroids)
    t_load = time.perf_counter() - t0

    t1 = time.perf_counter()
    result = hotspots(trips, cell_deg=args.cell, top=args.top)
    t_compute = time.perf_counter() - t1
    total = time.perf_counter() - t0

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        result.to_csv(args.out, index=False)

    print(f"[serial] trips={len(trips):,} hotspots={len(result)}")
    print(f"[serial] load={t_load:.2f}s compute={t_compute:.2f}s "
          f"total={total:.2f}s")
    if args.out:
        print(f"[serial] wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
