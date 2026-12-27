"""Points with a known winding, on which fits of PHerc0139 and PHercParis4 were scored. wraplink reads none of this.

usage: keys.py 0139 AH_CHECKOUT WRAPS_DIR LOW HIGH OUT.npz
       keys.py paris4 DOWNLOADS LOW HIGH FIRST LAST OUT.npz
LOW and HIGH are full-size heights in the 2.4 micron scan. Run it where wraplink is installed.

0139: every fourth vertex of the published wraps in WRAPS_DIR (from prepare_0139.py), numbered by AndreasHad's unrolling,
a checkout of https://github.com/AndreasHad04/pherc139-unrolled (CC BY-NC 4.0). It was made without any published trace.
paris4: the patches people checked, numbered FIRST to LAST by the organisers' fit where both lie within 3 voxels of 9.6
microns. DOWNLOADS is a folder for about 1 GB. Beyond winding 45 or so we do not trust this key.
Both are the best answers we know, not the truth.
"""

import importlib.util
import io
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests
import tifffile
from scipy.spatial import cKDTree

BUCKET = "https://vesuvius-challenge-open-data.s3.amazonaws.com/"
# full-size voxels of scan 20260102150214 to voxels (x, y, z) of the 9.4 micron scan that AndreasHad worked in:
# PHerc0139/transforms in the open data
TO_COARSE = np.array(
    [
        [-0.2568999598633339, -0.009848551212184824, 0.0027887468725190474, 6679.642225658978],
        [0.00983381983622065, -0.2569118508206943, -0.0013990508191658783, 6690.834338204249],
        [0.0028402565952329677, -0.0012912764176693837, 0.25708486146711745, 623.1714004692167],
    ]
)
PATCHES = (
    "PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/verified_patches/"
)
FIT = "PHercParis4/segments/20260926044226-spiral-output-generation-19/mesh/"
UMBILICUS = "PHercParis4/representations/umbilicus/20260411134726-umbilicus-20260524235033.json"


def read(folder):
    return np.stack([tifffile.imread(Path(folder) / f"{a}.tif") for a in "xyz"], -1)


def sheet_numbers(checkout, xyz, low, high):
    """AndreasHad's winding, with its fraction, at full-size points; NaN farther than 10 of his voxels from a sheet."""
    spec = importlib.util.spec_from_file_location("locate", Path(checkout) / "locate.py")
    locate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(locate)
    p = (xyz @ TO_COARSE[:, :3].T + TO_COARSE[:, 3])[:, ::-1].astype(np.float32)
    nearest, turn = np.full(len(p), np.inf), np.zeros(len(p))
    for kind in ("turns", "second_layers"):
        for folder in sorted((Path(checkout) / kind).iterdir()):
            if not (folder / "meta.json").exists():
                continue
            meta = json.loads((folder / "meta.json").read_text())
            if not low <= meta["turn"] <= high:
                continue
            a, b = (np.array(corner[::-1]) for corner in meta["bbox"])
            u = np.flatnonzero(((p >= a - 60) & (p <= b + 60)).all(1))
            if len(u):
                d = locate.near(*locate.load(folder), p[u], 28)[0]
                closer = d < nearest[u]
                nearest[u[closer]], turn[u[closer]] = d[closer], meta["turn"]
    return np.where(nearest <= 10, locate.winding(turn, p), np.nan)


def points_0139(checkout, wraps, z0, z1):
    points, names = [], []
    for folder in sorted(Path(wraps).iterdir(), key=lambda f: f.name.split("-w")[1]):
        xyz = read(folder)[::4, ::4].astype(float)
        points.append(xyz[(xyz[..., 2] > z0) & (xyz[..., 2] < z1)])
        names.append(int(re.search(r"-w(\d+)_", folder.name)[1]))
    points = np.concatenate(points)
    winding = sheet_numbers(checkout, points, min(names) - 8, max(names) + 8)
    known = np.isfinite(winding)
    return points[known], winding[known]


def session():
    s = requests.Session()
    s.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=32, max_retries=5))
    return s


def listing(s, prefix):
    """Folders right below a prefix."""
    out, token = [], None
    while True:
        query = {"list-type": "2", "prefix": prefix, "delimiter": "/"}
        if token:
            query["continuation-token"] = token
        r = s.get(BUCKET, params=query, timeout=60)
        r.raise_for_status()
        out += re.findall("CommonPrefixes><Prefix>([^<]*)", r.text)
        more = re.search("<NextContinuationToken>([^<]*)", r.text)
        if not more:
            return out
        token = more[1]


def checked_patches(z0, z1):
    """Vertex grids of the patches people checked that reach into z0 to z1, all in 9.6 micron voxels."""
    s = session()

    def meta(prefix):
        r = s.get(BUCKET + prefix + "meta.json", timeout=60)
        return r.json() if r.status_code == 200 else {}

    def grid(prefix):
        parts = []
        for a in "xyz":
            r = s.get(BUCKET + prefix + f"{a}.tif", timeout=60)
            r.raise_for_status()
            parts.append(tifffile.imread(io.BytesIO(r.content)))
        xyz = np.stack(parts, -1).astype(np.float32)
        xyz[xyz[..., 2] <= 0] = np.nan
        return xyz

    with ThreadPoolExecutor(32) as pool:
        names = listing(s, PATCHES)
        boxes = [m.get("bbox") for m in pool.map(meta, names)]
        inside = [n for n, b in zip(names, boxes) if b and b[1][2] >= z0 and b[0][2] < z1]
        return list(pool.map(grid, inside))


