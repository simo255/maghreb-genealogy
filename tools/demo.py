"""Generate a shareable preview using only the committed fictional fixture."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from engine import case, outputs, research

state = case.empty()
case.ingest(state, json.loads(Path("tests/synthetic.json").read_text("utf8")))
state["documents"]["demo"] = dict(
    method="text", text="Fatima Bennani, fille de Mohamed Bennani"
)
research.run(state)
with TemporaryDirectory() as directory:
    report = outputs.export(state, directory)
    html = (report / "index.html").read_text("utf8")
    Path("docs/demo.html").write_text(
        html.replace("Private atlas", "Synthetic demonstration"), "utf8"
    )
