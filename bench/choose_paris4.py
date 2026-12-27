"""Number OneSheet's PHercParis4 pieces, and keep those of windings FIRST to LAST with their hints, for a fit of a part.

usage: choose_paris4.py DEST DOWNLOADS LOW HIGH FIT_LOW FIT_HIGH FIRST LAST     (all heights full-size)
For example DEST from prepare_paris4.py with 13400 14400: 53600 57600 54240 56960 15 45
Writes DEST/chosen (the pieces) and DEST/hints.json. Run it where wraplink is installed, after `wraplink download`.
Takes about 11 GB of memory and 10 minutes on 4 cores for all pieces of 1,000 slices.

A fit of only some windings needs to know which pieces belong to them. One whole number from the key (keys.py) says
that; it is the same for all pieces and is not used for anything else. A fit without hints gets the same pieces.
"""

import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np
from keys import beside, checked_patches, fitted_surface
from scipy.spatial import cKDTree

from wraplink import hints, pieces
from wraplink.lasagna import Lasagna


def key_on(grids, angles, patches, fit, z0, z1):
    """For piece vertices beside a checked patch: piece, whole number the piece should have, winding."""
    surface, winding, normals = fit
    points, across = [], []
    for xyz in patches:
        xyz = xyz.astype(float)
        n = np.cross(np.gradient(xyz, axis=0), np.gradient(xyz, axis=1))
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
        k = np.isfinite(n[..., 0]) & (xyz[..., 2] > z0 / 4 - 20) & (xyz[..., 2] < z1 / 4 + 20)
        points.append(xyz[k])
        across.append(n[k])
    points, across = np.concatenate(points), np.concatenate(across)
    one = np.unique(points.round(1), axis=0, return_index=True)[1]
    points, across = points[one], across[one]
    j, far = beside(points, cKDTree(surface), surface, normals)
    of_patch = np.where(far < 3, winding[j], np.nan)

    inside = [(g[..., 2] >= z0) & (g[..., 2] < z1) for g in grids]
    vertex = np.concatenate([g[k] for g, k in zip(grids, inside)]) / 4
    piece = np.concatenate([np.full(k.sum(), i) for i, k in enumerate(inside)])
    angle = np.concatenate([a[k] for a, k in zip(angles, inside)])
    j, far = beside(vertex, cKDTree(points), points, across, np.isfinite(of_patch), 18)
    good = far < 3
    w = of_patch[j][good]
    return piece[good], np.round(w - angle[good]), w


def main():
    dest, cache = Path(sys.argv[1]), sys.argv[2]
    z0, z1, fit0, fit1, first, last = map(float, sys.argv[3:9])
    given = json.loads((dest / "inputs.json").read_text())
    field = Lasagna(dest / given["lasagna"]["manifest"])
    centres = pieces.umbilicus(dest / "umbilicus.json")
    names, grids = pieces.load_all([dest / "pieces"], 4.0, (z0, z1))
    found = hints.landings(field, grids, centres, z0, z1, os.cpu_count() or 1)
    angles = hints.unwrapped(grids, centres)
    got = hints.adapted(found, grids, centres, angles, "CW")
    del found
    groups = [g for _, g, _ in got.numbers.values()]
    largest = max(set(groups), key=groups.count)
    number = np.full(len(grids), np.nan)
    for i, (n, group, _) in got.numbers.items():
        if group == largest:
            number[i] = n

    patches, fit = checked_patches(z0 / 4, z1 / 4), fitted_surface(cache, z0 / 4, z1 / 4)
    piece, want, winding = key_on(grids, angles, patches, fit, z0, z1)
    off = number[piece] - want
    part = (winding >= first) & (winding < last)
    value, count = np.unique(off[part & np.isfinite(off)], return_counts=True)
    zero = value[count.argmax()]
    print(f"pieces with the right number, by area in windings {first:.0f} to {last:.0f}: {count.max() / part.sum():.3f}")

    middle = np.full(len(grids), np.nan)
    for i, (a, g) in enumerate(zip(angles, grids)):
        k = (g[..., 2] >= fit0) & (g[..., 2] < fit1)
        if k.sum() > 30:
            middle[i] = np.nanmedian(a[k]) + number[i] - zero
    keep = set(np.flatnonzero((middle >= first) & (middle < last)).tolist())
    use = [i for i, p in enumerate(got.pairs) if p.low in keep and p.high in keep]
    pairs, cross = [got.pairs[i] for i in use], [got.cross[i] for i in use]
    windings = hints.solve(pairs, cross, "CW", got.numbers)
    points = hints.pick(got.found, pairs, cross, windings, grids, fit0, fit1)
    (dest / "hints.json").write_text(json.dumps(hints.collections(points)))
    for i in keep:
        shutil.copytree(names[i], dest / "chosen" / Path(names[i]).name, dirs_exist_ok=True)
    print(f"{len(keep)} pieces in {dest / 'chosen'}, {len(points)} point pairs in {dest / 'hints.json'}")


if __name__ == "__main__":
    main()
