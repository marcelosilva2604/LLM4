"""Minimal reader for the 2022 NHAMCS emergency department public-use file (fixed width). Set NHAMCS_DIR to the folder holding `ed2022` and `doc22-ed-508.txt`."""
import os, re
from pathlib import Path
import numpy as np, pandas as pd
RAW = Path(os.environ.get("NHAMCS_DIR", "data/raw/nhamcs/2022"))
FIELDS = ["AGE", "AGEFL", "SEX", "SEXFL", "ARREMS", "TEMPF", "PULSE", "RESPR", "BPSYS", "BPDIAS", "POPCT", "PAINSCALE", "IMMEDR", "DOA"]


def positions():
    pos = {}
    for l in (RAW / "doc22-ed-508.txt").read_text().splitlines():
        m = re.match(r"^\s*\d+\s+(\d+)\s+(\d+)(?:-(\d+))?\s+\[(\w+)\]", l)
        if m:
            pos[m.group(4)] = (int(m.group(2)) - 1, int(m.group(3) or m.group(2)))
    return pos


def load():
    pos = positions()
    d = pd.read_fwf(RAW / "ed2022", colspecs=[pos[f] for f in FIELDS], names=FIELDS, header=None, dtype=str)
    d["case_id"] = np.arange(1, len(d) + 1)
    for f in FIELDS:
        d[f] = pd.to_numeric(d[f], errors="coerce")
    return d
