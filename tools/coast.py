"""Clip Natural Earth 1:50m coast to the Moroccan event map (see docs/Audit.md)."""

import json
from pathlib import Path

LON_MIN, LON_MAX = -18.0, 1.0
LAT_MIN, LAT_MAX = 20.0, 37.0
SCALE = 100
WIDTH = int((LON_MAX - LON_MIN) * SCALE)
HEIGHT = int((LAT_MAX - LAT_MIN) * SCALE)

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
        if LON_MIN - 0.5 <= lon <= LON_MAX + 0.5 and LAT_MIN - 0.5 <= lat <= LAT_MAX + 0.5:
            line.append(
                f"{(lon - LON_MIN) * SCALE:.1f},{(LAT_MAX - lat) * SCALE:.1f}"
            )
        elif line:
            segments.append(line)
            line = []
    segments.append(line)

path = "".join("M" + " ".join(line) for line in segments if len(line) > 1)

# Subtle degree graticule every 5 degrees with discreet labels
grat = []
for lat in (25, 30, 35):
    y = (LAT_MAX - lat) * SCALE
    grat.append(
        f'<line x1="0" y1="{y}" x2="{WIDTH}" y2="{y}" stroke="#b8cfc7" stroke-width="1.5" stroke-dasharray="10 10" opacity="0.65"/>'
        f'<text x="16" y="{y - 10}" fill="#536e69" font-size="36" font-family="system-ui,sans-serif" font-weight="600" opacity="0.72">{lat}°N</text>'
    )
for lon in (-15, -10, -5, 0):
    x = (lon - LON_MIN) * SCALE
    lbl = f"{abs(lon)}°W" if lon < 0 else "0°"
    grat.append(
        f'<line x1="{x}" y1="0" x2="{x}" y2="{HEIGHT}" stroke="#b8cfc7" stroke-width="1.5" stroke-dasharray="10 10" opacity="0.65"/>'
        f'<text x="{x + 12}" y="{HEIGHT - 22}" fill="#536e69" font-size="36" font-family="system-ui,sans-serif" font-weight="600" opacity="0.72">{lbl}</text>'
    )

svg = (
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" preserveAspectRatio="none">'
    + "".join(grat)
    + f'<path fill="none" stroke="#9fc3bc" stroke-width="14" stroke-linejoin="round" stroke-linecap="round" opacity="0.45" d="{path}"/>'
    + f'<path fill="none" stroke="#457f7e" stroke-width="4.5" stroke-linejoin="round" stroke-linecap="round" d="{path}"/>'
    + "</svg>"
)
Path("engine/coast.svg").write_text(svg, "utf8")
