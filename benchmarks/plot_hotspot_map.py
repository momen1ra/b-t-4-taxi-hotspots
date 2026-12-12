# -*- coding: utf-8 -*-
"""Proof artifact: hotspot map for every hour of the day.

Input : a FULL (hour, cell, trips) CSV - produced by
        src/distributed/hotspots.py --full <path>  (all cells, not top-5)
Output: docs/hotspots_per_hour.png - 24 panels, one per hour.

cell id = "<floor(lon/0.01)>_<floor(lat/0.01)>"  ->  centre lon/lat.

Run (inside the job container):
  python3 benchmarks/plot_hotspot_map.py \
      --in benchmarks/out/full_3m.csv \
      --centroids data/sample/zone_centroids.csv \
      --out docs/hotspots_per_hour.png
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt          # noqa: E402
import pandas as pd                       # noqa: E402
from matplotlib.colors import Normalize   # noqa: E402

CELL = 0.01


def load_counts(path):
    df = pd.read_csv(path, dtype={"cell": str})
    parts = df["cell"].str.split("_", expand=True).astype(int)
    df["lon"] = (parts[0] + 0.5) * CELL
    df["lat"] = (parts[1] + 0.5) * CELL
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--centroids", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--per-hour", type=int, default=60,
                    help="draw only the N busiest cells per hour")
    args = ap.parse_args()

    df = load_counts(args.inp)
    zones = pd.read_csv(args.centroids)

    # one shared colour scale so the panels are comparable
    top = (df.sort_values("trips", ascending=False)
             .groupby("hour").head(args.per_hour))
    norm = Normalize(vmin=0, vmax=top["trips"].max())

    fig, axes = plt.subplots(6, 4, figsize=(17, 21), dpi=110)
    for h, ax in enumerate(axes.flat):
        sub = top[top["hour"] == h]
        # every zone as a light reference cloud
        ax.scatter(zones["lon"], zones["lat"], s=4, c="#E4E0DA",
                   linewidths=0, zorder=1)
        if len(sub):
            sc = ax.scatter(sub["lon"], sub["lat"],
                            s=sub["trips"] / max(sub["trips"].max(), 1) * 90 + 8,
                            c=sub["trips"], cmap="YlOrRd", norm=norm,
                            linewidths=0.4, edgecolors="#7A2E12", zorder=2)
        ax.set_title(f"{h:02d}:00", fontsize=13, fontweight="bold",
                     color="#151311")
        ax.set_xlim(-74.05, -73.75)
        ax.set_ylim(40.55, 40.95)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_color("#CFC9C1")

    fig.suptitle("NYC yellow-taxi pickup hotspots by hour "
                 "(top cells per hour, 3 months of trips)",
                 fontsize=17, fontweight="bold", color="#151311", y=0.995)
    # explicit layout (tight_layout would drag the colourbar into the grid)
    fig.subplots_adjust(left=0.02, right=0.90, top=0.955, bottom=0.035,
                        wspace=0.04, hspace=0.22)
    # colourbar in its own strip in the right margin
    cax = fig.add_axes([0.915, 0.30, 0.013, 0.40])
    fig.colorbar(sc, cax=cax, label="trips in cell")
    print("cax pos:", cax.get_position())
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    fig.savefig(args.out, facecolor="white")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
