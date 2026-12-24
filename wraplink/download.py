"""Fetch the part of a public Lasagna prediction that a z range needs."""

import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

BUCKET = "https://vesuvius-challenge-open-data.s3.amazonaws.com/"


def listing(session, prefix, folders=False):
    """Keys below a prefix, or only its direct sub-folders."""
    out, token = [], None
    while True:
        query = {"list-type": "2", "prefix": prefix}
        if folders:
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
    if not runs:
        raise SystemExit(f"no public Lasagna prediction for {scroll} {volume or ''}")
    if len(runs) > 1:
        names = ", ".join(p.split("/")[-2] for p in runs)
        raise SystemExit(f"several predictions, choose one with --volume: {names}")
    run, dest = runs[0], Path(dest)

    def fetch(key):
        file = dest / key[len(run) :]
        if file.exists():
            return
        r = session.get(BUCKET + key, timeout=60)
        r.raise_for_status()
        file.parent.mkdir(parents=True, exist_ok=True)
        part = file.with_name(file.name + ".part")
        part.write_bytes(r.content)
        part.rename(file)

    r = session.get(
        BUCKET, params={"list-type": "2", "delimiter": "/", "prefix": run}, timeout=60
    )
    r.raise_for_status()
    top = [k for k in re.findall("<Key>([^<]*)", r.text) if k.endswith(".lasagna.json")]
    if len(top) != 1:
        raise SystemExit(f"no manifest in {run}")
    fetch(top[0])
    manifest = dest / top[0][len(run) :]
    meta = json.loads(manifest.read_text())
    keys, rows = [], []
    for c in ("nx", "ny", "grad_mag"):
        group = meta["groups"][c]
        store = group["zarr"].split("/")[0]
        keys += [f"{run}{store}/{f}" for f in (".zattrs", ".zgroup")]
        keys += [f"{run}{group['zarr']}/{f}" for f in (".zarray", ".zattrs")]
        chunk = 32 * 2 ** group["scaledown"] * meta.get("source_to_base", 1.0)
        rows += [
            f"{run}{group['zarr']}/{i}/"
            for i in range(int(z0 // chunk), int(z1 // chunk) + 1)
        ]
    with ThreadPoolExecutor(workers) as pool:
        for found in pool.map(lambda p: listing(session, p), rows):
            keys += found
        for n, _ in enumerate(pool.map(fetch, keys), 1):
            if n % 2000 == 0:
                print(f"{n} of {len(keys)} files", flush=True)
    return manifest
