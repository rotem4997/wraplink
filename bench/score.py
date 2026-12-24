"""How much of the published wraps does a spiral fit put on the right sheet and at the right spacing?

usage: score.py VILLA CHECKPOINT UMBILICUS_JSON WRAPS_DIR
Run it in the environment of Villa's spiral-fitting. WRAPS_DIR holds one tifxyz folder per
published wrap (w028, w029, ...) in full-size voxels.

The fit gives every vertex a winding. Turns are taken off by the vertex's own angle, so a wrap that
the fit gets right has one number everywhere, and neighbouring wraps differ by one. The score is the
largest share of vertices whose winding minus wrap number falls within one window one winding wide.
"""

import json
import sys
from pathlib import Path

import numpy as np
import tifffile

STEP = 80  # full-size voxels between the vertices that are scored


def load(folder):
    xyz = np.stack([tifffile.imread(folder / f"{a}.tif") for a in "xyz"], -1).astype(
        float
    )
    xyz[xyz[..., 2] <= 0] = -1
    ok = (xyz[:, 1:, 2] > 0) & (xyz[:, :-1, 2] > 0)
    gap = np.median(np.linalg.norm(np.diff(xyz, axis=1), axis=-1)[ok])
    step = max(1, round(STEP / gap))
    return xyz[::step, ::step]


def turning(xyz, z, x, y):
    """Angle round the umbilicus, unwrapped along the rows of a wrap."""
    a = np.arctan2(
        xyz[..., 1] - np.interp(xyz[..., 2], z, y),
        xyz[..., 0] - np.interp(xyz[..., 2], z, x),
    )
    out = np.full(a.shape, np.nan)
    for i, known in enumerate(xyz[..., 2] > 0):
        if known.sum() > 1:
            out[i, known] = np.unwrap(a[i, known])
    middle = np.full(len(out), np.nan)
    rows = np.isfinite(out).any(1)
    middle[rows] = np.nanmedian(out[rows], 1)
    shift = np.zeros(len(out))
    turn = 2 * np.pi
    shift[rows] = np.round((np.unwrap(middle[rows]) - middle[rows]) / turn) * turn
    return out + shift[:, None]


def start(angle):
    return np.median([r[np.isfinite(r)][0] for r in angle if np.isfinite(r).any()])


def main():
    villa, checkpoint, centre, wraps = map(Path, sys.argv[1:5])
    sys.path.insert(0, str(villa / "spiral-fitting"))
    import flatten_spiral_checkpoint as flat
    import torch
    from sample_spiral import get_theta_and_radii

    points = sorted(
        json.loads(centre.read_text())["control_points"], key=lambda p: p["z"]
    )
    line = [np.array([p[k] for p in points]) for k in "zxy"]
    level2 = checkpoint.parent / "umbilicus-level2.json"
    level2.write_text(
        json.dumps({"control_points": [{k: p[k] / 4 for k in "xyz"} for p in points]})
    )
    state = torch.load(checkpoint, map_location="cpu", weights_only=False)
    config = flat._checkpoint_config(state)
    model = flat._build_model(state, config, level2, torch.device("cpu"))
    to_spiral, pitch = model.get_slice_to_spiral_transform(), model.get_dr_per_winding()
    low, high = state["z_begin"] * 4, state["z_end"] * 4

    names = sorted(p.name for p in wraps.iterdir() if (p / "x.tif").exists())
    grids = {w: load(wraps / w) for w in names}
    angles = {w: turning(grids[w], *line) for w in names}
    first = start(angles[names[0]])
    fitted = {}
    for w in names:
        angle = angles[w] - 2 * np.pi * np.round(
            (start(angles[w]) - first) / (2 * np.pi)
        )
        z = grids[w][..., 2]
        use = (z > low) & (z < high) & np.isfinite(angle)
        with torch.inference_mode():
            zyx = torch.tensor(grids[w][use][:, ::-1].copy() / 4, dtype=torch.float32)
            theta, _, radius = get_theta_and_radii(to_spiral(zyx)[..., 1:], pitch)
            fitted[w] = angle[use], (radius / pitch).numpy(), theta.numpy()
    # the spiral's angle follows the scan's angle or its mirror image
    fit = {
        s: sum(np.exp(1j * (t - s * a)).sum() for a, _, t in fitted.values())
        for s in (1, -1)
    }
    sign = max(fit, key=lambda s: abs(fit[s]))
    offset = np.angle(fit[sign])
    error = []
    for w, (a, winding, theta) in fitted.items():
        whole = np.round((sign * a + offset - theta) / (2 * np.pi))
        error.append(winding - whole - int(w[1:]))
    error = np.sort(np.concatenate(error))
    count = np.searchsorted(error, error + 0.999) - np.arange(len(error))
    print(
        f"right sheet and right spacing: {count.max() / len(error):.3f} of {len(error)} vertices"
    )


if __name__ == "__main__":
    main()
