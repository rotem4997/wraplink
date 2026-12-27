"""Get published PHerc0139 wraps, cut them with OneSheet as in our tests, and write what wraplink and Villa need.

usage: prepare_0139.py ONESHEET_CHECKOUT DEST FIRST LAST      (wraps, for example 23 33)
Run it in OneSheet's own environment: cd ONESHEET_CHECKOUT && uv run --frozen python .../prepare_0139.py . DEST 23 33
OneSheet needs up to five minutes a wrap, most of it download.
"""

import json
import re
import shutil
import sys
from pathlib import Path

import requests

BUCKET = "https://vesuvius-challenge-open-data.s3.amazonaws.com/"
SCAN = "20260102150214"
UMBILICUS = f"PHerc0139/representations/umbilicus/{SCAN}-umbilicus-20260826112529.json"
NOT_USED = "20260130000001-w030_202601301912"  # w030 is published twice; we took the older one
INPUTS = {
    "schema_version": 1,
    "volume_uuid": SCAN,
    "scroll": {
        "name": "PHerc0139",
        "voxel_size_um": 2.399,
        "base_shape_zyx": [76953, 26511, 26511],
        "z_direction_is_top_to_bottom": True,
        "left_handed_coordinates": False,
        "num_windings": 70,
    },
    "umbilicus": {"path": "umbilicus.json", "coordinate_scale": 1},
    "lasagna": {"manifest": f"lasagna/PHerc0139-{SCAN}-lasagna-20260724.lasagna.json"},
}


def segments(first, last):
    """Full names of the published wraps, as OneSheet wants them."""
    query = {"list-type": "2", "delimiter": "/", "prefix": "PHerc0139/segments/"}
    r = requests.get(BUCKET, params=query, timeout=60)
    r.raise_for_status()
    names = re.findall(r"<Prefix>PHerc0139/segments/([^<]+)/</Prefix>", r.text)
    out = []
    for w in range(first, last + 1):
        found = [n for n in names if f"-w{w:03d}_" in n and "merged" not in n and n != NOT_USED]
        if len(found) != 1:
            raise SystemExit(f"expected one published wrap w{w:03d}, found {found}")
        out += found
    return out


def main():
    repo, dest = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    names = segments(int(sys.argv[3]), int(sys.argv[4]))
    dest.mkdir(parents=True, exist_ok=True)
    r = requests.get(BUCKET + UMBILICUS, timeout=60)
    r.raise_for_status()
    (dest / "umbilicus.json").write_bytes(r.content)
    (dest / "inputs.json").write_text(json.dumps(INPUTS, indent=1))

    sys.path[:0] = [str(repo / "src/winding"), str(repo / "src/labels")]
    import clean_mesh

    sys.argv = ["clean_mesh", "--scroll", "PHerc0139", *names, str(dest / "pieces")]
    clean_mesh.main()
    # the wraps themselves, in full-size voxels, are what a fit is scored on (keys.py)
    for name in names:
        shutil.copytree(
            clean_mesh.SCANS["PHerc0139"][1] / "meshes" / name,
            dest / "wraps" / name,
            dirs_exist_ok=True,
        )


if __name__ == "__main__":
    main()
