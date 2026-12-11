# -*- coding: utf-8 -*-
"""Distributed version: the same hotspot job on Spark (the cluster).

What is distributed: the groupBy(hour, cell) aggregation. Spark shuffles every
trip record to the worker that owns its (hour, cell) key, so the counting runs
in parallel across workers; the serial version counts in one process.
"""
import argparse
import csv
import os
import sys
import time
from pathlib import Path

from pyspark.sql import SparkSession, functions as F

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CENTROIDS = str(ROOT / "data" / "sample" / "zone_centroids.csv")


def top_per_hour(counts, top):
    """counts: list of (hour, cell, trips) -> top `top` cells per hour.

    Same ordering rule as the serial version:
    hour asc, trips desc, cell asc.
    """
    counts.sort(key=lambda r: (r[0], -r[2], r[1]))
    out, per_hour = [], {}
    for row in counts:
        h = row[0]
        if per_hour.get(h, 0) < top:
            out.append(row)
            per_hour[h] = per_hour.get(h, 0) + 1
    return out


def read_trips(spark, paths):
    """Read one or more yellow-taxi parquet files with ONE schema.

    The TLC files are not schema-consistent: 2023-01 stores PULocationID as
    int64 while 2023-02/03 store it as int32.  Reading them in one
    `spark.read.parquet(*paths)` merges the schemas to bigint and the
    vectorized reader then refuses to convert the INT32 files
    (SchemaColumnConvertNotSupportedException).  Reading each file with its
    own schema and casting to a common type avoids the merge entirely.
    """
    from functools import reduce

    frames = [
        spark.read.parquet(p).select(
            F.col("PULocationID").cast("int").alias("PULocationID"),
            F.col("tpep_pickup_datetime").cast("timestamp")
            .alias("tpep_pickup_datetime"))
        for p in paths
    ]
    return reduce(lambda a, b: a.unionByName(b), frames)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Spark taxi-hotspot job")
    ap.add_argument("--data", nargs="+", required=True,
                    help="one or more yellow-taxi parquet files")
    ap.add_argument("--centroids", default=DEFAULT_CENTROIDS)
    ap.add_argument("--out", default=None, help="write hotspots CSV here")
    ap.add_argument("--full", default=None,
                    help="write ALL (hour, cell, counts) here, for the map")
    ap.add_argument("--cell", type=float, default=0.01)
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--master", default=os.environ.get("SPARK_MASTER",
                                                       "local[*]"))
    ap.add_argument("--driver-host", default=os.environ.get(
        "SPARK_DRIVER_HOST", None))
    args = ap.parse_args(argv)

    t_start = time.perf_counter()
    builder = SparkSession.builder.appName("taxi-hotspots")
    if args.master.startswith("spark://"):
        builder = builder.master(args.master)
        if args.driver_host:
            builder = builder.config("spark.driver.host", args.driver_host)
            builder = builder.config("spark.driver.bindAddress", "0.0.0.0")
    spark = builder.getOrCreate()
    t_session = time.perf_counter()

    trips = read_trips(spark, args.data)
    zones = (spark.read.option("header", True).csv(args.centroids)
             .select(F.col("PULocationID").cast("int").alias("zid"),
                     F.col("lon").cast("double").alias("lon"),
                     F.col("lat").cast("double").alias("lat")))
    joined = trips.join(zones, trips["PULocationID"] == zones["zid"], "inner")
    t_read = time.perf_counter()

    # --- the distributed step: groupBy shuffles records by (hour, cell) ---
    cells = joined.withColumn(
        "hour", F.hour("tpep_pickup_datetime")).withColumn(
        "cell", F.concat_ws("_",
                            (F.floor(F.col("lon") / args.cell)).cast("int"),
                            (F.floor(F.col("lat") / args.cell)).cast("int")))
    counts_df = cells.groupBy("hour", "cell").count().withColumnRenamed(
        "count", "trips")
    rows = [(int(r.hour), r.cell, int(r.trips)) for r in counts_df.collect()]
    t_group = time.perf_counter()

    top = top_per_hour(list(rows), args.top)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)),
                    exist_ok=True)
        with open(args.out, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["hour", "cell", "trips"])
            w.writerows(top)
    if args.full:
        os.makedirs(os.path.dirname(os.path.abspath(args.full)),
                    exist_ok=True)
        with open(args.full, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["hour", "cell", "trips"])
            w.writerows(sorted(rows, key=lambda r: (r[0], -r[2], r[1])))

    n_trips = sum(r[2] for r in rows)
    total = time.perf_counter() - t_start
    print(f"[spark] trips={n_trips:,} hotspots={len(top)} "
          f"cells={len(rows)}")
    print(f"[spark] session={t_session - t_start:.2f}s "
          f"read+join={t_read - t_session:.2f}s "
          f"shuffle+group={t_group - t_read:.2f}s "
          f"total={total:.2f}s")
    if args.out:
        print(f"[spark] wrote {args.out}")
    spark.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
