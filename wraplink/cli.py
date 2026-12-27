"""Command line: download, umbilicus, hints."""

import argparse
import csv
import json
import os
from pathlib import Path

import numpy as np

from . import __version__, centre, download, hints, pieces
from .lasagna import Lasagna

WARN, REFUSE = 6, 15  # degrees between a piece and the Lasagna normals
JUMPY, FEW = 0.4, 0.25  # shares at which `check_answer` speaks up
LOOSE = 0.15  # and the hold on a block of pieces below which it does


def do_download(a):
    print(download.lasagna(a.scroll, *a.z, a.dest, a.volume))


def do_umbilicus(a):
    found, points = centre.line(Lasagna(a.lasagna), *a.z, a.workers)
    for z, x, y in points:
        print(f"z {z:.0f}: x {x:.0f}, y {y:.0f}")
    Path(a.out).write_text(json.dumps(found))
    print(f"wrote {a.out}. Look at it in VC3D before you use it.")


def scroll_inputs(a):
    """Lasagna manifest, umbilicus (z, x, y) and spiral sense, from Villa's inputs.json or one by one."""
    manifest, centre_file, sense, scale = a.lasagna, a.umbilicus, a.sense, 1.0
    source = "--sense"
    if a.inputs:
        root, given = Path(a.inputs).parent, json.loads(Path(a.inputs).read_text())
        manifest = manifest or root / given["lasagna"]["manifest"]
        if not centre_file:
            centre_file = root / given["umbilicus"]["path"]
            scale = given["umbilicus"].get("coordinate_scale", 1)
        scroll = given["scroll"]
        if not sense:
            sense, source = scroll.get("spiral_outward_sense", "").upper(), a.inputs
        if not sense and "left_handed_coordinates" in scroll:
            same = (
                scroll["left_handed_coordinates"]
                == scroll["z_direction_is_top_to_bottom"]
            )
            sense = "CW" if same else "ACW"  # Villa's own rule
    if not (manifest and centre_file and sense):
        raise ValueError("give --inputs, or all of --lasagna, --umbilicus and --sense")
    # nothing in the data tells a wrong direction reliably (docs/tests.md), so at least say it
    print(f"direction {sense}, from {source}; a wrong one can pass without a warning, so check it")
    return manifest, pieces.umbilicus(centre_file) * scale, sense


def write_numbers(path, names, grids, angles, numbers, sense, z):
    """A table with the winding of every linked piece, at its two ends and in the middle."""
    turn = {"ACW": -1, "CW": 1}[sense]
    groups = [g for _, g, _ in numbers.values()]
    order = sorted(set(groups), key=groups.count, reverse=True)
    rows = []
    for i, (n, group, support) in numbers.items():
        inside = (grids[i][..., 2] >= z[0]) & (grids[i][..., 2] <= z[1])
        w = n + turn * angles[i][inside & np.isfinite(angles[i])]
        if len(w):
            rows.append([names[i], order.index(group), w, support])
    lowest = {g: min(r[2].min() for r in rows if r[1] == g) for g in {r[1] for r in rows}}
    with open(path, "w", newline="") as f:
        table = csv.writer(f)
        table.writerow(["piece", "group", "from", "to", "middle", "support"])
        for name, g, w, support in rows:
            w = w - np.floor(lowest[g])
            ends = [f"{v:.2f}" for v in (w.min(), w.max(), np.median(w))]
            table.writerow([name, g, *ends, f"{support:.2f}"])
    print(f"wrote {path}: {len(rows)} pieces in {len(lowest)} linked group(s)")


def check_normals(field, names, grids, z):
    """The counts follow the Lasagna normals, so say so when these do not fit the pieces."""
    off = hints.misfit(field, grids, *z)
    known = np.isfinite(off)
    if not known.any():
        return
    middle = np.median(off[known])
    if middle > REFUSE:
        raise ValueError(
            f"the Lasagna normals do not fit these pieces (typically {middle:.0f} degrees off, "
            "good ones are 1 to 3). Is this the scan Lasagna was run on, and is --piece-scale right?"
        )
    bad = np.flatnonzero(off > WARN)
    if len(bad):
        print(
            f"WARNING: the Lasagna normals fit {len(bad)} of {known.sum()} pieces badly "
            f"(more than {WARN} degrees off). Do not trust their hints:"
        )
        for i in bad[np.argsort(-off[bad])][:10]:
            print(f"  {off[i]:3.0f} degrees  {names[i]}")


