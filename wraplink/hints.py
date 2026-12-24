"""Relative windings between pieces that lie on different sides of the scroll.

In a slice, start on a piece and follow the sheet direction given by the Lasagna normals round the
scroll. Where the path passes beside another piece, count the sheets in between with the Lasagna
density. Many such landings vote on one whole number per pair of pieces, and all pairs are then
solved together so that they agree with each other. Only positions are used: piece names, wrap
numbers and any known answer play no part.
"""

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import numpy as np
from scipy.ndimage import binary_erosion, map_coordinates
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, vstack
from scipy.spatial import cKDTree

SLICE_STEP = 184  # full-size voxels between slices
EDGE = 80  # full-size voxels kept free at both ends of the z range
NEAR_SLICE = 26  # a vertex belongs to a slice when it is this close, full-size voxels
PATH = 1300  # steps of one Lasagna voxel along the sheet
LOOK_EVERY = 16  # look for pieces beside the path every so many steps
MAX_TURN = 0.45  # stop counting landings beyond this part of a turn
REACH = 20  # how far beside the path to look, Lasagna voxels
ACROSS = (
    1.3  # a landing must lie straight across the sheets within this, Lasagna voxels
)
MAX_SHEETS = 4.6  # do not trust longer counts
MIN_LANDINGS, MIN_SLICES, MIN_SHARE = 15, 3, 0.6  # what a pair of pieces needs
PICKS = 3  # point pairs written per hint


@dataclass
class Landings:
    """One row per landing: vertex a, vertex b (piece, row, column), sheets, turn travelled, slice."""

    a: np.ndarray
    b: np.ndarray
    sheets: np.ndarray
    turn: np.ndarray
    z: np.ndarray


@dataclass
class Pair:
    """The vote of all landings between two pieces, in one direction round the scroll."""

    low: int
    high: int
    winding: int  # winding of `high` minus winding of `low`, where they face each other
    share: float
    landings: int
    rows: np.ndarray  # landings that agree
    sign: np.ndarray  # +1 when the landing runs from low to high


def direction(tensor, p):
    """Sheet direction at p (x, y) and how strong the prediction is there."""
    q = [map_coordinates(c, p[:, ::-1].T - 0.5, order=1) for c in tensor]
    angle = 0.5 * np.arctan2(2 * q[1], q[0] - q[2])
    return np.stack([-np.sin(angle), np.cos(angle)], -1), q[0] + q[2]


def follow(tensor, start, sign, centre, steps):
    """Paths along the sheet (steps + 1, points, xy); NaN after the prediction ends."""
    p = start.copy()
    path = [p.copy()]
    r = p - centre
    before = sign * np.stack([-r[:, 1], r[:, 0]], -1)
    before /= np.linalg.norm(before, axis=1)[:, None]
    alive = np.ones(len(p), bool)
    for _ in range(steps):
        t, w = direction(tensor, p)
        t *= np.where((t * before).sum(1) < 0, -1, 1)[:, None]
        t2, w2 = direction(tensor, p + t / 2)
        t2 *= np.where((t2 * t).sum(1) < 0, -1, 1)[:, None]
        alive &= (w > 0.05) & (w2 > 0.05)
        p = np.where(alive[:, None], p + t2, p)
        before = t2
        path.append(np.where(alive[:, None], p, np.nan))
    return np.array(path)


