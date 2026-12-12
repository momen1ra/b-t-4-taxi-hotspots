# Failure Log

Real bugs from building this project, in the order we hit them. The headline
bug (B4) is written out in full with the template the brief asks for; the rest
are logged briefly with the same fields.

---

## B4 (headline): `FileNotFound` on the executors — the data only existed in one container

### Symptom
`make run` passed the serial step, then the distributed step died with:

```
java.io.FileNotFoundException: /project/data/sample/yellow_sample.parquet
  at org.apache.hadoop.fs.RawLocalFileSystem.getFileStatus(...)
  at org.apache.parquet.hadoop.util.HadoopInputFile.newStream(...)
```

The same file, same path, worked fine when read from pandas in the serial run
in the very same shell, seconds earlier.

### Hypotheses
1. **H1 — wrong path / typo.** The path is built with `os.path.join(ROOT, ...)`
   and `ROOT` comes from `__file__`; maybe it resolved differently under
   `spark-submit`.
2. **H2 — permissions.** The worker containers run as a different UID and
   cannot read the file.
3. **H3 — the file genuinely is not there *where Spark looked*.** Spark
   standalone runs executors on the **worker containers**, not in the `job`
   container where we mounted the repo.

### Tests
- T1: `docker compose exec job ls -l /project/data/sample/` → file present,
  readable, 1.7 MB. Rules out H1 and H2 *inside the job container*.
- T2: serial run on the identical path in the same container → succeeded
  (already observed). Rules out path/permission problems for that container.
- T3: `docker compose exec spark-worker ls /project` → **No such file or
  directory**. Confirms H3: the volume was mounted only in `job`.
- T4: added `.:/project` to the `spark-worker` service and re-ran → job
  completed, `trips=245,918`.

### Root cause
In standalone mode the driver (in `job`) hands each task a **file path**, not
the bytes. Executors opened that path on **their own** filesystem. The repo was
mounted into `job` only, so from a worker's point of view
`/project/data/...` did not exist. A second, smaller part of the same bug:
relative paths (`data/sample/...`) resolve against each executor's working
directory, which is not `/project` — so the fix also had to switch every
`--data`/`--centroids`/`--out` argument to an **absolute** path.

### Fix
1. `docker-compose.yml`: mount `.:/project` into `spark-worker` too, with
   `working_dir: /project`.
2. `run.sh` and `benchmarks/run_benchmarks.sh`: compute
   `ROOT="$(pwd)"` after `cd` and pass `"$ROOT/..."` everywhere.

### Verification
`make run` → serial 245,918 trips, Spark 245,918 trips, then
`tests/test_correctness.py` printed **PASS** (every `(hour, cell, trips)` row
identical). Re-ran after `docker compose up -d --force-recreate spark-worker`
to prove the fix is in the compose file, not a manual `docker cp`.

### AI use
An AI assistant wrote the first `docker-compose.yml` with the volume on `job`
only (a natural mistake: the driver can read the data, so the happy path
looked fine) and generated H1–H3 as a starting checklist. The decisive evidence
(T3, `ls` inside a worker) was run manually, and the fix + re-verification
were done by hand.

---

## B1: serial baseline crashed on the default centroids path

- **Symptom:** `FileNotFoundError` pointing at `data/sample/zone_centroids.csv`
  two directories *above* the repo.
- **Root cause:** `src/serial/hotspots.py` sits three levels deep
  (`repo/src/serial/`), the code stripped only two with
  `os.path.dirname(os.path.dirname(...))`.
- **Fix:** three `dirname` calls (or `Path(__file__).resolve().parents[2]`).
- **Verification:** serial run printed `trips=245,918 hotspots=120`.
- **AI use:** AI spotted the off-by-one in the traceback; fix verified locally.

## B2: image build failed three times (pip / Python version)

- **Symptom:** `docker compose build` exit 1, three different errors in a row:
  1. `$(grep ... | tr '\n' ' ')` inside `RUN` broke line continuation.
  2. `no such option: --break-system-packages` — pip 20.0.2 in the base image
     is too old for the flag.
  3. `No matching distribution found for pandas==2.2.3` — the image ships
     **Python 3.8**, which pandas ≥ 2.1 does not support (pip listed versions
     only up to 2.0.3).
