"""How much of a scroll does a spiral fit put on the right sheet and at the right spacing, by the points of keys.py?

usage: score_points.py VILLA CHECKPOINT UMBILICUS_JSON POINTS.npz
Run it in the environment of Villa's spiral-fitting. The same measure as score.py, for points that carry a winding.
UMBILICUS_JSON is in full-size voxels.
"""

import json
import sys
import tempfile
from pathlib import Path

import numpy as np


def main():
    villa, checkpoint, centre, points = map(Path, sys.argv[1:5])
    sys.path.insert(0, str(villa / "spiral-fitting"))
    import flatten_spiral_checkpoint as flat
    import torch
    from sample_spiral import get_theta_and_radii

    key = np.load(points)
    control = json.loads(centre.read_text())["control_points"]
    with tempfile.TemporaryDirectory() as folder:
        level2 = Path(folder) / "umbilicus.json"
        level2.write_text(
            json.dumps({"control_points": [{k: p[k] / 4 for k in "xyz"} for p in control]})
        )
        state = torch.load(checkpoint, map_location="cpu", weights_only=False)
        model = flat._build_model(
            state, flat._checkpoint_config(state), level2, torch.device("cpu")
        )
    to_spiral, pitch = model.get_slice_to_spiral_transform(), model.get_dr_per_winding()
    turn, fitted = [], []
    with torch.inference_mode():
        for i in range(0, len(key["points"]), 50000):
            zyx = key["points"][i : i + 50000, ::-1].copy() / 4
            spiral = to_spiral(torch.tensor(zyx, dtype=torch.float32))
            theta, _, radius = get_theta_and_radii(spiral[..., 1:], pitch)
            turn.append(theta.numpy() / (2 * np.pi))
            fitted.append((radius / pitch).numpy())
    turn, fitted, winding = np.concatenate(turn), np.concatenate(fitted), key["winding"]
    # the spiral's angle follows the key's or its mirror image; without its turns a sheet has one number
    fits = {s: np.exp(2j * np.pi * (winding - s * turn)).mean() for s in (1, -1)}
    sign = max(fits, key=lambda s: abs(fits[s]))
    sheet = np.round(winding - sign * turn - np.angle(fits[sign]) / (2 * np.pi))
    error = np.sort(fitted - sheet)
    count = np.searchsorted(error, error + 0.999) - np.arange(len(error))
    print(f"right sheet and right spacing: {count.max() / len(error):.3f} of {len(error)} points")
    middle = {n: np.median(fitted[sheet == n]) for n in np.unique(sheet) if (sheet == n).sum() > 300}
    if middle:
        known = np.isin(sheet, list(middle))
        off = np.abs(fitted[known][:, None] - np.array(list(middle.values())))
        own = (np.array(list(middle))[off.argmin(1)] == sheet[known]).mean()
        print(f"nearest to its own sheet: {own:.3f}")


if __name__ == "__main__":
    main()
