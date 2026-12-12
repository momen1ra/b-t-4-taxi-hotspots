# Taxi Hotspots on Spark — where to send the cars, hour by hour

**NYC taxi pickup demand mapped to a spatial grid on a 5-node Spark cluster:
9.3M trips grouped by (hour, cell) in 20.8s on 1 worker / 28.3s on 4 workers,
verified row-for-row against a serial pandas baseline — and honestly, on this
4-core laptop more workers cost more than they save (see §7 and FAILURE_LOG B6).**

## 2. Team

| Name | GitHub |
|---|---|
| Momen Ramadan | [@momen1ra](https://github.com/momen1ra) |
| Mahmoud | [@MahmoudAsh155](https://github.com/MahmoudAsh155) |
| Ahmed Hany | [@Ahmed-Hany4223](https://github.com/Ahmed-Hany4223) |
| Adham Gamal | [@adham417](https://github.com/adham417) |
| Hassan Radwan | [@hassanradwan12006-glitch](https://github.com/hassanradwan12006-glitch) |

SCx61 Distributed Computing — Faculty of Computers and AI, Benha University,
Fall 2026.

## 3. Demo

- Video (3–5 min): `<link after recording>`
- ![running](docs/screenshots/terminal.png)

## 4. The problem

A taxi company must decide **where and when to send cars before demand peaks**.
Doing that by hand means staring at trip sheets for one city, one hour at a
time. One machine *can* hold a month of trips — but dispatch decisions are
needed every hour, for the whole city, and the operations team wants to try
different cell sizes and date ranges without waiting. We turn raw trip records
into a **top-5 hotspot map for every hour of the day**, so a dispatcher can see
"JFK area, 17:00–19:00" as one number instead of millions of rows.

## 5. Architecture

![architecture](docs/architecture.png)

Five containers (1 master + 4 workers) plus the job container, all in
`docker-compose.yml`:

- **spark-master** — schedules tasks, tracks the 4 workers (port 7077 / UI 8080).
- **spark-worker ×4** — each 1 core / 2 GB; they read parquet partitions and
  run the groupBy.
- **job** — runs `spark-submit` (or the serial baseline); holds the code and data.

What moves between them: the trip records are **shuffled** by `(hour, cell)`
key — every worker sends its counts for each key to the worker that owns it.
That shuffle *is* the distributed step (see section 4 of the card: "groupBy on
a spatial grid, partitions and shuffle").

**Which part is distributed:** Reading the trip files, mapping pickups to grid
cells, and the groupBy count run in parallel across partitions. The groupBy by
(hour, cell) is the shuffle, because rows of the same key sit on different
partitions and must be brought together to be counted.

## 6. Quick start

```bash
git clone https://github.com/<you>/<repo>.git && cd <repo>
bash data/download.sh          # ~145 MB, one time (sample is committed)
docker compose up -d --build   # starts the cluster (master + 4 workers)
make run                       # serial + distributed + correctness -> PASS
make bench                     # 1,2,4 workers x 3 runs -> results.csv + speedup.png
docker compose down
```

Master UI: http://localhost:8080 · App UI: http://localhost:4040

## 7. Results

`benchmarks/run_benchmarks.sh` → `benchmarks/results.csv` (raw, committed),
median of 3 runs per cell:

| data | 1 worker | 2 workers | 4 workers | speedup @4 |
|---|---|---|---|---|
| 1 month (3.0M trips) | 16.26 s | 20.57 s | 26.44 s | 0.62× |
| 3 months (9.3M trips) | 20.84 s | 22.50 s | 28.34 s | 0.74× |

![speedup](docs/speedup.png)

### Proof: the hotspot map, every hour (B-T-4 card)

`--full` writes all `(hour, cell, trips)` rows, then
`benchmarks/plot_hotspot_map.py` draws the top cells per hour — 24 panels
from the 3-month run (9.27M trips, 5,103 cells):

```bash
spark-submit ... src/distributed/hotspots.py --data <3 months> \
    --full benchmarks/out/full_3m.csv
python3 benchmarks/plot_hotspot_map.py --in benchmarks/out/full_3m.csv \
    --centroids data/sample/zone_centroids.csv --out docs/hotspots_per_hour.png
```

![hotspots per hour](docs/hotspots_per_hour.png)

Midtown Manhattan glows darkest through the afternoon and evening rush
(12:00–19:00), JFK sits as the isolated hotspot south-east, and the early
morning hours spread thin — exactly the pattern a dispatcher would expect.

**3-line explanation of the speedup chart (E4):**
1. **The line never crosses 1.0×** — 4 workers take *longer* than 1 (0.62× /
   0.74×), because this laptop has only **4 physical cores** shared by the
   driver + 4 executor JVMs + the desktop itself, so extra workers add
   contention instead of throughput.
2. **The gap narrows as data grows** (0.62× → 0.74×): the per-worker fixed
   costs (executor JVM start, extra scheduling, shuffle fan-out) are amortised
   over 3× more rows — on a machine with cores to spare the curve would keep
   rising.
3. **Both tuning fixes we found are in the harness**: capping each JVM with
   `-XX:ActiveProcessorCount` and cutting `shuffle.partitions` 200 → 32
   recovered ~40% of the 4-worker time; the diagnosis is in
   [docs/FAILURE_LOG.md](docs/FAILURE_LOG.md) (B6).

## 8. Correctness

`tests/test_correctness.py` runs **both** versions on the same input and
compares every `(hour, cell, trips)` row:

```bash
make test
# [1/2] running serial baseline ...
# [2/2] running distributed version ...
#        serial trips   = 245,918
#        distributed trips = 245,918
# PASS
```

The serial version counts in pandas; Spark must produce byte-identical rows.

## 9. What broke and how we fixed it

The first run of the distributed job passed in the driver's container and then
died with `FileNotFound` on the workers — the repo was only mounted into `job`,
and standalone executors read files from **their own** filesystem. Full
hypotheses/tests/root-cause: [docs/FAILURE_LOG.md](docs/FAILURE_LOG.md) (B4).
Five more real failures are logged there, including why 4 workers ended up
slower than 1 on this machine (B6).

## 10. Limitations and next steps

- **Honest "no" #1 — negative scaling:** on this 4-core laptop the 4-worker
  run is *slower* than 1 worker (28.3 s vs 20.8 s on 3 months). We publish the
  numbers anyway: the benchmark harness caps JVM threads and shuffle
  partitions (recovering ~40%), and the full diagnosis is FAILURE_LOG B6. On a
  machine with more physical cores the same code would cross 1.0× — the gap
  already shrinks from 0.62× to 0.74× as data grows.
- **Honest "no" #2:** on the 250k-row sample the distributed run is *slower* than
  serial (JVM start-up dominates) — distribution only pays off on the full
  months, which is exactly what the benchmark table shows.
- Zone centroids (not polygon areas) approximate the grid; a pickup in a large
  zone (e.g. parks) lands in its centroid's cell.
- Next: broadcast-join the zone table instead of shuffling it, raise
  `spark.sql.shuffle.partitions` beyond 32 once the data is 10× bigger, and
  stream the data instead of batch.

## 11. Tech stack

| Component | Version |
|---|---|
| Python | 3.11 (in image) |
| Apache Spark / PySpark | 3.5.6 |
| pandas / pyarrow | 2.2.3 / 18.1.0 |
| Docker / docker compose | 29.x / v2 |
| Data | NYC TLC Yellow Taxi 2023-01…03 (public domain) |

## 12. Acknowledgements

SCx61 Distributed Computing, Faculty of Computers and AI, Benha University —
instructor: Dr. Nourhan, TA: <name>. Data: NYC Taxi & Limousine Commission
(NYC Open Government License).
