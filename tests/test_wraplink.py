"""A made-up scroll, one spiral sheet with a known spacing, where every right answer is known."""

import csv
import json
import shutil
import time
from types import SimpleNamespace

import numcodecs
import numpy as np
import pytest
import tifffile

from wraplink import centre, download, hints, pieces
from wraplink.cli import main
from wraplink.lasagna import Lasagna

V = 16  # full-size voxels per Lasagna voxel
PITCH = 4.0  # Lasagna voxels between sheets
CX, CY = 131.0, 124.0  # centre, Lasagna voxels
Z = (0, 1024)


def radius(sheet, turn):
    """Sheet number `sheet`, followed outward by `turn` turns."""
    return PITCH * (sheet + turn)


def write_lasagna(root, thick=32, coarse=1):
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
        "grad_mag": np.where(paper, np.round(1000 / PITCH / V / 0.25 * coarse), 0),
    }
    codec = numcodecs.Blosc()
    groups = {}
    for c, field in fields.items():
        groups[c] = {"zarr": f"{c}.zarr/4", "scaledown": 4 - int(np.log2(coarse)), "channels": [c]}
        store = root / f"{c}.zarr/4"
        store.mkdir(parents=True)
        info = {
            "shape": [high, size, size],
            "chunks": [thick, 32, 32],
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
                raw = codec.encode(np.repeat(part[None], thick, 0).copy())
                for k in range(high // thick):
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


def test_a_margin_moves_no_hint_out_of_the_range(scroll):
    """Numbered over a taller range, the hints stay right and inside --z."""
    root, manifest = scroll
    whole, _ = run(root, manifest)
    out, rows = run(root, manifest, "pieces", "--z", "400", "700", "--margin", "2400")
    check(rows)
    ends = [p["p"][2] for c in out["collections"].values() for p in c["points"].values()]
    assert ends and 400 <= min(ends) and max(ends) <= 700
    # the range ends with the pieces, and nothing is left out when --z is all of it
    assert run(root, manifest, "pieces", "--margin", "2400")[0] == whole


def test_a_negative_margin_is_refused(scroll):
    with pytest.raises(SystemExit):
        run(*scroll, "pieces", "--margin", "-1")


def test_missing_heights_are_named(scroll):
    with pytest.raises(FileNotFoundError, match="wraplink download"):
        Lasagna(scroll[1]).slab("nx", 9999)


def test_numbers_without_a_fit(scroll):
    """The table gives every piece its winding, up to one shift for the whole group."""
    root, _ = scroll
    run(*scroll, "pieces", "--numbers", str(root / "numbers.csv"))
    rows = list(csv.DictReader((root / "numbers.csv").open()))
    assert len(rows) == len(PIECES)
    off = []
    for row in rows:
        sheet, first, last = PIECES[row["piece"].replace("\\", "/").split("/")[-1]]
        assert float(row["to"]) - float(row["from"]) == pytest.approx(last - first, abs=0.05)
        off.append(float(row["middle"]) - sheet - (first + last) / 2)
    assert np.ptp(off) < 0.05
    assert {row["group"] for row in rows} == {"0"}


def test_a_short_way_outweighs_a_long_one():
    row = np.arange(1)
    pair = lambda a, b, w, t: hints.Pair(a, b, w, 0.8, 100, row, row, t)
    pairs = [pair(0, 1, 1, 0.05), pair(0, 1, 2, 0.4)]
    assert hints.solve(pairs, [(0.0, None)] * 2) == [1, 1]


def test_pieces_that_do_not_follow_the_normals(scroll, tmp_path, capsys):
    """A piece across the sheets is named; when nothing fits, there are no hints."""
    root, manifest = scroll
    across = tmp_path / "across"
    across.mkdir()
    r, z = np.meshgrid(np.arange(40, 100, 5.0), np.arange(1, Z[1], 80.0))
    for a, v in zip("xyz", ((CX + r) * V, np.full_like(r, CY * V + 1), z)):
        tifffile.imwrite(across / f"{a}.tif", v.astype("f4"))
    rest = ["--lasagna", str(manifest), "--umbilicus", str(root / "umb.json")]
    rest += ["--sense", "CW", "--z", str(Z[0]), str(Z[1]), "--workers", "1"]
    rest += ["--out", str(tmp_path / "h.json")]
    main(["hints", str(root / "pieces"), str(across), *rest])
    said = capsys.readouterr().out
    assert "WARNING" in said and "across" in said.split("WARNING")[1]
    with pytest.raises(SystemExit, match="do not fit"):
        main(["hints", str(across), *rest])
    main(["hints", str(root / "pieces"), *rest])
    assert "WARNING: the Lasagna" not in capsys.readouterr().out


def test_pieces_that_jump_between_sheets(scroll, tmp_path, capsys):
    root, manifest = scroll
    (tmp_path / "umb.json").write_text((root / "umb.json").read_text())
    for n in range(4):
        halves = []
        for k in range(4):  # four strips, every second one on the next sheet
            first = 0.1 + 0.1 * k
            write_piece(tmp_path / f"part{n}{k}", 12 + 2 * n + k % 2, first, first + 0.1)
            strip = [tifffile.imread(tmp_path / f"part{n}{k}/{a}.tif") for a in "xyz"]
            halves.append(np.stack(strip))
        folder = tmp_path / "pieces" / str(n)
        folder.mkdir(parents=True)
        for a, grid in zip("xyz", np.concatenate(halves, 2)):
            tifffile.imwrite(folder / f"{a}.tif", grid)
    run(tmp_path, manifest)
    assert "jump between sheets" in capsys.readouterr().out


def test_many_sheets_missing(scroll, tmp_path, capsys):
    root, manifest = scroll
    (tmp_path / "umb.json").write_text((root / "umb.json").read_text())
    for name, sheet in {"a": 12, "b": 13, "c": 17, "d": 18}.items():
        write_piece(tmp_path / "pieces" / name, sheet, 0.1, 0.4)
    run(tmp_path, manifest)
    assert "sheets apart" in capsys.readouterr().out


def test_nothing_to_warn_about(scroll, tmp_path, capsys):
    root, manifest = scroll
    (tmp_path / "umb.json").write_text((root / "umb.json").read_text())
    for sheet in range(12, 17):
        write_piece(tmp_path / "pieces" / str(sheet), sheet, 0.1, 0.4)
    run(tmp_path, manifest)
    assert "WARNING" not in capsys.readouterr().out


def test_second_vote_repairs_a_wrong_number(scroll):
    """One piece starts a winding off and one without a number; both end up right."""
    root, manifest = scroll
    _, grids = pieces.load_all([root / "pieces"], 1.0, Z)
    centres = pieces.umbilicus(root / "umb.json")
    found = hints.landings(Lasagna(manifest), grids, centres, *Z)
    pairs = hints.vote(found)
    angles = hints.unwrapped(grids, centres)
    right = hints.number(pairs, hints.crossings(found, pairs, angles), "CW")
    wrong = dict(right)
    wrong[2] = (right[2][0] + 1, *right[2][1:])
    del wrong[4]
    fixed = hints.recheck(found, angles, wrong, "CW")
    step = {i: fixed[i][0] - right[i][0] for i in right}
    assert len(set(step.values())) == 1


def test_points_stay_where_the_fit_looks():
    """Not on the rim, not on an island, not in a strip too thin to have an inside."""
    y, x = np.mgrid[:12, :30] * 100.0
    piece = np.stack([x, np.zeros_like(x), y], -1)
    piece[:, 20] = np.nan  # an island of nine columns on the right
    rc, _ = hints.interior(piece, -1000, 5000)
    assert rc[:, 0].min() >= 2 and rc[:, 0].max() <= 9
    assert rc[:, 1].min() >= 2 and rc[:, 1].max() <= 17
    assert hints.interior(piece[:3], -1000, 5000) is None


def test_no_point_where_two_pieces_touch():
    """Villa may tie such a point to the other piece, so it has to stay away from there."""
    y, x = np.mgrid[:30, :30] * 80.0
    flat = np.stack([x, np.zeros_like(x), y], -1)
    crossing = np.stack([x, (x - 1200) / 4, y], -1)  # cuts through the first at x = 1200
    above = np.stack([x, np.full_like(x, 150.0), y], -1)  # the next sheet, does not touch
    a, b, c = hints.crowded([flat, crossing, above])
    assert a[:, 15].all() and b[:, 15].all()
    assert not a[:, :13].any() and not a[:, 18:].any()
    assert not c[:, :13].any() and not c[:, 26:].any()
    assert not hints.crowded([flat, above])[0].any()
    rc, _ = hints.interior(flat, -1000, 5000, a)
    assert not a[rc[:, 0], rc[:, 1]].any()


def test_tens_of_thousands_of_pairs():
    """A whole scroll of pieces: every number right although one count in ten is off, in seconds."""
    rng = np.random.default_rng(1)
    n, m = 4000, 80000
    a = rng.integers(0, n, m)
    b = (a + rng.integers(1, 40, m)) % n
    true = rng.integers(0, 60, n)
    off = rng.choice([-1, 1], m) * (rng.random(m) < 0.1)
    row = np.arange(1)
    pairs = [
        hints.Pair(int(i), int(j), int(v), 0.8, 100, row, row, 0.1)
        for i, j, v in zip(a, b, true[b] - true[a] + off)
    ]
    start = time.perf_counter()
    got = hints.number(pairs, [(0.0, None)] * m)
    assert time.perf_counter() - start < 60
    step = np.array([got[i][0] for i in range(n)]) - true
    assert np.ptp(step) == 0


class Bucket:
    """Stands in for the public bucket: lists and serves the files below a folder."""

    def __init__(self, root):
        self.root = root

    def __call__(self):
        return self

    def mount(self, *_):
        pass

    def get(self, url, params=None, timeout=None):
        if params is None:
            file = self.root / url[len(download.BUCKET) :]
            if not file.exists():  # some stores have no .zattrs or .zgroup
                return SimpleNamespace(status_code=404)
            return SimpleNamespace(
                content=file.read_bytes(), status_code=200, raise_for_status=lambda: None
            )
        prefix = params["prefix"]
        keys = [p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file()]
        keys = sorted(k for k in keys if k.startswith(prefix))
        folders = []
        if params.get("delimiter"):
            rest = [k[len(prefix) :] for k in keys]
            folders = sorted({prefix + k.split("/")[0] + "/" for k in rest if "/" in k})
            keys = [k for k, x in zip(keys, rest) if "/" not in x]
        text = "".join(f"<Key>{k}</Key>" for k in keys)
        text += "".join(f"<CommonPrefixes><Prefix>{k}</Prefix></CommonPrefixes>" for k in folders)
        return SimpleNamespace(text=text, raise_for_status=lambda: None)


@pytest.fixture(params=[32, 64])
def bucket(request, tmp_path, monkeypatch):
    """Chunks 32 slices high as in most scrolls, and 64 as in PHercParis4."""
    base = tmp_path / "bucket/PHercX/representations/predictions/lasagna"
    (base / "2-scan").mkdir(parents=True)
    manifest = write_lasagna(base / "2-scan", request.param)
    meta = json.loads(manifest.read_text()) | {"provenance": "inference.json"}
    manifest.write_text(json.dumps(meta))  # as in PHercParis4
    (base / "2-scan/inference.json").write_text("{}")
    (base / "1-no-manifest").mkdir()  # PHerc0139 has a folder like this
    (base / "1-no-manifest/notes.txt").write_text("x")
    monkeypatch.setattr(download.requests, "Session", Bucket(tmp_path / "bucket"))
    return base / "2-scan", request.param


def test_download_gets_the_heights_asked_for(bucket, tmp_path):
    source, thick = bucket
    got = Lasagna(download.lasagna("PHercX", 600, 1000, tmp_path / "got"))
    want = Lasagna(source / "s.lasagna.json")
    assert (tmp_path / "got/inference.json").exists()  # Villa wants it beside the manifest
    for k in range(600 // V, -(-1000 // V)):
        for c in ("nx", "ny", "grad_mag"):
            assert (got.slab(c, k) == want.slab(c, k)).all()
    rows = {int(p.name) for p in (tmp_path / "got/nx.zarr/4").iterdir() if p.is_dir()}
    assert rows == set(range(600 // V // thick, 999 // V // thick + 1))  # and nothing more


def test_download_never_comes_back_empty(bucket, tmp_path):
    source, thick = bucket
    with pytest.raises(ValueError, match="high; asked"):
        download.lasagna("PHercX", 5000, 6000, tmp_path / "a")
    shutil.rmtree(source / "ny.zarr/4/0")
    with pytest.raises(ValueError, match="holds no ny data"):
        download.lasagna("PHercX", 0, 100, tmp_path / "b")
    with pytest.raises(ValueError, match="no usable public Lasagna prediction"):
        download.lasagna("PHercY", 0, 100, tmp_path / "c")


def test_a_coarse_scan_gives_the_same_hints(scroll, tmp_path):
    """The same scroll scanned at voxels four times as large, where Lasagna's are 4 of them, not 16."""
    root, manifest = scroll
    want, rows = run(root, manifest)
    coarse = tmp_path / "las"
    coarse.mkdir()
    small = write_lasagna(coarse, coarse=4)
    umb = json.loads((root / "umb.json").read_text())
    points = [{k: p[k] / 4 for k in "xyz"} for p in umb["control_points"]]
    (tmp_path / "umb.json").write_text(json.dumps({"control_points": points}))
    out, table = tmp_path / "h.json", tmp_path / "h.csv"
    main(
        ["hints", str(root / "pieces"), "--lasagna", str(small), "--sense", "CW"]
        + ["--umbilicus", str(tmp_path / "umb.json"), "--piece-scale", "0.25", "--workers", "1"]
        + ["--z", str(Z[0] / 4), str(Z[1] / 4), "--out", str(out), "--pairs", str(table)]
    )
    assert list(csv.DictReader(table.open())) == rows
    got = json.loads(out.read_text())["collections"]
    for k, one in want["collections"].items():
        for i, p in one["points"].items():
            assert np.allclose(np.array(got[k]["points"][i]["p"]) * 4, p["p"])
            assert got[k]["points"][i]["wind_a"] == p["wind_a"]
    assert len(got) == len(want["collections"])


def facing(counted, pieces_):
    """Pieces in a row, each one to three sheets from the next, and too many sheets counted."""
    rng = np.random.default_rng(0)
    row = np.repeat(np.arange(pieces_ - 1), 10)
    apart = rng.integers(1, 4, pieces_ - 1)[row]
    zero = np.zeros_like(row)
    return hints.Landings(
        np.c_[row, zero, zero],
        np.c_[row + 1, zero, zero],
        apart * counted + rng.normal(0, 0.1, len(row)),
        rng.uniform(-0.05, 0.05, len(row)),
        zero,
    )


def test_a_wrong_density_shows_in_the_pieces():
    grids = [np.array([[[2000.0 + 5 * i, 0, 500]]]) for i in range(400)]
    centres = np.array([[0.0, 1000], [0, 0], [0, 0]])
    scale, whole = hints.miscount(facing(1.2, 400), grids, centres)
    assert np.allclose(scale, 1.2, atol=0.021) and whole == pytest.approx(1.2, abs=0.021)
    assert hints.miscount(facing(1.2, 100), grids, centres) is None  # too few to tell


def test_counts_are_corrected_place_by_place(scroll):
    """Lasagna counts 25% too many on one side of the scroll and 10% too few on the other."""
    root, manifest = scroll
    _, grids = pieces.load_all([root / "pieces"], 1.0, Z)
    centres = pieces.umbilicus(root / "umb.json")
    found = hints.landings(Lasagna(manifest), grids, centres, *Z)
    angles = hints.unwrapped(grids, centres)
    right = hints.answer(found, angles, "CW")
    wrong = np.where(hints.look_up(angles, found.a) % 1 < 0.5, 1.25, 0.9)
    bent = hints.replace(found, sheets=found.sheets * wrong)
    got = hints.adapted(bent, grids, centres, angles, "CW")
    as_counted = hints.answer(bent, angles, "CW")
    step = {i: got.numbers[i][0] - right.numbers[i][0] for i in right.numbers}
    assert len(set(step.values())) == 1
    assert got.against <= as_counted.against
    assert np.corrcoef(got.scale, wrong)[0, 1] > 0.5


def test_long_counts_numbered_one_off_do_not_pull_the_scale():
    """Beside a gap a count of 4.5 sheets can be numbered 5 where 4 is right; the scale is 1.1."""
    row = np.arange(200)
    zero = np.zeros_like(row)
    a = np.r_[np.c_[row, zero, zero], np.c_[row, zero, zero]]
    b = np.r_[np.c_[row + 200, zero, zero], np.c_[row + 400, zero, zero]]
    counts = np.r_[np.full(200, 1.1), np.full(200, 4.5)]
    found = hints.Landings(a, b, counts, np.zeros(400), np.zeros(400, int))
    angles = [np.array([[0.2]])] * 600
    numbers = {i: ((0, 1, 5)[i // 200], 0, 1.0) for i in range(600)}
    scale = hints.local_scale(found, angles, numbers, np.ones(400), "CW")
    assert np.allclose(scale, 1.1, atol=0.01)


def test_a_block_that_nothing_holds():
    """Two halves, each well tied, with links between them that say one thing as often as another."""
    row = np.arange(1)
    pair = lambda a, b, w: hints.Pair(a, b, w, 0.8, 100, row, row, 0.1)
    halves = [range(10), range(10, 20)]
    inside = [pair(a, b, 0) for h in halves for a in h for b in h if a < b]
    grids = [np.zeros((5, 5, 3))] * 20
    numbers = {i: (0, 0, 1.0) for i in range(20)}
    torn = inside + [pair(0, 10, 0), pair(1, 11, 1), pair(2, 12, 0), pair(3, 13, 1)]
    firm = inside + [pair(k, k + 10, 0) for k in range(10)]
    hold, block = hints.loose_block(torn, [(0.0, None)] * len(torn), numbers, grids)
    assert abs(hold) < 0.01 and sorted(block) in ([*range(10)], [*range(10, 20)])
    hold, _ = hints.loose_block(firm, [(0.0, None)] * len(firm), numbers, grids)
    assert hold > 0.9


def test_a_forgotten_scale_is_named(scroll):
    """Pieces in coarse voxels, no --piece-scale: they lie at other heights, and the message says which scale fits."""
    root, manifest = scroll
    high = root / "high"
    for folder in sorted((root / "small").iterdir()):
        out = high / folder.name
        shutil.copytree(folder, out, dirs_exist_ok=True)
        z = tifffile.imread(out / "z.tif")
        tifffile.imwrite(out / "z.tif", np.where(z > 0, z + 1000, z).astype(np.float32))
    window = (4000.0, 4000.0 + Z[1])
    with pytest.raises(ValueError, match=r"With --piece-scale 1 .* With --piece-scale 4, \d+ of"):
        pieces.load_all([high], 1.0, window)
    names, _ = pieces.load_all([high], 4.0, window)
    assert len(names) == len(PIECES)
    # in the unit of a coarse scan the message still speaks of full-size voxels
    with pytest.raises(ValueError, match="z 4000 to 5024"):
        pieces.load_all([high], 1.0, tuple(v / 0.25 for v in window), 0.25)


def test_no_scale_is_named_when_none_fits(scroll):
    root, _ = scroll
    with pytest.raises(ValueError, match="no piece reaches") as e:
        pieces.load_all([root / "pieces"], 1.0, (900000.0, 901000.0))
    assert "would reach in" not in str(e.value)


def test_the_direction_is_said(scroll, capsys):
    run(*scroll)
    assert "direction CW, from --sense" in capsys.readouterr().out
