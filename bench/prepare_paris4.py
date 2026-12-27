"""Get OneSheet's pieces of the unchecked PHercParis4 traces in a z window, and write what wraplink and Villa need.

usage: prepare_paris4.py ONESHEET_CHECKOUT DEST LOW HIGH     (z in 9.6 micron voxels, for example 13400 14400)
Run it in OneSheet's own environment: cd ONESHEET_CHECKOUT && uv run --frozen python .../prepare_paris4.py . DEST 13400 14400
Downloads 283 MB once. The pieces are by OneSheet, from traces of the Vesuvius Challenge, CC BY-NC 4.0.
"""

import json
import sys
import zipfile
from pathlib import Path

import requests

BUCKET = "https://vesuvius-challenge-open-data.s3.amazonaws.com/"
SCAN = "20260411134726"
UMBILICUS = f"PHercParis4/representations/umbilicus/{SCAN}-umbilicus-20260524235033.json"
PIECES = "https://github.com/praysimanjuntak/onesheet/releases/download/v0.19.0/onesheet-paris4.zip"
INPUTS = {
    "schema_version": 1,
    "volume_uuid": SCAN,
    "scroll": {
        "name": "PHercParis4",
        "voxel_size_um": 2.4,
        "base_shape_zyx": [75784, 32693, 32693],
        "z_direction_is_top_to_bottom": True,
        "left_handed_coordinates": True,
        "num_windings": 70,
    },
    "umbilicus": {"path": "umbilicus.json", "coordinate_scale": 1},
    "lasagna": {"manifest": f"lasagna/PHercParis4-{SCAN}-las-sd2-5b17ff6c.lasagna.json"},
}


def fetch(url, file):
    if file.exists():
        return
    part = file.with_name(file.name + ".part")
    with requests.get(url, timeout=180, stream=True) as r:
        r.raise_for_status()
        with part.open("wb") as f:
            for block in r.iter_content(1 << 20):
                f.write(block)
    part.rename(file)


def main():
    repo, dest = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    low, high = int(sys.argv[3]), int(sys.argv[4])
    dest.mkdir(parents=True, exist_ok=True)
    fetch(BUCKET + UMBILICUS, dest / "umbilicus.json")
    (dest / "inputs.json").write_text(json.dumps(INPUTS, indent=1))
    fetch(PIECES, dest / "onesheet-paris4.zip")
    with zipfile.ZipFile(dest / "onesheet-paris4.zip") as z:
        z.extractall(dest)

    sys.path[:0] = [str(repo / "src/winding"), str(repo / "src/labels")]
    import fit_pool

    pool = next(p.parent for p in sorted(dest.rglob("labels-*.jsonl")))
    fit_pool.main(pool, low, high, dest / "pieces")


if __name__ == "__main__":
    main()
