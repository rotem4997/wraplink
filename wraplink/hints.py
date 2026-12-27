"""Relative windings between pieces that lie on different sides of the scroll.

In a slice, start on a piece and follow the sheet direction given by the Lasagna normals round the
scroll. Where the path passes beside another piece, count the sheets in between with the Lasagna
density. Many such landings vote on one whole number per pair of pieces, and all pairs are then
solved together so that they agree with each other. Only positions are used: piece names, wrap
numbers and any known answer play no part.
"""

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace

import numpy as np
from scipy.ndimage import binary_erosion, gaussian_filter, label, map_coordinates
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import breadth_first_order, connected_components, maximum_flow
from scipy.spatial import cKDTree

# Lengths below are in voxels of a 2.4 micron scan, where a Lasagna voxel is 16 of them. In a coarser
# scan it is 4, about the same size on the papyrus, so `do_hints` in cli.py brings everything to
# this unit first and the point pairs back at the end.
VOXEL = 16
SLICE_STEP = 184  # between slices
EDGE = 80  # kept free at both ends of the z range
NEAR_SLICE = 26  # a vertex belongs to a slice when it is this close
PATH = 1300  # steps of one Lasagna voxel along the sheet
LOOK_EVERY = 16  # look for pieces beside the path every so many steps
MAX_TURN = 0.45  # stop counting landings beyond this part of a turn
REACH = 20  # how far beside the path to look, Lasagna voxels
ACROSS = (
    1.3  # a landing must lie straight across the sheets within this, Lasagna voxels
)
MAX_SHEETS = 4.6  # do not trust longer counts
COUNTED = 7  # longest count kept until the density is checked, or its limit looks like a distance
MIN_LANDINGS, MIN_SLICES, MIN_SHARE = 15, 3, 0.6  # what a pair of pieces needs
NEAR = 0.15  # a link counts for less by a factor e for every such part of a turn travelled
CLEARLY = 1.3  # a piece moves in `recheck` when the new number has so much more behind it
ROUNDS = 10
BLOCK = 8  # vertices a side, for the second look at a piece
MAX_OFF = 6  # how far off a block may say its piece is
TOUCH = 24  # another piece this close to a vertex touches it
ASIDE = 90  # how far to the side to look for one
SCALES = np.arange(0.9, 2.001, 0.02)  # how many sheets Lasagna may count for one
ENOUGH = 300  # pairs of pieces that face each other, needed to tell
AROUND = 1000  # the scale at a radius is read from the pairs this close to it
BETTER = 0.9  # start from that scale only if the links then contradict each other so much less
ADAPT = 4  # rounds of reading the local scale from the numbers and numbering again
CELL = (0.5, 1 / 16, 500)  # windings, turns and height; the local scale is read in such cells
SMOOTH = (1, 1 / 16, 1500)  # and smoothed over these
SHORT = 2  # sheets; a longer count that is numbered one off would pull the scale until it seems right
PRIOR = 200  # sheets' worth of trust in the scale of the whole window
TRIES = 40  # pieces from which `loose_block` starts
LARGE = 0.1  # share of the surface that makes a block worth a warning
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
    travelled: float = 0.0  # typical part of a turn between the two

    @property
    def weight(self):
        """More landings, better agreement and a shorter way make a count more reliable."""
        clear = self.share - 0.35
        return min(self.landings, 200) ** 0.5 * clear * np.exp(-self.travelled / NEAR)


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
                keep = np.abs(count) < COUNTED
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


def slices(field, z0, z1, step=SLICE_STEP):
    """Lasagna slices to look at between two full-size heights."""
    heights = np.arange(z0 + EDGE, z1, step)
    return sorted({int(h / field.voxel) for h in heights})


