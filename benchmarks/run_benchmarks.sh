#!/usr/bin/env bash
# E3: benchmark 1, 2 and 4 workers x 3 runs each, on 1 month and on 3 months.
# Writes benchmarks/results.csv (raw timings, committed) and docs/speedup.png.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"   # absolute paths: executors live in OTHER containers

OUT_DIR="$ROOT/benchmarks/out"
CSV="$ROOT/benchmarks/results.csv"
mkdir -p "$OUT_DIR" "$ROOT/docs"

MONTH1="$ROOT/data/raw/yellow_tripdata_2023-01.parquet"
MONTH3="$ROOT/data/raw/yellow_tripdata_2023-01.parquet $ROOT/data/raw/yellow_tripdata_2023-02.parquet $ROOT/data/raw/yellow_tripdata_2023-03.parquet"

echo "months,workers,run,time_s" > "$CSV"

# wait until N workers are alive in the cluster
wait_workers() {
  local want=$1
  for i in $(seq 1 60); do
    alive=$(curl -s http://spark-master:8080/json/ \
            | python3 -c "import sys,json; print(len([w for w in json.load(sys.stdin)['workers'] if w['state']=='ALIVE']))" \
            2>/dev/null || echo 0)
    [ "$alive" -ge "$want" ] && return 0
    sleep 2
  done
  echo "ERROR: only $alive/$want workers alive" >&2
  exit 1
}

# time one spark-submit; prints seconds on the last line of stdout.
# Fails loudly if spark-submit fails or produced no output (an aborted job
# must never be recorded as a valid timing).
time_one() {
  local workers=$1; shift
  local out=$1; shift
  local start end
  start=$(date +%s.%N)
  # Two tuning fixes measured on this host (see docs/FAILURE_LOG.md B6):
  #  - ActiveProcessorCount: without it every JVM spawns GC/JIT threads for all
  #    8 vCPUs; 5 JVMs x 8 threads thrash the 4 physical cores.
  #  - shuffle.partitions=32: the default 200 is far too many for ~5k groups.
  if ! spark-submit --master "$SPARK_MASTER" \
    --conf spark.driver.host="${SPARK_DRIVER_HOST:-job}" \
    --conf spark.driver.bindAddress=0.0.0.0 \
    --conf spark.cores.max=$((workers)) \
    --conf spark.executor.extraJavaOptions=-XX:ActiveProcessorCount=1 \
    --conf spark.driver.extraJavaOptions=-XX:ActiveProcessorCount=2 \
    --conf spark.sql.shuffle.partitions=32 \
    src/distributed/hotspots.py "$@" > "$OUT_DIR/last_run.log" 2>&1; then
    echo "spark-submit FAILED - last 30 lines:" >&2
    tail -n 30 "$OUT_DIR/last_run.log" >&2
    exit 1
  fi
  if [ ! -s "$out" ]; then
    echo "spark-submit produced no output: $out" >&2
    tail -n 30 "$OUT_DIR/last_run.log" >&2
    exit 1
  fi
  end=$(date +%s.%N)
  python3 -c "print(f'{$end - $start:.2f}')"
}

for months in 1 3; do
  if [ "$months" = "1" ]; then DATA="$MONTH1"; else DATA="$MONTH3"; fi
  for workers in 1 2 4; do
    wait_workers "$workers"
    for run in 1 2 3; do
      OUT="$OUT_DIR/bench_${months}m_${workers}w_r${run}.csv"
      t=$(time_one "$workers" "$OUT" --data $DATA \
            --centroids "$ROOT/data/sample/zone_centroids.csv" \
            --out "$OUT")
      echo "$months,$workers,$run,$t" >> "$CSV"
      echo "  months=$months workers=$workers run=$run -> ${t}s"
    done
  done
done

echo "== results.csv =="
cat "$CSV"

echo "== plotting =="
python3 "$ROOT/benchmarks/plot_speedup.py" "$CSV" "$ROOT/docs/speedup.png"