def land(field, grids, centres, z):
    """All landings in one Lasagna slice."""
    v = field.voxel
    height = (z + 0.5) * v
    points, vertex = [], []
    for i, xyz in enumerate(grids):
        near = np.abs(xyz[..., 2] - height) < NEAR_SLICE  # False for NaN
        r, c = np.nonzero(near)
        points.append(xyz[near][:, :2] / v)
        vertex.append(np.stack([np.full(len(r), i), r, c], -1))
    points, vertex = np.concatenate(points), np.concatenate(vertex)
    empty = np.empty((0, 9))
    if len(points) < 2:
        return empty
    nx, ny, _ = field.normals(z)
    tensor = np.stack([nx * nx, nx * ny, ny * ny])
    sheets = field.sheets(z)
    centre = np.array([np.interp(height, centres[0], c) for c in centres[1:]]) / v
    tree = cKDTree(points)
    start = np.arange(0, len(points), 5)
    out = []
    for sign in (1, -1):
        path = follow(tensor, points[start], sign, centre, PATH)
        angle = np.arctan2(path[..., 1] - centre[1], path[..., 0] - centre[0])
        turn = np.unwrap(np.nan_to_num(angle), axis=0) / (2 * np.pi)
        for i in range(20, PATH + 1, LOOK_EVERY):
            gone = turn[i] - turn[0]
            ok = np.isfinite(path[i, :, 0]) & (np.abs(gone) < MAX_TURN)
            if not ok.any():
                continue
            p, s, far = path[i][ok], start[ok], gone[ok]
            t, _ = direction(tensor, p)
            n = np.stack([t[:, 1], -t[:, 0]], -1)
            n *= np.sign((n * (p - centre)).sum(1))[:, None]  # outward
            d, j = tree.query(p, k=60, distance_upper_bound=REACH)
            for k in range(d.shape[1]):
                hit = np.isfinite(d[:, k])
                to = j[hit, k]
                step = points[to] - p[hit]
                across = (step * n[hit]).sum(1)
                straight = np.abs((step * t[hit]).sum(1)) < ACROSS
                if not straight.any():
                    continue
                a, b = p[hit][straight], points[to[straight]]
                f = np.linspace(0, 1, 24)[None, :, None]
                line = a[:, None] + (b - a)[:, None] * f
                mean = (
                    map_coordinates(
                        sheets,
                        [line[..., 1].ravel() - 0.5, line[..., 0].ravel() - 0.5],
                        order=1,
                    )
                    .reshape(len(a), -1)
                    .mean(1)
                )
                count = mean * np.linalg.norm(b - a, axis=1) * np.sign(across[straight])
                keep = np.abs(count) < MAX_SHEETS
                out.append(
                    np.column_stack(
                        [
                            vertex[s[hit][straight][keep]],
                            vertex[to[straight][keep]],
                            count[keep],
                            far[hit][straight][keep],
                            np.full(keep.sum(), z),
                        ]
                    )
                )
    return np.concatenate(out) if out else empty


def slices(field, z0, z1):
    """Lasagna slices to look at between two full-size heights."""
    heights = np.arange(z0 + EDGE, z1, SLICE_STEP)
    return sorted({int(h / field.voxel) for h in heights})


def landings(field, grids, centres, z0, z1, workers=1):
    """Follow the sheets in every slice of the z range."""
    jobs = slices(field, z0, z1)
    if len(jobs) < MIN_SLICES:
        raise ValueError(
            f"the z range holds {len(jobs)} slices, at least {MIN_SLICES} are needed"
        )
    if workers > 1:
        with ProcessPoolExecutor(workers) as pool:
            n = len(jobs)
            rows = list(pool.map(land, [field] * n, [grids] * n, [centres] * n, jobs))
    else:
        rows = [land(field, grids, centres, z) for z in jobs]
    rows = np.concatenate(rows)
    ends = rows[:, :6].astype(int)
    return Landings(ends[:, :3], ends[:, 3:], rows[:, 6], rows[:, 7], rows[:, 8])


def vote(found):
    """One whole number per pair of pieces and direction round the scroll."""
    a, b = found.a[:, 0], found.b[:, 0]
    sign = np.where(a <= b, 1, -1)
    low, high = np.minimum(a, b), np.maximum(a, b)
    turn, count = found.turn * sign, found.sheets * sign
    size = int(high.max()) + 1 if len(high) else 1
    key = (low.astype(np.int64) * size + high) * 2 + (turn > 0)
    order = np.argsort(key, kind="stable")
    out = []
    for q in np.split(order, np.flatnonzero(np.diff(key[order])) + 1):
        if (
            len(q) < MIN_LANDINGS
            or low[q[0]] == high[q[0]]
            or len(set(found.z[q])) < MIN_SLICES
        ):
            continue
        winding = int(np.round(np.median(count[q])))
        good = np.abs(count[q] - winding) < 0.6
        if good.mean() < MIN_SHARE:
            continue
        out.append(
            Pair(
                int(low[q[0]]),
                int(high[q[0]]),
                winding,
                float(good.mean()),
                len(q),
                q[good],
                sign[q][good],
            )
        )
    return out


def unwrapped(grids, centres):
    """Angle of every vertex round the centre, in turns, without a jump inside a piece."""
    out = []
    for xyz in grids:
        ok = np.isfinite(xyz[..., 0])
        p = xyz[ok]
        angle = np.full(ok.shape, np.nan)
        angle[ok] = np.arctan2(
            p[:, 1] - np.interp(p[:, 2], centres[0], centres[2]),
            p[:, 0] - np.interp(p[:, 2], centres[0], centres[1]),
        ) / (2 * np.pi)
        column = np.array(
            [
                np.angle(np.nanmean(np.exp(2j * np.pi * a[np.isfinite(a)])))
                / (2 * np.pi)
                if np.isfinite(a).any()
                else np.nan
                for a in angle.T
            ]
        )
        known = np.isfinite(column)
        column[known] = np.unwrap(column[known], period=1)
        out.append(angle + np.round(column[None] - angle))
    return out


