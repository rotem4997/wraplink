"""Load surface pieces stored as tifxyz folders."""

import json
from pathlib import Path

import numpy as np
import tifffile

SPACING = 80  # between vertices, voxels of a 2.4 micron scan; the method was tested at this spacing


def find(sources):
    """Every folder with x.tif, y.tif and z.tif at or below the given folders, sorted by path."""
    found = []
    for source in map(Path, sources):
        if not source.is_dir():
            raise FileNotFoundError(source)
        found += {p.parent for p in source.rglob("x.tif")}
    return sorted(set(found))


def spacing(xyz):
    """Median distance between neighbouring vertices."""
    ok = np.isfinite(xyz[..., 0])
    steps = []
    for axis in (0, 1):
        d = np.linalg.norm(np.diff(xyz, axis=axis), axis=-1)
        a = np.take(ok, range(ok.shape[axis] - 1), axis)
        b = np.take(ok, range(1, ok.shape[axis]), axis)
        steps.append(d[a & b])
    steps = np.concatenate(steps)
    return float(np.median(steps)) if len(steps) else np.nan


def load(folder, scale=1.0):
    """Vertices (rows, columns, xyz) in full-size voxels; NaN where the piece has no surface."""
    xyz = np.stack(
        [tifffile.imread(Path(folder) / f"{a}.tif") for a in "xyz"], -1
    ).astype(float)
    xyz[xyz[..., 2] <= 0] = np.nan
    return xyz * scale


def load_all(sources, scale=1.0, z=None, unit=1.0):
    """Names and vertex grids of the pieces that reach into z = (low, high), thinned to about SPACING.

    `unit` is how many full-size voxels the coordinates and z count as one, for coarse scans.
    """
    names, grids = [], []
    folders = find(sources)
    if not folders:
        raise ValueError("no tifxyz pieces found")
    for folder in folders:
        xyz = load(folder, scale / unit)
        h = xyz[..., 2]
        if not np.isfinite(h).any():
            continue
        if z and (np.nanmax(h) < z[0] or np.nanmin(h) > z[1]):
            continue
        gap = spacing(xyz)
        if gap > 1.5 * SPACING:
            raise ValueError(
                f"{folder}: vertices are {gap * unit:.0f} full-size voxels apart, expected about "
                f"{SPACING * unit:.0f} or less; check --piece-scale"
            )
        step = max(1, round(SPACING / gap)) if gap > 0 else 1
        names.append(str(folder))
        grids.append(xyz[::step, ::step])
    if not grids:
        raise ValueError("no piece reaches into this z range")
    return names, grids


def umbilicus(path):
    """z, x and y of the control points of a VC umbilicus JSON, in full-size voxels."""
    points = json.loads(Path(path).read_text())["control_points"]
    table = np.array([[p["z"], p["x"], p["y"]] for p in points], float)
    return table[np.argsort(table[:, 0])].T
