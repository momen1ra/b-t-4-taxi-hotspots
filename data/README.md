# Data

## What
NYC TLC Yellow Taxi trip records (one row = one trip: pickup/dropoff time,
pickup zone, fare, ...). We use the pickup time and pickup zone only.

## Where to get it
`bash data/download.sh` fetches everything (~145 MB total, not committed):

| File | Size | Source |
|---|---|---|
| `raw/yellow_tripdata_2023-01.parquet` | 45.5 MB | https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2023-01.parquet |
| `raw/yellow_tripdata_2023-02.parquet` | 45.5 MB | .../yellow_tripdata_2023-02.parquet |
| `raw/yellow_tripdata_2023-03.parquet` | 53.5 MB | .../yellow_tripdata_2023-03.parquet |
| `raw/taxi_zone_lookup.csv` | 11 KB | .../misc/taxi_zone_lookup.csv |
| `raw/taxi_zones.geojson` | 3.7 MB | NYC Open Data dataset `8meu-9t5y` (zone polygons) |

Three consecutive months = the "1 month vs 3 months" experiment our proof asks for.

## Licence
NYC TLC trip record data is public domain (NYC Open Government License).
Taxi zone geometry: NYC Open Data, same licence.

## Committed sample (runs offline)
- `sample/yellow_sample.parquet` - first 250,000 rows of 2023-01, **1.7 MB**
- `sample/zone_centroids.csv` - 263 zones -> (lon, lat) centroid, derived from
  `taxi_zones.geojson` by `src/build_sample.py`

Both are built by `python3 src/build_sample.py` (called from download.sh).
