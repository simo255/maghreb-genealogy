"""Optional integration check. Only run with the reviewed upstream snapshots."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from engine import case, outputs

s = case.empty()
case.ingest(s, json.loads(Path("tests/synthetic.json").read_text("utf8")))
data = outputs.ged(s, True)
with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "synthetic.ged"
    for label, text in [
        ("base", data),
        ("date", data.replace("DATE 1900", "DATE 1940")),
    ]:
        path.write_text(text, "utf8")
        for name, cmd in [
            ("autoresearch-genealogy", ["scripts/family_tree.py", "check", "--strict"]),
            ("ex-ussr-kinship-research", ["scripts/check_gedcom.py"]),
            ("genealogy-research", ["scripts/gedcom_check.py"]),
            ("family-tree-skill", ["skills/family-tree/scripts/verify.py"]),
        ]:
            out = subprocess.run(
                [sys.executable, "-B", "-X", "utf8", *cmd, str(path)],
                cwd=Path(".audit") / name,
                capture_output=True,
                encoding="utf8",
                timeout=20,
            )
            print(label, name, out.returncode, (out.stdout + out.stderr).strip()[:500])
