# -*- coding: utf-8 -*-
"""E4: plot speedup vs workers (median of 3 runs) with the ideal line."""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def main(csv_path, png_path):
    df = pd.read_csv(csv_path)
    med = (df.groupby(["months", "workers"])["time_s"]
             .median().reset_index())

    fig, ax = plt.subplots(figsize=(7.5, 4.8), dpi=150)
    colors = {1: "#c8371e", 3: "#5C60AE"}
    for months in sorted(med["months"].unique()):
        sub = med[med["months"] == months].sort_values("workers")
        t1 = sub[sub["workers"] == 1]["time_s"].iloc[0]
        ax.plot(sub["workers"], sub["time_s"], "o-", lw=2.2, ms=8,
                color=colors[months],
                label=f"{months} month(s) of data (median of 3)")
        ideal = [t1 / w for w in sub["workers"]]
        ax.plot(sub["workers"], ideal, "--", lw=1.3, color="#999999",
                label="ideal speedup" if months == 1 else None)

    ax.set_xlabel("workers", fontsize=12)
    ax.set_ylabel("time (s)", fontsize=12)
    ax.set_title("Hotspot job: time vs workers (Spark standalone)",
                 fontsize=13, fontweight="bold")
    ax.set_xticks(sorted(med["workers"].unique()))
    ax.grid(alpha=0.3)
    ax.legend(fontsize=10)
    fig.tight_layout()
    fig.savefig(png_path)
    print(f"wrote {png_path}")

    # the 3 lines of explanation E4 asks for (also pasted into the README)
    print("\nWhy scaling stops (paste into README):")
    print("- At 1 worker the whole job - read, join, groupBy - runs on one core.")
    print("- groupBy is a shuffle: every record is sent over the network to the "
          "worker that owns its (hour, cell) key, so more workers also means "
          "more network traffic.")
    print("- On a fixed dataset the serial part (starting Spark, collecting "
          "120 rows, writing the CSV) does not shrink, so speedup is always "
          "below the ideal line.")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