def fitted_surface(cache, z0, z1):
    """Points, windings and normals of the organisers' fit in z0 to z1. The winding is the number of turns along the surface."""
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    s = session()
    for name in ("intermediate/tifxyz_normalized/" + a for a in ("x.tif", "y.tif", "z.tif")):
        download(s, FIT + name, cache / Path(name).name)
    download(s, FIT + "spiral-fit/windings.tif", cache / "windings.tif")
    download(s, UMBILICUS, cache / "umbilicus.json")
    centre = json.loads((cache / "umbilicus.json").read_text())["control_points"]
    centre = sorted(centre, key=lambda p: p["z"])
    cz, cx, cy = (np.array([p[k] for p in centre], float) / 4 for k in "zxy")
    xyz, ids = read(cache), tifffile.imread(cache / "windings.tif")
    near = (xyz[..., 2] > z0 - 30) & (xyz[..., 2] < z1 + 30)
    winding = np.full(near.shape, np.nan)
    for r in np.flatnonzero(near.any(1)):
        k = xyz[r, :, 2] > 0
        p = xyz[r, k].astype(float)
        y, x = p[:, 1] - np.interp(p[:, 2], cz, cy), p[:, 0] - np.interp(p[:, 2], cz, cx)
        turns = np.unwrap(np.arctan2(y, x) / (2 * np.pi), period=1)
        known = ids[r, k] > 0
        winding[r, k] = turns - np.round(np.median(turns[known] - ids[r, k][known]) + 0.5)
    i, j = np.flatnonzero(near.any(1)), np.flatnonzero(near.any(0))
    i0, i1, j0, j1 = max(i[0] - 2, 0), i[-1] + 3, max(j[0] - 2, 0), j[-1] + 3
    xyz, near, winding = (v[i0:i1, j0:j1].copy() for v in (xyz, near, winding))
    normals = []
    for a in range(0, len(xyz), 200):  # a few rows at a time, for memory
        b = max(a - 2, 0)
        x = xyz[b : a + 202]
        n = np.cross(np.gradient(x, axis=1), np.gradient(x, axis=0))
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
        normals.append(n[a - b : a - b + 200][near[a : a + 200]].astype(np.float32))
    return xyz[near], winding[near], np.concatenate(normals)


def download(s, key, file):
    if file.exists():
        return
    part = file.with_name(file.name + ".part")
    with s.get(BUCKET + key, timeout=180, stream=True) as r:
        r.raise_for_status()
        with part.open("wb") as f:
            for block in r.iter_content(1 << 20):
                f.write(block)
    part.rename(file)


def beside(points, tree, surface, normals, usable=None, reach=20):
    """Index of the nearest surface point to each point, measured across the sheet, and that distance (99 for none)."""
    index, across = np.zeros(len(points), int), np.full(len(points), 99.0)
    for i in range(0, len(points), 300000):
        p = points[i : i + 300000]
        d, j = tree.query(p, k=8, distance_upper_bound=reach, workers=-1)
        found = np.isfinite(d)
        j = np.where(found, j, 0)
        h = np.where(found, np.abs(((p[:, None] - surface[j]) * normals[j]).sum(-1)), 99)
        if usable is not None:
            h = np.where(usable[j], h, 99)
        best, row = h.argmin(1), np.arange(len(p))
        index[i : i + 300000], across[i : i + 300000] = j[row, best], h[row, best]
    return index, across


def points_paris4(cache, z0, z1, first, last, patches=None, fit=None):
    """Full-size points of the checked patches in windings first to last, and their windings."""
    z0, z1 = z0 / 4, z1 / 4
    patches = checked_patches(z0, z1) if patches is None else patches
    surface, winding, normals = fitted_surface(cache, z0, z1) if fit is None else fit
    points = []
    for xyz in patches:
        xyz = xyz.astype(float)
        across = np.cross(np.gradient(xyz, axis=0), np.gradient(xyz, axis=1))
        points.append(
            xyz[np.isfinite(across[..., 0]) & (xyz[..., 2] >= z0) & (xyz[..., 2] < z1)]
        )
    points = np.concatenate(points)
    one = np.unique((points / 8).astype(int), axis=0, return_index=True)[1]  # one point per 77 microns
    points = points[one]
    j, across = beside(points, cKDTree(surface), surface, normals)
    known = (across < 3) & (winding[j] >= first) & (winding[j] < last)
    return points[known] * 4, winding[j][known]


def main():
    kind, *rest, out = sys.argv[1:]
    if kind == "0139":
        points, winding = points_0139(rest[0], rest[1], float(rest[2]), float(rest[3]))
    elif kind == "paris4":
        points, winding = points_paris4(rest[0], *map(float, rest[1:5]))
    else:
        raise SystemExit(__doc__)
    np.savez(out, points=points, winding=winding)
    print(f"wrote {out}: {len(points)} points in windings {winding.min():.1f} to {winding.max():.1f}")


if __name__ == "__main__":
    main()
