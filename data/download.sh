#!/usr/bin/env bash
# Fetch NYC TLC yellow-taxi trip data + taxi-zone lookup.
# Datasets stay OUT of git (>50 MB rule). Re-run any time; files are skipped if present.
set -euo pipefail
cd "$(dirname "$0")"

BASE="https://d37ci6vzurychx.cloudfront.net"
mkdir -p raw sample

fetch() {
  local url="$1" dest="$2"
  if [ -s "$dest" ]; then
    echo "exists: $dest"
  else
    echo "downloading: $dest"
    curl -fL --retry 3 -o "$dest" "$url"
  fi
}

# 1 month vs 3 months is part of our proof -> three consecutive months
fetch "$BASE/trip-data/yellow_tripdata_2023-01.parquet" raw/yellow_tripdata_2023-01.parquet
fetch "$BASE/trip-data/yellow_tripdata_2023-02.parquet" raw/yellow_tripdata_2023-02.parquet
fetch "$BASE/trip-data/yellow_tripdata_2023-03.parquet" raw/yellow_tripdata_2023-03.parquet
fetch "$BASE/misc/taxi_zone_lookup.csv"                 raw/taxi_zone_lookup.csv

# Build the tiny committed sample + zone centroids (offline demo works after this)
python ../src/build_sample.py

echo "done. raw/ is git-ignored, sample/ is committed (< 5 MB)."