def crossings(found, pairs, angles):
    """Per pair: how often the way from low to high passes the start of a turn."""
    at = lambda ends: np.array([angles[i][r, c] for i, r, c in ends])
    out = []
    for p in pairs:
        travelled = found.turn[p.rows]
        between = at(found.b[p.rows]) - at(found.a[p.rows])
        k = np.round(travelled - between) * p.sign
        out.append((float(np.median(k)), k))
    return out


def solve(pairs, cross, sense="ACW"):
    """One winding per piece by weighted least absolute deviation; returns the agreed hint per pair.

    `sense` is Villa's spiral_outward_sense. "ACW": the sheet comes closer to the centre as the
    angle from x to y grows. The wrong one makes ways round the scroll contradict each other.
    """
    turn = {"ACW": 1, "CW": -1}[sense]
    nodes = sorted({x for p in pairs for x in (p.low, p.high)})
    index = {x: i for i, x in enumerate(nodes)}
    n, m = len(nodes), len(pairs)
    a = np.array([index[p.low] for p in pairs])
    b = np.array([index[p.high] for p in pairs])
    value = np.array([p.winding - turn * c for p, (c, _) in zip(pairs, cross)], float)
    weight = np.array([min(p.landings, 200) ** 0.5 * p.share for p in pairs])
    row = np.arange(m)

    def side(s):
        data = np.r_[-s * np.ones(m), s * np.ones(m), -np.ones(m)]
        return coo_matrix(
            (data, (np.r_[row, row, row], np.r_[a, b, n + row])), (m, n + m)
        )

    answer = linprog(
        np.r_[np.zeros(n), weight],
        A_ub=vstack([side(1), side(-1)]).tocsr(),
        b_ub=np.r_[value, -value],
        bounds=[(None, None)] * n + [(0, None)] * m,
        method="highs",
    )
    if answer.x is None:
        raise RuntimeError(f"the pairs could not be solved together: {answer.message}")
    x = answer.x[:n]
    return [round(float(x[j] - x[i] + turn * c)) for i, j, (c, _) in zip(a, b, cross)]


def interior(xyz, z0, z1):
    """Vertices well inside a piece and the z range, so a point does not sit on a ragged edge."""
    inside = (xyz[..., 2] > z0 + EDGE) & (xyz[..., 2] < z1 - EDGE)
    whole = np.isfinite(xyz[..., 0])
    for times in (4, 3, 2, 1, 0):
        m = binary_erosion(whole, np.ones((3, 3)), iterations=times) if times else whole
        if (m & inside).sum() >= 6:
            break
    rc = np.argwhere(m & inside)
    return (rc, cKDTree(rc)) if len(rc) else None


def pick(found, pairs, cross, windings, grids, z0, z1, seed=0):
    """Up to PICKS point pairs per hint: [(pair number, xyz on low, xyz on high, winding), ...]."""
    rng = np.random.default_rng(seed)
    inner, out = {}, []
    for number, (p, (middle, k), winding) in enumerate(zip(pairs, cross, windings)):
        good = np.flatnonzero(np.abs(k - middle) < 0.1)
        if not len(good):
            continue
        for g in rng.choice(good, min(PICKS, len(good)), replace=False):
            ends = [found.a[p.rows[g]], found.b[p.rows[g]]][:: int(p.sign[g])]
            place = []
            for i, r, c in ends:
                if i not in inner:
                    inner[i] = interior(grids[i], z0, z1)
                if inner[i] is not None:
                    rc, tree = inner[i]
                    place.append(grids[i][tuple(rc[tree.query([r, c])[1]])])
            if len(place) == 2:
                out.append((number, *place, winding))
    return out


def collections(points, first_id=1):
    """VC3D point collections: two points each, with their windings relative to one another."""
    out = {}
    for n, (number, low, high, winding) in enumerate(points):
        ends = {}
        for k, (xyz, w) in enumerate(((low, 0), (high, winding))):
            ends[str(first_id + 2 * n + k)] = {
                "p": [float(x) for x in xyz],
                "wind_a": float(w),
                "creation_time": 0,
            }
        out[str(n)] = {
            "name": f"wraplink_{number}_{n}",
            "color": [0.8, 0.4, 0.2],
            "metadata": {"winding_is_absolute": False},
            "points": ends,
        }
    return {"vc_pointcollections_json_version": "1", "collections": out}
