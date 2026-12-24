"""Get the published PHerc1667 wraps w028-w033 and cut them with OneSheet, as in our test.

usage: prepare_1667.py ONESHEET_CHECKOUT DEST
Run it in OneSheet's own environment: cd ONESHEET_CHECKOUT && uv run --frozen python .../prepare_1667.py . DEST
"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import requests
import tifffile

BUCKET = "https://vesuvius-challenge-open-data.s3.amazonaws.com/"
SCAN = "20251217075048"
WRAPS = [f"w{i:03d}" for i in range(28, 34)]
SHAPE = (
    np.array([952, 952, 2318]) * 16 - 16
)  # OneSheet refuses points outside Lasagna's grid


def folders():
    r = requests.get(
        BUCKET,
        params={"list-type": "2", "delimiter": "/", "prefix": "PHerc1667/segments/"},
        timeout=60,
    )
    r.raise_for_status()
    names = re.findall(r"<Prefix>PHerc1667/segments/([^<]+)/</Prefix>", r.text)
    return {
        w: next(n for n in names if f"-{w}_" in n and "merged" not in n) for w in WRAPS
    }


def fetch(name, dest):
    """One wrap in full-size voxels of the 2.4 micron scan."""
    dest.mkdir(parents=True, exist_ok=True)
    base = (
        f"{BUCKET}PHerc1667/segments/{name}/mesh/{name[:14]}-on-{SCAN}-2.399um.tifxyz/"
    )
    for file in ("x.tif", "y.tif", "z.tif", "meta.json"):
        if not (dest / file).exists():
            r = requests.get(base + file, timeout=180)
            r.raise_for_status()
            (dest / file).write_bytes(r.content)


def main():
    repo, dest = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    sys.path[:0] = [str(repo / "src/winding"), str(repo / "src/labels")]
    import clean_mesh  # OneSheet; its PHerc1667 scan entry exists but its command line does not offer it

    clean_mesh.FINE["PHerc1667"] = SCAN
    inside = []
    for wrap, name in folders().items():
        fetch(name, dest / "wraps" / wrap)
        xyz = np.stack(
            [tifffile.imread(dest / "wraps" / wrap / f"{a}.tif") for a in "xyz"], -1
        )
        xyz[~(xyz < SHAPE).all(-1)] = -1
        cut = dest / "clipped" / wrap
        cut.mkdir(parents=True, exist_ok=True)
        for i, a in enumerate("xyz"):
            tifffile.imwrite(cut / f"{a}.tif", xyz[..., i])
        meta = json.loads((dest / "wraps" / wrap / "meta.json").read_text())
        (cut / "meta.json").write_text(json.dumps(meta))
        inside.append(str(cut))
    sys.argv = ["clean_mesh", "--scroll", "PHerc1667", *inside, str(dest / "pieces")]
    clean_mesh.main()


if __name__ == "__main__":
    main()
