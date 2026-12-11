# -*- coding: utf-8 -*-
"""Build the committed sample and the zone-centroid table.

Run once after data/download.sh:
  * data/sample/zone_centroids.csv  - PULocationID -> (lon, lat) from taxi_zones.geojson
  * data/sample/yellow_sample.parquet - first N rows of 2023-01 (< 5 MB, offline demo)
"""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, "data", "raw")
SAMPLE = os.path.join(ROOT, "data", "sample")
SAMPLE_ROWS = 250_000


def centroid(ring):
    pts = ring[:-1] if ring[0] == ring[-1] else ring
    n = len(pts)
    return (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)


def build_centroids():
    src = os.path.join(RAW, "taxi_zones.geojson")
    dst = os.path.join(SAMPLE, "zone_centroids.csv")
    with open(src, encoding="utf-8") as f:
        geo = json.load(f)
    rows = []
    for feat in geo["features"]:
        props = feat["properties"]
        geom = feat["geometry"]
        parts = (geom["coordinates"] if geom["type"] == "MultiPolygon"
                 else [geom["coordinates"]])
        # biggest polygon part = the zone itself (drops tiny islands)
        ring = max((p[0] for p in parts), key=len)
        lon, lat = centroid(ring)
        rows.append((int(props["locationid"]), round(lon, 6), round(lat, 6)))
    rows.sort()
    with open(dst, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["PULocationID", "lon", "lat"])
        w.writerows(rows)
    print(f"zone_centroids.csv: {len(rows)} zones")


def build_sample():
    import pandas as pd
    src = os.path.join(RAW, "yellow_tripdata_2023-01.parquet")
    dst = os.path.join(SAMPLE, "yellow_sample.parquet")
    df = pd.read_parquet(
        src, columns=["PULocationID", "tpep_pickup_datetime"]
    ).head(SAMPLE_ROWS)
    df.to_parquet(dst, index=False)
    print(f"yellow_sample.parquet: {len(df):,} rows, "
          f"{os.path.getsize(dst) / 1e6:.1f} MB")


if __name__ == "__main__":
    os.makedirs(SAMPLE, exist_ok=True)
    build_centroids()
    build_sample()
