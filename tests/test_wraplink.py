"""A made-up scroll, one spiral sheet with a known spacing, where every right answer is known."""

import csv
import json

import numcodecs
import numpy as np
import pytest
import tifffile

from wraplink import centre, hints, pieces
from wraplink.cli import main
from wraplink.lasagna import Lasagna

V = 16  # full-size voxels per Lasagna voxel
PITCH = 4.0  # Lasagna voxels between sheets
CX, CY = 131.0, 124.0  # centre, Lasagna voxels
Z = (0, 1024)


def radius(sheet, turn):
    """Sheet number `sheet`, followed outward by `turn` turns."""
    return PITCH * (sheet + turn)


def write_lasagna(root):
    size, high = 256, Z[1] // V
    y, x = np.mgrid[:size, :size] + 0.5
    dx, dy = x - CX, y - CY
    r = np.hypot(dx, dy)
    # normal of r = PITCH * (n + angle / 2 pi)
    lean = PITCH / (2 * np.pi) / np.maximum(r, 1)
    nx, ny = dx / r + lean * dy / r, dy / r - lean * dx / r
    size_n = np.hypot(nx, ny)
    paper = (r > 30) & (r < 110)
    fields = {
        "nx": np.where(paper, np.round(128 + 127 * nx / size_n), 0),
        "ny": np.where(paper, np.round(128 + 127 * ny / size_n), 0),
        "grad_mag": np.where(paper, np.round(1000 / PITCH / V / 0.25), 0),
    }
    codec = numcodecs.Blosc()
    groups = {}
    for c, field in fields.items():
        groups[c] = {"zarr": f"{c}.zarr/4", "scaledown": 4, "channels": [c]}
        store = root / f"{c}.zarr/4"
        store.mkdir(parents=True)
        info = {
            "shape": [high, size, size],
            "chunks": [32, 32, 32],
            "dtype": "|u1",
            "order": "C",
            "compressor": codec.get_config(),
        }
        (store / ".zarray").write_text(json.dumps(info))
        for i in range(0, size, 32):
            for j in range(0, size, 32):
                part = field[i : i + 32, j : j + 32].astype(np.uint8)
                if not part.any():
                    continue  # absent chunks hold no prediction, as in the public data
                raw = codec.encode(np.repeat(part[None], 32, 0).copy())
                for k in range(high // 32):
                    file = store / f"{k}/{i // 32}/{j // 32}"
                    file.parent.mkdir(parents=True, exist_ok=True)
                    file.write_bytes(raw)
    meta = {
        "source_to_base": 1.0,
        "grad_mag_encode_scale": 1000.0,
        "grad_mag_factor": 0.25,
    }
    (root / "s.lasagna.json").write_text(json.dumps(meta | {"groups": groups}))
    return root / "s.lasagna.json"


def write_piece(folder, sheet, first, last, scale=1.0, step=80):
    """Part of one sheet between two angles, in turns."""
    turn = np.arange(
        first, last, step / V / (2 * np.pi * radius(sheet, (first + last) / 2))
    )
    z = np.arange(Z[0] + 1, Z[1], step)
    r = radius(sheet, turn)
    x, y = CX + r * np.cos(2 * np.pi * turn), CY + r * np.sin(2 * np.pi * turn)
    grid = np.stack(
        [
            np.tile(x * V, (len(z), 1)),
            np.tile(y * V, (len(z), 1)),
            np.tile(z[:, None], len(x)),
        ],
        -1,
    )
    folder.mkdir(parents=True)
    for i, a in enumerate("xyz"):
        tifffile.imwrite(folder / f"{a}.tif", (grid[..., i] / scale).astype("f4"))


# name -> sheet number at angle 0, first and last angle in turns
PIECES = {
    "a": (12, 0.02, 0.22),
    "b": (12, 0.35, 0.55),
    "c": (14, 0.30, 0.50),
    "d": (16, 0.60, 0.80),
    "e": (15, 0.85, 1.05),  # runs over the start of a turn
    "f": (18, 0.05, 0.25),
}


def truth(a, b):
    """Sheets from a to b, counted at b after following a's sheet there by less than half a turn."""
    (sa, a0, a1), (sb, b0, b1) = PIECES[a], PIECES[b]
    gone = np.linspace(b0 - a1, b1 - a0, 50)
    return {
        sb - sa + int(n) for n in np.round(gone)[np.abs(gone - np.round(gone)) < 0.45]
    }


@pytest.fixture(scope="module")
def scroll(tmp_path_factory):
    root = tmp_path_factory.mktemp("scroll")
    manifest = write_lasagna(root / "lasagna")
    for name, place in PIECES.items():
        write_piece(root / "pieces" / name, *place)
        write_piece(root / "small" / name, *place, scale=4.0)
        write_piece(root / "fine" / name, *place, step=20)
    points = [{"x": CX * V, "y": CY * V, "z": z} for z in (0, 2000)]
    (root / "umb.json").write_text(json.dumps({"control_points": points}))
    return root, manifest


def run(root, manifest, folder="pieces", *extra):
    out = root / f"{folder}.json"
    table = root / f"{folder}.csv"
    main(
        [
            "hints",
            str(root / folder),
            "--lasagna",
            str(manifest),
            "--umbilicus",
            str(root / "umb.json"),
        ]
        + [
            "--z",
            str(Z[0]),
            str(Z[1]),
            "--out",
            str(out),
            "--pairs",
            str(table),
            "--workers",
            "1",
            "--sense",
            "CW",
            *extra,
        ]
    )
    rows = list(csv.DictReader(table.open()))
    return json.loads(out.read_text()), rows


def check(rows):
    assert len(rows) >= 8
    for row in rows:
        a, b = (
            row[k].replace("\\", "/").split("/")[-1] for k in ("piece_a", "piece_b")
        )
        assert int(row["winding_b_minus_a"]) in truth(a, b), (a, b)


def test_every_hint_is_right(scroll):
    points, rows = run(*scroll)
    check(rows)
    assert {r["piece_a"][-1] + r["piece_b"][-1] for r in rows} >= {
        "ab",
        "ac",
        "cd",
        "de",
    }
    for c in points["collections"].values():
        # the written points lie on the sheets that the hint is about
        (p, q) = c["points"].values()
        rq, rp = (np.hypot(v["p"][0] / V - CX, v["p"][1] / V - CY) for v in (q, p))
        aq, ap = (
            np.arctan2(v["p"][1] / V - CY, v["p"][0] / V - CX) / (2 * np.pi)
            for v in (q, p)
        )
        gone = (aq - ap + 0.5) % 1 - 0.5
        assert (rq - rp) / PITCH - gone == pytest.approx(
            q["wind_a"] - p["wind_a"], abs=0.1
        )
        assert c["metadata"]["winding_is_absolute"] is False


def test_scale_and_dense_vertices(scroll):
    check(run(*scroll, "small", "--piece-scale", "4")[1])
    check(run(*scroll, "fine")[1])


def test_wrong_scale_is_refused(scroll):
    with pytest.raises(SystemExit):
        run(*scroll, "small", "--piece-scale", "16")


def test_order_and_names_do_not_matter(scroll):
    root, manifest = scroll
    grids = [pieces.load(root / "pieces" / n) for n in PIECES]
    centres = pieces.umbilicus(root / "umb.json")

    def solved(order):
        g = [grids[i] for i in order]
        found = hints.landings(Lasagna(manifest), g, centres, *Z)
        pairs = hints.vote(found)
        cross = hints.crossings(found, pairs, hints.unwrapped(g, centres))
        out = {}
        for p, w in zip(pairs, hints.solve(pairs, cross, "CW")):
            a, b = order[p.low], order[p.high]
            out.setdefault((min(a, b), max(a, b)), set()).add(w if a < b else -w)
        return out

    names = list(PIECES)
    for order in (range(6), [4, 2, 5, 0, 3, 1]):
        found = solved(order)
        assert len(found) >= 8
        for (a, b), windings in found.items():
            assert windings <= truth(names[a], names[b])


def test_solving_together_repairs_a_wrong_count():
    row = np.arange(1)
    pair = lambda a, b, w, n: hints.Pair(a, b, w, 1.0, n, row, row)
    pairs = [pair(0, 1, 1, 100), pair(1, 2, 1, 100), pair(0, 2, 3, 20)]
    assert hints.solve(pairs, [(0.0, None)] * 3) == [1, 1, 2]


def test_wrong_sense_breaks_the_answer(scroll):
    """So the option matters, and the right answers above are not luck."""
    with pytest.raises(AssertionError):
        check(run(*scroll, "pieces", "--sense", "ACW")[1])


def test_villa_inputs(scroll):
    root, manifest = scroll
    given = {
        "scroll": {
            "z_direction_is_top_to_bottom": True,
            "left_handed_coordinates": True,
        },
        "umbilicus": {"path": "umb.json", "coordinate_scale": 1},
        "lasagna": {"manifest": str(manifest)},
    }
    (root / "inputs.json").write_text(json.dumps(given))
    table = root / "inputs.csv"
    main(
        [
            "hints",
            str(root / "pieces"),
            "--inputs",
            str(root / "inputs.json"),
            "--z",
            str(Z[0]),
            str(Z[1]),
        ]
        + ["--out", str(root / "i.json"), "--pairs", str(table), "--workers", "1"]
    )
    check(list(csv.DictReader(table.open())))


def test_centre(scroll):
    x, y = centre.centre(Lasagna(scroll[1]), 20)
    assert np.hypot(x / V - CX, y / V - CY) < 2


def test_missing_heights_are_named(scroll):
    with pytest.raises(FileNotFoundError, match="wraplink download"):
        Lasagna(scroll[1]).slab("nx", 9999)
