"""How many vertices of PHerc0139 pieces get the right winding from `wraplink hints --numbers`, without a fit?

usage: score_numbers.py AH_CHECKOUT NUMBERS.csv UMBILICUS_JSON LOW HIGH      (the heights given to wraplink)
Run it where wraplink is installed, from the folder wraplink ran in. The answers are AndreasHad's sheet numbers, see keys.py.
"""

import csv
import re
import sys

import numpy as np
from keys import sheet_numbers

from wraplink import hints, pieces


def main():
    checkout, table, centre = sys.argv[1:4]
    z0, z1 = float(sys.argv[4]), float(sys.argv[5])
    rows = list(csv.DictReader(open(table)))
    _, grids = pieces.load_all([r["piece"] for r in rows], 4.0, (z0, z1))
    order = np.argsort([r["piece"] for r in rows])
    rows = [rows[i] for i in order]  # as load_all sorts them
    if len(rows) != len(grids):
        raise SystemExit("the pieces of the table are not where it says they are")
    angles = hints.unwrapped(grids, pieces.umbilicus(centre))
    inside = [(g[..., 2] >= z0) & (g[..., 2] <= z1) for g in grids]
    wraps = [int(re.search(r"-w(\d+)_", r["piece"])[1]) for r in rows]
    key = sheet_numbers(
        checkout,
        np.concatenate([g[k] for g, k in zip(grids, inside)]),
        min(wraps) - 8,
        max(wraps) + 8,
    )
    winding = []
    for i, (row, a, k) in enumerate(zip(rows, angles, inside)):
        # the winding falls as the angle grows (ACW); only the largest group shares one count
        lost = 0 if row["group"] == "0" else 1e6 + 10.0 * i
        winding.append(float(row["middle"]) + np.median(a[k]) - a[k] + lost)
    error = (np.concatenate(winding) - key)[np.isfinite(key)]
    error = np.sort(error)
    count = np.searchsorted(error, error + 0.999) - np.arange(len(error))
    print(f"right winding: {count.max() / len(error):.3f} of {len(error)} vertices")


if __name__ == "__main__":
    main()