def check_answer(names, grids, got, angles, sense):
    """Say so when the pieces are of a kind for which the hints were often wrong in our tests."""
    found, first = got.found, got.first
    without = len(names) - len(first)
    if without > FEW * len(names):
        print(
            f"WARNING: {without} of {len(names)} pieces got no hint, too few links reach them. "
            "Small pieces and short z ranges do this; a smaller --slice-step can help."
        )
    # the second vote hides most of the trouble, so ask about the first answer
    doubt, gap = hints.second_look(found, angles, first, sense)
    if doubt > JUMPY:
        print(
            f"WARNING: {doubt:.0%} of the parts of the pieces ask for another winding than the rest "
            "of their piece (clean pieces: below 10%). The pieces probably jump between sheets. "
            "Clean them first, for example with OneSheet, and do not use these hints."
        )
    if gap >= 4:
        print(
            f"WARNING: somewhere the nearest pieces are {gap} sheets apart. With more than 4 sheets in "
            "a row without pieces, the two sides did not fit together in our tests."
        )

    hold, block = hints.loose_block(got.pairs, got.cross, got.numbers, grids, sense)
    if hold < LOOSE:
        size = np.array([np.isfinite(g[..., 0]).sum() for g in grids])
        print(
            f"WARNING: almost nothing ties {len(block)} pieces, {size[block].sum() / size.sum():.0%} of "
            "the surface, to the rest. Their numbers fit each other, but all of them could be one "
            "winding off together. Look at the place where they meet the others, for example at:"
        )
        for i in sorted(block, key=lambda i: -size[i])[:5]:
            print(f"  {names[i]}")


def do_hints(a):
    z0, z1 = a.z
    manifest, centres, sense = scroll_inputs(a)
    field = Lasagna(manifest)
    unit = field.voxel / hints.VOXEL  # full-size voxels in what the lengths in hints.py count as one
    field.voxel, centres, z0, z1 = hints.VOXEL, centres / unit, z0 / unit, z1 / unit
    # the pieces are numbered over this range, the hints come only from z0 to z1
    low, high = z0 - a.margin / unit, z1 + a.margin / unit
    names, grids = pieces.load_all(a.pieces, a.piece_scale, (low, high), unit)
    if a.margin:
        heights = [g[..., 2][np.isfinite(g[..., 2])] for g in grids]
        low = min(z0, max(low, min(h.min() for h in heights)))
        high = max(z1, min(high, max(h.max() for h in heights)))
    print(f"{len(grids)} pieces in z {low * unit:.0f} to {high * unit:.0f}", flush=True)
    check_normals(field, names, grids, (low, high))
    step = a.slice_step / unit if a.slice_step else hints.SLICE_STEP
    found = hints.landings(
        field, grids, centres, low, high, a.workers, step
    )
    angles = hints.unwrapped(grids, centres)
    if a.as_counted:
        got = hints.answer(found, angles, sense)
    else:
        got = hints.adapted(found, grids, centres, angles, sense)
    if not got:
        raise SystemExit(
            f"no hints: {len(found.z)} landings, none of them enough for a pair"
        )
    if not a.as_counted:
        low, middle, high = np.percentile(got.scale, [5, 50, 95])
        print(
            f"Lasagna counts about {middle:.2f} sheets for every real one here ({low:.2f} to "
            f"{high:.2f} from place to place), judging by the pieces; this was corrected"
        )
    found, pairs, cross, numbers = got.found, got.pairs, got.cross, got.numbers
    check_answer(names, grids, got, angles, sense)
    windings = hints.solve(pairs, cross, sense, numbers)
    if a.margin:
        pairs, cross, windings = hints.within(
            found, pairs, cross, windings, z0 / field.voxel, z1 / field.voxel
        )
    points = hints.pick(found, pairs, cross, windings, grids, z0, z1)
    points = [(n, low * unit, high * unit, w) for n, low, high, w in points]
    Path(a.out).write_text(json.dumps(hints.collections(points)))
    moved = sum(w != p.winding for w, p in zip(windings, pairs))
    print(
        f"{len(found.z)} landings, {len(pairs)} pairs of pieces, "
        f"{moved} counts changed when all pairs were solved together"
    )
    print(f"wrote {a.out}: {len(points)} point pairs")
    print(
        "In the fit, set loss_weight_unattached_pcl_dt to 0.0: hint points that Villa ties to no "
        "piece can tear a fit apart in its last steps (README, Villa's last step)."
    )
    if a.numbers:
        write_numbers(a.numbers, names, grids, angles, numbers, sense, (z0, z1))
    if a.pairs:
        with open(a.pairs, "w", newline="") as f:
            table = csv.writer(f)
            table.writerow(
                [
                    "piece_a",
                    "piece_b",
                    "winding_b_minus_a",
                    "counted",
                    "agree",
                    "landings",
                ]
            )
            for p, w in zip(pairs, windings):
                table.writerow(
                    [
                        names[p.low],
                        names[p.high],
                        w,
                        p.winding,
                        f"{p.share:.2f}",
                        p.landings,
                    ]
                )
        print(f"wrote {a.pairs}")


