#!/usr/bin/env bash
# Quick start: serial baseline -> distributed run -> correctness PASS.
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$(pwd)"   # absolute: executors on OTHER containers resolve this path

SAMPLE="$ROOT/data/sample/yellow_sample.parquet"
CENT="$ROOT/data/sample/zone_centroids.csv"
mkdir -p "$ROOT/benchmarks/out"

echo "== 1/3 serial baseline =="
python3 src/serial/hotspots.py --data "$SAMPLE" --centroids "$CENT" \
        --out "$ROOT/benchmarks/out/serial_sample.csv"

echo "== 2/3 distributed (cluster) =="
spark-submit --master "${SPARK_MASTER:-local[*]}" \
        --conf spark.driver.host="${SPARK_DRIVER_HOST:-$(hostname)}" \
        --conf spark.driver.bindAddress=0.0.0.0 \
        src/distributed/hotspots.py --data "$SAMPLE" --centroids "$CENT" \
        --out "$ROOT/benchmarks/out/distributed_sample.csv"

echo "== 3/3 correctness =="
python3 tests/test_correctness.py
