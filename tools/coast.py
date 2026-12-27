"""Clip Natural Earth 1:50m coast to the Moroccan event map (see docs/Audit.md)."""

import json
from pathlib import Path

segments = []


def lines():
    for feature in json.loads(Path(".audit-coast.geojson").read_text("utf8"))[
        "features"
    ]:
        geometry = feature["geometry"]
        if geometry["type"] == "MultiLineString":
            yield from geometry["coordinates"]
        else:
            yield geometry["coordinates"]


for points in lines():
    line = []
    for lon, lat in points:
        if -12.5 <= lon <= 2.5 and 26.5 <= lat <= 37.5:
            line.append(f"{(lon + 12) * 100:.1f},{(37 - lat) * 100:.1f}")
        elif line:
            segments.append(line)
            line = []
    segments.append(line)
path = "".join("M" + " ".join(line) for line in segments if len(line) > 1)
Path("engine/coast.svg").write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 1000" preserveAspectRatio="none"><path fill="none" stroke="#639594" stroke-width="4" d="'
    + path
    + '"/></svg>',
    "utf8",
)