- **Root cause:** assumed the base image had a modern Python/pip.
- **Fix:** plain `pip3 install -r requirements.txt`, and pins compatible with
  Python 3.8 (`pandas==1.5.3`, `pyarrow==14.0.2`, `matplotlib==3.7.5`).
- **Verification:** build succeeded; `docker compose ps` showed all 6
  containers Up, master healthy.
- **AI use:** AI proposed each fix after reading the build log; versions were
  cross-checked against the image's `python3 --version`.

## B3: `spark-submit: command not found` inside `docker compose exec`

- **Symptom:** `run.sh` died at step 2 with `command not found`, and
  `import pyspark` failed with `ModuleNotFoundError`.
- **Root cause:** the `apache/spark` image exports `SPARK_HOME`/`PATH`/
  `PYTHONPATH` only in its **entrypoint**. `docker compose exec` starts a bare
  shell that never runs the entrypoint, so none of them exist.
- **Fix:** declare `PATH` and `PYTHONPATH` explicitly under
  `services.job.environment` in `docker-compose.yml` (commented so nobody
  "cleans" them up later).
- **Verification:** `run.sh` step 2 produced `[spark] trips=245,918 ... total=25.62s`.
- **AI use:** AI read `/opt/entrypoint.sh` and the container env to find where
  the variables were set.

## B5 (anticipated, honest note): distribution is *slower* on the sample

- **Symptom:** on 250k rows the Spark run (~26 s) is far slower than pandas
  (~0.4 s).
- **Root cause:** fixed costs — JVM start, session setup, scheduling — do not
  shrink with data; they dominate a tiny input.
- **Action:** not a bug to fix but a result to report (README §10 + the
  benchmark table): distribution pays off only on the full months, which is
  exactly what the 1-month vs 3-month benchmark is for.
- **AI use:** flagged while designing the benchmark, to avoid claiming an
  honest "no" away.

## B6: 4 workers slower than 1 — oversubscribed CPU on a 4-core laptop

- **Symptom:** every benchmark run showed *negative scaling*: 1 worker ≈ 17 s,
  2 workers ≈ 25 s, 4 workers ≈ 27 s on 3 months (and the same pattern on
  1 month). More workers made the job **slower**, which would have made
  `docs/speedup.png` meaningless.
- **Hypotheses (tested in order):**
  1. *Cold executor JVMs timed inside the run* → added a warm-up action before
     the timed section: reads went from 3.9 s to ~1.0 s, but actions stayed
     slower at 4 workers. Partial fix only.
  2. *Windows bind-mount I/O serialising 4 parallel reads* → copied the parquet
     to each container's local disk (`/tmp`): **no change**. Ruled out.
  3. *Not enough resources* → `docker stats` during a run: memory < 1 GB per
     container (limit 7.6 GB), CPU peaks 150–300 % per worker. Not memory, not
     idle CPU. Ruled out.
  4. **The real one: too many JVM threads for the hardware.** The host is an
     i5-1145G7 — **4 physical cores** — while the Docker VM exposes 8 vCPUs.
     Every JVM (driver + 4 executors + master) sized its GC/JIT thread pools
     for 8 CPUs: ~5 JVMs × 8 threads ≈ 40+ threads fighting over 4 cores.
     Measured: baseline 47 s → with `-XX:ActiveProcessorCount` per JVM 34 s.
  5. *200 default shuffle partitions for ~5k groups* → set
     `spark.sql.shuffle.partitions=32`: 4-worker run 28 s → 26 s.
- **Root cause:** the cluster shape (5 JVMs) is bigger than the physical
  machine. The tuning in (4)+(5) recovered ~40 %, but 1 worker still wins on
  this hardware — the fixed per-worker costs (executor JVM start, extra
  scheduling, shuffle fan-out across containers) exceed the parallel gain at
  9.3 M rows.
- **Action:** report it honestly instead of hiding it — the benchmark table
  and `docs/speedup.png` show the real numbers, README §10 explains why, and
  this log carries the diagnosis. The two tuning fixes are baked into
  `benchmarks/run_benchmarks.sh` so every recorded run uses them.
- **AI use:** AI ran the A/B experiments (warm-up, local-disk copy,
  `docker stats` sampling, `ActiveProcessorCount`, partition count) and
  proposed the thread-oversubscription hypothesis; each fix was measured
  before being kept, and the decision to publish the negative result was
  taken with the team.
