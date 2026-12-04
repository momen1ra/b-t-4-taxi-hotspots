# b-t-4-taxi-hotspots


## Our extension
**Problem it solves:** A taxi company must decide where and when to send cars before demand peaks.

**Course concept used:** Spark groupBy on a spatial grid; partitions and shuffle.

**What we built:** We map each pickup (lat/lon) to a grid cell, then group by (hour, cell) and count pickups to find the top hotspots for each hour. The output is a hotspot map per hour.

**Baseline:** Same job and same NYC TLC data, run on 1 month of data with 1 worker. We compare against 3 months of data and against 2 workers. Only one thing changes at a time.

**Result:** <TODO after measuring: e.g. 3 months took X× longer than 1 month; 2 workers gave Y× speedup>

**Proof:** <TODO: command to reproduce + chart in docs/>

**Limits:** <TODO: where it did not help, honestly>

**Which part is distributed:** Reading the trip files, mapping pickups to grid cells, and the groupBy count run in parallel across partitions. The groupBy by (hour, cell) is the shuffle, because rows of the same key sit on different partitions and must be brought together to be counted.