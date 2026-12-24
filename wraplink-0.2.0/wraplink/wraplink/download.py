"""Fetch the part of a public Lasagna prediction that a z range needs."""

import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

BUCKET = "https://vesuvius-challenge-open-data.s3.amazonaws.com/"


def listing(session, prefix, folders=False, flat=False):
    """Keys below a prefix, only its direct sub-folders, or (flat) only the files right in it."""
    out, token = [], None
    while True:
        query = {"list-type": "2", "prefix": prefix}
        if folders or flat:
            query["delimiter"] = "/"
        if token:
            query["continuation-token"] = token
        r = session.get(BUCKET, params=query, timeout=60)
        r.raise_for_status()
        tag = "CommonPrefixes><Prefix" if folders else "Key"
        out += re.findall(f"<{tag}>([^<]*)", r.text)
        more = re.search("<NextContinuationToken>([^<]*)", r.text)
        if not more:
            return out
        token = more[1]


def lasagna(scroll, z0, z1, dest, volume=None, workers=32):
    """Download nx, ny and grad_mag for full-size z0 to z1; returns the path of the manifest."""
    session = requests.Session()
    session.mount(
        "https://",
        requests.adapters.HTTPAdapter(pool_maxsize=workers, max_retries=5),
    )
    base = f"{scroll}/representations/predictions/lasagna/"
    runs = [p for p in listing(session, base, True) if not volume or f"/{volume}" in p]
    manifests = {}
    for p in runs:  # some folders are published without a manifest; they cannot be used
        found = [k for k in listing(session, p, flat=True) if k.endswith(".lasagna.json")]
        if len(found) == 1:
            manifests[p] = found[0]
    if not manifests:
        raise ValueError(f"no usable public Lasagna prediction for {scroll} {volume or ''}")
    if len(manifests) > 1:
        names = ", ".join(p.split("/")[-2] for p in manifests)
        raise ValueError(f"several predictions, choose one with --volume: {names}")
    run, top = next(iter(manifests.items()))
    dest = Path(dest)

    def fetch(key, needed=True):
        file = dest / key[len(run) :]
        if file.exists():
            return
        r = session.get(BUCKET + key, timeout=60)
        if r.status_code == 404 and not needed:
            return
        r.raise_for_status()
        file.parent.mkdir(parents=True, exist_ok=True)
        part = file.with_name(file.name + ".part")
        part.write_bytes(r.content)
        part.rename(file)

    fetch(top)
    manifest = dest / top[len(run) :]
    meta = json.loads(manifest.read_text())
    record = meta.get("provenance")
    if isinstance(record, str) and record and record == Path(record).name:
        fetch(run + record)  # Villa's fitter refuses the manifest without it
    keys, rows = [], {}
    for c in ("nx", "ny", "grad_mag"):
        group = meta["groups"].get(c)
        if not group:
            raise ValueError(f"the prediction {run} has no {c}, which wraplink needs")
        store = group["zarr"].split("/")[0]
        # descriptions of the store, which not every prediction has
        for extra in (f"{store}/.zattrs", f"{store}/.zgroup", f"{group['zarr']}/.zattrs"):
            fetch(run + extra, needed=False)
        array = f"{group['zarr']}/.zarray"
        fetch(run + array)
        info = json.loads((dest / array).read_text())
        voxel = 2 ** group["scaledown"] * meta.get("source_to_base", 1.0)
        thick = info["chunks"][0] * voxel  # full-size height of one layer of chunks
        high = info["shape"][0] * voxel
        if z0 >= high or z1 <= 0:
            raise ValueError(f"{scroll} is {high:.0f} full-size voxels high; asked: {z0:.0f} to {z1:.0f}")
        last = int((min(z1, high) - 1) // thick)
        for i in range(int(max(z0, 0) // thick), last + 1):
            rows[f"{run}{group['zarr']}/{i}/"] = c
    with ThreadPoolExecutor(workers) as pool:
        some = dict.fromkeys(("nx", "ny", "grad_mag"), 0)
        for (row, c), found in zip(rows.items(), pool.map(lambda p: listing(session, p), rows)):
            keys += found
            some[c] += len(found)
        empty = [c for c, n in some.items() if not n]
        if empty:
            raise ValueError(
                f"the public prediction holds no {', '.join(empty)} data between z {z0:.0f} and "
                f"{z1:.0f}; nothing usable was downloaded"
            )
        for n, _ in enumerate(pool.map(fetch, keys), 1):
            if n % 2000 == 0:
                print(f"{n} of {len(keys)} files", flush=True)
    return manifest