def misfit(field, grids, z0, z1, most=9):
    """Angle in degrees between each piece and the Lasagna normals, in the slice plane (median).

    The method follows the Lasagna normals, so where they do not fit the pieces its counts mean
    nothing. NaN where fewer than 10 vertices could be compared.
    """
    ways = []
    for g in grids:
        across = np.cross(np.gradient(g, axis=0), np.gradient(g, axis=1))
        ways.append(across[..., :2])
    jobs = slices(field, z0, z1)
    jobs = [jobs[i] for i in np.unique(np.linspace(0, len(jobs) - 1, most).astype(int))]
    off = [[] for _ in grids]
    for z in jobs:
        nx, ny, _ = field.normals(z)
        tensor = np.stack([nx * nx, nx * ny, ny * ny])
        for i, (g, n) in enumerate(zip(grids, ways)):
            size = np.linalg.norm(n, axis=-1)
            near = np.abs(g[..., 2] - (z + 0.5) * field.voxel) < NEAR_SLICE
            near &= size > 0  # False for NaN
            if near.any():
                along, strength = direction(tensor, g[near][:, :2] / field.voxel)
                lean = np.abs((along * n[near]).sum(1) / size[near])
                off[i].append(np.degrees(np.arcsin(lean.clip(0, 1)))[strength > 0.05])
    off = [np.concatenate(o) if o else np.empty(0) for o in off]
    return np.array([np.median(o) if len(o) >= 10 else np.nan for o in off])


def landings(field, grids, centres, z0, z1, workers=1, step=SLICE_STEP):
    """Follow the sheets in every slice of the z range."""
    jobs = slices(field, z0, z1, step)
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
    ends = rows[:, :6].astype(np.int32)
    return Landings(ends[:, :3], ends[:, 3:], rows[:, 6], rows[:, 7], rows[:, 8])


def trusted(found):
    """Only the landings whose counts are short enough. Call it after the counts are corrected."""
    k = np.abs(found.sheets) < MAX_SHEETS
    return Landings(found.a[k], found.b[k], found.sheets[k], found.turn[k], found.z[k])


def miscount(found, grids, centres):
    """How many sheets the density counts for every real one, read from the pieces alone.

    Pieces that face each other are a whole number of sheets apart, so the right scale is the one
    that brings their counts closest to whole numbers. Returns the scale of every landing (it may
    change with the radius) and the scale of all together, or None when there are too few pairs and
    there is nothing to tell by.
    """
    q = np.flatnonzero(np.abs(found.turn) < 0.1)
    a, b = found.a[q, 0].astype(np.int64), found.b[q, 0].astype(np.int64)
    sheets = np.where(a < b, 1, -1) * found.sheets[q]
    p = look_up(grids, found.a)
    z, x, y = centres
    radius = np.hypot(p[:, 0] - np.interp(p[:, 2], z, x), p[:, 1] - np.interp(p[:, 2], z, y))
    key = np.minimum(a, b) * len(grids) + np.maximum(a, b)
    order = np.argsort(key, kind="stable")
    apart = []
    for rows in np.split(order, np.flatnonzero(np.diff(key[order])) + 1):
        if len(rows) < 8:
            continue
        low, middle, high = np.percentile(sheets[rows], [25, 50, 75])
        if high - low < 0.5 and 0.5 < abs(middle) < 6:
            apart.append((np.median(radius[q[rows]]), abs(middle)))
    if len(apart) < ENOUGH:
        return None
    at, count = np.array(apart).T

    def best(count):
        return SCALES[np.cos(2 * np.pi * count / SCALES[:, None]).mean(1).argmax()]

    whole = best(count)
    places = np.arange(at.min(), at.max() + 400, 400)
    near = [np.abs(at - r) < AROUND for r in places]
    enough = [n.sum() >= ENOUGH for n in near]
    if not any(enough):
        return np.full(len(radius), whole), whole
    scale = [best(count[n]) for n, e in zip(near, enough) if e]
    return np.interp(radius, places[enough], scale), whole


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
                float(np.median(np.abs(turn[q][good]))),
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


def look_up(angles, ends):
    """The angle, or whatever else the grids hold, at every (piece, row, column)."""
    wide = np.array([a.shape[1] for a in angles])
    begin = np.r_[0, np.cumsum([a.shape[0] * a.shape[1] for a in angles])[:-1]]
    i, r, c = np.asarray(ends).reshape(-1, 3).T
    return np.concatenate([a.reshape(-1, *a.shape[2:]) for a in angles])[begin[i] + r * wide[i] + c]


