"""Read single slices of a published Lasagna prediction (sheet normals and sheet density)."""

import json
from pathlib import Path

import numcodecs
import numpy as np


class Lasagna:
    """The nx, ny and grad_mag groups of a `.lasagna.json` manifest, read slice by slice."""

    def __init__(self, manifest):
        self.root = Path(manifest).parent
        meta = json.loads(Path(manifest).read_text())
        groups = meta["groups"]
        missing = [c for c in ("nx", "ny", "grad_mag") if c not in groups]
        if missing:
            raise ValueError(f"{manifest} has no {', '.join(missing)}")
        steps = {
            2 ** groups[c]["scaledown"] * meta.get("source_to_base", 1.0)
            for c in ("nx", "ny", "grad_mag")
        }
        if len(steps) != 1:
            raise ValueError("nx, ny and grad_mag must share one resolution")
        self.voxel = steps.pop()  # full-size voxels per Lasagna voxel
        self.full = self.voxel  # stays so when hints.py works in another unit
        # stored grad_mag byte -> sheets per Lasagna voxel
        self.density = (
            meta["grad_mag_factor"] / meta["grad_mag_encode_scale"] * self.voxel
        )
        self.path, self.meta, self.codec = {}, {}, {}
        for c in ("nx", "ny", "grad_mag"):
            self.path[c] = self.root / groups[c]["zarr"]
            info = json.loads((self.path[c] / ".zarray").read_text())
            if info["dtype"] != "|u1" or info["order"] != "C":
                raise ValueError(f"unexpected array layout in {self.path[c]}")
            self.meta[c] = info
            comp = info["compressor"]
            self.codec[c] = numcodecs.get_codec(comp) if comp else None
        self.shape = tuple(self.meta["nx"]["shape"])

    def slab(self, channel, z):
        """One z slice as bytes. Chunks that were never written hold no prediction and read as 0."""
        info, codec = self.meta[channel], self.codec[channel]
        cz, cy, cx = info["chunks"]
        _, ny, nx = info["shape"]
        out = np.zeros((-(-ny // cy) * cy, -(-nx // cx) * cx), np.uint8)
        row = self.path[channel] / str(z // cz)
        if not row.is_dir():
            raise FileNotFoundError(
                f"no Lasagna data at full-size z {int(z * self.full)} ({row}); "
                "run `wraplink download` for that range"
            )
        for file in row.glob("*/*"):
            y, x = int(file.parent.name), int(file.name)
            raw = file.read_bytes()
            block = np.frombuffer(codec.decode(raw) if codec else raw, np.uint8)
            out[y * cy : (y + 1) * cy, x * cx : (x + 1) * cx] = block.reshape(
                cz, cy, cx
            )[z % cz]
        return out

    def normals(self, z):
        """In-plane part of the sheet normal (x, y), each -1 to 1, and where there is a prediction."""
        a, b = (self.slab(c, z).astype(np.float32) for c in ("nx", "ny"))
        known = (a > 0) | (b > 0)
        return (a - 128) / 127 * known, (b - 128) / 127 * known, known

    def sheets(self, z):
        """Sheets per Lasagna voxel."""
        return self.slab("grad_mag", z).astype(np.float32) * self.density