def main(argv=None):
    cli = argparse.ArgumentParser(prog="wraplink", description=__doc__)
    cli.add_argument("--version", action="version", version=__version__)
    sub = cli.add_subparsers(dest="command", required=True)
    z = {
        "nargs": 2,
        "type": float,
        "required": True,
        "metavar": ("LOW", "HIGH"),
        "help": "height range in full-size voxels of the volume Lasagna was run on",
    }
    cores = {
        "type": int,
        "default": os.cpu_count() or 1,
        "help": "processes (default: all cores)",
    }

    p = sub.add_parser(
        "download", help="fetch the public Lasagna prediction for a z range"
    )
    p.add_argument("scroll", help="for example PHerc1667")
    p.add_argument("dest", help="folder to put it in")
    p.add_argument("--z", **z)
    p.add_argument("--volume", help="scan ID, when a scroll has several predictions")
    p.set_defaults(run=do_download)

    p = sub.add_parser("umbilicus", help="estimate the centre line from the normals")
    p.add_argument("lasagna", help="the .lasagna.json manifest")
    p.add_argument("--z", **z)
    p.add_argument("--out", default="umbilicus.json")
    p.add_argument("--workers", **cores)
    p.set_defaults(run=do_umbilicus)

    p = sub.add_parser("hints", help="write relative windings between pieces")
    p.add_argument(
        "pieces", nargs="+", help="tifxyz folders, or folders that hold them"
    )
    p.add_argument("--inputs", help="Villa's inputs.json; gives the next three at once")
    p.add_argument("--lasagna", help="the .lasagna.json manifest")
    p.add_argument("--umbilicus", help="VC umbilicus JSON, full-size voxels")
    p.add_argument(
        "--sense", choices=("ACW", "CW"), help="Villa's spiral_outward_sense"
    )
    p.add_argument("--z", **z)
    p.add_argument(
        "--piece-scale",
        type=float,
        default=1.0,
        help="full-size voxels per unit of the pieces; 4 for OneSheet's pieces",
    )
    p.add_argument(
        "--slice-step",
        type=float,
        help="full-size voxels between the slices looked at (default: 184 in a 2.4 micron scan, "
        "46 in a 9.4 micron one); take half for pieces under 5 mm, it takes twice as long",
    )
    p.add_argument(
        "--margin",
        type=float,
        default=0.0,
        help="number the pieces this many full-size voxels further at both ends of --z, and write "
        "hints only inside --z; 2400 made the numbers depend much less on where the range is cut. "
        "Lasagna must be downloaded for the longer range (default: 0)",
    )
    p.add_argument(
        "--as-counted",
        action="store_true",
        help="take Lasagna's counts as they are, without correcting them place by place, as in 0.2.0",
    )
    p.add_argument("--out", default="hints.json", help="VC3D point collections")
    p.add_argument("--pairs", help="also write the hints as a table (CSV)")
    p.add_argument(
        "--numbers",
        help="also write the winding of every piece as a table (CSV); needs no fit",
    )
    p.add_argument("--workers", **cores)
    p.set_defaults(run=do_hints)

    a = cli.parse_args(argv)
    if a.z[0] >= a.z[1]:
        cli.error("--z needs LOW below HIGH")
    if getattr(a, "margin", 0) < 0:
        cli.error("--margin can't be negative")
    try:
        a.run(a)
    except (ValueError, FileNotFoundError) as e:
        raise SystemExit(f"wraplink: {e}") from None


if __name__ == "__main__":
    main()