def crossings(found, pairs, angles):
    """Per pair: how often the way from low to high passes the start of a turn."""
    out = []
    if not pairs:
        return out
    gone = look_up(angles, found.b) - look_up(angles, found.a)
    for p in pairs:
        travelled = found.turn[p.rows]
        between = gone[p.rows]
        k = np.round(travelled - between) * p.sign
        out.append((float(np.median(k)), k))
    return out


def number(pairs, cross, sense="ACW"):
    """One whole number per piece by weighted least absolute deviation.

    The winding of a vertex is the number of its piece minus (sense "ACW") or plus ("CW") its angle
    in turns, as `unwrapped` gives it. `sense` is Villa's spiral_outward_sense. "ACW": the sheet
    comes closer to the centre as the angle from x to y grows. The wrong one makes ways round the
    scroll contradict each other. Returns {piece: (number, group, support)}. Numbers can only be
    compared inside a group of linked pieces, and only their differences mean something. `support`
    is the weight share of the links of a piece that agree with its number.
    """
    turn = {"ACW": 1, "CW": -1}[sense]
    nodes = sorted({x for p in pairs for x in (p.low, p.high)})
    index = {x: i for i, x in enumerate(nodes)}
    n, m = len(nodes), len(pairs)
    a = np.array([index[p.low] for p in pairs])
    b = np.array([index[p.high] for p in pairs])
    value = np.array([p.winding - turn * c for p, (c, _) in zip(pairs, cross)], float)
    weight = np.array([p.weight for p in pairs])
    row = np.arange(m)
    # solved from the other side: one row per piece instead of two per pair, so that tens of
    # thousands of pairs take seconds; the numbers are the prices of the rows
    ends = coo_matrix((np.r_[-np.ones(m), np.ones(m)], (np.r_[a, b], np.r_[row, row])), (n, m))
    answer = linprog(
        -value,
        A_eq=ends.tocsr(),
        b_eq=np.zeros(n),
        bounds=np.c_[-weight, weight],
        method="highs",
    )
    if answer.x is None:
        raise RuntimeError(f"the pairs could not be solved together: {answer.message}")
    x = -answer.eqlin.marginals
    group = connected_components(coo_matrix((np.ones(m), (a, b)), (n, n)), False)[1]
    x = np.round(x - np.array([x[group == g].min() for g in group])).astype(int)
    agree = np.abs(x[b] - x[a] - value) < 0.5
    all_links = np.bincount(np.r_[a, b], np.r_[weight, weight], n)
    good = np.bincount(np.r_[a, b], np.r_[weight * agree, weight * agree], n)
    return {
        node: (int(x[i]), int(group[i]), float(good[i] / all_links[i]))
        for i, node in enumerate(nodes)
    }


def recheck(found, angles, numbers, sense="ACW"):
    """Let every piece vote once more with all its landings, now that its neighbours have a number.

    The pairs need many landings that agree, so small pieces and hard places lose most of theirs.
    Here each landing counts on its own. Pieces are asked in turn until nothing changes; one moves
    only when the new number has clearly more behind it, and pieces outside the largest group join
    when they can. Returns numbers like `number`; `support` is the share of the votes of a piece
    that agree with its number.
    """
    turn = {"ACW": 1, "CW": -1}[sense]
    groups = [g for _, g, _ in numbers.values()]
    largest = max(set(groups), key=groups.count)
    x = np.full(len(angles), np.nan)
    for i, (n, group, _) in numbers.items():
        if group == largest:
            x[i] = n
    ends = found.a[:, 0] != found.b[:, 0]
    a, b, gone = found.a[ends], found.b[ends], found.turn[ends]
    between = look_up(angles, b) - look_up(angles, a)
    step = found.sheets[ends] - turn * np.round(gone - between)
    weight = np.tile(np.exp(-np.abs(gone) / NEAR), 2)
    piece, other = np.r_[a[:, 0], b[:, 0]], np.r_[b[:, 0], a[:, 0]]
    step = np.r_[-step, step]
    order = np.argsort(piece, kind="stable")
    rows = np.split(order, np.searchsorted(piece[order], np.arange(1, len(angles))))
    support = {}
    for _ in range(ROUNDS):
        moved = False
        for i, q in enumerate(rows):
            says = x[other[q]] + step[q]
            q, says = q[np.isfinite(says)], says[np.isfinite(says)]
            if len(q) < MIN_LANDINGS:
                continue
            whole = np.round(says)
            choice, which = np.unique(whole, return_inverse=True)
            clear = weight[q] * (np.abs(says - whole) < 0.4)
            votes = np.bincount(which.ravel(), clear)
            best, now = votes.max(), votes[choice == x[i]].sum()
            if best > CLEARLY * now:
                x[i] = choice[votes.argmax()]
                moved, now = True, best
            support[i] = float(now / weight[q].sum())
        if not moved:
            break
    x -= np.nanmin(x)
    out = {i: (int(x[i]), 0, support.get(i, 0.0)) for i in np.flatnonzero(np.isfinite(x))}
    rest = sorted({g for g in groups if g != largest})
    for i, (n, group, share) in numbers.items():
        if i not in out:
            out[i] = (n, 1 + rest.index(group), share)
    return out


