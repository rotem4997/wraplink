"""Estimate the scroll's centre line from the Lasagna normals, for scrolls without a published umbilicus."""

from concurrent.futures import ProcessPoolExecutor
from itertools import combinations

import numpy as np
from scipy.optimize import minimize

STEP = 24  # Lasagna voxels between slices


def centre(field, z):
    """The point (x, y, full-size voxels) that the sheet normals of one slice point to, inner sheets first."""
    nx, ny, known = field.normals(z)
    known = known.copy()
    known[::2] = False
    known[:, ::2] = False
    y, x = np.nonzero(known)
    normal = np.stack([nx[known], ny[known]], -1).astype(float)
    length = np.linalg.norm(normal, axis=1)
    flat = length > 0.5
    if flat.sum() < 100:
        raise ValueError(f"too few normals in Lasagna slice {z}")
    normal = normal[flat] / length[flat, None]
    p = np.stack([x[flat], y[flat]], -1) + 0.5

    def misfit(c, reach):
        d = p - c
        r = np.linalg.norm(d, axis=1) + 1e-6
        off = 1 - np.abs((d * normal).sum(1)) / r
        w = np.exp(-r / reach) if reach else np.ones(len(r))
        return (w * off).sum() / w.sum()

    c = np.median(p, 0)
    grid = np.array([[i, j] for i in range(-60, 61, 6) for j in range(-60, 61, 6)])
    for reach, size in ((0, 1), (150, 1), (60, 0.5), (30, 0.5)):
        tries = c + grid * size
        c = tries[np.argmin([misfit(t, reach) for t in tries])]
        first = c + np.array([[0, 0], [3, 0], [0, 3]])
        c = minimize(
            misfit,
            c,
            (reach,),
            method="Nelder-Mead",
            options={"xatol": 0.1, "initial_simplex": first},
        ).x
    return c * field.voxel


def line(field, z0, z1, workers=1):
    """A straight centre line through z0 to z1, as an umbilicus JSON object, and the points it was fitted to."""
    jobs = sorted({int(z / field.voxel) for z in np.arange(z0, z1, STEP * field.voxel)})
    if len(jobs) < 3:
        raise ValueError("the z range is too short for a centre line")
    if workers > 1:
        with ProcessPoolExecutor(workers) as pool:
            found = list(pool.map(centre, [field] * len(jobs), jobs))
    else:
        found = [centre(field, z) for z in jobs]
    z = (np.array(jobs) + 0.5) * field.voxel
    xy = np.array(found)
    fit = []
    for v in xy.T:  # Theil-Sen, so a single bad slice does not tilt it
        slope = np.median(
            [(v[j] - v[i]) / (z[j] - z[i]) for i, j in combinations(range(len(z)), 2)]
        )
        fit.append((slope, np.median(v - slope * z)))
    heights = np.arange(z0 - 4000, z1 + 4001, 400.0)
    points = [
        {"x": fit[0][0] * h + fit[0][1], "y": fit[1][0] * h + fit[1][1], "z": h}
        for h in heights
        if h >= 0
    ]
    return {"control_points": points}, np.column_stack([z, xy])
