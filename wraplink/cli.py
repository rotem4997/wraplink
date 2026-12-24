"""Command line: download, umbilicus, hints."""

import argparse
import csv
import json
import os
from pathlib import Path

from . import __version__, centre, download, hints, pieces
from .lasagna import Lasagna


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
    if a.inputs:
        root, given = Path(a.inputs).parent, json.loads(Path(a.inputs).read_text())
        manifest = manifest or root / given["lasagna"]["manifest"]
        if not centre_file:
            centre_file = root / given["umbilicus"]["path"]
            scale = given["umbilicus"].get("coordinate_scale", 1)
        scroll = given["scroll"]
        if not sense:
            sense = scroll.get("spiral_outward_sense", "").upper()
        if not sense and "left_handed_coordinates" in scroll:
            same = (
                scroll["left_handed_coordinates"]
                == scroll["z_direction_is_top_to_bottom"]
            )
            sense = "CW" if same else "ACW"  # Villa's own rule
    if not (manifest and centre_file and sense):
        raise ValueError("give --inputs, or all of --lasagna, --umbilicus and --sense")
    return manifest, pieces.umbilicus(centre_file) * scale, sense


def do_hints(a):
    z0, z1 = a.z
    manifest, centres, sense = scroll_inputs(a)
    names, grids = pieces.load_all(a.pieces, a.piece_scale, (z0, z1))
    print(f"{len(grids)} pieces in z {z0:.0f} to {z1:.0f}", flush=True)
    found = hints.landings(Lasagna(manifest), grids, centres, z0, z1, a.workers)
    pairs = hints.vote(found)
    if not pairs:
        raise SystemExit(
            f"no hints: {len(found.z)} landings, none of them enough for a pair"
        )
    cross = hints.crossings(found, pairs, hints.unwrapped(grids, centres))
    windings = hints.solve(pairs, cross, sense)
    points = hints.pick(found, pairs, cross, windings, grids, z0, z1)
    Path(a.out).write_text(json.dumps(hints.collections(points)))
    moved = sum(w != p.winding for w, p in zip(windings, pairs))
    print(
        f"{len(found.z)} landings, {len(pairs)} pairs of pieces, "
        f"{moved} counts changed when all pairs were solved together"
    )
    print(f"wrote {a.out}: {len(points)} point pairs")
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
    p.add_argument("--out", default="hints.json", help="VC3D point collections")
    p.add_argument("--pairs", help="also write the hints as a table (CSV)")
    p.add_argument("--workers", **cores)
    p.set_defaults(run=do_hints)

    a = cli.parse_args(argv)
    if a.z[0] >= a.z[1]:
        cli.error("--z needs LOW below HIGH")
    try:
        a.run(a)
    except (ValueError, FileNotFoundError) as e:
        raise SystemExit(f"wraplink: {e}") from None


if __name__ == "__main__":
    main()
