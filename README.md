# Taxi Hotspots on Spark — where to send the cars, hour by hour

**NYC taxi pickup demand mapped to a spatial grid on a 5-node Spark cluster: the
3-month run finishes in X.Xs on 4 workers (X.X× the 1-worker time), verified
against a serial pandas baseline.**

<!-- ^ fill the real number from benchmarks/results.csv before tagging v1.0 -->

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
| 1 month | X.XX s | X.XX s | X.XX s | X.X× |
| 3 months | X.XX s | X.XX s | X.XX s | X.X× |

![speedup](docs/speedup.png)

**Why scaling stops (E4):**
1. At 1 worker everything — read, join, groupBy — runs on one core, so that is
   the baseline everything is measured against.
2. `groupBy` is a **shuffle**: each of the ~3M records/worker is sent over the
   network to the owner of its `(hour, cell)` key, so more workers also means
   more traffic.
3. Fixed serial parts (starting the JVM, collecting 120 hotspot rows, writing
   the CSV) do not shrink when workers are added, so the curve always lies
   below the ideal line.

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

The first run of the distributed job failed because the driver bound itself to
a hostname the workers could not resolve (details, hypotheses and the fix:
[docs/FAILURE_LOG.md](docs/FAILURE_LOG.md)).

## 10. Limitations and next steps

- **Honest "no":** on the 250k-row sample the distributed run is *slower* than
  serial (JVM start-up dominates) — distribution only pays off on the full
  months, which is exactly what the benchmark table shows.
- Zone centroids (not polygon areas) approximate the grid; a pickup in a large
  zone (e.g. parks) lands in its centroid's cell.
- Next: broadcast-join the zone table instead of shuffling it, test
  `spark.sql.shuffle.partitions`, and stream the data instead of batch.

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