def contradiction(found, pairs, cross, numbers, sense="ACW"):
    """Weight share of the links that the numbers go against. Needs no known answer."""
    turn = {"ACW": 1, "CW": -1}[sense]
    against = total = 0.0
    for p, (c, _) in zip(pairs, cross):
        low, high = numbers.get(p.low), numbers.get(p.high)
        if low and high and low[1] == high[1]:
            total += p.weight
            against += p.weight * (abs(high[0] - low[0] - p.winding + turn * c) > 0.5)
    return against / total if total else 0.0


def local_scale(found, angles, numbers, scale, sense="ACW"):
    """How many sheets the density counts for every real one, place by place, given the numbers.

    The numbers say how many sheets lie between the ends of every landing. Landings that agree with
    them are compared with what they counted, in cells of winding, angle and height. Where there are
    few, the scale of the whole window takes over. `found` holds the counts as they came, `scale` is
    the one used so far. Returns the new scale of every landing.
    """
    turn = {"ACW": 1, "CW": -1}[sense]
    groups = [g for _, g, _ in numbers.values()]
    largest = max(set(groups), key=groups.count)
    x = np.full(len(angles), np.nan)
    for i, (n, group, _) in numbers.items():
        if group == largest:
            x[i] = n
    a, b = found.a, found.b
    angle = look_up(angles, a)
    gone = np.round(found.turn - (look_up(angles, b) - angle))
    sheets = x[b[:, 0]] - x[a[:, 0]] + turn * gone
    winding = x[a[:, 0]] - turn * angle  # where the landing starts
    agree = (np.abs(sheets) >= 1) & (np.abs(sheets) <= SHORT)  # False for NaN
    agree &= np.abs(found.sheets / scale - sheets) < 0.6
    if not agree.any():
        return scale
    low = np.nanmin(winding) - 6
    height = (found.z - found.z.min()) * VOXEL
    size = (
        int((np.nanmax(winding) + 6 - low) / CELL[0]) + 1,
        round(1 / CELL[1]),
        int(height.max() / CELL[2]) + 1,
    )

    def cells(at, rows):
        row = np.clip(np.nan_to_num((at - low) / CELL[0]), 0, size[0] - 1).astype(int)
        column = (angle[rows] % 1 / CELL[1]).astype(int) % size[1]
        return row, column, (height[rows] / CELL[2]).astype(int)

    where = cells((winding + sheets / 2)[agree], agree)
    counted, real = np.zeros(size), np.zeros(size)
    np.add.at(counted, where, (found.sheets * np.sign(sheets))[agree])
    np.add.at(real, where, np.abs(sheets[agree]))
    whole = counted.sum() / real.sum()
    wide = [s / c for s, c in zip(SMOOTH, CELL)]
    one = np.zeros(size)
    one[tuple(k // 2 for k in size)] = 1
    peak = gaussian_filter(one, wide, mode=("nearest", "wrap", "nearest")).max()
    counted, real = (
        gaussian_filter(v, wide, mode=("nearest", "wrap", "nearest")) / peak
        for v in (counted, real)
    )
    field = (counted + PRIOR * whole) / (real + PRIOR)
    return field[cells(winding + found.sheets / whole / 2, slice(None))]


@dataclass
class Answer:
    """What the landings say after the vote, the solution and the second vote."""

    found: Landings
    pairs: list
    cross: list
    first: dict
    numbers: dict
    against: float
    scale: np.ndarray  # one per landing as it came, before `trusted`


def answer(found, angles, sense="ACW", scale=1.0):
    """Vote, solve and vote again with the counts divided by `scale`; None without any pair."""
    scale = np.broadcast_to(scale, found.sheets.shape)
    used = trusted(replace(found, sheets=found.sheets / scale))
    pairs = vote(used)
    if not pairs:
        return None
    cross = crossings(used, pairs, angles)
    first = number(pairs, cross, sense)
    numbers = recheck(used, angles, first, sense)
    against = contradiction(used, pairs, cross, numbers, sense)
    return Answer(used, pairs, cross, first, numbers, against, scale)


def adapted(found, grids, centres, angles, sense="ACW"):
    """Like `answer`, with the counts corrected place by place.

    Lasagna's density counts too many or too few sheets, and not everywhere the same. The first
    numbers show where, a corrected count gives better numbers, and so on. One scale for all,
    `miscount`, is only a place to start from, and only where the links then agree clearly better.
    """

    def brief(scale):  # an answer holds its own copy of the landings, so keep only what is needed
        got = answer(found, angles, sense, scale)
        return got and (got.against, got.numbers, got.scale)

    best = brief(1.0)
    if best is None:
        return None
    whole = miscount(found, grids, centres)
    if whole:
        other = brief(whole[0])
        if other and other[0] < BETTER * best[0]:
            best = other
    for _ in range(ADAPT - 1):
        best = brief(local_scale(found, angles, *best[1:], sense)) or best
    last = answer(found, angles, sense, local_scale(found, angles, *best[1:], sense))
    return last or answer(found, angles, sense, best[2])


def loose_block(pairs, cross, numbers, grids, sense="ACW", seed=0):
    """The large block of pieces that could most easily move by one winding, all together.

    The numbers can be right on both sides of a seam and one off across it, and then few links speak
    against it. So hold the largest piece, move another one by one winding, and let every other
    piece go with the side where the links are contradicted least (a minimum cut). Returns how much
    contradiction the move adds for the weight of the links it stretches (about 0.4 or more in good
    windows, near 0 or below when nothing decides), and the names of the pieces, as indices. (inf,
    []) when no block holds LARGE of the surface.
    """
    turn = {"ACW": 1, "CW": -1}[sense]
    groups = [g for _, g, _ in numbers.values()]
    largest = max(set(groups), key=groups.count)
    nodes = [i for i, v in numbers.items() if v[1] == largest]
    index = {x: k for k, x in enumerate(nodes)}
    surface = np.array([np.isfinite(grids[i][..., 0]).sum() for i in nodes], float)
    surface /= surface.sum()
    n = len(nodes)
    links = [
        (index[p.low], index[p.high], p.weight, p.winding - turn * c)
        for p, (c, _) in zip(pairs, cross)
        if p.low in index and p.high in index
    ]
    if n < 3 or not links:
        return np.inf, []
    a, b, weight, value = map(np.array, zip(*links))
    x = np.array([numbers[i][0] for i in nodes])
    off = x[b] - x[a] - value
    # what it costs when only b moves up, and when only a does; the sum is never negative
    only_b = weight * (np.abs(off + 1) - np.abs(off))
    only_a = weight * (np.abs(off - 1) - np.abs(off))
    alone, edge_ab, edge_ba = np.zeros(n), only_b.copy(), only_a.copy()
    for edge, other, up, down in ((edge_ab, edge_ba, b, a), (edge_ba, edge_ab, a, b)):
        gain = edge < 0  # moved over to the pieces, because a cut takes no negative weight
        np.add.at(alone, up[gain], edge[gain])
        np.add.at(alone, down[gain], -edge[gain])
        other[gain] += edge[gain]
        edge[gain] = 0
    stay, move = n, n + 1
    every = np.arange(n)
    start = np.r_[a, b, np.full(n, stay), every]
    end = np.r_[b, a, every, np.full(n, move)]
    room = np.r_[edge_ab, edge_ba, np.maximum(alone, 0), np.maximum(-alone, 0)]
    hub = int(surface.argmax())
    rng = np.random.default_rng(seed)
    others = rng.choice(n, min(n, TRIES, np.count_nonzero(surface)), replace=False, p=surface)
    best = np.inf, []
    for other in others[others != hub]:
        for fixed, moved in ((hub, other), (other, hub)):
            flow = csr_matrix(
                (
                    np.round(np.r_[room, 1e6, 1e6] * 1000).astype(np.int32),
                    (np.r_[start, stay, moved], np.r_[end, fixed, move]),
                ),
                (n + 2, n + 2),
            )
            left = flow - maximum_flow(flow, stay, move).flow
            left.data = np.maximum(left.data, 0)
            left.eliminate_zeros()
            up = np.ones(n + 2, bool)
            up[breadth_first_order(left, stay, return_predecessors=False)] = False
            up = up[:n]
            share = surface[up].sum()
            if not LARGE <= share <= 1 - LARGE:
                continue
            stretched = up[a] != up[b]
            cost = only_b[up[b] & ~up[a]].sum() + only_a[up[a] & ~up[b]].sum()
            ratio = cost / weight[stretched].sum() if stretched.any() else 0.0
            if ratio < best[0]:
                side = up if share <= 0.5 else ~up
                best = float(ratio), [nodes[k] for k in np.flatnonzero(side)]
    return best


def second_look(found, angles, numbers, sense="ACW"):
    """Ask small blocks of every piece again, now that all pieces have a number.

    Returns the share of clear blocks that want another number than their piece has, and the widest
    gap: the smallest count that still carries links across the thinnest place, 1 where neighbouring
    sheets are both there. The share says whether pieces jump between sheets on the whole; it does
    not find the single piece that does.
    """
    turn = {"ACW": 1, "CW": -1}[sense]
    known = np.array(list(numbers))
    ends = np.isin(found.a[:, 0], known) & np.isin(found.b[:, 0], known)
    ends &= found.a[:, 0] != found.b[:, 0]
    if not ends.any():
        return 0.0, 0
    a, b, count, gone = (v[ends] for v in (found.a, found.b, found.sheets, found.turn))
    x = np.zeros(known.max() + 1)
    x[known] = [numbers[i][0] for i in known]
    angle_a, angle_b = look_up(angles, a), look_up(angles, b)
    k = np.round(gone - (angle_b - angle_a))
    off = count - turn * k - (x[b[:, 0]] - x[a[:, 0]])
    weight = np.exp(-np.abs(gone) / NEAR)

    vertex = np.concatenate([a, b])
    wants = np.concatenate([-off, off])
    both = np.r_[weight, weight]
    _, block = np.unique(
        np.c_[vertex[:, 0], vertex[:, 1:] // BLOCK], axis=0, return_inverse=True
    )
    block = block.ravel()
    votes = np.array(
        [
            np.bincount(block, both * (np.abs(wants - s) < 0.4))
            for s in range(-MAX_OFF, MAX_OFF + 1)
        ]
    )
    clear = (np.bincount(block) >= 10) & (
        votes.max(0) >= 0.5 * np.bincount(block, both)
    )
    other = votes.argmax(0) != MAX_OFF
    doubt = float(other[clear].mean()) if clear.any() else 0.0

    near = (np.abs(gone) < 0.25) & (np.abs(off) < 0.4) & (np.abs(count) > 0.5)
    start = (x[a[:, 0]] - turn * angle_a)[near]
    low, high = np.sort([start, start + count[near]], axis=0)
    size = np.round(np.abs(count[near]))
    widest = 0
    if len(low):
        for level in np.arange(*np.percentile(np.r_[low, high], [5, 95]), 0.25):
            over = size[(low < level) & (high > level)]
            if len(over) >= 20:
                widest = max(widest, int(np.percentile(over, 10)))
    return doubt, widest


def solve(pairs, cross, sense="ACW", numbers=None):
    """The hint per pair that agrees with all the others, from one number per piece."""
    turn = {"ACW": 1, "CW": -1}[sense]
    x = numbers or number(pairs, cross, sense)
    return [
        round(x[p.high][0] - x[p.low][0] + turn * c) for p, (c, _) in zip(pairs, cross)
    ]


def crowded(grids):
    """Per piece, the vertices where another piece touches or crosses it.

    Villa ties a hint point to the piece it lies on by position alone. Where two pieces touch, that
    can be the wrong one, so no point is put there.
    """
    valid = [np.isfinite(g[..., 0]) for g in grids]
    points, normals, owner = [], [], []
    for i, (g, ok) in enumerate(zip(grids, valid)):
        if min(g.shape[:2]) > 1:
            n = np.cross(np.gradient(g, axis=0), np.gradient(g, axis=1))
            n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
        else:
            n = np.full(g.shape, np.nan)
        points.append(g[ok])
        normals.append(n[ok])
        owner.append(np.full(ok.sum(), i))
    points, normals, owner = map(np.concatenate, (points, normals, owner))
    touch = np.zeros(len(points), bool)
    if len(points):
        tree = cKDTree(points)
        for part in np.array_split(np.arange(len(points)), len(points) // 100000 + 1):
            d, j = tree.query(points[part], k=24, distance_upper_bound=ASIDE, workers=-1)
            j = np.where(np.isfinite(d), j, part[:, None])
            apart = np.abs(((points[part][:, None] - points[j]) * normals[j]).sum(-1))
            apart = np.where(np.isfinite(apart), apart, d)  # no normal on a rim
            touch[part] = ((owner[j] != owner[part][:, None]) & (apart < TOUCH)).any(1)
    out, i = [], 0
    for ok in valid:
        mask = np.zeros(ok.shape, bool)
        mask[ok] = touch[i : i + ok.sum()]
        out.append(mask)
        i += ok.sum()
    return out


def interior(xyz, z0, z1, taken=None):
    """Vertices well inside the part of a piece that Villa's fit works on.

    The fit takes one vertex off every edge and keeps only the largest connected part of a piece in
    its z range. It treats a hint point elsewhere as a loose point and, late in the fit, snaps it on
    its own, which tore our test fits apart. So no point is put there.
    """
    whole = binary_erosion(np.isfinite(xyz[..., 0]))  # the same steps as Villa, to get the same part
    corners = [np.s_[:-1, :-1], np.s_[1:, :-1], np.s_[:-1, 1:], np.s_[1:, 1:]]
    height = np.mean([xyz[..., 2][c] for c in corners], axis=0)
    cells = np.all([whole[c] for c in corners], axis=0) & (height >= z0) & (height < z1)
    part, n = label(cells, np.ones((3, 3)))
    if not n:
        return None
    cells = np.pad(part == 1 + np.argmax(np.bincount(part.ravel())[1:]), 1)
    kept = np.all([cells[c] for c in corners], axis=0)  # all four cells round the vertex
    inside = (xyz[..., 2] > z0 + EDGE) & (xyz[..., 2] < z1 - EDGE)
    if taken is not None:
        inside &= ~taken
    for times in (3, 2, 1, 0):
        m = binary_erosion(kept, np.ones((3, 3)), iterations=times) if times else kept
        if (m & inside).sum() >= 6:
            break
    rc = np.argwhere(m & inside)
    return (rc, cKDTree(rc)) if len(rc) else None


def within(found, pairs, cross, windings, first, last):
    """The pairs seen in the slices from `first` up to `last`, with only their landings there."""
    out = [], [], []
    for p, (middle, k), winding in zip(pairs, cross, windings):
        keep = (found.z[p.rows] + 0.5 >= first) & (found.z[p.rows] + 0.5 < last)
        if keep.any():
            out[0].append(replace(p, rows=p.rows[keep], sign=p.sign[keep]))
            out[1].append((middle, k[keep]))
            out[2].append(winding)
    return out


def pick(found, pairs, cross, windings, grids, z0, z1, seed=0):
    """Up to PICKS point pairs per hint: [(pair number, xyz on low, xyz on high, winding), ...]."""
    rng = np.random.default_rng(seed)
    inner, out, taken = {}, [], crowded(grids)
    for number, (p, (middle, k), winding) in enumerate(zip(pairs, cross, windings)):
        good = np.flatnonzero(np.abs(k - middle) < 0.1)
        if not len(good):
            continue
        for g in rng.choice(good, min(PICKS, len(good)), replace=False):
            ends = [found.a[p.rows[g]], found.b[p.rows[g]]][:: int(p.sign[g])]
            place = []
            for i, r, c in ends:
                if i not in inner:
                    inner[i] = interior(grids[i], z0, z1, taken[i])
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
